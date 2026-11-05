"""Pilot 5b: the Deal or No Deal luck test on Claude (closed weights, `claude -p` on the subscription).

Same prompts as experiments.llm.dond_shock ("none" vs "note" = one sentence on this round's luck), asking for a
chance (0-100) that the contestant takes the deal. Effect = bad-luck minus middle-luck deal chance inside
offer/EV bins (dond_shock.effect). Human: -6.1 [-9.9, -1.8] points. Resumable; about 2,700 calls.
    python -m experiments.llm.dond_claude [--model claude-haiku-5-5] [--workers 4]
"""
import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from agents.llm.client import LLMClient
from experiments.llm.dond_shock import PROMPTS, SYSTEM, effect
from experiments.llm.replay import OUT, guard

ASK = "Will they accept the deal? Answer with one word: deal or no."
PROB = "Give the chance (0 to 100) that they accept the deal, and one short sentence of reasoning."
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["p_deal", "thought"],
          "properties": {"p_deal": {"type": "number"}, "thought": {"type": "string"}}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    guard()
    rows = json.loads(PROMPTS.read_text())
    path = OUT / f"dond_claude_{a.model}.jsonl"
    done = {(r["i"], r["cond"]) for r in map(json.loads, path.open(encoding="utf-8"))} if path.exists() else set()
    llm, lock = LLMClient(max_calls_per_session=10 ** 9), threading.Lock()
    todo = [(i, c) for i in range(len(rows)) for c in ("none", "note") if (i, c) not in done]
    print(f"{len(done)} done, {len(todo)} to go -> {path}", flush=True)

    def one(ic):
        i, c = ic
        r = llm.ask(a.model, SYSTEM, rows[i][c].replace(ASK, PROB), SCHEMA)
        return i, c, r

    with path.open("a", encoding="utf-8") as f, ThreadPoolExecutor(a.workers) as ex:
        for n, fu in enumerate(as_completed([ex.submit(one, x) for x in todo]), 1):
            i, c, r = fu.result()
            if r:
                with lock:
                    f.write(json.dumps({"i": i, "cond": c, "p": min(max(float(r["p_deal"]), 0), 100) / 100,
                                        "thought": r["thought"]}) + "\n"); f.flush()
            if n % 200 == 0:
                print(f"  {n}/{len(todo)}", flush=True)
    got = {}
    for r in map(json.loads, path.open(encoding="utf-8")):
        got[(r["i"], r["cond"])] = r["p"]
    for c in ("none", "note"):
        keep = [i for i in range(len(rows)) if (i, c) in got]
        p = np.array([got[(i, c)] for i in keep])
        print(c, f"n={len(keep)} effect={effect([rows[i] for i in keep], p):+.1f} points, mean p_deal={p.mean():.3f}")


if __name__ == "__main__":
    main()
