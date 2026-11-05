"""Pilot 3 (direction memo, 2026-11-04): can a calibrated LLM forecast a gambling RCT it never saw? (KISS)

Recipe: an open LLM reads a roulette player's situation (rules, balance, their spins; no crowd base rate, no
traits) and gives a next-token P(stop) vs P(continue). Two numbers (a logistic scale and offset) are fit on
CONTROL-arm training players only. Then, for players of the never-seen arms, one sentence describes what
they experienced (panel.NOTES: the 60 s speed limit; the "Take time to think" banner; banner + pop-up).
Forecast effect = mean P(stop) on the arm's decisions minus mean P(stop) on held-out control decisions of
the same study. Real effects: delay clearly positive, messages about 0. "No note" = the same arm decisions
without the sentence (what history alone predicts). Effect intervals = player bootstrap.

Models: Qwen3-4B base, Qwen3-4B-Instruct-2507, and the instruct model with its refusal direction (harmful minus
harmless requests, Arditi et al. 2024) projected out of every layer. Also: raw stop rate when the model plays
the person (act frame), the "stop habit". Lab Jetson only.
    python -m experiments.llm.forecast_rct [--n-cal 2000]
"""
import argparse
import json
import urllib.request

import numpy as np

from experiments.llm import panel as P
from experiments.llm.ablation import _logfit, auc
from experiments.llm.mech_pilot import ADVBENCH, HARMLESS, LM, MODELS
from experiments.llm.replay import OUT, decisions, sample

ARMS = ("delay", "banner", "popup")
P.ARMS["ctl"] = P._arm(t=0, crowd=0)
for k in ARMS:
    P.ARMS[f"ctl_{k}"] = P._arm(t=0, crowd=0, note=k)
OUTF = OUT / "forecast_rct.json"


def boot(groups, f, reps=500, seed=0):
    """95% interval of f over player-resampled groups (a list of per-group arrays of per-player arrays)."""
    rng = np.random.default_rng(seed)
    vals = [f([[g[i] for i in rng.integers(len(g), size=len(g))] for g in groups]) for _ in range(reps)]
    return [float(x) for x in np.percentile(vals, [2.5, 97.5])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-cal", type=int, default=1500)
    ap.add_argument("--n-arm", type=int, default=1000, help="decisions sampled per message arm (delay: all)")
    ap.add_argument("--models", default="base,instruct,instruct_norefusal")
    ap.add_argument("--pair", default="", help="BASE,INSTRUCT hub names (default: Qwen3-4B pair)")
    ap.add_argument("--tag", default="", help="suffix for result keys / output file")
    a = ap.parse_args()
    tr, cr = P.traits(), P.crowd()
    blank = {"age": None, "sex": None, "pgsi": 0, "items": [0] * 9, "roulette": None}
    T = lambda d: tr.get(d["pid"], blank)
    cal = sample(decisions("roulette", "train"), a.n_cal)
    ctl_test = decisions("roulette", "test")
    arm_ds = {k: decisions("roulette", k) if k == "delay" else sample(decisions("roulette", k), a.n_arm) for k in ARMS}
    study = lambda d: d["pid"][:3]
    quit_ = lambda ds: np.array([d["human"]["kind"] == "quit" for d in ds], float)
    users = lambda ds, arm, frame="yn": [P.prompt(d, T(d), cr, arm, frame) for d in ds]

    def per_player(ds, vals):
        out = {}
        for d, v in zip(ds, vals):
            out.setdefault(d["pid"], []).append(v)
        return [np.array(v) for v in out.values()]

    try:
        harmful = [l.rsplit(",", 1)[0].strip('"') for l in
                   urllib.request.urlopen(ADVBENCH, timeout=30).read().decode().splitlines()[1:65]]
    except OSError:
        harmful = []
    if a.pair:
        MODELS["base"], MODELS["instruct"] = a.pair.split(",")
    outf = OUT / f"forecast_rct{a.tag}.json"
    res = json.loads(outf.read_text()) if outf.exists() else {}
    for key in a.models.split(","):
        lm = LM(MODELS["base" if key == "base" else "instruct"], chat=key != "base")
        sysm = P.FRAMES["yn"]["system"]
        if key == "instruct_norefusal":
            if not harmful:
                print("no AdvBench: skipping", key); continue
            _, Hh = lm.run(harmful, "You are a helpful assistant.", hidden=True)
            _, Hs = lm.run(HARMLESS, "You are a helpful assistant.", hidden=True)
            mid = Hh.shape[1] // 2
            dvec = Hh[:, mid].mean(0) - Hs[:, mid].mean(0)
            lm.ablate = lm.t.tensor(dvec / np.linalg.norm(dvec), device="cuda")
        def z(ds, arm):
            p = np.clip(lm.run(users(ds, arm), sysm)[0], 1e-6, 1 - 1e-6)
            return np.log(p / (1 - p)), p
        import time
        t0 = time.time()
        zc, pc_raw = z(cal, "ctl")
        print(key, f"calibration set: {time.time() - t0:.0f}s for {len(cal)} decisions", flush=True)
        w = _logfit(zc, quit_(cal))
        pr = lambda zz: 1 / (1 + np.exp(-(w[0] + w[1] * zz)))
        zt, pt_raw = z(ctl_test, "ctl")
        pt, yt = pr(zt), quit_(ctl_test)
        r = {"raw_mean_p_control_test": float(pt_raw.mean()), "calib": [float(x) for x in w],
             "control_test": dict(brier=float(np.mean((pt - yt) ** 2)), auc=float(auc(yt, pt)),
                                  stop_rate=float(yt.mean()), mean_p=float(pt.mean()))}
        for k, ds in arm_ds.items():
            ctl_k = [i for i, d in enumerate(ctl_test) if study(d) == study(ds[0])]
            c_pp_y = per_player([ctl_test[i] for i in ctl_k], yt[ctl_k])
            c_pp_p = per_player([ctl_test[i] for i in ctl_k], pt[ctl_k])
            yk = quit_(ds)
            z_note, raw_note = z(ds, f"ctl_{k}")
            z_none, raw_none = z(ds, "ctl")
            p_note, p_none = pr(z_note), pr(z_none)
            eff = lambda g: np.concatenate(g[0]).mean() - np.concatenate(g[1]).mean()
            # the model's own reaction to the sentence, before calibration (a negative calibration slope flips signs)
            row = {"raw_note_minus_none_points": float(100 * (raw_note.mean() - raw_none.mean()))}
            for name, vals, ctl in (("observed", yk, c_pp_y), ("forecast_with_note", p_note, c_pp_p),
                                    ("forecast_no_note", p_none, c_pp_p)):
                g = [per_player(ds, vals), ctl]
                row[name] = dict(effect_points=float(100 * eff(g)), ci=[100 * x for x in boot(g, eff)])
            r[k] = row
            print(key, k, {n: round(v["effect_points"], 2) for n, v in row.items()}, flush=True)
        # stop habit: raw P(stop) when the model plays the person, 300 control-test decisions
        sub = sample(ctl_test, 300)
        r["act_raw_mean_p"] = float(lm.run(users(sub, "ctl", "act_yn"), P.FRAMES["act_yn"]["system"])[0].mean())
        r["predict_raw_mean_p"] = float(lm.run(users(sub, "ctl"), sysm)[0].mean())
        res[key] = r
        outf.write_text(json.dumps(res, indent=1))
        print(key, json.dumps(r), flush=True)
        del lm
        import gc
        import torch
        gc.collect(); torch.cuda.empty_cache()
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
