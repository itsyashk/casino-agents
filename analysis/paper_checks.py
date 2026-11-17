"""Four paper numbers with no saved result file, recomputed from bet_trials.py's loaders and weights.

Sign rule: every effect is LOSS minus WIN (share after a loss minus share after a win), in percentage
points. bet_trials.py stores win minus loss, so its sign is flipped here. 95% ranges: 500 bootstrap
repeats resampling players (seed 0).
  a  placebo (decision going INTO the trial bet) inside (player, exact win chance p) strata
  b  raise effect with exact matching on p (strata = p)
  c  stop effect for p in [0.45, 0.55]
  d  share of trial bets that are safe (p > 0.7)
Stratified estimate: inside each stratum, mean after a loss minus mean after a win (the weights 1/p and
1/(1-p) are constant inside a stratum, so they drop out); average over strata that have both, each
stratum weighted by its number of trial bets.

    python -m analysis.paper_checks
"""
import json

import numpy as np
import pandas as pd
from scipy import sparse

from agents.paths import OUTPUTS
from analysis.bet_trials import clean, etheroll, fmt, lab, setup

PAPER = {"a": "-0.08 (old sign; now +0.08)", "b": 22.9, "c": -3, "d_E": 42, "d_N": 2.7}   # values the paper had before this check


def stratified(est, y, mask, by_player):
    """Loss minus win in pp, strata = exact p (or player and p). Returns (effect, bootstrap, n strata)."""
    f = est.f
    y = np.asarray(f[y], float)
    m = mask & np.isfinite(y)
    p = f["p"].round(6).to_numpy()[m]
    pc = est.c[m]
    s = pd.factorize(pd.Series(list(zip(pc, p))))[0] if by_player else pd.factorize(p)[0]
    S, win = s.max() + 1, est.win[m]
    q = {"wn": win, "ln": ~win, "wy": win * y[m], "ly": ~win * y[m]}
    A = {k: sparse.coo_matrix((v.astype(float), (pc, s)), shape=(est.P, S)).tocsr() for k, v in q.items()}
    pt = {k: np.asarray(A[k].sum(0)).ravel() for k in A}

    def avg(a, w):    # per-stratum diff and size, then the size-weighted mean
        ok = (a["wn"] > 0) & (a["ln"] > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(ok, a["ly"] / a["ln"] - a["wy"] / a["wn"], 0), np.where(ok, a["wn"] + a["ln"], 0), ok

    d, n, ok = avg(pt, None)
    if by_player:     # each stratum sits inside one player: resampling a player scales its strata
        own = sparse.coo_matrix((np.ones(len(s)), (pc, s)), shape=(est.P, S)).tocsr()
        own.data[:] = 1
        T, Nn = own @ (n * d), own @ n
        return 100 * T.sum() / Nn.sum(), 100 * (est.B @ T) / (est.B @ Nn), int(ok.sum())
    bt = {k: np.asarray(est.B @ A[k]) for k in A}
    db, nb, _ = avg(bt, None)
    return 100 * (d * n).sum() / n.sum(), 100 * (db * nb).sum(1) / nb.sum(1), int(ok.sum())


def rng(eff, boot):
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return dict(effect=float(eff), ci_lo=float(lo), ci_hi=float(hi))


def flip(r):
    """bet_trials result (win minus loss) -> loss minus win."""
    return dict(effect=-r["effect"], ci_lo=-r["ci_hi"], ci_hi=-r["ci_lo"])


def main():
    fe, _ = etheroll()
    fn, _, _ = lab()
    (E,) = setup(fe)
    (N,) = setup(fn)
    chk = {"pooled E raise": flip(E.diff("raise")), "pooled E placebo raise": flip(E.diff("pl_raise"))}
    out = {"checks": chk, "a": {}, "b": {}, "c": {}, "c_strata": {}, "d": {}}
    for k, est in (("E", E), ("N", N)):
        all_ = np.ones(len(est.f), bool)
        for o in ("raise", "lower", "longer", "safer"):
            e, b, ns = stratified(est, "pl_" + o, all_, True)
            out["a"][f"{k} {o}"] = dict(**rng(e, b), strata=ns)
        e, b, ns = stratified(est, "raise", all_, False)
        out["b"][k] = dict(**rng(e, b), strata=ns)
        band = (est.p >= 0.45 - 1e-9) & (est.p <= 0.55 + 1e-9)
        out["c"][k] = dict(**flip(est.diff("stop", band)), n_bets=int(band.sum()))
        e, b, ns = stratified(est, "stop", band, False)
        out["c_strata"][k] = dict(**rng(e, b), strata=ns)
        out["d"][k] = dict(share_pct=float(100 * (est.p > 0.7).mean()), n_trial_bets=len(est.f))

    L = lambda r: fmt(r, 2)
    md = ["# Paper checks: four numbers recomputed\n",
          "**Sign rule: every effect is LOSS minus WIN** (share after a loss minus share after a win), in percentage "
          "points. `bet_trials.py` stores win minus loss, so its sign is flipped here. A win is weighted 1/p and a loss "
          "1/(1-p). Ranges: 95%, 500 bootstrap repeats resampling players, seed 0. E = real-money dice, N = lab roulette. "
          "Made by `python -m analysis.paper_checks`.\n",
          "Setup check (`bet_trials.md` says E raise +23.0 [+18.3, +27.9] and E placebo raise -0.71 win minus loss):\n",
          *[f"- {k}: {L(v)}" for k, v in chk.items()], "",
          "| number | paper | recomputed [95%] | definition |", "|---|---|---|---|"]
    for k in ("E", "N"):
        for o in ("raise", "lower", "longer", "safer"):
            r = out["a"][f"{k} {o}"]
            md.append(f"| (a) {k} placebo {o}, inside player and p | {PAPER['a'] if (k, o) == ('E', 'raise') else ''} "
                      f"| {L(r)} | {r['strata']:,} strata |")
    for k in ("E", "N"):
        md.append(f"| (b) {k} raise, matched on exact p | {PAPER['b'] if k == 'E' else ''} | {L(out['b'][k])} | "
                  f"{out['b'][k]['strata']} strata |")
    for k in ("E", "N"):
        md.append(f"| (c) {k} stop, p 0.45 to 0.55 | {PAPER['c']} | {L(out['c'][k])} | {out['c'][k]['n_bets']:,} bets |")
        md.append(f"| (c) {k} stop, p 0.45 to 0.55, exact-p strata | | {L(out['c_strata'][k])} | "
                  f"{out['c_strata'][k]['strata']} strata |")
    for k in ("E", "N"):
        md.append(f"| (d) {k} share of trial bets with p > 0.7 | {PAPER['d_' + k]}% | {out['d'][k]['share_pct']:.1f}% | "
                  f"{out['d'][k]['n_trial_bets']:,} trial bets |")
    md += ["\nNo earlier definition was found in the context files or git history, so: (a) strata = (player, exact p), "
           "averaged over strata with both a win and a loss, weighted by trial bets; (b) strata = exact p, same "
           "averaging; (c) p from 0.45 to 0.55 inclusive, weights 1/p and 1/(1-p); (d) safe = p > 0.7."]
    d = OUTPUTS / "analysis"
    (d / "paper_checks.json").write_text(json.dumps(clean(out), indent=1))
    (d / "paper_checks.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
