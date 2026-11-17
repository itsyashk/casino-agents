"""What kind of raise follows a loss? Pre-registered in context/prereg-raise-types-2026-11-16.md.

Sorts every raise (next stake larger than this stake) into exact double (A1), recovery of the last loss (A2),
break-even sizing (B) and other (C), in Etheroll dice (E) and Newall lab roulette (N). Uses the trial bets,
inverse-probability weights and player bootstrap of analysis/bet_trials.py. Effects here are LOSS minus WIN.

    python -m analysis.raise_types
"""
import json

import numpy as np
import pandas as pd

from analysis.bet_trials import MIN30, clean, etheroll, fmt, lab, res, setup
from agents.paths import OUTPUTS

TOL = 0.02
BANDS = {"all": None, "long shot p < 0.3": (0, 0.3), "middle 0.3-0.7": (0.3, 0.7), "safe p > 0.7": (0.7, 1.01)}
TYPES = ["A1", "A2", "B", "C"]
TNAME = {"A1": "A1 exact double", "A2": "A2 recover last loss", "B": "B break-even sizing", "C": "C other"}


def types(s, sn, lost, R, b, raise_, grid, tol=TOL, avail=None):
    """Boolean masks (A1, A2, B, C, B_overlap) over raises. All inputs are arrays on the same rows.
    s = this stake, sn = next stake, lost = this bet lost, R = running result after this bet,
    b = net odds of the next bet, grid = stake step."""
    ok = np.isfinite(b) & (b > 0.005)
    bb = np.where(ok, b, 1.0)

    def close(target):
        if avail is not None:
            target = np.minimum(target, avail)
        return ok & (np.abs(sn - target) <= np.maximum(tol * target, grid / 2) + 1e-9)

    r = raise_.astype(bool)
    a1 = r & (np.abs(sn - 2 * s) < 1e-9)
    a2 = r & ~a1 & lost & close(s / bb)
    bany = r & ~a1 & (R < -1e-9) & close(-R / bb)
    b_ = bany & ~a2
    c = r & ~a1 & ~a2 & ~b_
    return a1, a2, b_, c, bany


def shift(a):
    return np.r_[a[1:], np.nan]


def e_frame(tol=TOL):
    f, info = etheroll(full=True)
    pid, t, bet, p, res_ = f["pid"].to_numpy(), f["t"].to_numpy(), f["bet"].to_numpy(), f["p"].to_numpy(), f["res"].to_numpy()
    lost = res_ == "lost"
    profit = np.where(lost, -bet, np.where(res_ == "won", bet * (0.99 / p - 1), 0.0))
    same_prev = np.r_[False, pid[1:] == pid[:-1]]
    tp = np.r_[np.nan, t[:-1]]
    sess = np.cumsum(~same_prev | (t - tp >= MIN30))
    R = pd.Series(profit).groupby(sess).cumsum().to_numpy()
    pn = shift(p)
    b = 0.99 / pn - 1
    return f, dict(s=bet, sn=shift(bet), lost=lost, R=R, b=b, grid=0.01, avail=None), info


def n_frame():
    f, g, info = lab(full=True)
    after = (f["before"] - f["stake"] + f["ret"]).to_numpy()
    start = f.groupby("pid")["before"].transform("first").to_numpy()
    nn = shift(f["n"].to_numpy(float))
    nn = np.where(f["go"].to_numpy(bool), nn, np.nan)
    b = 36 / nn - 1
    return f, g, dict(s=f["stake"].to_numpy(), sn=shift(f["stake"].to_numpy()), lost=~f["win"].to_numpy(bool),
                      R=after - start, b=b, grid=0.10, avail=after), (before_vs_start(f, start)), info


def before_vs_start(f, start):
    d = f["before"].to_numpy() - start
    return np.where(d < -1e-9, "below", np.where(d > 1e-9, "above", "at"))


def add_types(f, kw, tol=TOL):
    a1, a2, b_, c, bany = types(kw["s"], kw["sn"], kw["lost"], kw["R"], kw["b"], f["raise"].to_numpy() == 1,
                                kw["grid"], tol, kw["avail"])
    f = f.copy()
    for k, v in zip(TYPES + ["Bany"], (a1, a2, b_, c, bany)):
        f[k] = v.astype(float)
    return f


class Lv:
    """Loss and win levels (x100) of an outcome y on mask m, with bootstrap draws."""

    def __init__(self, est, y, m=None):
        y = np.asarray(y, float)
        m = np.ones(len(y), bool) if m is None else np.asarray(m, bool)
        m = m & np.isfinite(y)
        pt, bt = est.agg(m, [est.ipw * g * v for g in (est.win, ~est.win) for v in (1, np.where(m, y, 0))])
        with np.errstate(invalid="ignore", divide="ignore"):
            self.win, self.loss = 100 * pt[1] / pt[0], 100 * pt[3] / pt[2]
            self.bwin, self.bloss = 100 * bt[:, 1] / bt[:, 0], 100 * bt[:, 3] / bt[:, 2]
        self.n_loss, self.n_win = int((m & ~est.win).sum()), int((m & est.win).sum())

    def effect(self):                                           # loss minus win
        return res(self.loss - self.win, self.bloss - self.bwin, n_win=self.n_win, n_loss=self.n_loss,
                   loss_level=self.loss, win_level=self.win)


def ratio(a, b, k=100):                                         # a / b with bootstrap, in percent
    with np.errstate(invalid="ignore", divide="ignore"):
        return res(k * a[0] / b[0], k * a[1] / b[1])


def analyse(est, f, raw_loss_raise, fast=None):
    """All tables for one data set. est: Est on frame f (with type columns); fast: bool array or None."""
    r = f["raise"].to_numpy(float)
    p = f["p"].to_numpy()
    T = {k: f[k].to_numpy(float) for k in TYPES}
    out = {}
    for band, rng in BANDS.items():
        m = np.ones(len(f), bool) if rng is None else (p >= rng[0]) & (p < rng[1])
        base = Lv(est, r, m)
        lv = {k: Lv(est, T[k], m) for k in TYPES}
        share = {k: ratio((lv[k].loss, lv[k].bloss), (base.loss, base.bloss)) for k in TYPES}
        ml = m & ~est.win
        rl = ml & (r == 1)
        sh = dict(n_raises_after_loss=int(rl.sum()), n_loss_bets=int(ml.sum()),
                  raw_share_A1=100 * float(T["A1"][rl].sum() / max(rl.sum(), 1)),
                  raw_share_A1_A2_B_C={k: 100 * float(T[k][rl].sum() / max(rl.sum(), 1)) for k in TYPES},
                  weighted_share=share)
        Bany = Lv(est, f["Bany"].to_numpy(float), m)
        sh["weighted_share_B_incl_A2_overlap"] = ratio((Bany.loss, Bany.bloss), (base.loss, base.bloss))
        eff = {"all raises": base.effect(), **{f"part carried by {TNAME[k]}": lv[k].effect() for k in TYPES}}
        rm = lambda *ks: r * (1 - np.max([T[k] for k in ks], axis=0))
        eff["without A1"] = Lv(est, rm("A1"), m).effect()
        eff["without A1, A2"] = Lv(est, rm("A1", "A2"), m).effect()
        eff["without A1, A2, B (C only)"] = Lv(est, rm("A1", "A2", "B"), m).effect()
        if fast is not None:
            fl = fast.astype(float)
            eff["without fast bets"] = Lv(est, r * (1 - fl), m).effect()
            eff["part carried by fast bets"] = Lv(est, r * fl, m).effect()
            lf = Lv(est, r * fl, m)
            sh["weighted_share_fast"] = ratio((lf.loss, lf.bloss), (base.loss, base.bloss))
            sh["raw_share_fast"] = 100 * float(fl[rl].sum() / max(rl.sum(), 1))
            fe_, be_ = eff["part carried by fast bets"], eff["all raises"]
            sh["share_of_effect_carried_by_fast"] = ratio((fe_["effect"], fe_["boot"]), (be_["effect"], be_["boot"]))
        out[band] = dict(share=sh, effect=eff)
    return out


def sens_shares(est, f, kw, tols=(0.01, 0.02, 0.04)):
    out = {}
    for tol in tols:
        g = add_types(f, kw, tol)
        r = g["raise"].to_numpy(float)
        base = Lv(est, r)
        out[f"{int(tol * 100)}%"] = {k: ratio((lv.loss, lv.bloss), (base.loss, base.bloss))
                                     for k, lv in ((k, Lv(est, g[k].to_numpy(float))) for k in TYPES)}
    return out


def below_above(est, f, grp):
    r = f["raise"].to_numpy(float)
    nd = r * (1 - f["A1"].to_numpy(float))
    out = {}
    for g in ("below", "at", "above"):
        m = grp == g
        out[g] = dict(raise_=Lv(est, r, m).effect(), no_A1=Lv(est, nd, m).effect(),
                      A1=Lv(est, f["A1"].to_numpy(float), m).effect(),
                      B_or_A2=Lv(est, f["A2"].to_numpy(float) + f["B"].to_numpy(float), m).effect(),
                      n_bets=int(m.sum()))
    d = {}
    for k in ("raise_", "no_A1", "A1", "B_or_A2"):
        a, b = out["below"][k], out["above"][k]
        d[k] = res(a["effect"] - b["effect"], a["boot"] - b["boot"])
    out["below_minus_above"] = d
    return out


def share_table(R, title, fast=False):
    md = [f"**{title}**\n",
          "| odds band | raises after a loss | A1 double (raw) | A1 double | A2 recover last loss | B break-even | C other | B incl. A2 overlap |"
          + (" fast (<30 s) |" if fast else ""),
          "|---|---|---|---|---|---|---|---|" + ("---|" if fast else "")]
    for band, v in R.items():
        s = v["share"]
        w = s["weighted_share"]
        row = (f"| {band} | {s['n_raises_after_loss']:,} | {s['raw_share_A1']:.1f}% | "
               + " | ".join(f"{fmt(w[k], 1)}%" for k in TYPES) + f" | {fmt(s['weighted_share_B_incl_A2_overlap'], 1)}% |")
        if fast:
            row += f" {fmt(s['weighted_share_fast'], 1)}% |"
        md.append(row)
    return md + [""]


def effect_table(R, title):
    md = [f"**{title}** (loss minus win, points; 95% range)\n", "| what | " + " | ".join(R) + " |",
          "|---|" + "---|" * len(R)]
    for k in next(iter(R.values()))["effect"]:
        md.append(f"| {k} | " + " | ".join(fmt(v["effect"][k], 1) for v in R.values()) + " |")
    return md + [""]


def add_habit(f, kw):
    """Player's doubling rate after a loss: over earlier decisions only (prior) and over the whole session (whole)."""
    pid = f["pid"].to_numpy()
    opp = kw["lost"] & f["go"].to_numpy(bool)
    dbl = opp & (np.abs(kw["sn"] - 2 * kw["s"]) < 1e-9)
    g = lambda a: pd.Series(a.astype(float)).groupby(pid)
    po, pd_ = g(opp).cumsum().to_numpy() - opp, g(dbl).cumsum().to_numpy() - dbl      # through the previous spin
    f = f.copy()
    f["prior_opps"], f["prior_rate"] = po, np.where(po > 0, pd_ / np.maximum(po, 1), np.nan)
    f["whole_rate"] = g(dbl).transform("sum").to_numpy() / np.maximum(g(opp).transform("sum").to_numpy(), 1)
    f["whole_opps"] = g(opp).transform("sum").to_numpy()
    return f


def fe_lpm(est, y, x_loss, above, m):
    """Weighted player-fixed-effects linear probability model of y on loss, above, loss x above. Points.
    Returns the loss x above coefficient (above minus below loss effect) and the loss coefficient (below start)."""
    y, L, A = (np.asarray(v, float) for v in (y, x_loss, above))
    X = np.stack([L, A, L * A], 1)
    c = est.c
    idx = np.flatnonzero(m)
    y, X, c, w0 = y[idx], X[idx], c[idx], est.ipw[idx]
    u, c = np.unique(c, return_inverse=True)
    def fit(cnt):
        w = w0 * cnt[c]
        sw = np.bincount(c, w)
        with np.errstate(invalid="ignore", divide="ignore"):
            ym = np.bincount(c, w * y) / sw
            Xm = np.stack([np.bincount(c, w * X[:, j]) / sw for j in range(3)], 1)
        yd, Xd = y - ym[c], X - Xm[c]
        keep = w > 0
        Xw = Xd[keep] * w[keep, None]
        return 100 * np.linalg.lstsq(Xw.T @ Xd[keep], Xw.T @ yd[keep], rcond=None)[0]
    pt = fit(np.ones(len(u)))
    return pt, fit, u


def within(N, f, grp):
    """Post-hoc checks that the below/above gap in the lab is not just who the players are."""
    r = f["raise"].to_numpy(float)
    c = N.c
    below, above = grp == "below", grp == "above"
    out = {}
    # 1. players with trial spins both below and above
    nb, na = np.bincount(c[below], minlength=N.P), np.bincount(c[above], minlength=N.P)
    both = ((nb > 0) & (na > 0))[c]
    ms = (below | above) & both
    out["both_sides"] = dict(players=int(((nb > 0) & (na > 0)).sum()), spins=int(ms.sum()))
    def pair(m):
        a = {g: Lv(N, r, m & (grp == g)).effect() for g in ("below", "above")}
        d = res(a["below"]["effect"] - a["above"]["effect"], a["below"]["boot"] - a["above"]["boot"])
        a["below_minus_above"] = d
        a["players"] = int(len(np.unique(c[m & (below | above)])))
        a["spins"] = int((m & (below | above)).sum())
        return a
    out["1_same_players"] = pair(both)
    out["1_same_players_without_A1"] = {g: Lv(N, r * (1 - f["A1"].to_numpy(float)), both & (grp == g)).effect()
                                        for g in ("below", "above")}
    # 2. habit
    pr, wr, po = f["prior_rate"].to_numpy(), f["whole_rate"].to_numpy(), f["prior_opps"].to_numpy()
    habit = {"prior habit: high (rate >= 0.5, 2+ earlier chances)": (po >= 2) & (pr >= 0.5),
             "prior habit: low (rate < 0.5, 2+ earlier chances)": (po >= 2) & (pr < 0.5),
             "prior habit: unknown (under 2 earlier chances)": po < 2,
             "whole-session habit: high (rate >= 0.5)": wr >= 0.5, "whole-session habit: low (rate < 0.5)": wr < 0.5}
    out["2_habit"] = {k: pair(m) for k, m in habit.items()}
    # 3. fixed effects
    m = below | above
    pt, fit, u = fe_lpm(N, r, (~N.win).astype(float), above.astype(float), m)
    cm = N.c[m]
    ucode = np.unique(cm)
    pos = np.searchsorted(ucode, cm)
    boots = []
    for rep in range(N.B.shape[0]):
        boots.append(fit(N.B[rep, ucode]))
    boots = np.array(boots)
    names = ["loss effect below start (loss coefficient)", "above minus below (spin above start)", "loss x above: above minus below loss effect"]
    out["3_fixed_effects"] = {n: res(pt[j], boots[:, j], players=int(len(ucode)), spins=int(m.sum())) for j, n in enumerate(names)}
    return out


def within_md(W):
    md = ["## 6. Post hoc (not pre-registered): is the lab gap who the players are?\n",
          "Asked after review: players who double after every loss may sit above the start balance more, so the gap "
          "between below and above could be about who plays, not where they stand. Same weights and player bootstrap. "
          "Loss effect on raising, loss minus win, points. 'Above minus below' = minus the 'below minus above' column.\n",
          f"**1. Same players only** (players with trial spins both below and above the start): "
          f"{W['both_sides']['players']:,} players, {W['both_sides']['spins']:,} spins.\n",
          "| sample | below start | above start | below minus above | players | spins |", "|---|---|---|---|---|---|"]
    a = W["1_same_players"]
    md.append(f"| same players, all raises | {fmt(a['below'], 1)} | {fmt(a['above'], 1)} | {fmt(a['below_minus_above'], 1)} | {a['players']:,} | {a['spins']:,} |")
    b = W["1_same_players_without_A1"]
    md.append(f"| same players, without exact doubles | {fmt(b['below'], 1)} | {fmt(b['above'], 1)} | | | |")
    md += ["", "**2. Split by the player's own doubling habit** (chance = a lost spin with a next spin; habit = share of "
           "those answered with an exact double; 'prior' uses only decisions before this spin, 'whole-session' uses all "
           "of them and can mix in the outcome).\n",
           "| habit group | below start | above start | below minus above | players | spins |", "|---|---|---|---|---|---|"]
    for k, a in W["2_habit"].items():
        md.append(f"| {k} | {fmt(a['below'], 1)} | {fmt(a['above'], 1)} | {fmt(a['below_minus_above'], 1)} | {a['players']:,} | {a['spins']:,} |")
    md += ["", "**3. Player fixed effects** (weighted linear probability model of raised on loss, above-start and loss x "
           "above-start, spins below or above start only; coefficients x 100; 95% range from the player bootstrap).\n",
           "| coefficient | estimate | players | spins |", "|---|---|---|---|"]
    for k, a in W["3_fixed_effects"].items():
        md.append(f"| {k} | {fmt(a, 1)} | {a['players']:,} | {a['spins']:,} |")
    return md + [""]


def main():
    fe, kwe, info_e = e_frame()
    fn_full, fg, kwn, grp, info_n = n_frame()
    te = add_types(fe, kwe)
    tn = add_habit(add_types(fn_full, kwn), kwn)
    te["fast"] = (te["gap"].to_numpy() < 30)
    te, tn_ = te[te["trial"]].reset_index(drop=True), tn[tn["trial"]]
    grp = grp[tn["trial"].to_numpy()]
    tn_ = tn_.reset_index(drop=True)
    kwe_t = {k: (v[fe["trial"].to_numpy()] if isinstance(v, np.ndarray) else v) for k, v in kwe.items()}
    kwn_t = {k: (v[tn["trial"].to_numpy()] if isinstance(v, np.ndarray) else v) for k, v in kwn.items()}
    (E,) = setup(te)
    N, _ = setup(tn_, fg)
    chk = {"E raise loss effect (should be +23.0)": Lv(E, te["raise"]).effect(),
           "N raise loss effect (should be +16.1)": Lv(N, tn_["raise"]).effect()}
    print({k: round(v["effect"], 2) for k, v in chk.items()}, flush=True)

    RE = analyse(E, te, None, te["fast"].to_numpy())
    RN = analyse(N, tn_, None)
    SE, SN = sens_shares(E, te, kwe_t), sens_shares(N, tn_, kwn_t)
    BA = below_above(N, tn_, grp)
    afford = (tn_["before"].to_numpy() >= 3 * tn_["stake"].to_numpy() - 1e-9)    # post hoc: a double is affordable after a loss
    BA_aff = below_above(N, tn_, np.where(afford, grp, "skip"))

    WI = within(N, tn_, grp)
    # E check: payout rule (win pays stake x 0.99 / p) is built in; nothing to read from Paid_ETH here
    fastE = RE["all"]["share"]["share_of_effect_carried_by_fast"]
    ex = {
        "1": {k: {t: RD["all"]["share"]["weighted_share"][t]["effect"] for t in TYPES} for k, RD in (("E", RE), ("N", RN))},
        "2": {k: dict(B=RD["all"]["share"]["weighted_share"]["B"]["effect"],
                      B_incl_A2_overlap=RD["all"]["share"]["weighted_share_B_incl_A2_overlap"]["effect"])
              for k, RD in (("E", RE), ("N", RN))},
        "3": {k: dict(effect=RD["all"]["effect"]["without A1"]["effect"], lo=RD["all"]["effect"]["without A1"]["ci_lo"])
              for k, RD in (("E", RE), ("N", RN))},
        "4": dict(point=fastE["effect"], lo=fastE["ci_lo"], hi=fastE["ci_hi"]),
        "5": dict(point=BA["below_minus_above"]["raise_"]["effect"], lo=BA["below_minus_above"]["raise_"]["ci_lo"]),
    }
    verdict = {
        "1": all(max(TYPES, key=lambda t: v[t]) == "A1" for v in ex["1"].values()),
        "2": all(v["B"] < 10 for v in ex["2"].values()),
        "2_with_overlap": all(v["B_incl_A2_overlap"] < 10 for v in ex["2"].values()),
        "3": all(v["effect"] > 5 for v in ex["3"].values()),
        "3_firm": all(v["lo"] > 5 for v in ex["3"].values()),
        "4": ex["4"]["point"] < 30,
        "5": ex["5"]["point"] > 0,
        "5_firm": ex["5"]["lo"] > 0,
    }
    out = dict(prereg="context/prereg-raise-types-2026-11-16.md", units="percent of raises after a loss (shares); points (effects, LOSS minus WIN)",
               tolerance=TOL, checks=chk, E=RE, N=RN, sensitivity=dict(E=SE, N=SN), lab_below_above=BA, lab_below_above_posthoc_affordable=BA_aff, posthoc_within_players=WI,
               expectation_numbers=ex, verdicts=verdict,
               data=dict(E_trial=len(te), N_trial=len(tn_), E_info=info_e, N_info=info_n))
    with open(OUTPUTS / "analysis/raise_types.json", "w") as fh:
        json.dump(clean(out), fh, indent=1)

    md = ["# Raise types after a loss\n",
          "Pre-registered in `context/prereg-raise-types-2026-11-16.md`. Made by `python -m analysis.raise_types`. "
          "Same trial bets, inverse-probability weights and player bootstrap (500 repeats, seed 0) as "
          "`outputs/analysis/bet_trials.md`. **E** = Etheroll real-money dice, **N** = Newall lab roulette. "
          "Effects are **loss minus win**, in points. Brackets are 95% ranges.\n",
          "Types (each raise is in exactly one): **A1** exact double; **A2** the stake that would win back the last "
          "lost stake at the next bet's odds (not a double); **B** the stake that would bring the running result "
          "(session in E, balance minus start in N) back to zero, beyond A2; **C** other. Tolerance: 2% of the "
          "target or half a stake step, whichever is larger.\n",
          "Sanity: loss effect on raising = " + "; ".join(f"{k}: {fmt(v, 1)}" for k, v in chk.items()) + ".\n",
          f"Samples: E {len(te):,} trial bets; N {len(tn_):,} trial spins.\n",
          "## 1. Share of raises after a loss, by type\n",
          "Shares are weighted like the effects (loss bets by 1/(1-p)); 'A1 double (raw)' is the plain share, to compare "
          "with the 44% (E) and 64% (N) quoted in the bet-trials report.\n",
          *share_table(RE, "E real money", fast=True), *share_table(RN, "N lab"),
          "## 2. The loss effect on raising, with types removed\n",
          "'Part carried by' rows add up to 'all raises'. 'Without' rows set the raise to 0 for that type, after "
          "wins and losses alike.\n",
          *effect_table(RE, "E real money"), *effect_table(RN, "N lab"),
          "**Share of the real-money effect carried by fast bets (E):** " + "; ".join(
              f"{b}: {fmt(v['share']['share_of_effect_carried_by_fast'], 1)}%" for b, v in RE.items()) + ".\n",
          "## 3. Lab: below versus above the starting balance\n",
          "Split by the balance **before** the spin (fixed before the result). Loss effect on raising, loss minus win.\n",
          "| group | trial spins | all raises | without A1 | A1 only | A2 + B only |", "|---|---|---|---|---|---|"]
    for g in ("below", "at", "above"):
        v = BA[g]
        md.append(f"| {g} start | {v['n_bets']:,} | {fmt(v['raise_'], 1)} | {fmt(v['no_A1'], 1)} | {fmt(v['A1'], 1)} | {fmt(v['B_or_A2'], 1)} |")
    d = BA["below_minus_above"]
    md += [f"| below minus above | | {fmt(d['raise_'], 1)} | {fmt(d['no_A1'], 1)} | {fmt(d['A1'], 1)} | {fmt(d['B_or_A2'], 1)} |", "",
           "**Post hoc (not in the pre-registration):** the same split, keeping only spins where the balance before "
           "is at least 3 x the stake, so a double is affordable even after a loss. This tests whether the lab result is "
           "just players who cannot afford to double.\n",
           "| group | trial spins | all raises | without A1 | A1 only | A2 + B only |", "|---|---|---|---|---|---|",
           *[f"| {g} start | {BA_aff[g]['n_bets']:,} | {fmt(BA_aff[g]['raise_'], 1)} | {fmt(BA_aff[g]['no_A1'], 1)} | {fmt(BA_aff[g]['A1'], 1)} | {fmt(BA_aff[g]['B_or_A2'], 1)} |" for g in ("below", "at", "above")],
           f"| below minus above | | {fmt(BA_aff['below_minus_above']['raise_'], 1)} | {fmt(BA_aff['below_minus_above']['no_A1'], 1)} | {fmt(BA_aff['below_minus_above']['A1'], 1)} | {fmt(BA_aff['below_minus_above']['B_or_A2'], 1)} |", "",
           "## 4. Sensitivity of the shares to the tolerance (all odds)\n", "| data | tolerance | " + " | ".join(TYPES) + " |",
           "|---|---|" + "---|" * 4]
    for k, S in (("E", SE), ("N", SN)):
        for tol, v in S.items():
            md.append(f"| {k} | {tol} | " + " | ".join(f"{fmt(v[t], 1)}%" for t in TYPES) + " |")
    md += ["", "## 5. Expectations\n", "| # | expectation | number | verdict |", "|---|---|---|---|",
           f"| 1 | exact doubles are the largest type in both | A1 / A2 / B / C shares, E: " + " / ".join(f"{ex['1']['E'][t]:.1f}" for t in TYPES)
           + "; N: " + " / ".join(f"{ex['1']['N'][t]:.1f}" for t in TYPES) + f" | {'right' if verdict['1'] else 'wrong'} (E: A1 below C; A1 beats A2 and B in both) |",
           f"| 2 | break-even sizing under 10% of raises after a loss | B: E {ex['2']['E']['B']:.1f}%, N {ex['2']['N']['B']:.1f}%; incl. A2 overlap: E {ex['2']['E']['B_incl_A2_overlap']:.1f}%, N {ex['2']['N']['B_incl_A2_overlap']:.1f}% | {'right' if verdict['2'] else 'wrong'} (with overlap: {'right' if verdict['2_with_overlap'] else 'wrong'}) |",
           f"| 3 | without A1 the effect stays above +5 in both | E {fmt(RE['all']['effect']['without A1'], 1)}; N {fmt(RN['all']['effect']['without A1'], 1)} | {'right' if verdict['3'] else 'wrong'} (E point above +5: {ex['3']['E']['effect'] > 5}, N: {ex['3']['N']['effect'] > 5}; lower ends above +5: E {ex['3']['E']['lo'] > 5}, N {ex['3']['N']['lo'] > 5}) |",
           f"| 4 | fast bets carry under 30% of the E effect | {fmt(fastE, 1)}% | {'right' if verdict['4'] else 'wrong'} |",
           f"| 5 | lab effect larger below the start than above | below minus above {fmt(d['raise_'], 1)} | {'right' if verdict['5'] else 'wrong'} (point {'above' if verdict['5'] else 'below'} 0; 95% range {'excludes' if (ex['5']['lo'] > 0 or d['raise_']['ci_hi'] < 0) else 'includes'} 0) |",
           "", *within_md(WI)]
    with open(OUTPUTS / "analysis/raise_types.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
