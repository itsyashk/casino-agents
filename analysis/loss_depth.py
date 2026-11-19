"""Four deeper looks at the loss reaction. Pre-registered in context/prereg-loss-depth-2026-11-19.md.

Loss size, losing streaks, a regression with player fixed effects, and the problem-gambling (PGSI) gradient.
Same trial bets, weights, outcomes and player bootstrap (500 repeats, seed 0) as analysis/bet_trials.py.
E = Etheroll real-money dice, N = Newall lab roulette. Effects are LOSS minus WIN, in points.

Regressions are done with numpy: weighted least squares, player fixed effects by weighted within-player
demeaning, standard errors clustered by player with the factor G/(G-1) * (N-1)/(N-K) (K counts the
coefficients, not the fixed effects). The 95% ranges come from the player bootstrap.

    python -m analysis.loss_depth
"""
import json

import numpy as np
import pandas as pd

from agents.paths import OUTPUTS
from analysis import addiction_score as ad
from analysis.bet_trials import MIN30, clean, fmt, res, setup
from analysis.raise_types import Lv, e_frame, n_frame

STREAKS = {"0": 0, "1": 1, "2": 2, "3+": 3}
PGSI = ["0", "1-2", "3-7", "8+"]


def strength(f):
    """Habit: raise rate after a loss minus after a win in the 30 bets before this one (same session), in points.
    Copy of strength() in experiments/copies_rescore.py (importing it pulls in torch and the Claude client)."""
    n, st, win = len(f), f["stake"].to_numpy(float), f["win"].to_numpy(bool)
    r = np.r_[st[1:] > st[:-1] + 1e-9, False].astype(float)
    lost, won = (~win).astype(float), win.astype(float)
    cs = lambda a: np.r_[0.0, np.cumsum(a)]
    cRL, cNL, cRW, cNW = cs(r * lost), cs(lost), cs(r * won), cs(won)
    i = np.arange(n)
    a = np.maximum(f["row_start"].to_numpy(int), i - 30)
    rl, nl, rw, nw = cRL[i] - cRL[a], cNL[i] - cNL[a], cRW[i] - cRW[a], cNW[i] - cNW[a]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where((nl > 0) & (nw > 0), 100 * (rl / nl - rw / nw), np.nan)


def extras(f, new):
    """Add stake relative to the player's median, losses in a row before this bet, bet number in the session, habit."""
    cnt = f.groupby(new.cumsum()).cumcount().to_numpy()
    lost = f["lost"].to_numpy(bool)
    run = pd.Series(lost.astype(int)).groupby(np.cumsum(~lost | new)).cumsum().to_numpy()
    f["ratio"] = f["stake"] / f.groupby("pid")["stake"].transform("median")
    f["streak"] = np.where(new, 0, np.r_[0, run[:-1]])
    f["n_in_sess"] = cnt + 1
    f["row_start"] = np.arange(len(f)) - cnt
    f["habit"] = strength(f)
    return f


def load():
    """Trial-bet frames for E and N with the extra columns, plus N's above/below-start flag and PGSI."""
    f, _, _ = e_frame()
    f = f[f["res"].isin(["won", "lost"])].reset_index(drop=True)      # as experiments/agent_reactions.py load("E")
    f["stake"], f["lost"] = f["bet"], f["res"] == "lost"
    pid = f["pid"].to_numpy()
    new = np.r_[True, (pid[1:] != pid[:-1]) | (np.diff(f["t"].to_numpy()) > MIN30)]
    te = extras(f, new)[f["trial"]].reset_index(drop=True)

    f, fg, _, grp, _ = n_frame()
    f["lost"] = ~f["win"]
    pid = f["pid"].to_numpy()
    f = extras(f, np.r_[True, pid[1:] != pid[:-1]])
    tn = f[f["trial"]].reset_index(drop=True)
    tn["grp"] = grp[f["trial"].to_numpy()]
    pg = ad.lab_people().drop_duplicates("pid").set_index("pid")["pgsi"]
    tn["pgsi"] = tn["pid"].map(pg).to_numpy()
    (E,) = setup(te)
    N, _ = setup(tn, fg)                                              # same bootstrap draws as the paper's N numbers
    return (E, te), (N, tn)


# ---------------------------------------------------------------- regression
def wls(y, X, w, c, P, fe):
    """Weighted least squares; fe = subtract each player's weighted mean first (X then has no intercept)."""
    if fe:
        sw = np.bincount(c, w, P)
        sw[sw == 0] = 1
        mean = lambda a: np.bincount(c, w * a, P) / sw
        y = y - mean(y)[c]
        X = X - np.stack([mean(x) for x in X.T], 1)[c]
    Xw = X * w[:, None]
    A = Xw.T @ X
    return np.linalg.solve(A, Xw.T @ y), A, y, X


def regress(est, y, cols, m, fe):
    """cols: list of (name, array), the first is the loss dummy. Returns {name: dict(effect, se, ci_lo, ci_hi)}.
    Intercept added unless fe. y is the 0/1 outcome; coefficients are in points."""
    idx = np.flatnonzero(m)
    names = (["const"] if not fe else []) + [n for n, _ in cols]
    X = np.stack(([np.ones(len(idx))] if not fe else []) + [np.asarray(a, float)[idx] for _, a in cols], 1)
    y, c, w0, P = 100 * np.asarray(y, float)[idx], est.c[idx], est.ipw[idx], est.P
    b, A, yd, Xd = wls(y, X, w0, c, P, fe)
    G = np.stack([np.bincount(c, Xd[:, j] * w0 * (yd - Xd @ b), P) for j in range(len(b))], 1)
    G = G[np.bincount(c, minlength=P) > 0]
    n, k, ng = len(y), len(b), len(G)
    Ai = np.linalg.inv(A)
    se = np.sqrt(np.diag(Ai @ (G.T @ G) @ Ai * ng / (ng - 1) * (n - 1) / (n - k)))
    boots = np.array([wls(y, X, w0 * cnt[c], c, P, fe)[0] for cnt in est.B])
    return {nm: res(b[j], boots[:, j], se=float(se[j]), n=n, players=ng) for j, nm in enumerate(names) if nm != "const"}


def specs(est, f, is_n):
    """The five columns of the plan's regression table, for one data set. Returns {column: (cols, mask, fe)}."""
    p, loss = f["p"].to_numpy(), (~f["win"].to_numpy(bool)).astype(float)
    edges = np.unique(np.quantile(p, np.linspace(0, 1, 11)[1:-1]))
    dec = np.searchsorted(edges, p, side="right")
    ctrl = [(f"p decile {k + 1}", (dec == k).astype(float)) for k in range(1, dec.max() + 1)]
    ctrl += [("log stake / median", np.log(f["ratio"].to_numpy())), ("log bet number", np.log(f["n_in_sess"].to_numpy()))]
    L = [("loss", loss)]
    all_ = np.ones(len(f), bool)
    h = f["habit"].to_numpy()
    z = (h - np.nanmean(h)) / np.nanstd(h)
    S = {"1 loss only": (L, all_, False), "2 plus controls": (L + ctrl, all_, False),
         "3 plus player fixed effects": (L + ctrl, all_, True),
         "4 plus loss x habit": (L + ctrl + [("habit (per SD)", np.nan_to_num(z)), ("loss x habit", loss * np.nan_to_num(z))],
                                 np.isfinite(h), True)}
    if is_n:
        above = (f["grp"] == "above").to_numpy()
        S["5 plus loss x above start"] = (L + ctrl + [("above start", above.astype(float)), ("loss x above start", loss * above)],
                                          (f["grp"] != "at").to_numpy(), True)
    return S


# ---------------------------------------------------------------- report
def split(est, f, groups, ys=("raise", "stop")):
    return {g: {y: Lv(est, f[y], m).effect() for y in ys} for g, m in groups.items()}


def split_md(R, title, label):
    md = [f"**{title}** (loss minus win, points; 95% range)\n", f"| {label} | raise | stop | bets (win / loss) |", "|---|---|---|---|"]
    for g, v in R.items():
        md.append(f"| {g} | {fmt(v['raise'], 1)} | {fmt(v['stop'], 1)} | {v['raise']['n_win']:,} / {v['raise']['n_loss']:,} |")
    return md + [""]


def reg_md(R, title, y):
    cols = list(R)
    names = list(dict.fromkeys(n for c in cols for n in R[c] if not n.startswith("p decile")))
    md = [f"**{title}** (outcome = 100 if {y}; coefficient with player-clustered standard error)\n",
          "| | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for n in names:
        md.append(f"| {n} | " + " | ".join(f"{R[c][n]['effect']:+.1f} ({R[c][n]['se']:.1f})" if n in R[c] else "" for c in cols) + " |")
    md.append("| bets | " + " | ".join(f"{R[c]['loss']['n']:,}" for c in cols) + " |")
    md.append("| players | " + " | ".join(f"{R[c]['loss']['players']:,}" for c in cols) + " |")
    md += ["", "95% ranges (bootstrap) for the terms that matter:\n"]
    for n in [n for n in ("loss", "loss x habit", "loss x above start") if any(n in R[c] for c in cols)]:
        md.append(f"- {n}: " + "; ".join(f"col {c[0]} {fmt(R[c][n], 1)}" for c in cols if n in R[c]))
    return md + ["(controls: win-chance decile dummies, log stake over the player's median stake, log bet number in the session)", ""]


def main():
    (E, te), (N, tn) = load()
    D = {"E": (E, te), "N": (N, tn)}
    out = {}
    for k, (est, f) in D.items():                                      # sanity: the paper's overall numbers
        out[f"{k}_overall"] = Lv(est, f["raise"]).effect()
    assert abs(out["E_overall"]["effect"] - 23.0) < 0.1 and abs(out["N_overall"]["effect"] - 16.1) < 0.1, \
        (out["E_overall"]["effect"], out["N_overall"]["effect"])
    print("overall loss effect on raise: E %.2f, N %.2f" % (out["E_overall"]["effect"], out["N_overall"]["effect"]), flush=True)

    out["size"], out["streak"], out["reg"] = {}, {}, {}
    for k, (est, f) in D.items():
        r = f["ratio"].to_numpy()
        at = np.abs(r - 1) < 1e-9          # terciles are impossible: most stakes sit exactly on the player's own median
        out["size"][k] = split(est, f, {"below own median": r < 1 - 1e-9, "at own median": at, "above own median": r > 1 + 1e-9})
        s = f["streak"].to_numpy()
        out["streak"][k] = split(est, f, {f"{n} losses before": (s >= v if n == "3+" else s == v) for n, v in STREAKS.items()})
        out["reg"][k] = {}
        for y in ("raise", "stop"):
            out["reg"][k][y] = {c: regress(est, f[y], cols, m, fe) for c, (cols, m, fe) in specs(est, f, k == "N").items()}
        print(k, "regressions done", flush=True)
        # self-check: column 1 is the plain weighted difference
        gap = abs(out["reg"][k]["raise"]["1 loss only"]["loss"]["effect"] - out[f"{k}_overall"]["effect"])
        assert gap < 0.01, gap
    # PGSI (N only)
    g = pd.Series(ad.pgsi_group(tn["pgsi"])).to_numpy()
    out["pgsi"] = split(N, tn, {b: g == b for b in PGSI})
    out["pgsi_diff"] = {y: res(out["pgsi"]["8+"][y]["effect"] - out["pgsi"]["0"][y]["effect"],
                               out["pgsi"]["8+"][y]["boot"] - out["pgsi"]["0"][y]["boot"]) for y in ("raise", "stop")}
    has = np.isfinite(tn["pgsi"].to_numpy())
    loss = (~tn["win"].to_numpy(bool)).astype(float)
    pg = np.nan_to_num(tn["pgsi"].to_numpy())
    out["pgsi_slope"] = {y: regress(N, tn[y], [("loss", loss), ("PGSI", pg), ("loss x PGSI (per point)", loss * pg)], has, False)
                         ["loss x PGSI (per point)"] for y in ("raise", "stop")}
    assert abs(out["pgsi_diff"]["raise"]["effect"] + 2.5) < 0.1, out["pgsi_diff"]["raise"]["effect"]   # the paper's -2.5

    # habit: the paper's median split in E (+45.0 and +3.2), as a check on the habit column
    h = te["habit"].to_numpy()
    cut = np.nanmedian(h)
    out["habit_split_E"] = split(E, te, {"stronger half": h > cut, "other half": np.isfinite(h) & (h <= cut)}, ("raise",))

    reading, verdict = read(out)
    out["verdict"] = verdict
    md = ["# Loss size, streaks, fixed effects and PGSI (planned 2026-11-19, issue #124)\n",
          "Loss minus win, in points. 95% ranges from 500 player-bootstrap repeats (seed 0). Further analysis, planned after the "
          "main results: not confirmatory.\n", "## Reading\n"] + reading + [""]
    for k in D:
        md += [f"## 1. Loss size, {k}\n"] + split_md(out["size"][k], f"{k}", "stake relative to own median")
    for k in D:
        md += [f"## 2. Losing streaks, {k}\n"] + split_md(out["streak"][k], f"{k}", "losses in a row just before the bet")
    for k in D:
        for y in ("raise", "stop"):
            md += [f"## 3. Regression, {k}, {y}\n"] + reg_md(out["reg"][k][y], f"{k}, {y}", y)
    md += ["## 4. PGSI gradient (N)\n"] + split_md(out["pgsi"], "N by PGSI band", "PGSI band")
    d, s = out["pgsi_diff"], out["pgsi_slope"]
    md += [f"8+ minus 0: raise {fmt(d['raise'], 1)}, stop {fmt(d['stop'], 1)}.\n",
           f"Slope of the loss effect per PGSI point: raise {fmt(s['raise'], 2)}, stop {fmt(s['stop'], 2)}.\n",
           "## Check on the habit column (E, median split of all trial bets; the paper's +45.0 and +3.2 use the held-out 30% of players, so they differ a little)\n"]
    md += [f"- {n}: {fmt(v['raise'], 1)}" for n, v in out["habit_split_E"].items()]
    (OUTPUTS / "analysis").mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "analysis/loss_depth.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUTPUTS / "analysis/loss_depth.json").write_text(json.dumps(clean(out), indent=1), encoding="utf-8")
    print("\n".join(reading))


def read(o):
    """Plain-language findings and a held/failed call per expectation, from fixed rules."""
    v, lines = {}, []
    pt = lambda r: r["effect"]
    # 1
    sp = {k: max(pt(x["raise"]) for x in o["size"][k].values()) - min(pt(x["raise"]) for x in o["size"][k].values()) for k in "EN"}
    v["1"] = all(s < 10 for s in sp.values())
    eff = {k: [pt(x["raise"]) for x in o["size"][k].values()] for k in "EN"}
    lines.append(f"1. Loss size. Raise effect for stakes below, at and above the player's own median: E {eff['E'][0]:+.1f}, {eff['E'][1]:+.1f}, {eff['E'][2]:+.1f}; "
                 f"N {eff['N'][0]:+.1f}, {eff['N'][1]:+.1f}, {eff['N'][2]:+.1f}. Spread E {sp['E']:.1f}, N {sp['N']:.1f} points. "
                 f"Expectation \"the three groups within 10 points of each other on raise in both data sets\" (terciles are impossible, see the report): {'held' if v['1'] else 'failed'}.")
    # 2
    st = {k: [pt(x["raise"]) for x in o["streak"][k].values()] for k in "EN"}
    up = all(min(s[1], s[2]) >= s[0] for s in st.values())
    fall = any(s[3] < min(s[1], s[2]) for s in st.values())
    v["2"] = up and fall
    lines.append(f"2. Streaks. Raise effect at 0, 1, 2, 3+ losses before: E " + ", ".join(f"{x:+.1f}" for x in st["E"]) +
                 "; N " + ", ".join(f"{x:+.1f}" for x in st["N"]) + f". Expectation \"at least as large at 1 and 2 as at 0, and "
                 f"falling at 3 or more in at least one data set\": {'held' if v['2'] else 'failed'} (rise part {'held' if up else 'failed'}, fall part {'held' if fall else 'failed'}).")
    # 3
    R = {k: o["reg"][k]["raise"] for k in "EN"}
    near = all(abs(R[k][c]["loss"]["effect"] - R[k]["1 loss only"]["loss"]["effect"]) < 5 for k in "EN" for c in ("2 plus controls", "3 plus player fixed effects"))
    hab = all(R[k]["4 plus loss x habit"]["loss x habit"]["ci_lo"] > 0 for k in "EN")
    ab = R["N"]["5 plus loss x above start"]["loss x above start"]["effect"] > 0
    v["3"] = near and hab and ab
    c1 = {k: R[k]["1 loss only"]["loss"]["effect"] for k in "EN"}
    c3 = {k: R[k]["3 plus player fixed effects"]["loss"]["effect"] for k in "EN"}
    lines.append(f"3. Regression, raise. Loss coefficient column 1 to column 3 (fixed effects): E {c1['E']:+.1f} to {c3['E']:+.1f}; N {c1['N']:+.1f} to {c3['N']:+.1f}. "
                 f"Loss x habit (per SD) E {fmt(R['E']['4 plus loss x habit']['loss x habit'], 1)}, N {fmt(R['N']['4 plus loss x habit']['loss x habit'], 1)}. "
                 f"Loss x above start (N) {fmt(R['N']['5 plus loss x above start']['loss x above start'], 1)}. Expectation \"columns 2 and 3 within 5 points "
                 f"of column 1; loss x habit positive with its range above 0 in both; loss x above start positive in N\": {'held' if v['3'] else 'failed'} "
                 f"(within 5: {'held' if near else 'failed'}; habit: {'held' if hab else 'failed'}; above start: {'held' if ab else 'failed'}).")
    # 4
    s = o["pgsi_slope"]["raise"]
    v["4"] = s["ci_lo"] <= 0 <= s["ci_hi"]
    pg = [pt(o["pgsi"][b]["raise"]) for b in PGSI]
    lines.append(f"4. PGSI. Raise effect for PGSI 0, 1-2, 3-7, 8+: " + ", ".join(f"{x:+.1f}" for x in pg) + f". Slope per PGSI point {fmt(s, 2)}. "
                 f"Expectation \"the slope's 95% interval includes 0\": {'held' if v['4'] else 'failed'}.")
    return lines, v


if __name__ == "__main__":
    main()
