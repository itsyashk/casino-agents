"""Headless run: no window, N steps, writes a JSONL event log and a per-agent summary to outputs/sim/."""
import json
import random
from pathlib import Path

from .casino import Casino


def run(rounds=500, seed=0, out_dir="outputs/sim"):
    random.seed(seed)                      # pokerkit shuffles with the global RNG
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log_path, sum_path = out / f"events_seed{seed}.jsonl", out / f"summary_seed{seed}.json"
    with open(log_path, "w") as f:
        casino = Casino(seed, on_event=lambda e: f.write(json.dumps(e) + "\n"))
        for _ in range(rounds):
            casino.step()
    summary = casino.summary()
    sum_path.write_text(json.dumps(summary, indent=2))

    print(f"{'agent':16}{'trained':>8}{'rounds':>8}{'wagered':>10}{'net':>10}{'quits':>7}{'busts':>7}{'bankroll':>10}")
    for key, a in summary["agents"].items():
        print(f"{key:16}{str(a['trained']):>8}{a['rounds']:>8}{a['wagered']:>10.0f}{a['net']:>10.1f}"
              f"{a['quits']:>7}{a['busts']:>7}{a['bankroll']:>10.1f}")
    print(f"poker hands: {summary['poker_hands']}  registry loaded: {summary['registry_ok']}")
    print(f"wrote {log_path} and {sum_path}")
    return summary
