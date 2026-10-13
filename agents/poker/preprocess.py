"""Parse PHH HandHQ hand histories into per-decision poker training shards.

One example = one human decision (fold / check / call / raise-size bucket), built only from what
that player could see at that moment: position, stacks, pot, amount to call, street, board, the
earlier actions of this hand, and the player's own results in their previous hands (tilt features).
Hole cards are stored only when the data reveals them, with a source flag (see FEATURES below).

Run (from the repo root):
    python -m agents.poker.preprocess --files-per-folder 16 --block 4 --out data/processed/poker/sample   # ~20 s sample
    python -m agents.poker.preprocess --block 16                           # all non-IPN hands, ~15-25 min
Writes <out>/<SITE>_<STAKE>_<firstfile>.npz (default data/processed/poker/full) and skips shards that already exist.
"""
import argparse
import glob
import json
import math
import os
import re
import time
import zlib
from bisect import bisect
from collections import deque
from multiprocessing import Pool

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data", "poker", "phh-dataset", "repo", "data", "handhq")
OUT = os.path.join(ROOT, "data", "processed", "poker", "full")

SITES = ["ABS", "FTP", "ONG", "PS", "PTY", "IPN"]  # IPN has no stacks (inf): excluded by default
RANKS, SUITS, NO_CARD = "23456789TJQKA", "cdhs", 52
HIST_LEN = 32                                  # previous actions kept per decision (most recent)
RAISE_EDGES = (0.4, 0.6, 0.85, 1.15, 2.0)      # raise increment / (pot + to_call) bucket edges
RAISE_FRACS = (0.3, 0.5, 0.75, 1.0, 1.5, 2.5)  # representative size per bucket (used by brain.py)
ACTIONS = ["fold", "check", "call", "raise_xs", "raise_s", "raise_m", "raise_pot", "raise_l", "raise_xl", "allin"]
SESSION_GAP = 3600   # seconds without a hand before a player's session (tilt state) resets
BIG_LOSS_BB = 20     # a hand lost by >= this many big blinds counts as a "big loss"
# FEATURES
#  floats[17]: log stack, log effective stack, log pot, log to_call (all in BB), to_call/(pot+to_call),
#              raises this street, active/players, players/10, log10(BB $), then 8 tilt features
#              (prev net, last-5 net, session net, session hands, minutes since last hand,
#              recency of last big loss, session VPIP, new-session flag)
#  ints[11]:   position code (0 SB, 1 BB, 2 BTN, 3 CO, ...), players, street, hole1, hole2,
#              hole source (0 unknown, 1 seen at deal, 2 shown at showdown = future info!), board x5
#  hist[32,4]: previous actions this hand: (position+1, action+1, street, is_self); 0 rows = padding
N_FLOAT, N_INT = 17, 11


def card(c):
    return RANKS.index(c[0]) * 4 + SUITS.index(c[1])


def cards(s):
    return [] if "?" in s else [card(s[i:i + 2]) for i in range(0, len(s), 2)]


def slog(x):
    return math.copysign(math.log1p(abs(x)), x)


def pos_code(i, n):
    """0 SB, 1 BB, then 2 BTN, 3 CO, ... counting back from the button (PHH order: p1 = SB)."""
    return i if i < 2 or n == 2 else 2 + (n - 1 - i)


def nums(s):
    return [float(x) for x in s.strip()[1:-1].split(",") if x.strip()]


def strs(s):
    return re.findall(r"'([^']*)'", s)


def read_hands(path):
    """Yield one dict of raw `key = value` strings per hand section."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for block in re.split(r"^\[\d+\]\s*$", text, flags=re.M)[1:]:
        h = {}
        for line in block.splitlines():
            if " = " in line:
                k, v = line.split(" = ", 1)
                h[k] = v
        yield h


def tilt_features(st, t):
    """Player's own results in earlier hands of the current session (empty state -> new session)."""
    if st is None or t - st["t"] > SESSION_GAP:
        return [0.0] * 7 + [1.0]
    last = st["last"]
    return [slog(last[-1]) if last else 0.0, slog(sum(last)), slog(st["net"]),
            math.log1p(st["hands"]) / 5, math.log1p((t - st["t"]) / 60) / 3,
            1 / (1 + st["since_big"]) if st["since_big"] is not None else 0.0,
            st["vpip"] / st["hands"], 0.0]


def update_player(players, p, t, net, vpip):
    st = players.get(p)
    if st is None or t - st["t"] > SESSION_GAP:
        st = players[p] = {"t": t, "net": 0.0, "hands": 0, "vpip": 0, "last": deque(maxlen=5), "since_big": None}
    st["t"], st["hands"], st["vpip"] = t, st["hands"] + 1, st["vpip"] + vpip
    if net is None:
        st["since_big"] = None if st["since_big"] is None else st["since_big"] + 1
        return
    st["net"] += net
    st["last"].append(net)
    st["since_big"] = 0 if net <= -BIG_LOSS_BB else (None if st["since_big"] is None else st["since_big"] + 1)


def replay(h, site, players_state, out):
    """Replay one hand, append its decision examples to `out`, update players' tilt state."""
    names = strs(h["players"])
    n = len(names)
    stacks = nums(h["starting_stacks"])
    bb = float(h.get("min_bet", "0") or 0)
    if n < 2 or bb <= 0 or len(stacks) != n or not all(math.isfinite(s) for s in stacks):
        return 0
    stack = list(stacks)
    contrib, bet = [0.0] * n, [0.0] * n
    for i, a in enumerate(nums(h.get("antes", "[]"))[:n]):
        x = min(a, stack[i]); stack[i] -= x; contrib[i] += x
    for i, b in enumerate(nums(h.get("blinds_or_straddles", "[]"))[:n]):
        x = min(b, stack[i]); stack[i] -= x; contrib[i] += x; bet[i] = x
    max_bet, street, raises = max(bet), 0, 0
    folded, vpip = [False] * n, [0] * n
    hole, hole_src, board, hist = [[NO_CARD, NO_CARD] for _ in range(n)], [0] * n, [], []
    pos = [pos_code(i, n) for i in range(n)]
    hh, mm, ss = (int(x) for x in h.get("time", "0:0:0").split(":"))
    day = int(h.get("day", "0"))
    t = day * 86400 + hh * 3600 + mm * 60 + ss
    tilt = [tilt_features(players_state.get(p), t) for p in names]
    stake = math.log10(bb)
    examples = []
    for a in strs(h["actions"]):
        parts = a.split()
        if parts[0] == "d":
            if parts[1] == "db":
                street += 1; board += cards(parts[2]); bet = [0.0] * n; max_bet = 0.0; raises = 0
            elif parts[1] == "dh" and len(parts) > 3 and cards(parts[3]):
                k = int(parts[2][1:]) - 1; hole[k] = cards(parts[3])[:2]; hole_src[k] = 1
            continue
        k, op = int(parts[0][1:]) - 1, parts[1]
        if op == "sm":
            if len(parts) > 2 and cards(parts[2]) and hole_src[k] == 0:
                hole[k] = cards(parts[2])[:2]; hole_src[k] = 2
            continue
        if op not in ("f", "cc", "cbr"):
            continue
        pot = sum(contrib)
        to_call = max(0.0, min(max_bet - bet[k], stack[k]))
        if op == "f":
            cls = 0
        elif op == "cc":
            cls = 1 if to_call <= 0 else 2
        else:
            target = float(parts[2])
            if target - bet[k] >= stack[k] - 1e-9:
                cls = 9
            else:
                cls = 3 + bisect(RAISE_EDGES, (target - max_bet) / max(pot + to_call, 1e-9))
        can_raise = stack[k] > to_call
        legal = (0b101 if to_call > 0 else 0b010) | (0b1111111000 if can_raise else 0) | (1 << cls)
        others = [stack[j] for j in range(n) if j != k and not folded[j]]
        active = n - sum(folded)
        floats = [math.log1p(stack[k] / bb) / 5, math.log1p(min(stack[k], max(others, default=0)) / bb) / 5,
                  math.log1p(pot / bb) / 5, math.log1p(to_call / bb) / 5, to_call / max(pot + to_call, 1e-9),
                  raises / 4, active / n, n / 10, stake] + tilt[k]
        toks = [(p + 1, c + 1, s, int(j == k)) for p, c, s, j in hist[-HIST_LEN:]]
        examples.append((k, floats, [pos[k], n, street], list(board[:5]), toks, cls, legal))
        # apply the action
        if op == "f":
            folded[k] = True
        else:
            x = min(max_bet - bet[k], stack[k]) if op == "cc" else min(float(parts[2]) - bet[k], stack[k])
            x = max(0.0, x)
            stack[k] -= x; contrib[k] += x; bet[k] += x
            if op == "cbr":
                max_bet = max(max_bet, bet[k]); raises += 1
            if street == 0 and x > 0:
                vpip[k] = 1
        hist.append((pos[k], cls, street, k))
    # refund the uncalled part of the top bet (HandHQ `winnings` excludes it), so net = win - matched chips
    top = max(range(n), key=contrib.__getitem__)
    contrib[top] = min(contrib[top], max(c for j, c in enumerate(contrib) if j != top))
    # results: trust `winnings` only when non-zero; an uncontested pot goes to the last player left
    pot = sum(contrib)
    win = nums(h["winnings"]) if "winnings" in h else []
    if len(win) != n or sum(win) <= 0:
        alive = [i for i in range(n) if not folded[i]]
        win = [pot if i == alive[0] else 0.0 for i in range(n)] if len(alive) == 1 else None
    for i, p in enumerate(names):
        update_player(players_state, p, t, None if win is None else (win[i] - contrib[i]) / bb, vpip[i])
    site_id = SITES.index(site)
    buckets = [zlib.crc32(f"{site}:{p}".encode()) % 100 for p in names]
    for k, floats, head, b, toks, cls, legal in examples:
        out.append((floats, head + hole[k] + [hole_src[k]] + b + [NO_CARD] * (5 - len(b)), toks, cls, legal,
                    buckets[k], day, site_id))
    return 1


def to_arrays(rows):
    N = len(rows)
    hist = np.zeros((N, HIST_LEN, 4), np.uint8)
    for i, r in enumerate(rows):
        if r[2]:
            hist[i, HIST_LEN - len(r[2]):] = r[2]  # right-aligned: most recent action last
    return dict(floats=np.array([r[0] for r in rows], np.float16), ints=np.array([r[1] for r in rows], np.uint8),
                hist=hist, label=np.array([r[3] for r in rows], np.uint8), legal=np.array([r[4] for r in rows], np.uint16),
                bucket=np.array([r[5] for r in rows], np.uint8), day=np.array([r[6] for r in rows], np.uint8),
                site=np.array([r[7] for r in rows], np.uint8))


def process_block(task):
    """Parse a run of consecutive files from one folder (time-ordered) into one shard."""
    site, out_path, files = task
    if os.path.exists(out_path):
        return out_path, 0, 0, 0.0, True
    t0, rows, hands, players_state = time.time(), [], 0, {}
    for f in files:
        for h in read_hands(f):
            try:
                hands += replay(h, site, players_state, rows)
            except (KeyError, ValueError, IndexError):
                pass  # malformed hand: skip it
    tmp = out_path + ".tmp.npz"
    np.savez(tmp, **to_arrays(rows)) if rows else np.savez(tmp, label=np.zeros(0, np.uint8))
    os.replace(tmp, out_path)
    return out_path, hands, len(rows), time.time() - t0, False


def file_index(path):
    return int(re.search(r"handhq_(\d+)", path).group(1))


def make_tasks(sites, files_per_folder, block, limit_files, out=OUT):
    per_folder = []
    for folder in sorted(glob.glob(os.path.join(RAW, "*_OBFU"))):
        name = os.path.basename(folder)
        site, stake = name.split("-")[0], re.search(r"_(\d+)NLH_", name).group(1)
        if site not in sites:
            continue
        files = sorted(glob.glob(os.path.join(folder, "*", "*.phhs")), key=file_index)
        if files_per_folder and files_per_folder < len(files):  # contiguous blocks spread over all days
            nb = math.ceil(files_per_folder / block)
            starts = sorted({int(s) for s in np.linspace(0, len(files) - block, nb)})
            chunks = [files[s:s + block] for s in starts]
        else:
            chunks = [files[s:s + block] for s in range(0, len(files), block)]
        per_folder.append([(site, os.path.join(out, f"{site}_{stake}_{file_index(c[0]):05d}.npz"), c) for c in chunks])
    tasks, i = [], 0
    while any(per_folder):  # round-robin across folders so --limit-files samples every site/stake
        if per_folder[i % len(per_folder)]:
            tasks.append(per_folder[i % len(per_folder)].pop(0))
        i += 1
    if limit_files:
        kept, total = [], 0
        for t in tasks:
            if total >= limit_files:
                break
            kept.append(t); total += len(t[2])
        tasks = kept
    return tasks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sites", default="ABS,FTP,ONG,PS,PTY", help="comma list; IPN excluded by default (no stacks)")
    ap.add_argument("--files-per-folder", type=int, default=0, help="0 = all files")
    ap.add_argument("--block", type=int, default=8, help="consecutive files per shard (player history spans a block)")
    ap.add_argument("--limit-files", type=int, default=0, help="cap on total files (quick runs)")
    ap.add_argument("--out", default=OUT, help="shard directory (use a new one per --block/--files-per-folder setting)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    tasks = make_tasks(args.sites.split(","), args.files_per_folder, args.block, args.limit_files, args.out)
    nfiles = sum(len(t[2]) for t in tasks)
    print(f"{len(tasks)} shards from {nfiles} files -> {args.out} ({args.workers} workers)")
    t0, hands, examples, done, skipped = time.time(), 0, 0, 0, 0
    with Pool(args.workers) as pool:
        for path, h, e, sec, skip in pool.imap_unordered(process_block, tasks):
            done += 1; skipped += skip; hands += h; examples += e
            if not skip:
                print(f"[{done}/{len(tasks)}] {os.path.basename(path)}: {h} hands, {e} examples, {sec:.1f}s", flush=True)
    wall = time.time() - t0
    stats = dict(shards=len(tasks), skipped=skipped, files=nfiles, hands=hands, examples=examples,
                 wall_seconds=round(wall, 1), workers=args.workers,
                 hands_per_sec=round(hands / wall, 1) if wall else 0)
    print(json.dumps(stats))
    os.makedirs(os.path.join(ROOT, "outputs", "poker"), exist_ok=True)
    with open(os.path.join(ROOT, "outputs", "poker", "preprocess_stats.json"), "w") as f:
        json.dump(stats, f, indent=1)


if __name__ == "__main__":
    main()
