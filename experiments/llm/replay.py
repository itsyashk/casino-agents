"""Teacher-forced LLM replay on held-out house-game players (context/llm-budget.md section 3).

Each sampled decision is one prompt built from that player's real history up to that step and
their real bankroll. Nothing later is visible. Calls go only through `claude -p` on the logged-in
Claude subscription, never a billed API (see guard()), and the run stops at the first failed call.

  python -m experiments.llm.replay --brain llm --game slots --n 50     # pilot slice
  python -m experiments.llm.replay --brain all --game all --n 1000     # main house-game run

Writes outputs/llm/replay_<brain>_<game>.jsonl, one row per decision (player IDs hashed).
Reruns skip decisions already written, so a stopped run resumes where it left off.
"""
import argparse
import json
import os
import subprocess
import zlib
from collections import defaultdict

import numpy as np

from agents.brain import Observation
from agents.data import load_task
from agents.data.common import SEED, by_split
from agents.llm.client import PAID_ENV
from agents.paths import OUTPUTS

OUT = OUTPUTS / "llm"
SLOT_BETS = [1, 2, 3, 4, 5]
CHIP, MAX_CHIPS = 0.10, 20   # Newall roulette: GBP 0.10 chips, at most 20


def guard():
    """Refuse to run unless every call is bound to the Claude subscription."""
    os.environ["LLM_BACKEND"] = "claude-cli"
    for k in PAID_ENV:
        os.environ.pop(k, None)
    r = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True, encoding="utf-8")
    try:
        auth = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise SystemExit("stopped: `claude auth status` failed; log in with `claude` first")
    if auth.get("authMethod") != "claude.ai" or not auth.get("subscriptionType"):
        raise SystemExit(f"stopped: claude is not on a subscription login ({auth.get('authMethod')})")
    print(f"billing: claude.ai {auth['subscriptionType']} subscription limits only")


def decisions(game, split="test"):
    """Every non-first decision of the held-out test players (or another split), with its stratum."""
    task = load_task(game)
    out = []
    for p in by_split(task, split):
        start = task["meta"]["start"] if game == "slots" else p["start"]
        rounds = p["rounds"]
        last = len(rounds) + (game == "roulette" and p["quit"])  # roulette: final quit is a decision
        for t in range(1, last):
            hist, bank = rounds[:t], start + sum(r["net"] for r in rounds[:t])
            human = {"kind": "bet", "amount": rounds[t]["bet"]} if t < len(rounds) else {"kind": "quit", "amount": 0}
            if game == "slots":
                stratum = hist[-1]["outcome"]
                # Palmer had a fixed spin count, so humans could not stop: no quit option either.
                legal = {"actions": ["bet"], "bets": [b for b in SLOT_BETS if b <= bank]}
            else:
                cum = sum(r["net"] for r in hist)
                stratum = f"{hist[-1]['outcome']}/{'up' if cum >= 0 else 'down'}"
                bets = [round(k * CHIP, 2) for k in range(1, MAX_CHIPS + 1) if k * CHIP <= bank + 1e-9]
                legal = {"bets": bets, "min_bet": CHIP, "max_bet": bets[-1]}
            out.append({"key": f"{game}:{zlib.crc32(str(p['pid']).encode())}:{t}", "game": game, "pid": p["pid"],
                        "player": zlib.crc32(str(p["pid"]).encode()), "t": t, "stratum": stratum,
                        "bankroll": round(bank, 2), "history": hist, "legal": legal, "human": human})
    return out


def sample(rows, n):
    """Equal share per stratum; a small stratum gives all it has and the rest fill the gap (seeded)."""
    rng = np.random.default_rng(SEED)
    cells = defaultdict(list)
    for r in rows:
        cells[r["stratum"]].append(r)
    queues = [list(rng.permutation(c)) for _, c in sorted(cells.items())]
    picked = []
    while len(picked) < n and any(queues):
        for q in queues:
            if q and len(picked) < n:
                picked.append(q.pop())
    return picked


def make_brain(key):
    from agents.registry import load_brain
    brain = load_brain(key)
    if brain.llm._client is not None or not brain.llm._cli:
        raise SystemExit("stopped: brain is not on the claude -p backend")
    ask = brain.llm.ask

    def checked(*a, **k):  # stop at the first failure (usage limit, logout, refusal) instead of falling back
        out = ask(*a, **k)
        if out is None:
            raise SystemExit(f"stopped: claude -p call failed ({brain.llm.last_error}); rerun to resume")
        return out
    brain.llm.ask = checked
    return brain


def run(key, game, n):
    path = OUT / f"replay_{key}_{game}.jsonl"
    done = {json.loads(l)["key"] for l in path.open(encoding="utf-8")} if path.exists() else set()
    todo = [d for d in sample(decisions(game), n) if d["key"] not in done]
    print(f"{key} {game}: {len(done)} done, {len(todo)} to go -> {path}")
    if not todo:
        return
    brain = make_brain(key)
    with path.open("a", encoding="utf-8") as f:
        for i, d in enumerate(todo, 1):
            obs = Observation(game, d["bankroll"], d["history"], d["legal"])
            brain.reset(game, d["bankroll"])
            a = brain.act(obs)
            row = {k: d[k] for k in ("key", "game", "player", "t", "stratum", "bankroll", "human")}
            row |= {"brain": key, "llm": {"kind": a.kind, "amount": a.amount}, "thought": a.thought}
            if getattr(brain, "traces", None):
                row |= {"gut": brain.traces[-1]["reports"]["gut"], "gut_overridden": brain.traces[-1]["gut_overridden"]}
            f.write(json.dumps(row) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}  calls={brain.llm.usage['calls']}")


def summary(key, game):
    """Human vs LLM per stratum: quit rate and mean stake when betting."""
    path = OUT / f"replay_{key}_{game}.jsonl"
    rows = [json.loads(l) for l in path.open(encoding="utf-8")]
    by = defaultdict(list)
    for r in rows:
        by[r["stratum"]].append(r)
    print(f"\n{key} {game} (n={len(rows)})   stratum: quit% human/llm | mean stake human/llm")
    for s, rs in sorted(by.items()):
        q = [np.mean([r[w]["kind"] == "quit" for r in rs]) * 100 for w in ("human", "llm")]
        m = [np.mean([r[w]["amount"] for r in rs if r[w]["kind"] == "bet"] or [np.nan]) for w in ("human", "llm")]
        print(f"  {s:10} n={len(rs):4}  {q[0]:5.1f} / {q[1]:5.1f} | {m[0]:.2f} / {m[1]:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", choices=["llm", "llm_deliberate", "all"], default="all")
    ap.add_argument("--game", choices=["slots", "roulette", "all"], default="all")
    ap.add_argument("--n", type=int, default=50, help="decisions per brain per game")
    args = ap.parse_args()
    guard()
    OUT.mkdir(parents=True, exist_ok=True)
    keys = ["llm", "llm_deliberate"] if args.brain == "all" else [args.brain]
    games = ["slots", "roulette"] if args.game == "all" else [args.game]
    for k in keys:
        for g in games:
            run(k, g, args.n)
            summary(k, g)


if __name__ == "__main__":
    main()
