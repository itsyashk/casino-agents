"""Poker tilt natural experiment, step 1 of 2 (ticket #16): extract all-in shocks and what came after.

Design: in a heads-up all-in before the river where both hands are shown, the rest of the board is
random once the money is in. So players with the same equity who lost vs won differ only by luck.
For each such hand (both players, loser and winner) we record:
  - equity at the moment the money went in (handeval: exact on flop/turn, 10k Monte Carlo preflop),
  - pot at stake S = matched chips in BB (what the loser loses), street, whether the player covered,
  - the player's previous <= 20 hands at that table (placebo baseline) and next <= 20 hands there
    (VPIP, PFR, raises / decisions, raise size as a fraction of the pot, stack), cut at a 30-min gap,
  - leaving: not dealt into any of the table's next 3 hands; gone from table hands +16..+20,
  - per-hand previous 20 hands (pre-trend), players dealt in on the shock hand (table size),
  - bystanders (S >= 50 BB): every other player dealt in, labeled by the covering player's outcome.
Only hands from the 5 money sites (IPN has no stacks or opponents' cards). Hand IDs are deduped.
Player IDs are never written: only crc32 hashes (for clustering, and the poker brain's 100 buckets).

Run (repo root, <= 4 workers):
    python -m analysis.poker_tilt --files-per-folder 16      # sample: ~16 files from every site x stake
    python -m analysis.poker_tilt                             # all files (resumable: skips finished blocks)
    python -m analysis.tilt_report                            # step 2 -> outputs/analysis/poker_tilt.{md,json}
Writes one outputs/analysis/poker_tilt_rows_v2/<SITE>_<STAKE>_<first>.npz per block of files.
"""
import argparse
import glob
import math
import os
import re
import time
import zlib
from multiprocessing import Pool

import numpy as np

from analysis.handeval import equity, score7

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "data", "poker", "phh-dataset", "repo", "data", "handhq")
OUT = os.path.join(ROOT, "outputs", "analysis", "poker_tilt_rows_v2")
SITES = ["ABS", "FTP", "ONG", "PS", "PTY"]          # IPN excluded: no stacks, no opponents' cards
RANKS, SUITS = "23456789TJQKA", "cdhs"
WINDOW, GAP, MIN_S_BB = 20, 1800, 20                # hands followed; session gap (s); smallest pot kept
POST = ["present", "vpip", "pfr", "dec", "raises", "size_sum", "size_n", "stack_bb", "pos", "n"]
# pos: 0 SB, 1 BB, 2 BTN, 3 CO, ... (PHH order p1 = SB); n = players dealt in. Used to remove position effects.


def cards(s):
    return [] if "?" in s else [RANKS.index(s[i]) * 4 + SUITS.index(s[i + 1]) for i in range(0, len(s), 2)]


def nums(s):
    return [float(x) for x in s.strip()[1:-1].split(",") if x.strip()]


def strs(s):
    return re.findall(r"'([^']*)'", s)


def read_hands(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for block in re.split(r"^\[\d+\]\s*$", text, flags=re.M)[1:]:
        yield dict(line.split(" = ", 1) for line in block.splitlines() if " = " in line)


def parse(h):
    """Replay one hand -> (summary, all-in event or None). Summary holds per-player action stats."""
    names, stacks = strs(h["players"]), nums(h["starting_stacks"])
    n, bb = len(names), float(h.get("min_bet", "0") or 0)
    if n < 2 or bb <= 0 or len(stacks) != n or not all(map(math.isfinite, stacks)):
        return None, None
    stack, contrib, bet = list(stacks), [0.0] * n, [0.0] * n
    for i, a in enumerate(nums(h.get("antes", "[]"))[:n]):
        x = min(a, stack[i]); stack[i] -= x; contrib[i] += x
    for i, b in enumerate(nums(h.get("blinds_or_straddles", "[]"))[:n]):
        x = min(b, stack[i]); stack[i] -= x; contrib[i] += x; bet[i] = x
    max_bet, folded, board, shown, last_bet_board = max(bet), [False] * n, [], {}, 0
    st = {k: [0.0] * n for k in POST[1:7]}
    for a in strs(h["actions"]):
        p = a.split()
        if p[0] == "d":
            if p[1] == "db":
                board += cards(p[2]); bet = [0.0] * n; max_bet = 0.0
            continue
        k, op = int(p[0][1:]) - 1, p[1]
        if op == "sm":
            if len(p) > 2 and len(cards(p[2])) == 2:
                shown[k] = cards(p[2])
            continue
        if op not in ("f", "cc", "cbr"):
            continue
        last_bet_board = len(board)
        pot, to_call = sum(contrib), max(0.0, min(max_bet - bet[k], stack[k]))
        st["dec"][k] += 1
        if op == "f":
            folded[k] = True
            continue
        x = to_call if op == "cc" else min(float(p[2]) - bet[k], stack[k])
        if op == "cbr":
            st["raises"][k] += 1
            st["size_sum"][k] += min((bet[k] + x - max_bet) / max(pot + to_call, 1e-9), 5.0)
            st["size_n"][k] += 1
            st["pfr"][k] = st["pfr"][k] or float(not board)
        if not board and x > 0:
            st["vpip"][k] = 1.0
        x = max(0.0, x); stack[k] -= x; contrib[k] += x; bet[k] += x; max_bet = max(max_bet, bet[k])
    hh, mm, ss = (int(v) for v in h["time"].split(":"))
    summ = dict(t=int(h["day"]) * 86400 + hh * 3600 + mm * 60 + ss, day=int(h["day"]), names=names,
                stack_bb=[s / bb for s in stacks], pos=[i if i < 2 or n == 2 else 1 + n - i for i in range(n)],
                n=[n] * n, **st)
    alive = [i for i in range(n) if not folded[i]]
    if len(alive) != 2 or last_bet_board >= 5 or len(board) != 5 or any(i not in shown for i in alive):
        return summ, None
    a, b = alive
    s_bb = min(contrib[a], contrib[b]) / bb
    if s_bb < MIN_S_BB:
        return summ, None
    sa, sb = score7(np.array([shown[a] + board, shown[b] + board]))
    if sa == sb:
        return summ, None                                   # chop: no shock
    eq = equity(shown[a], shown[b], board[:last_bet_board])
    return summ, dict(seats=(a, b), eq=(eq, 1 - eq), lost=(int(sa < sb), int(sb < sa)), s_bb=s_bb,
                      street=[0, 0, 0, 1, 2][last_bet_board], covers=(stacks[a] > stacks[b], stacks[b] > stacks[a]))


def follow(hands, i, name, step):
    """Player's hands at this table from table position i in direction step (+1/-1), same session."""
    out, t_last, j = [], hands[i]["t"], i + step
    while 0 <= j < len(hands) and len(out) < WINDOW:
        hj = hands[j]
        if abs(hj["t"] - t_last) > GAP:
            break
        if name in hj["names"]:
            k = hj["names"].index(name)
            out.append([1.0] + [hj[c][k] for c in POST[1:]])
            t_last = hj["t"]
        j += step
    return out


def leave_flags(hands, i, name):
    """(left now, gone at +16..+20); NaN when the table recording stops or pauses > 30 min first."""
    nxt, t = [], hands[i]["t"]
    for hj in hands[i + 1:i + 21]:
        if hj["t"] - t > GAP:
            break
        nxt.append(name in hj["names"]); t = hj["t"]
    now = float(not any(nxt[:3])) if len(nxt) >= 3 else math.nan
    gone = float(not any(nxt[15:20])) if len(nxt) >= 20 else math.nan
    return now, gone


def process(task):
    site, stake, files, core, out_path = task
    if os.path.exists(out_path):
        return out_path, 0, 0, 0.0
    t0, seen, tables, events, n_core = time.time(), set(), {}, [], 0
    for fi, f in enumerate(files):
        for h in read_hands(f):
            hid = h.get("hand")
            if hid is None or hid in seen:
                continue                                    # dedupe hand IDs; skip hands without one
            seen.add(hid)
            try:
                summ, ev = parse(h)
            except (KeyError, ValueError, IndexError):
                continue                                    # malformed hand
            if summ is None:
                continue
            summ["hid"], summ["id"] = len(seen), hid        # file order breaks time ties (IDs can be strings)
            tables.setdefault(h.get("table", "?"), []).append(summ)
            if core[0] <= fi < core[1]:
                n_core += 1
                if ev:
                    events.append((h.get("table", "?"), summ, ev))
    for hs in tables.values():
        hs.sort(key=lambda s: (s["t"], s["hid"]))
    pos = {id(s): i for hs in tables.values() for i, s in enumerate(hs)}
    rows, post, pre, prearr, by_rows, by_post, by_pre = [], [], [], [], [], [], []

    def windows(hs, i, name):
        nxt, prv = follow(hs, i, name, +1), follow(hs, i, name, -1)
        a, b = (np.full((WINDOW, len(POST)), np.nan, np.float32) for _ in range(2))
        if nxt:
            a[:len(nxt)] = nxt
        if prv:
            b[:len(prv)] = prv                              # b[0] = the hand just before the shock
        return a, b, prv

    for table, summ, ev in events:
        hs, i = tables[table], pos[id(summ)]
        for side in (0, 1):
            k = ev["seats"][side]
            name = summ["names"][k]
            arr, parr, prv = windows(hs, i, name)
            post.append(arr); prearr.append(parr)
            p = np.array(prv, np.float32).reshape(-1, len(POST))
            pre.append([len(p), *(p[:, 1:7].sum(0) if len(p) else [0.0] * 6)])
            rows.append([stake, summ["day"], zlib.crc32(f"{site}:{name}".encode()) % 100,
                         zlib.crc32(f"{site}:{name}".encode()), ev["eq"][side], ev["lost"][side], ev["s_bb"],
                         ev["street"], ev["covers"][side], summ["stack_bb"][k], *leave_flags(hs, i, name),
                         SITES.index(site), zlib.crc32(summ["id"].encode()), summ["n"][0]])
        # bystander placebo: everyone else dealt in, labeled by the covering player's outcome
        cov = [s for s in (0, 1) if ev["covers"][s]]
        if not cov or ev["s_bb"] < 50:
            continue
        c = cov[0]
        for k, name in enumerate(summ["names"]):
            if k in ev["seats"]:
                continue
            arr, parr, _ = windows(hs, i, name)
            by_post.append(arr); by_pre.append(parr)
            by_rows.append([stake, summ["day"], zlib.crc32(f"{site}:{name}".encode()) % 100,
                            zlib.crc32(f"{site}:{name}".encode()), ev["eq"][c], ev["lost"][c], ev["s_bb"],
                            SITES.index(site), zlib.crc32(summ["id"].encode()), summ["n"][0]])
    cols = ["stake", "day", "bucket", "pid", "equity", "lost", "s_bb", "street", "covers", "stack_bb",
            "left_now", "gone_20", "site", "hand", "n_shock"]
    by_cols = ["stake", "day", "bucket", "pid", "equity", "lost", "s_bb", "site", "hand", "n_shock"]
    tmp = out_path + ".tmp.npz"
    np.savez(tmp, cols=np.array(cols), rows=np.array(rows, np.float64).reshape(-1, len(cols)),
             post=np.array(post, np.float32).reshape(-1, WINDOW, len(POST)),
             pre=np.array(pre, np.float32).reshape(-1, 7), hands=n_core,
             prearr=np.array(prearr, np.float32).reshape(-1, WINDOW, len(POST)),
             by_cols=np.array(by_cols), by_rows=np.array(by_rows, np.float64).reshape(-1, len(by_cols)),
             by_post=np.array(by_post, np.float32).reshape(-1, WINDOW, len(POST)),
             by_pre=np.array(by_pre, np.float32).reshape(-1, WINDOW, len(POST)))
    os.replace(tmp, out_path)
    return out_path, n_core, len(rows), time.time() - t0


def file_index(path):
    return int(re.search(r"handhq_(\d+)", path).group(1))


def make_tasks(files_per_folder, block, out):
    per_folder = []
    for folder in sorted(glob.glob(os.path.join(RAW, "*_OBFU"))):
        site, stake = os.path.basename(folder).split("-")[0], int(re.search(r"_(\d+)NLH_", folder).group(1))
        if site not in SITES:
            continue
        files = sorted(glob.glob(os.path.join(folder, "*", "*.phhs")), key=file_index)
        starts = range(0, len(files), block)
        if files_per_folder and files_per_folder < len(files):   # contiguous blocks spread over all days
            starts = sorted({int(s) for s in np.linspace(0, len(files) - block, math.ceil(files_per_folder / block))})
        tasks = []
        for s in starts:
            lo, hi = max(0, s - 1), min(len(files), s + block + 2)  # 1 file before (baseline), 2 after (follow-up)
            tasks.append((site, stake, files[lo:hi], (s - lo, s - lo + min(block, len(files) - s)),
                          os.path.join(out, f"{site}_{stake}_{file_index(files[s]):05d}.npz")))
        per_folder.append(tasks)
    tasks, i = [], 0
    while any(per_folder):                                  # round-robin so partial runs cover every folder
        if per_folder[i % len(per_folder)]:
            tasks.append(per_folder[i % len(per_folder)].pop(0))
        i += 1
    return tasks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files-per-folder", type=int, default=0, help="0 = all files")
    ap.add_argument("--block", type=int, default=16, help="consecutive core files per task")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--minutes", type=float, default=0, help="stop after this wall time (finished blocks are kept)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    tasks = make_tasks(args.files_per_folder, args.block, args.out)
    print(f"{len(tasks)} tasks, {sum(t[3][1] - t[3][0] for t in tasks)} core files -> {args.out}", flush=True)
    t0, hands, rows = time.time(), 0, 0
    with Pool(args.workers) as pool:
        for d, (path, h, r, sec) in enumerate(pool.imap_unordered(process, tasks), 1):
            hands += h; rows += r
            if h:
                print(f"[{d}/{len(tasks)}] {os.path.basename(path)}: {h} hands, {r} rows, {sec:.0f}s "
                      f"| total {hands} hands {rows} rows {time.time() - t0:.0f}s", flush=True)
            if args.minutes and time.time() - t0 > args.minutes * 60:
                print("time budget reached; stopping (rerun to resume)", flush=True)
                break                                       # leaving the `with` terminates the workers


if __name__ == "__main__":
    main()
