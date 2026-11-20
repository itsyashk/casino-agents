"""Dump every number the new deck charts use into one JSON (from paper/make_figures.py and the scored reports)."""
import json, sys
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(ROOT / "paper"))
import make_figures as mf
e = mf.est
d = {"raise_share": {"after a loss": 41.4, "after a win": 18.4}}
d["habit"] = {"stronger": list(e(mf.hab_top)), "other": list(e(mf.hab_bot))}
f1 = mf.fig1
d["breakeven"] = {"back to even": list(e(f1[4][1])), "still down": list(e(f1[5][1]))}
d["odds"] = {k: [list(p) for p in mf.f3[k]] for k in ("people", "A1")}
d["agents"] = {k: {"stronger": list(e(mf.sc["habit"]["1000"][k]["E"]["stronger"])), "other": list(e(mf.sc["habit"]["1000"][k]["E"]["other"]))}
               for k in ("human", "A1", "A2", "A3", "H1", "L3")}
s = json.loads((ROOT / "outputs/analysis/slot_bench.json").read_text(encoding="utf-8"))["scores"]
d["slot"] = {m: [100 * v["addiction"]["value"]] + [100 * x for x in v["addiction"]["range95"]] for m, v in s.items()}
t = json.loads((ROOT / "outputs/analysis/addiction_target.json").read_text(encoding="utf-8"))["means"]
d["target"] = {c: {"aggr": 100 * t[c]["aggressiveness"], "bust": 100 * t[c]["bust"]} for c in t}
(OUT / "deck_data.json").write_text(json.dumps(d, indent=1, default=float))
print(json.dumps(d, default=float)[:3000])
