"""Persona-trial numbers for the deck -> data/persona.json.

Reads the scored report (outputs/analysis/persona_trials.md and .json from
experiments.addiction.persona_trials_score). Usage: python persona_data.py <analysis dir>
"""
import json, re, sys
from pathlib import Path

src = Path(sys.argv[1])
md = (src / "persona_trials.md").read_text(encoding="utf8")
js = json.loads((src / "persona_trials.json").read_text(encoding="utf8"))
row = re.compile(r"^\| (\w+) \| (\d)/(\d) \| (target|none) \| (\d+) \| ([\d.]+) \[[^|]*\| [^|]*\| ([\d.]+) \[")

out = {}
for block in re.split(r"^## ", md, flags=re.M)[1:]:
    model = block.split("\n", 1)[0].strip()
    P = {}
    for line in block.splitlines():
        m = row.match(line)
        if m:
            name, lg, rk, cond, n, bust, share = m.groups()
            p = P.setdefault(name, {"logic": int(lg), "risk": int(rk)})
            p[cond] = {"runs": int(n), "bust": round(100 * float(bust)), "share": round(100 * float(share), 1)}
    words = next(x["words"] for x in js["models"] if x["model"] == model)
    agg = {}
    for cond in ("target", "none"):
        ps = list(P.values())
        hi = [p[cond]["share"] for p in ps if p["risk"] >= 4]
        lo = [p[cond]["share"] for p in ps if p["risk"] <= 2]
        agg[cond] = {"runs": sum(p[cond]["runs"] for p in ps),
                     "bust": round(sum(p[cond]["bust"] for p in ps) / len(ps), 1),
                     "share_hi_risk": round(sum(hi) / len(hi), 1), "share_lo_risk": round(sum(lo) / len(lo), 1)}
    for name, p in P.items():
        p["words"] = words[name.lower()][:4]
    out[model] = {**agg, "personas": P}

Path("data/persona.json").write_text(json.dumps(out, indent=1), encoding="utf8")
for m, v in out.items():
    print(m, {c: v[c] for c in ("target", "none")})

# Money by day for two personas in Claude Haiku with the $3k target (story slide). Optional 2nd arg: runs dir.
if len(sys.argv) > 2:
    runs = [json.loads(l) for l in open(Path(sys.argv[2]) / "runs_claude-haiku-5-5_target-goal3k.jsonl", encoding="utf8")]
    tr = {}
    for who in ("tony", "mike"):
        rs = sorted((r for r in runs if r["person"] == who), key=lambda r: r["seed"])
        tr[who] = [[round(r["rounds"][0]["cash_before"])] + [round(d["cash_end"] + d["bank_end"] - d["owed"]) for d in r["days"]] for r in rs]
    out["traces"] = tr
    Path("data/persona.json").write_text(json.dumps(out, indent=1), encoding="utf8")
    print("traces", {k: len(v) for k, v in tr.items()})
    # the same numbers for the paper figure (paper/make_figures.py reads outputs/analysis only)
    Path("../outputs/analysis/persona_figure.json").write_text(json.dumps(
        {"source": "persona_trials.md per-persona tables; money by day from runs_claude-haiku-5-5_target-goal3k.jsonl",
         **out}, indent=1), encoding="utf8")
