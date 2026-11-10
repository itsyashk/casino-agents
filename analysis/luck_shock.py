"""Luck-shock study: what does a random poker loss change, beyond the chip stack?

Runs the analysis pre-registered in context/prereg-luck-shock-2026-11-09.md on the saved all-in rows
(outputs/analysis/poker_tilt_rows_v2/*.npz, from analysis.poker_tilt). No re-scan of raw hands.

Sample: sites ABS, FTP, PS; covered players (more chips than the opponent, so a loss never busts them);
pot at stake S >= 20 big blinds (BB); equity 0.05-0.95.
Effect = loser mean minus winner mean. Each row is weighted by 1 / (chance of the outcome it got), so
both groups are re-weighted to the same mix of equities (inverse-probability weights, normalized within
each group). 95% intervals: 500 bootstrap repeats, each player gets one Poisson(1) weight, seed 0.
Rates are reported in percentage points (pp).

Writes outputs/analysis/luck_shock.md and outputs/analysis/luck_shock.json.

    python -m analysis.luck_shock
"""
import json
import os
import time

import numpy as np

from analysis.tilt_report import OUT, SITES, load, position_norms, window

REPS, KEEP = 500, ("ABS", "FTP", "PS")
ADJ = ("pfr_adj", "vpip_adj", "raise_freq_adj")


def res(eff, boot, **kw):
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return dict(effect=float(eff), ci_lo=float(lo), ci_hi=float(hi), **kw, boot=boot)


def dif(a, b):
    return res(a["effect"] - b["effect"], a["boot"] - b["boot"])


class Est:
    """Inverse-probability-weighted loser-minus-winner estimates with a player bootstrap."""

    def __init__(self, d):
        p = 1 - d["equity"]                                  # chance of losing, known from the cards
        self.lost = d["lost"] == 1
        self.a = np.where(self.lost, 1 / p, 1 / (1 - p))
        self.codes = np.unique(d["pid"], return_inverse=True)[1]
        self.P = int(self.codes.max()) + 1
        self.B = np.random.default_rng(0).poisson(1, (REPS, self.P)).astype(float)

    def sums(self, m, cols):
        """Point sums and bootstrap sums (REPS x k) of each column over rows m."""
        X = np.stack([c[m] for c in cols], 1)
        agg = np.stack([np.bincount(self.codes[m], x, self.P) for x in X.T], 1)
        return X.sum(0), self.B @ agg

    def n(self, m):
        return dict(n_lost=int((m & self.lost).sum()), n_won=int((m & ~self.lost).sum()))

    def diff(self, y, m, scale=100):
        m = m & np.isfinite(y)
        yz = np.where(m, y, 0)
        cols = [self.a * g * v for g in (self.lost, ~self.lost) for v in (1, yz)]
        pt, bt = self.sums(m, cols)
        with np.errstate(invalid="ignore", divide="ignore"):
            f = lambda s: scale * (s[..., 1] / s[..., 0] - s[..., 3] / s[..., 2])
            return res(f(pt), f(bt), lost_mean=scale * pt[1] / pt[0], won_mean=scale * pt[3] / pt[2], **self.n(m))

    def slope(self, y, x, m, scale=100):
        """Change in the effect per unit of x: weighted slope of y on x for losers minus that for winners."""
        m = m & np.isfinite(y)
        yz, xz = np.where(m, y, 0), np.where(m, x, 0)
        cols = [self.a * g * v for g in (self.lost, ~self.lost) for v in (1, xz, xz * xz, yz, xz * yz)]
        pt, bt = self.sums(m, cols)

        def f(s):
            one = lambda s0, sx, sxx, sy, sxy: (sxy - sx * sy / s0) / (sxx - sx * sx / s0)
            return scale * (one(*(s[..., i] for i in range(5))) - one(*(s[..., i] for i in range(5, 10))))
        return res(f(pt), f(bt), **self.n(m))

    def lee(self, y, stay, m, scale=100):
        """Weighted share with data, by outcome. If the gap is over 1 pp, Lee bounds: drop the extra
        stayers from the group that stays more, once from the top of y and once from the bottom."""
        q = [(self.a * g * stay)[m].sum() / (self.a * g)[m].sum() for g in (self.lost, ~self.lost)]
        out = dict(stay_lost=100 * q[0], stay_won=100 * q[1], gap=100 * (q[0] - q[1]))
        if abs(out["gap"]) <= 1:
            return out
        keep = m & stay & np.isfinite(y)
        idx = np.flatnonzero(keep & (self.lost if q[0] > q[1] else ~self.lost))
        order = idx[np.argsort(y[idx])]
        wn = self.a[order] / self.a[order].sum()
        cw, frac = np.cumsum(wn), abs(q[0] - q[1]) / max(q)
        mean = lambda g, k: np.average(y[k & g], weights=self.a[k & g])
        bounds = []
        for drop in (order[cw > 1 - frac], order[cw - wn < frac]):
            k = keep.copy()
            k[drop] = False
            bounds.append(scale * (mean(self.lost, k) - mean(~self.lost, k)))
        return out | dict(lee_lo=min(bounds), lee_hi=max(bounds), trimmed="losers" if q[0] > q[1] else "winners")


def fmt(r, nd=1):
    return f"{r['effect']:+.{nd}f} [{r['ci_lo']:+.{nd}f}, {r['ci_hi']:+.{nd}f}]"


def nn(r):
    return f"{r['n_lost']:,} / {r['n_won']:,}"


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k != "boot"}
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 4)
    return x


def verdicts(h):
    r = h["H1"]
    v = {"H1_exists": "yes: interval above 0" if r["ci_lo"] > 0 else "no: interval below 0" if r["ci_hi"] < 0
         else "not shown: interval includes 0",
         "H1_size": "meaningful: interval above +1" if r["ci_lo"] > 1 else "absent: interval below +1"
         if r["ci_hi"] < 1 else "unclear: interval includes +1"}
    pts = [x["effect"] for x in h["H2"].values()]
    v["H2"] = ("falls" if all(a >= b for a, b in zip(pts, pts[1:])) else "does not fall steadily") + \
        " across the 4 stack bins (point estimates); under-20 minus 100-and-up: " + \
        ("above 0" if h["H2_drop"]["ci_lo"] > 0 else "interval includes 0 or is below")
    r = h["H3_fav_minus_dog"]
    v["H3"] = "flat: interval within +-2" if r["ci_lo"] >= -2 and r["ci_hi"] <= 2 else \
        "grows with surprise: interval above 0" if r["ci_lo"] > 0 else \
        "shrinks with surprise: interval below 0" if r["ci_hi"] < 0 else "unclear: not flat, sign not shown"
    r = h["H4_big_minus_small"]
    v["H4"] = "larger for big pots: interval above 0" if r["ci_lo"] > 0 else \
        "smaller for big pots: interval below 0" if r["ci_hi"] < 0 else "no clear size difference: interval includes 0"
    r, last = h["H5_first_minus_last"], h["H5"]["11-20"]
    v["H5"] = ("fades: hands 1-5 minus 11-20 above 0" if r["ci_lo"] > 0 else "grows: interval below 0"
               if r["ci_hi"] < 0 else "no clear decay: interval includes 0") + \
        ("; hands 11-20 still above 0" if last["ci_lo"] > 0 else "; hands 11-20 interval includes 0 or is below")
    return v


def main():
    t0 = time.time()
    d = load()
    keep = np.isin(d["site"], [SITES.index(s) for s in KEEP])
    test = (d["bucket"] >= 90) | (d["day"] >= 20)
    norms = position_norms(d["post"][keep & ~test])        # same rows tilt_report.main passes in
    e = d["equity"]
    base = keep & (d["covers"] == 1) & (d["s_bb"] >= 20) & (e >= 0.05) & (e <= 0.95)
    d = {k: v[base] for k, v in d.items() if isinstance(v, np.ndarray) and len(v) == len(base)}
    t_load = time.time() - t0
    print(f"loaded {len(d['lost']):,} covered rows in {t_load:.0f}s", flush=True)

    est = Est(d)
    D = est.diff
    e, S, lost, post = d["equity"], d["s_bb"], d["lost"] == 1, d["post"]
    left = d["stack_bb"] - S                                 # chips kept even after losing
    allc = np.ones(len(e), bool)
    neutral, shocked = left >= 100, left < 100
    full20 = (post[:, :, 0] == 1).all(1)
    has1 = post[:, 0, 0] == 1
    w = {"1-5": window(post, 1, 5, norms), "6-10": window(post, 6, 10, norms), "11-20": window(post, 11, 20, norms),
         "-5 to -1": window(d["prearr"], 1, 5, norms), "-20 to -1": window(d["prearr"], 1, 20, norms)}
    bins_left = {"under 20": left < 20, "20-50": (left >= 20) & (left < 50), "50-100": (left >= 50) & (left < 100),
                 "100 and up": neutral}
    bins_eq = {"under 0.4": e < 0.4, "0.4-0.6": (e >= 0.4) & (e <= 0.6), "over 0.6": e > 0.6}
    bins_S = {"20-50": S < 50, "50 and up": S >= 50}
    halves = {"buckets 0-49": d["bucket"] < 50, "buckets 50-99": d["bucket"] >= 50}

    hyp = {}
    for k in ADJ:
        y = w["1-5"][k]
        h = dict(H1=D(y, neutral), H2={b: D(y, m) for b, m in bins_left.items()},
                 all_covered_S20=D(y, allc), all_covered_S50=D(y, S >= 50))
        sh = h["H1"]["boot"] / h["all_covered_S20"]["boot"]
        h["H2_share"] = res(h["H1"]["effect"] / h["all_covered_S20"]["effect"], sh)
        h["H2_drop"] = dif(h["H2"]["under 20"], h["H2"]["100 and up"])
        h["H3"] = {b: D(y, neutral & m) for b, m in bins_eq.items()}
        h["H3_fav_minus_dog"] = dif(h["H3"]["over 0.6"], h["H3"]["under 0.4"])
        h["H3_slope_per_0.1_equity"] = est.slope(y, 10 * e, neutral)
        h["H4"] = {b: D(y, neutral & m) for b, m in bins_S.items()}
        h["H4_big_minus_small"] = dif(h["H4"]["50 and up"], h["H4"]["20-50"])
        h["H4_slope_per_unit_lnS"] = est.slope(y, np.log(S), neutral)
        h["H5"] = {win: D(w[win][k], neutral & full20) for win in ("1-5", "6-10", "11-20")}
        h["H5_first_minus_last"] = dif(h["H5"]["1-5"], h["H5"]["11-20"])
        h["check1_balance"] = {win: D(w[win][k], neutral) for win in ("-5 to -1", "-20 to -1")}
        h["check2_did"] = D(y - w["-20 to -1"][k], neutral)
        h["check3_attrition"] = {"1-5": est.lee(y, has1, neutral),
                                 **{f"H5 {win}": est.lee(w[win][k], full20, neutral) for win in ("1-5", "6-10", "11-20")}}
        h["check4_left_150"] = D(y, left >= 150)
        h["check5_halves"] = {b: D(y, neutral & m) for b, m in halves.items()}
        h["verdicts"] = verdicts(h)
        hyp[k] = h
        print(f"{k}: H1 {fmt(h['H1'])}  ({time.time() - t0:.0f}s)", flush=True)

    nxt = np.where(has1, post[:, 0, 7], np.nan)
    expect = np.where(lost, d["stack_bb"] - S, d["stack_bb"] + S)
    reload = np.where(has1, (nxt > expect + 15).astype(float), np.nan)
    samples = {"stack-neutral": neutral, "stack-shocked": shocked, "all covered": allc}
    leave = {s: {"left_now": D(d["left_now"], m), "gone_20": D(d["gone_20"], m), "reload": D(reload, m)}
             for s, m in samples.items()}

    P = hyp["pfr_adj"]
    targets = {"T1": P["H2"]["under 20"], "T2": P["H2"]["20-50"], "T3": P["H2"]["50-100"], "T4": P["H1"],
               "T5": P["H3"]["under 0.4"], "T6": P["H3"]["0.4-0.6"], "T7": P["H3"]["over 0.6"],
               "T8": P["H4"]["20-50"], "T9": P["H4"]["50 and up"], "T10": P["H5"]["6-10"], "T11": P["H5"]["11-20"],
               "T12": leave["stack-shocked"]["reload"], "T13": leave["stack-neutral"]["left_now"],
               "T14": hyp["vpip_adj"]["H1"]}
    labels = {"T1": "pfr_adj 1-5, left if lost under 20", "T2": "pfr_adj 1-5, left if lost 20-50",
              "T3": "pfr_adj 1-5, left if lost 50-100", "T4": "pfr_adj 1-5, stack-neutral (primary)",
              "T5": "T4, equity under 0.4", "T6": "T4, equity 0.4-0.6", "T7": "T4, equity over 0.6",
              "T8": "T4, S 20-50 BB", "T9": "T4, S 50+ BB", "T10": "pfr_adj 6-10, stack-neutral, present all 20",
              "T11": "pfr_adj 11-20, stack-neutral, present all 20", "T12": "reload share, stack-shocked",
              "T13": "left_now, stack-neutral", "T14": "vpip_adj 1-5, stack-neutral"}
    context = {"all covered, S >= 20, pfr_adj 1-5": P["all_covered_S20"],
               "all covered, S >= 50, pfr_adj 1-5": P["all_covered_S50"],
               "T10 sample (present all 20), pfr_adj 1-5": P["H5"]["1-5"]}

    # sanity (a): loss rate vs 1 - equity, and inverse weights averaging to 1, in each sample
    cells = {"all covered": allc, **{f"left if lost {b}": m for b, m in bins_left.items()},
             "left if lost 150 and up": left >= 150, "stack-neutral, present all 20": neutral & full20,
             **{f"stack-neutral, equity {b}": neutral & m for b, m in bins_eq.items()},
             **{f"stack-neutral, S {b}": neutral & m for b, m in bins_S.items()},
             **{f"stack-neutral, {b}": neutral & m for b, m in halves.items()}}
    calib = {c: dict(n=int(m.sum()), loss_rate=100 * lost[m].mean(), expected=100 * (1 - e[m]).mean(),
                     mean_w_lost=float((lost / (1 - e))[m].mean()), mean_w_won=float((~lost / e)[m].mean()))
             for c, m in cells.items()}
    # sanity (c): next-hand stack in the stack-neutral sample
    nl = neutral & lost & has1
    stack = dict(next_stack=D(nxt, neutral, scale=1), raw_lost_mean=float(nxt[nl].mean()),
                 raw_won_mean=float(nxt[neutral & ~lost & has1].mean()),
                 share_losers_under_100=100 * float((nxt[nl] < 100).mean()),
                 share_losers_below_expected_by_1=100 * float((nxt[nl] < expect[nl] - 1).mean()),
                 n_losers_with_next_hand=int(nl.sum()))
    runtime = time.time() - t0

    out = dict(prereg="context/prereg-luck-shock-2026-11-09.md", units="pp (percentage points) unless noted",
               rows=len(e), players=est.P, runtime_s=round(runtime), targets=targets, context=context,
               hypotheses=hyp, leaving_reload=leave, sanity_loss_rate=calib, sanity_next_stack=stack)
    with open(os.path.join(OUT, "luck_shock.json"), "w") as f:
        json.dump(clean(out), f, indent=1)

    md = ["# Luck shock: what a random poker loss changes, beyond the chip stack\n",
          "Pre-registered in `context/prereg-luck-shock-2026-11-09.md`. Made by `python -m analysis.luck_shock`.\n",
          f"Sample: sites {', '.join(KEEP)}; covered players only (they had more chips, so a loss never busted them); "
          f"pot at stake S >= 20 big blinds (BB); equity 0.05-0.95. {len(e):,} player-rows, {est.P:,} players.\n",
          "**How to read the numbers.** Each effect is the losers' mean minus the winners' mean, in percentage "
          "points (pp). Each row is weighted by 1 / (chance of the outcome it got), so losers and winners stand "
          "for the same mix of hands (inverse-probability weighting). Brackets are 95% intervals from 500 bootstrap "
          "repeats over players. `_adj` = each hand minus the average for that seat and table size. "
          "**Stack-neutral** = the player keeps at least 100 BB even after losing (`left if lost >= 100`).\n",
          "## Forecast targets\n", "| id | what | effect lost - won (pp) [95%] | n lost / won |", "|---|---|---|---|",
          *[f"| {t} | {labels[t]} | {fmt(r)} | {nn(r)} |" for t, r in targets.items()],
          "\nFor context (same estimator):\n", "| sample | effect (pp) [95%] | n lost / won |", "|---|---|---|",
          *[f"| {c} | {fmt(r)} | {nn(r)} |" for c, r in context.items()]]
    for k, h in hyp.items():
        v = h["verdicts"]
        md += [f"\n## Hypotheses: `{k}`, hands 1-5 after the all-in\n",
               f"**H1 (existence), stack-neutral:** {fmt(h['H1'])} pp, n {nn(h['H1'])}. "
               f"Above 0? {v['H1_exists']}. Size: {v['H1_size']}.\n",
               "**H2 (stack share)**, by chips left if lost:\n", "| left if lost (BB) | effect (pp) | n lost / won |", "|---|---|---|",
               *[f"| {b} | {fmt(r)} | {nn(r)} |" for b, r in h["H2"].items()],
               f"| all covered (S >= 20) | {fmt(h['all_covered_S20'])} | {nn(h['all_covered_S20'])} |",
               f"\nStack-neutral as a share of all covered: {fmt(h['H2_share'], 2)}. "
               f"Under-20 minus 100-and-up: {fmt(h['H2_drop'])}. Verdict: {v['H2']}.\n",
               "**H3 (surprise)**, stack-neutral, by the player's equity:\n", "| equity | effect (pp) | n lost / won |", "|---|---|---|",
               *[f"| {b} | {fmt(r)} | {nn(r)} |" for b, r in h["H3"].items()],
               f"\nFavorite (over 0.6) minus underdog (under 0.4): {fmt(h['H3_fav_minus_dog'])}. "
               f"Slope: {fmt(h['H3_slope_per_0.1_equity'], 2)} pp per 0.1 equity. Verdict: {v['H3']}.\n",
               "**H4 (size)**, stack-neutral, by pot at stake S:\n", "| S (BB) | effect (pp) | n lost / won |", "|---|---|---|",
               *[f"| {b} | {fmt(r)} | {nn(r)} |" for b, r in h["H4"].items()],
               f"\n50+ minus 20-50: {fmt(h['H4_big_minus_small'])}. Slope: {fmt(h['H4_slope_per_unit_lnS'], 2)} pp "
               f"per unit of ln S (x2.7 in S). Verdict: {v['H4']}.\n",
               "**H5 (decay)**, stack-neutral, only players present all 20 hands:\n", "| hands after | effect (pp) | n lost / won |",
               "|---|---|---|", *[f"| {b} | {fmt(r)} | {nn(r)} |" for b, r in h["H5"].items()],
               f"\nHands 1-5 minus 11-20: {fmt(h['H5_first_minus_last'])}. Verdict: {v['H5']}.\n",
               "**Checks** (stack-neutral):\n", "| check | effect (pp) | n lost / won |", "|---|---|---|",
               *[f"| 1. balance, hands {b} (should be ~0) | {fmt(r)} | {nn(r)} |" for b, r in h["check1_balance"].items()],
               f"| 2. diff-in-diff, hands 1-5 minus hands -20 to -1 | {fmt(h['check2_did'])} | {nn(h['check2_did'])} |",
               f"| 4. stricter: left if lost >= 150 | {fmt(h['check4_left_150'])} | {nn(h['check4_left_150'])} |",
               *[f"| 5. split half, {b} | {fmt(r)} | {nn(r)} |" for b, r in h["check5_halves"].items()],
               "\nCheck 3, attrition (weighted share with data, by outcome; Lee bounds when the gap is over 1 pp):\n",
               "| window | losers with data (%) | winners with data (%) | gap (pp) | Lee bounds (pp) |", "|---|---|---|---|---|",
               *[f"| {b} | {a['stay_lost']:.1f} | {a['stay_won']:.1f} | {a['gap']:+.2f} | "
                 + (f"[{a['lee_lo']:+.1f}, {a['lee_hi']:+.1f}] (trim {a['trimmed']})" if "lee_lo" in a else "not needed")
                 + " |" for b, a in h["check3_attrition"].items()]]
    md += ["\n## Leaving and reload\n",
           "`left_now` = not dealt into any of the table's next 3 hands. `gone_20` = absent from hands +16 to +20. "
           "Reload = next-hand stack more than 15 BB above the expected stack (stack - S after a loss, stack + S after "
           "a win). Auto top-up exists, so reload is descriptive only.\n",
           "| sample | left_now (pp) | gone_20 (pp) | reload (pp) | n lost / won (reload) |", "|---|---|---|---|---|",
           *[f"| {s} | {fmt(r['left_now'])} | {fmt(r['gone_20'])} | {fmt(r['reload'])} | {nn(r['reload'])} |"
             for s, r in leave.items()],
           "\n## Sanity checks\n",
           "**(a) Loss rate vs 1 - equity.** If only the run-out decides who loses, these match, and the inverse "
           "weights average to about 1 in each group.\n",
           "| sample | n | loss rate (%) | expected (%) | mean weight, losers | mean weight, winners |", "|---|---|---|---|---|---|",
           *[f"| {c} | {r['n']:,} | {r['loss_rate']:.2f} | {r['expected']:.2f} | {r['mean_w_lost']:.3f} | {r['mean_w_won']:.3f} |"
             for c, r in calib.items()],
           "\n**(b) Balance:** see check 1 in each hypothesis section.\n",
           f"**(c) Next-hand stack, stack-neutral sample.** Weighted mean: losers {stack['next_stack']['lost_mean']:.1f} BB, "
           f"winners {stack['next_stack']['won_mean']:.1f} BB (raw: {stack['raw_lost_mean']:.1f} vs {stack['raw_won_mean']:.1f}). "
           f"Losers with a next hand under 100 BB: {stack['share_losers_under_100']:.2f}% of {stack['n_losers_with_next_hand']:,}. "
           f"Losers whose next stack is more than 1 BB below stack - S: {stack['share_losers_below_expected_by_1']:.2f}%.\n",
           "**(d) n per cell:** every table above gives n lost / won.\n",
           "## Deviations and choices\n",
           "- Position norms use the kept sites' rows outside the test split (bucket < 90 and day < 20), all S >= 20, "
           "both players, as `tilt_report.main` does. The effects themselves use all rows (train and test): the "
           "pre-registration names no split.",
           "- Range ends: equity 0.05-0.95 and 0.4-0.6 include both ends; 'under' and 'over' are strict; "
           "20-50 and 50-100 include the low end only.",
           "- The bootstrap uses one set of 500 player weights for every estimate, so differences between "
           "estimates (favorite minus underdog, etc.) get intervals from the same draws.",
           "- H3 and H4 slopes: weighted straight-line fit of the outcome on equity (or ln S), done separately for "
           "losers and winners; the slope of the effect is losers' slope minus winners' slope.",
           "- H2 has no stated decision rule. Verdict reads the 4 point estimates in order plus the interval of "
           "under-20 minus 100-and-up. H4 and H5 likewise use the interval of the stated difference.",
           "- Attrition: share with at least one hand in the window (for H5: present all 20 hands), weighted by "
           "the inverse weights. Lee bounds are point bounds only (no interval). They trim by weight, not by "
           "fractional rows.",
           "- Reload and next-hand stack use the player's first hand back at the table; rows without one are left out.",
           "- Leaving outcomes skip rows where the table recording stops or pauses first (NaN in the saved rows).",
           "- Check 6 (a second, independent implementation) is not part of this script.",
           f"\nRuntime: {runtime / 60:.1f} min (loading {t_load / 60:.1f} min)."]
    with open(os.path.join(OUT, "luck_shock.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
