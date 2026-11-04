"""Poker tilt natural experiment, step 2 of 2 (ticket #16): equity-matched effects -> report + targets.

Reads outputs/analysis/poker_tilt_rows_v2/*.npz (from analysis.poker_tilt) and writes
outputs/analysis/poker_tilt.md (tables) and outputs/analysis/poker_tilt.json (targets for the poker brain).

Estimator: rows are bucketed into 20 equity bins of width 0.05. Within each bin, losers and winners differ
only by the board run-out, so effect = sum_b n_b (mean_lost_b - mean_won_b) / sum_b n_b over bins holding
both. 95% CIs: 200-rep bootstrap clustered by player (Poisson weights per player).
"Big shock" = pot at stake S >= 50 BB (each player's matched all-in amount).

    python -m analysis.tilt_report
"""
import glob
import json
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "outputs", "analysis")
NB, REPS, BIG = 20, 200, 50
MAX_GAP = 0.03   # a site is dropped if its loss rate misses 1 - equity by more than this (see calibration)
STAKES = [25, 50, 100, 200, 400, 600, 1000]
SITES = ["ABS", "FTP", "ONG", "PS", "PTY"]
METRICS = {  # name: (unit multiplier, unit label, description)
    "vpip": (100, "pp", "voluntarily put $ in preflop (share of hands)"),
    "pfr": (100, "pp", "raised preflop (share of hands)"),
    "raise_freq": (100, "pp", "bets+raises / all decisions"),
    "vpip_adj": (100, "pp", "per-hand VPIP minus the mean for that position and table size"),
    "pfr_adj": (100, "pp", "per-hand PFR minus the mean for that position and table size"),
    "raise_freq_adj": (100, "pp", "per-hand bets+raises share minus the mean for that position and table size"),
    "raise_size": (100, "% pot", "raise increment / (pot + to call), capped at 5x"),
    "hands_played": (1, "hands", "own hands at the table in the window (max 20; 30-min gap ends it)"),
    "left_now": (100, "pp", "not dealt into any of the table's next 3 hands"),
    "gone_20": (100, "pp", "absent from table hands +16..+20"),
    "stack_next_bb": (1, "BB", "starting stack on the next hand (mechanical: losers are shorter or rebought)"),
}


def load():
    files = [f for f in sorted(glob.glob(os.path.join(OUT, "poker_tilt_rows_v2", "*.npz"))) if not f.endswith(".tmp.npz")]
    parts = [np.load(f) for f in files]
    cols = list(parts[0]["cols"])
    rows = np.concatenate([p["rows"] for p in parts])
    d = {c: rows[:, i] for i, c in enumerate(cols)}
    for k in ("post", "pre", "prearr"):
        d[k] = np.concatenate([p[k] for p in parts])
    by = np.concatenate([p["by_rows"] for p in parts])
    d["by"] = {c: by[:, i] for i, c in enumerate(parts[0]["by_cols"])}
    d["by"]["post"] = np.concatenate([p["by_post"] for p in parts])
    site_of = [os.path.basename(f).split("_")[0] for f in files]
    d["hands_by_site"] = {s: sum(int(p["hands"]) for x, p in zip(site_of, parts) if x == s) for s in SITES}
    d["files_by_site"] = {s: site_of.count(s) for s in SITES}
    return d


def calibration(d):
    """Per site and cover status: loss rate vs 1 - mean equity. They must match if the run-out (not
    the outcome) decides which all-ins reach the data; a gap means outcome-dependent recording."""
    out = {}
    for i, s in enumerate(SITES):
        out[s] = {}
        for cv in (0, 1):
            m = (d["site"] == i) & (d["covers"] == cv)
            out[s]["covered" if cv else "short"] = dict(n=int(m.sum()), loss_rate=float(d["lost"][m].mean()),
                                                        expected=float(1 - d["equity"][m].mean()))
        out[s]["ok"] = all(abs(v["loss_rate"] - v["expected"]) < MAX_GAP for v in out[s].values())
    return out


def ratio(a, b):
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1), np.nan)


def per_hand(p):
    """Per-hand vpip, pfr, raise share (bets+raises / decisions) from post-style arrays (..., 10)."""
    return {"vpip": p[..., 1], "pfr": p[..., 2], "raise_freq": ratio(p[..., 4], p[..., 3])}


def position_norms(post):
    """Mean per-hand vpip / pfr / raise share for each (players dealt in, position) cell, pooled over all rows."""
    p = post[post[:, :, 0] == 1]
    cell = (p[:, 9] * 10 + p[:, 8]).astype(int)
    out = {}
    for k, v in per_hand(p).items():
        ok = np.isfinite(v)
        out[k] = ratio(np.bincount(cell[ok], v[ok], 110), np.bincount(cell[ok], minlength=110).astype(float))
    return out


def window(post, lo, hi, norms):
    """Per-row metrics over the player's post-shock hands lo..hi (1-based, inclusive).
    *_adj = mean over hands of (value - norm for that hand's position and table size): position-free."""
    raw = post[:, lo - 1:hi]
    p = np.nan_to_num(raw)
    s = p.sum(1)
    out = dict(vpip=ratio(s[:, 1], s[:, 0]), pfr=ratio(s[:, 2], s[:, 0]), raise_freq=ratio(s[:, 4], s[:, 3]),
               raise_size=ratio(s[:, 5], s[:, 6]), hands_played=s[:, 0])
    cell = (p[:, :, 9] * 10 + p[:, :, 8]).astype(int)
    for k, v in per_hand(raw).items():
        dev = np.where(raw[:, :, 0] == 1, v - norms[k][cell], np.nan)
        with np.errstate(invalid="ignore"):
            out[k + "_adj"] = ratio(np.nansum(dev, 1), np.isfinite(dev).sum(1).astype(float))
    return out


def estimate(y, d, sel, reps=REPS, strata=None):
    """strata: extra integer cells to match on inside each equity bin (e.g. stack after the shock)."""
    m = sel & np.isfinite(y)
    y, lost = y[m], d["lost"][m].astype(int)
    st = np.zeros(len(y), int) if strata is None else strata[m].astype(int)
    K = int(st.max()) + 1 if len(st) else 1
    b = (np.minimum((d["equity"][m] * NB).astype(int), NB - 1) * K + st) * 2 + lost
    codes = np.unique(d["pid"][m], return_inverse=True)[1]

    def one(w):
        s = np.bincount(b, w * y, 2 * NB * K).reshape(NB * K, 2)
        c = np.bincount(b, w, 2 * NB * K).reshape(NB * K, 2)
        ok = (c > 0).all(1)
        if not ok.any():
            return np.nan, np.nan
        mean, n = s[ok] / c[ok], c[ok].sum(1)
        return (n * (mean[:, 1] - mean[:, 0])).sum() / n.sum(), (n * mean[:, 0]).sum() / n.sum()

    if len(y) == 0:
        return None
    eff, base = one(np.ones(len(y)))
    rng = np.random.default_rng(0)
    boots = np.array([one(rng.poisson(1, codes.max() + 1)[codes].astype(float)) for _ in range(reps)])
    lo, hi = np.nanpercentile(boots[:, 0], [2.5, 97.5])
    lost_b = boots[:, 0] + boots[:, 1]
    return dict(effect=eff, ci=[lo, hi], won_mean=base, lost_mean=base + eff,
                won_ci=list(np.nanpercentile(boots[:, 1], [2.5, 97.5])), lost_ci=list(np.nanpercentile(lost_b, [2.5, 97.5])),
                n_lost=int(lost.sum()), n_won=int(len(lost) - lost.sum()))


def analyze(d, split, norms):
    big = split & (d["s_bb"] >= BIG)
    win = lambda a, b: window(d["post"], a, b, norms)
    w20, w10 = win(1, 20), win(1, 10)
    pre = d["pre"]
    pre_m = dict(vpip=ratio(pre[:, 1], pre[:, 0]), pfr=ratio(pre[:, 2], pre[:, 0]),
                 raise_freq=ratio(pre[:, 4], pre[:, 3]), raise_size=ratio(pre[:, 5], pre[:, 6]),
                 hands_played=pre[:, 0])
    leave = dict(left_now=d["left_now"], gone_20=d["gone_20"], stack_next_bb=d["post"][:, 0, 7])
    covered = big & (d["covers"] == 1)
    deep = covered & (d["stack_bb"] - d["s_bb"] >= 100)   # pre-treatment: >= 100 BB left even after losing
    res = {"main_next20": {k: estimate(v, d, big) for k, v in {**w20, **leave}.items()},
           "covered_only_next10": {k: estimate(v, d, covered) for k, v in w10.items()},
           "placebo_prev20": {k: estimate(v, d, big) for k, v in pre_m.items()},
           "placebo_prev20_covered": {k: estimate(v, d, covered) for k, v in pre_m.items()},
           "did_vpip_next20_minus_prev": estimate(w20["vpip"] - np.where(pre[:, 0] >= 5, pre_m["vpip"], np.nan), d, big),
           "covered_only_next20": {k: estimate(v, d, covered) for k, v in {**w20, **leave}.items()},
           "covered_deep_next20": {k: estimate(v, d, deep) for k, v in {**w20, **leave}.items()}}
    # breakdowns use covered players only (no bust, so no differential attrition) and position-adjusted
    # rates (the seat rotates differently after an opponent busts, which would zigzag a per-hand curve)
    three = ("vpip_adj", "pfr_adj", "raise_freq_adj")
    per = [win(j, j) for j in range(1, 21)]
    res["decay"] = {k: [estimate(w[k], d, covered) for w in per] for k in three}
    res["decay_windows"] = {f"{a}-{b}": {k: estimate(win(a, b)[k], d, covered) for k in three}
                            for a, b in ((1, 5), (6, 10), (11, 15), (16, 20))}
    res["stakes"] = {str(s): {k: estimate(w20[k], d, covered & (d["stake"] == s)) for k in three}
                     | {"left_now": estimate(d["left_now"], d, covered & (d["stake"] == s))} for s in STAKES}
    grp = {"underdog_0.10-0.30": (0.10, 0.30), "flip_0.40-0.60": (0.40, 0.60), "favorite_0.70-0.90": (0.70, 0.90)}
    res["surprise"] = {g: {k: estimate(w20[k], d, covered & (d["equity"] >= a) & (d["equity"] < b)) for k in three}
                       for g, (a, b) in grp.items()}
    sizes = {"20-50BB": (20, 50), "50-100BB": (50, 100), "100-200BB": (100, 200), "200BB+": (200, 1e9)}
    res["size"] = {g: {k: estimate(w20[k], d, split & (d["covers"] == 1) & (d["s_bb"] >= a) & (d["s_bb"] < b))
                       for k in three} for g, (a, b) in sizes.items()}
    return res


def confounds(d, split, norms):
    """Is the covered-player effect psychological, or mechanical (table size, stack, a loose phase before)?"""
    three = ("vpip_adj", "pfr_adj", "raise_freq_adj")
    covered = split & (d["s_bb"] >= BIG) & (d["covers"] == 1)
    post = d["post"]
    seats = lambda p: ratio(np.nansum(np.where(p[:, :, 0] == 1, p[:, :, 9], np.nan), 1),
                            (p[:, :, 0] == 1).sum(1).astype(float))
    pick = lambda w: {k: w[k] for k in three}
    out = {"headline": {**pick(window(post, 1, 20, norms)), "players_dealt_in": seats(post)}}
    # 1. table size: drop later hands with fewer players dealt in than the shock hand
    full = post.copy()
    full[post[:, :, 9] < d["n_shock"][:, None]] = np.nan
    out["full_table_hands_only"] = {**pick(window(full, 1, 20, norms)), "players_dealt_in": seats(full)}
    # 2. who moved: change from the previous 20 hands to the next 20 (both position-adjusted)
    w_pre = window(d["prearr"], 1, 20, norms)
    w_post = window(post, 1, 20, norms)
    out["change_next20_minus_prev20"] = {k: w_post[k] - w_pre[k] for k in three}
    res = {g: {k: estimate(v, d, covered) for k, v in ys.items()} for g, ys in out.items()}
    # 3. stack match: 10 bins of log stack on the next hand, inside each equity bin
    ls = np.log(np.clip(post[:, 0, 7], 1, None))
    edges = np.nanpercentile(ls[covered], np.linspace(0, 100, 11)[1:-1])
    strata = np.where(np.isfinite(ls), np.digitize(ls, edges), 0)
    res["stack_matched"] = {k: estimate(v, d, covered, strata=strata) for k, v in pick(w_post).items()}
    # 4. pre-trend by window (hands before the shock; should all be ~0)
    for a, b in ((16, 20), (11, 15), (6, 10), (1, 5)):
        res[f"pre_hands_-{b}_to_-{a}"] = {k: estimate(v, d, covered) for k, v in pick(window(d["prearr"], a, b, norms)).items()}
    # 5. within player: only players with both a lost and a won covered all-in; y demeaned by player
    pid, lost = d["pid"], d["lost"]
    has = np.zeros(len(pid), bool)
    both = np.intersect1d(np.unique(pid[covered & (lost == 1)]), np.unique(pid[covered & (lost == 0)]))
    has[np.isin(pid, both)] = True
    wp = covered & has
    codes = np.unique(pid, return_inverse=True)[1]
    dm = {}
    for k in three:
        y = np.where(wp & np.isfinite(w_post[k]), w_post[k], np.nan)
        ok = np.isfinite(y)
        mu = np.bincount(codes[ok], y[ok], codes.max() + 1) / np.maximum(np.bincount(codes[ok], minlength=codes.max() + 1), 1)
        dm[k] = y - mu[codes]
    res["within_player_demeaned"] = {k: estimate(v, d, wp) for k, v in dm.items()}
    # 6. bystander placebo: other players at the table, labeled by the covering player's outcome
    by = d["by"]
    by_sel = np.ones(len(by["lost"]), bool)                # confounds run on all players only
    wb = window(by["post"], 1, 20, norms)
    res["bystanders"] = {**{k: estimate(wb[k], by, by_sel) for k in three},
                         "players_dealt_in": estimate(seats(by["post"]), by, by_sel)}
    res["n_players_within"] = int(len(both))
    return res


def confound_md(c):
    names = {"headline": "headline (same as above)",
             "full_table_hands_only": "1. only later hands with >= as many players as the shock hand",
             "stack_matched": "2. matched on stack size in the next hand (10 bins)",
             "within_player_demeaned": f"3. within player ({c['n_players_within']:,} players with both outcomes, player mean removed)",
             "bystanders": "4. placebo: bystanders at the same table, by the covering player's outcome (should be ~0)",
             "pre_hands_-20_to_-16": "5. pre-trend, hands -20 to -16 (should be ~0)",
             "pre_hands_-15_to_-11": "5. pre-trend, hands -15 to -11", "pre_hands_-10_to_-6": "5. pre-trend, hands -10 to -6",
             "pre_hands_-5_to_-1": "5. pre-trend, hands -5 to -1"}
    lines = ["\n### Confound checks (ticket #37): covered players, next 20 hands, S >= 50 BB\n",
             "| check | vpip_adj (pp) | pfr_adj (pp) | raise_freq_adj (pp) | players dealt in | n lost / won |", "|---|---|---|---|---|---|"]
    for k, label in names.items():
        rs = c[k]
        n = next((f"{r['n_lost']} / {r['n_won']}" for r in rs.values() if r), "0")
        seats = fmt(rs["players_dealt_in"], 1) if "players_dealt_in" in rs else ""
        lines.append(f"| {label} | {fmt(rs['vpip_adj'])} | {fmt(rs['pfr_adj'])} | {fmt(rs['raise_freq_adj'])} | {seats} | {n} |")
    lines += ["\n**Who moved?** Change from the 20 hands before to the 20 hands after (position-adjusted, pp):\n",
              "| metric | winners | losers | losers - winners |", "|---|---|---|---|"]
    for k, r in c["change_next20_minus_prev20"].items():
        if r:
            lines.append(f"| {k} | {r['won_mean'] * 100:+.1f} [{r['won_ci'][0] * 100:+.1f}, {r['won_ci'][1] * 100:+.1f}] | "
                         f"{r['lost_mean'] * 100:+.1f} [{r['lost_ci'][0] * 100:+.1f}, {r['lost_ci'][1] * 100:+.1f}] | {fmt(r)} |")
    lines.append("\nBoth groups were picked for getting all-in, which may follow a loose spell, so both may drift back after; "
                 "the bystander row shows how much the table itself drifts.")
    return "\n".join(lines)


def fmt(r, mult=100):
    if r is None or not np.isfinite(r["effect"]):
        return "n/a"
    return f"{r['effect'] * mult:+.1f} [{r['ci'][0] * mult:+.1f}, {r['ci'][1] * mult:+.1f}]"


def md_table(title, block, metrics=None, label="metric"):
    lines = [f"\n### {title}\n", f"| {label} | effect lost - won [95% CI] | won mean | lost mean | n lost / won |", "|---|---|---|---|---|"]
    for k, r in block.items():
        if r is None:
            continue
        mult = METRICS.get(k, (100,))[0] if metrics is None else metrics
        lines.append(f"| {k} | {fmt(r, mult)} | {r['won_mean'] * mult:.1f} | {r['lost_mean'] * mult:.1f} | {r['n_lost']} / {r['n_won']} |")
    return "\n".join(lines)


def grid(title, block, rowname):
    keys = list(next(iter(block.values())).keys())
    lines = [f"\n### {title}\n", f"| {rowname} | " + " | ".join(f"{k} (pp)" for k in keys) + " | n lost / won |",
             "|---" * (len(keys) + 2) + "|"]
    for g, rs in block.items():
        n = next((f"{r['n_lost']} / {r['n_won']}" for r in rs.values() if r), "0")
        lines.append(f"| {g} | " + " | ".join(fmt(rs[k]) for k in keys) + f" | {n} |")
    return "\n".join(lines)


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 5)
    return x


def main():
    d = load()
    calib = calibration(d)
    ok_sites = [s for s in SITES if calib[s]["ok"]]
    keep = np.isin(d["site"], [SITES.index(s) for s in ok_sites])
    n_all = len(keep)
    d.update({k: v[keep] for k, v in d.items() if isinstance(v, np.ndarray) and len(v) == n_all})
    by_keep = np.isin(d["by"]["site"], [SITES.index(s) for s in ok_sites])
    d["by"] = {k: v[by_keep] for k, v in d["by"].items()}
    test = (d["bucket"] >= 90) | (d["day"] >= 20)
    everyone = np.ones(len(d["lost"]), bool)
    events = len(d["lost"]) // 2
    big = d["s_bb"] >= BIG
    meta = dict(sites_kept=ok_sites, calibration=calib, hands_scanned_all_sites=sum(d["hands_by_site"].values()),
                hands_kept_sites=sum(d["hands_by_site"][s] for s in ok_sites),
                blocks_of_16_files=sum(d["files_by_site"].values()), allin_events_s20=events,
                rows_s20=len(d["lost"]), big_shock_events=int(big.sum() // 2),
                players=int(len(np.unique(d["pid"]))),
                events_by_site={s: int(((d["site"] == i)).sum() // 2) for i, s in enumerate(SITES)},
                events_by_stake={str(s): int((d["stake"] == s).sum() // 2) for s in STAKES},
                events_by_street={k: int((d["street"] == i).sum() // 2) for i, k in enumerate(["preflop", "flop", "turn"])},
                big_shock_bb=BIG, equity_bins=NB, bootstrap_reps=REPS,
                test_split="crc32('SITE:player') % 100 >= 90 or day >= 20 (same as agents/poker/train.py)",
                metrics={k: dict(unit=v[1], scale=v[0], definition=v[2]) for k, v in METRICS.items()})
    print(json.dumps(meta, indent=1), flush=True)
    norms = position_norms(d["post"][~test])
    res = {"all": analyze(d, everyone, norms), "train_split": analyze(d, ~test, norms), "test_split": analyze(d, test, norms)}
    res["all"]["confounds"] = confounds(d, everyone, norms)
    with open(os.path.join(OUT, "poker_tilt.json"), "w") as f:
        json.dump(clean(dict(meta=meta, effects_are="mean(lost) - mean(won), equity-matched; proportions unless unit says otherwise",
                             use="calibrate brains on train_split only; test_split is for scoring; all is descriptive",
                             results=res)), f, indent=1)
    a = res["all"]
    md = [f"# Poker tilt: equity-matched all-in natural experiment (ticket #16)\n",
          f"Scanned every non-IPN HandHQ file: {meta['hands_scanned_all_sites']:,} hands (ABS/FTP/ONG/PS/PTY). "
          f"Kept sites that pass the calibration check below: {', '.join(ok_sites)} ({meta['hands_kept_sites']:,} hands), giving "
          f"{events:,} heads-up all-in-before-river showdowns with S >= 20 BB and {meta['big_shock_events']:,} with S >= {BIG} BB "
          f"({meta['rows_s20']:,} player-rows, {meta['players']:,} players).",
          f"Streets: {meta['events_by_street']}. Stakes: {meta['events_by_stake']}.\n",
          "### Calibration check: does the run-out alone decide which all-ins are recorded?\n",
          "| site | short stack: loss rate / expected (1 - equity) | covering stack: loss rate / expected | kept |",
          "|---|---|---|---|",
          *[f"| {s} | {c['short']['loss_rate']:.3f} / {c['short']['expected']:.3f} (n={c['short']['n']:,}) | "
            f"{c['covered']['loss_rate']:.3f} / {c['covered']['expected']:.3f} (n={c['covered']['n']:,}) | {'yes' if c['ok'] else 'NO'} |"
            for s, c in calib.items()],
          "\nOn a site where a busted short stack's hand is often missing from the data, the short stack 'wins' far more "
          "often than its equity says. That is selection on the outcome, which equity matching cannot fix, so the site is dropped.\n",
          "Effects are loser minus winner at matched equity (20 bins), next hands of the same player at the same table. "
          "Units: pp for rates, % pot for raise size, hands for hands_played. 95% CI = player-clustered bootstrap.",
          "**Headline = covered players** (they had the opponent covered, so a loss never busted them). "
          "Leaving still differs a little (gone_20 below), so the behavior rows are mildly survivor-selected. "
          "All breakdowns below use them. The confound checks after the headline ask whether the gap is mechanical "
          "(table size, stack, an earlier loose spell) or a change in the player.",
          md_table(f"Balance check: previous <= 20 hands before the all-in (should be ~0), covered, S >= {BIG} BB",
                   a["placebo_prev20_covered"]),
          md_table(f"Balance check, all players, S >= {BIG} BB", a["placebo_prev20"]),
          md_table(f"Headline: covered players, next 20 hands, S >= {BIG} BB", a["covered_only_next20"]),
          confound_md(a["confounds"]),
          md_table(f"Covered players, next 10 hands, S >= {BIG} BB", a["covered_only_next10"]),
          md_table("Covered and deep (>= 100 BB left even after losing), next 20 hands", a["covered_deep_next20"]),
          md_table(f"All players, next 20 hands, S >= {BIG} BB (busted losers leave or rebuy: behavior rows are survivor-selected)",
                   a["main_next20"]),
          f"\nDiff-in-diff VPIP, all players (next 20 minus previous hands, >= 5 previous hands): {fmt(a['did_vpip_next20_minus_prev'])} pp\n",
          grid("Decay: effect by post-shock hand window (covered)", a["decay_windows"], "hands after"),
          grid(f"Stakes gradient (covered, next 20 hands, S >= {BIG} BB)", a["stakes"], "stake NL"),
          grid(f"Surprise: equity when the money went in (covered, S >= {BIG} BB)", a["surprise"], "equity"),
          grid("Size: pot at stake (covered, all equities)", a["size"], "S"),
          md_table(f"Held-out test split only (players in buckets 90-99 or day >= 20): covered, next 20 hands, S >= {BIG} BB",
                   res["test_split"]["covered_only_next20"]),
          "\nPer-hand decay curves (k = 1..20, position-adjusted) are in poker_tilt.json -> results.*.decay. They still "
          "zigzag a little over hands 1-4 (seat order changes after a bust at the table), so score brains on the 5-hand windows.",
          "\n## Caveats\n",
          "- Losers have much smaller stacks afterwards (stack_next_bb). The 'deep' table keeps only players with >= 100 BB "
          "left even after losing (chosen before the run-out); an effect that shrinks there (raise size) is partly stack-driven.",
          "- The balance check shows a small pre-existing gap (~+0.5 pp PFR / raise share, from equity differences inside "
          "a 0.05 bin): subtract it for a conservative estimate.",
          "- Surprise and stake rows compare different kinds of all-ins (underdogs are often the shover), so read them as "
          "heterogeneity of the effect, not as a second experiment.",
          "- The run-out is random, entering an all-in is not: effects are for players who get all-in, not the average hand.",
          "- Busted losers (all players table) must rebuy or leave, so their behavior rows are survivor-selected; use covered rows.",
          "- Same table only; leaving is censored when the observer scrape of a table pauses > 30 min or ends.",
          "- 2009 online regulars (HandHQ scrape); site and stake are confounded (kept sites: 25NL is PS only, 100NL ABS only)."]
    with open(os.path.join(OUT, "poker_tilt.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
