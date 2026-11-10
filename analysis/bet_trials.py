"""Bet-trials study: what does a random win (vs a loss) do to the next decision in house games?

Runs the analysis pre-registered in context/prereg-bet-trials-2026-11-09.md on two data sets:
  E = Etheroll real-money crypto dice (2017), every bet;
  N = the three Newall lab roulette studies (gifted £3-5 bonus), every spin.
Given the bet, winning is pure chance with a known probability p. So each bet is a small randomized
trial. Each trial bet is weighted by 1/p if it won and 1/(1-p) if it lost (weights normalized within each
group). The effect is the weighted mean after wins minus the weighted mean after losses (WIN minus LOSS),
in percentage points (pp) unless noted. 95% intervals: 500 bootstrap repeats that resample players
(seed 0). All estimates in a data set share the same draws, so differences between them get intervals.

Writes outputs/analysis/bet_trials.md and outputs/analysis/bet_trials.json. Aggregates only: no
participant ids or raw rows are printed or saved.

    python -m analysis.bet_trials
"""
import hashlib
import json

import numpy as np
import pandas as pd

from agents.data import newall_2022, newall_2023, newall_funstops
from agents.paths import DATA, OUTPUTS

REPS = 500
MIN30, DAY = 1800, 86400
MAIN = ["stop", "raise", "lower", "longer", "safer"]
NAMES = {"stop": "stop", "raise": "go on and raise the stake", "lower": "go on and lower the stake",
         "longer": "go on with a longer shot", "safer": "go on with a safer bet",
         "log_ratio": "log(next stake / this stake) x 100, among those who go on",
         "dp": "change in p (points), among those who go on"}
T0 = pd.Timestamp("2017-01-01")


def half(pid):
    return hashlib.md5(str(pid).encode()).digest()[0] % 2


def outcomes(f, p, stake):
    """Next-decision outcomes for every row of f (sorted by player, then time). f needs pid, go."""
    nxt = lambda a: np.r_[a[1:], np.nan]
    prv = lambda a: np.r_[np.nan, a[:-1]]
    pid, go = f["pid"].to_numpy(), f["go"].to_numpy(bool)
    has_prev = np.r_[False, pid[1:] == pid[:-1]]
    pn, sn, pp, sp = nxt(p), nxt(stake), prv(p), prv(stake)
    o = {"stop": (~go).astype(float),
         "raise": (go & (sn > stake + 1e-9)).astype(float), "lower": (go & (sn < stake - 1e-9)).astype(float),
         "longer": (go & (pn < p - 1e-9)).astype(float), "safer": (go & (pn > p + 1e-9)).astype(float),
         "log_ratio": np.where(go, np.log(sn / stake), np.nan), "dp": np.where(go, 100 * (pn - p), np.nan),
         # placebo: the decision going INTO this bet, compared with the bet before
         "pl_raise": np.where(has_prev, stake > sp + 1e-9, np.nan), "pl_lower": np.where(has_prev, stake < sp - 1e-9, np.nan),
         "pl_longer": np.where(has_prev, p < pp - 1e-9, np.nan), "pl_safer": np.where(has_prev, p > pp + 1e-9, np.nan)}
    return pd.DataFrame(o, index=f.index)


# ---------------------------------------------------------------- Etheroll
def etheroll(full=False):
    d = pd.concat([pd.read_csv(DATA / f"dice/etheroll/data/c{i}.csv", sep=";").iloc[::-1] for i in range(1, 5)],
                  ignore_index=True)                      # each file is newest first: flip to oldest first
    d["pid"] = d["Player"].str.extract(r"#\s*(\d+)\s*$")[0].astype(int)
    d["t"] = (pd.to_datetime(d["Date"]) - T0).dt.total_seconds()
    d = d.sort_values(["pid", "t"], kind="stable").reset_index(drop=True)
    pid, t, bet = d["pid"].to_numpy(), d["t"].to_numpy(), d["Bet"].to_numpy(float)
    p = (d["Chance"].to_numpy(float) - 1) / 100
    same_next = np.r_[pid[1:] == pid[:-1], False]
    same_prev = np.r_[False, pid[1:] == pid[:-1]]
    tn = np.r_[t[1:], np.nan]
    tp = np.r_[np.nan, t[:-1]]
    shares = (same_next & (tn == t)) | (same_prev & (tp == t))
    day = (t // DAY).astype(int)
    zero = sorted(set(range(day.min(), day.max() + 1)) - set(day))
    end = t.max()
    wend = t + MIN30
    ok_window = (wend <= end) & ~np.isin((wend // DAY).astype(int), zero)
    resolved = d["Result"].isin(["won", "lost"]).to_numpy()
    trial = resolved & ~shares & (p >= 0.02) & (p <= 0.98) & ok_window
    gap = np.where(same_next, tn - t, np.nan)              # time to the next row (strictly later for trial bets)
    d["go"] = gap <= MIN30
    o = outcomes(d, p, bet)
    # the next timestamp holds more than one bet: the "next bet" is then the first of them in file order
    multi_next = same_next & np.r_[(pid[2:] == pid[1:-1]) & (t[2:] == t[1:-1]), False, False]

    # check 1: scripts. 5+ exact stake doublings in a row after losses; top 1% of players by bets
    dbl = pd.Series((d["Result"].to_numpy() == "lost") & same_next & (np.abs(np.r_[bet[1:], np.nan] - 2 * bet) < 1e-9))
    run = dbl.groupby((~dbl).cumsum()).cumsum()
    script = run.groupby(pid).transform("max").to_numpy() >= 5
    nb = d.groupby("pid")["pid"].transform("size").to_numpy()
    top1 = nb > np.quantile(d.groupby("pid").size(), 0.99)

    # H7: first-ever bet; outcomes over the next 30 days
    first = ~same_prev
    t0 = d.groupby("pid")["t"].transform("first").to_numpy()
    in30 = (t > t0) & (t <= t0 + 30 * DAY)
    new_sess = in30 & same_prev & (t - tp >= MIN30)
    g = pd.DataFrame({"pid": pid, "n": in30, "s": bet * in30, "ns": new_sess}).groupby("pid")
    day0 = (t0 // DAY).astype(int)
    cut = int((pd.Timestamp("2017-11-12") - T0).total_seconds() // DAY)
    h7 = first & (day0 <= cut) & (day0 != day.min()) & ~np.isin(day0 - 1, zero)
    f = pd.DataFrame({"pid": pid, "p": p, "win": d["Result"].to_numpy() == "won", "gap": gap, "multi_next": multi_next,
                      "script": script, "top1": top1, "h7": h7,
                      "h7_session": np.where(h7, g["ns"].transform("any").to_numpy(float), np.nan),
                      "h7_log_bets": np.where(h7, np.log1p(g["n"].transform("sum").to_numpy(float)), np.nan),
                      "h7_log_stake": np.where(h7, np.log1p(g["s"].transform("sum").to_numpy(float)), np.nan)})
    f = pd.concat([f, o], axis=1)
    if full:                    # every row, for agents that need the whole history (experiments/agent_reactions.py)
        f["trial"], f["labelled"] = trial, resolved & ~shares & ok_window
        f["bet"], f["t"], f["res"] = bet, t, d["Result"].to_numpy()
    else:
        f = f[trial].reset_index(drop=True)
    info = dict(rows=len(d), players=int(d["pid"].nunique()), resolved=int(resolved.sum()),
                zero_bet_days=[str((T0 + pd.Timedelta(days=z)).date()) for z in zero],
                data_end=str(T0 + pd.Timedelta(seconds=end)), dropped_window=int((resolved & ~shares & (p >= 0.02)
                                                                                 & (p <= 0.98) & ~ok_window).sum()),
                script_players=int(pd.Series(script).groupby(pid).first().sum()),
                top1_players=int(pd.Series(top1).groupby(pid).first().sum()))
    return f, info


# ---------------------------------------------------------------- Newall lab roulette
def lab(full=False):
    D = newall_2022.D
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[(p["progress"] == "outro") & p["exp_cond"].isin(["normal", "delay"])]
    b = pd.read_csv(D / "bets_anon.csv").merge(p[["ppt_id", "exp_cond"]], on="ppt_id")
    s22 = pd.DataFrame({"pid": "sp_" + b["ppt_id"], "study": "speed 2022", "control": b["exp_cond"] == "normal",
                        "bet_no": b["bet_no"], "before": b["old_bonus"], "stake": -b["total_amt_bet"], "ret": b["win"],
                        "n": b["total_numbers_bet"], "odds": b["average_odds"]})
    D = newall_funstops.D
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[p["exp_cond"].isin(list(newall_funstops.ARMS)) & ~p["ppt_id"].isin(newall_funstops.EXCLUDE)]
    b = pd.read_csv(D / "bets_anon.csv").merge(p[["ppt_id", "exp_cond"]], on="ppt_id")
    fs = pd.DataFrame({"pid": "fs_" + b["ppt_id"], "study": "fun stops 2022", "control": b["exp_cond"] == "none",
                       "bet_no": b["bet_no"], "before": b["old_bonus"], "stake": -b["total_amt_bet"], "ret": b["win"],
                       "n": b["total_numbers_bet"], "odds": b["average_odds"]})
    D, M = newall_2023.D, newall_2023._money
    p = pd.read_csv(D / "participants_conditions.csv")
    p = p[p["analysed"] == 1]                               # drops test ids 1-3, both 2287/2309, incomplete, captcha < 2
    r = pd.read_csv(D / "raw/data/roulette_2022-04-08.csv", names=newall_2023.COLS, skiprows=1, encoding="utf-8")
    r = r.merge(p[["ppt_id", "expt_cond"]], on="ppt_id")
    s23 = pd.DataFrame({"pid": "tt_" + r["ppt_id"].astype(str), "study": "think 2023", "control": r["expt_cond"] == 0,
                        "bet_no": r["bet_no"], "before": M(r["old_bonus"]), "stake": M(r["total_stake"]),
                        "ret": M(r["winnings"]), "n": r["total_numbers_bet"], "odds": M(r["average_odds"])})
    pay = np.array([json.loads(x) for x in r["payoffs"]], float)
    pos = pay > 0
    big, small = np.where(pos, pay, -np.inf).max(1), np.where(pos, pay, np.inf).min(1)
    s23["simple_pay"] = pos.any(1) & (big - small < 1e-9)
    s23["n_pay"] = pos.sum(1)
    s23["p_gain"] = (pay > s23["stake"].to_numpy()[:, None] + 1e-9).sum(1) / 37
    s23["pay_match"] = np.isclose(pay[np.arange(len(r)), r["win_number"].to_numpy()], s23["ret"])
    f = pd.concat([s22, fs, s23], ignore_index=True)
    for c in ("before", "stake", "ret", "odds"):
        f[c] = f[c].astype(float).round(2)
    f = f.sort_values(["pid", "bet_no"], kind="stable").reset_index(drop=True)
    f["simple_odds"] = np.abs(f["odds"] - 0.03 - (36 / f["n"] - 1)) < 0.006
    f["simple"] = np.where(f["study"] == "think 2023", f["simple_pay"].fillna(False), f["simple_odds"]).astype(bool)
    pid = f["pid"].to_numpy()
    f["go"] = np.r_[pid[1:] == pid[:-1], False]
    f["first"] = np.r_[True, pid[1:] != pid[:-1]]
    f["p"] = f["n"] / 37
    f["win"] = f["ret"] > 0
    f["bal_loss"] = f["before"] - f["stake"]               # balance if this spin loses (known before the spin)
    keep = f["bal_loss"] >= 0.10 - 1e-9
    f["trial"] = f["simple"] & (f["p"] >= 0.02) & (f["p"] <= 0.98) & keep
    g = f.groupby("pid")
    f["h7_spins"] = np.where(f["first"], g["pid"].transform("size") - 1, np.nan)
    f["h7_stake"] = np.where(f["first"], g["stake"].transform("sum") - f["stake"], np.nan)
    main = pd.concat([f, outcomes(f, f["p"].to_numpy(), f["stake"].to_numpy())], axis=1)
    # check 4: 2023 with the exact chance of a net gain (any spin, not only simple), win = net gain
    t = f[f["study"] == "think 2023"].copy()
    t["p"], t["win"] = t["p_gain"], t["ret"] > t["stake"] + 1e-9
    t["trial"] = (t["p"] >= 0.02) & (t["p"] <= 0.98) & (t["bal_loss"] >= 0.10 - 1e-9)
    gain = pd.concat([t, outcomes(t, t["p"].to_numpy(), t["stake"].to_numpy())], axis=1)
    a = f[f["study"] == "think 2023"]
    info = dict(spins=len(f), players=int(f["pid"].nunique()),
                spins_by_study=f.groupby("study").size().to_dict(),
                simple_rule_2023=dict(both=int((a["simple_pay"] & a["simple_odds"]).sum()),
                                      payoff_only=int((a["simple_pay"] & ~a["simple_odds"]).sum()),
                                      odds_only=int((~a["simple_pay"] & a["simple_odds"]).sum()),
                                      neither=int((~a["simple_pay"] & ~a["simple_odds"]).sum()),
                                      n_mismatch_on_simple=int((a["simple_pay"] & (a["n_pay"] != a["n"])).sum()),
                                      payoff_array_matches_return=float(a["pay_match"].mean())),
                simple_share=float(f["simple"].mean()),
                kept_after_loss_share_of_simple=float(keep[f["simple"]].mean()))
    return (main if full else main[main["trial"]].reset_index(drop=True)), gain[gain["trial"]].reset_index(drop=True), info


# ---------------------------------------------------------------- estimator
def res(eff, boot, **kw):
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return dict(effect=float(eff), ci_lo=float(lo), ci_hi=float(hi), **kw, boot=boot)


def dif(a, b):
    return res(a["effect"] - b["effect"], a["boot"] - b["boot"], n_win=a["n_win"], n_loss=a["n_loss"])


class Est:
    """IPW win-minus-loss differences on frame f, bootstrap counts B (REPS x players) shared by data set."""

    def __init__(self, f, codes, B):
        self.f, self.c, self.B, self.P = f, codes, B, B.shape[1]
        self.win, self.p = f["win"].to_numpy(bool), f["p"].to_numpy(float)
        self.ipw = np.where(self.win, 1 / self.p, 1 / (1 - self.p))

    def agg(self, m, cols):
        X = np.stack([c[m] for c in cols], 1)
        return X.sum(0), self.B @ np.stack([np.bincount(self.c[m], x, self.P) for x in X.T], 1)

    def diff(self, y, m=None, naive=False, equal=False, scale=100):
        y = np.asarray(self.f[y] if isinstance(y, str) else y, float)
        m = (np.ones(len(y), bool) if m is None else np.asarray(m, bool)) & np.isfinite(y)
        a = np.ones(len(y)) if naive else self.ipw
        if equal:                                              # every player gets the same total weight
            with np.errstate(divide="ignore"):
                a = a / np.bincount(self.c[m], None, self.P)[self.c]   # by bet count: fixed before the outcome
        yz = np.where(m, y, 0)
        pt, bt = self.agg(m, [a * g * v for g in (self.win, ~self.win) for v in (1, yz)])
        with np.errstate(invalid="ignore", divide="ignore"):
            fn = lambda s: scale * (s[..., 1] / s[..., 0] - s[..., 3] / s[..., 2])
            return res(fn(pt), fn(bt), win_level=scale * pt[1] / pt[0], loss_level=scale * pt[3] / pt[2],
                       n_win=int((m & self.win).sum()), n_loss=int((m & ~self.win).sum()),
                       n_players=int(len(np.unique(self.c[m]))))

    def calib(self, m=None):
        m = np.ones(len(self.p), bool) if m is None else np.asarray(m, bool)
        pt, bt = self.agg(m, [np.ones(len(self.p)), self.win.astype(float), self.p])
        fn = lambda s: 100 * (s[..., 1] - s[..., 2]) / s[..., 0]
        w, p = self.win[m], self.p[m]
        return res(fn(pt), fn(bt), n=int(m.sum()), win_rate=100 * w.mean(), mean_p=100 * p.mean(),
                   z=float((w.sum() - p.sum()) / np.sqrt((p * (1 - p)).sum())),
                   mean_w_win=float((w / p).mean()), mean_w_loss=float((~w / (1 - p)).mean()))


def setup(*frames):
    """Player codes over the union of players in the frames, and one set of bootstrap counts (seed 0)."""
    ids = np.unique(np.concatenate([fr["pid"].astype(str).to_numpy() for fr in frames]))
    P = len(ids)
    B = np.random.default_rng(0).multinomial(P, np.full(P, 1 / P), size=REPS).astype(float)
    return [Est(fr, np.searchsorted(ids, fr["pid"].astype(str).to_numpy()), B) for fr in frames]


def battery(est, m=None, **kw):
    out = {k: est.diff(k, m, **kw) for k in MAIN}
    out.update({k: est.diff(k, m, scale=1 if k == "dp" else 100, **kw) for k in ("log_ratio", "dp")})
    return out


def with_bias(est):
    w = battery(est)
    nv = {k: est.diff(k, naive=True) for k in MAIN}
    return dict(weighted=w, naive=nv, bias={k: dif(nv[k], w[k]) for k in MAIN})


# ---------------------------------------------------------------- report helpers
def sig(r):
    return "+" if r["ci_lo"] > 0 else "-" if r["ci_hi"] < 0 else "0"


def fmt(r, nd=2):
    return f"{r['effect']:+.{nd}f} [{r['ci_lo']:+.{nd}f}, {r['ci_hi']:+.{nd}f}]"


def row(name, r, nd=2):
    lvl = f"{r['loss_level']:.{nd}f} / {r['win_level']:.{nd}f}" if "loss_level" in r else ""
    np_ = f"{r['n_players']:,}" if "n_players" in r else ""
    return f"| {name} | {fmt(r, nd)} | {lvl} | {r['n_win']:,} / {r['n_loss']:,} | {np_} |"


HEAD = ["| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |", "|---|---|---|---|---|"]


def table(rs, nd=2):
    return HEAD + [row(NAMES.get(k, k), r, nd) for k, r in rs.items()]


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k != "boot"}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 4)
    return x


def says(r, what):
    s = sig(r)
    return f"yes, a win {'raises' if s == '+' else 'lowers'} {what}" if s != "0" else "not shown (interval includes 0)"


def main():
    fe, info_e = etheroll()
    fn, fg, info_n = lab()
    (E,) = setup(fe)
    N, G = setup(fn, fg)
    print(f"E: {len(fe):,} trial bets; N: {len(fn):,} trial spins", flush=True)

    R = {"E": with_bias(E), "N": with_bias(N)}
    for k in ("E", "N"):
        R[k]["H4_material"] = {o: bool(sig(b) != "0" and abs(b["effect"]) >= abs(R[k]["weighted"][o]["effect"]) / 4)
                               for o, b in R[k]["bias"].items()}
    # H6 (E, by odds)
    p = fe["p"].to_numpy()
    bands = {"long shot p < 0.3": p < 0.3, "middle 0.3-0.7": (p >= 0.3) & (p <= 0.7), "safe p > 0.7": p > 0.7}
    H6 = {b: {o: E.diff(o, m) for o in MAIN} for b, m in bands.items()}
    H6_diff = {o: dif(H6["long shot p < 0.3"][o], H6["safe p > 0.7"][o]) for o in MAIN}
    # H7
    h = fe["h7"].to_numpy()
    H7E = {"any new session in 30 days (pp)": E.diff("h7_session", h),
           "log(1 + further bets in 30 days) x 100": E.diff("h7_log_bets", h),
           "log(1 + further stake in ETH, 30 days) x 100": E.diff("h7_log_stake", h)}
    h = fn["first"].to_numpy()
    H7N = {"further spins (spins)": N.diff("h7_spins", h, scale=1),
           "further stake (GBP)": N.diff("h7_stake", h, scale=1),
           "stopped right away (pp)": N.diff("stop", h)}
    # lab: H1 by balance-after-a-loss terciles (balance before - stake)
    bl = fn["bal_loss"].to_numpy()
    q1, q2 = np.quantile(bl, [1 / 3, 2 / 3])
    terc = {f"low (<= {q1:.2f})": bl <= q1, f"middle ({q1:.2f}-{q2:.2f}]": (bl > q1) & (bl <= q2),
            f"high (> {q2:.2f})": bl > q2}
    TER = {b: N.diff("stop", m) for b, m in terc.items()}
    # checks
    gap = fe["gap"].to_numpy()
    seen = lambda s: ~(gap < s)                                # drop bets whose next bet came < s seconds later
    C = {"1 scripts (E)": {"no doubling players": {o: E.diff(o, ~fe["script"].to_numpy()) for o in MAIN},
                           "no top 1% players": {o: E.diff(o, ~fe["top1"].to_numpy()) for o in MAIN},
                           "equal player weight": {o: E.diff(o, equal=True) for o in MAIN}},
         "2 result seen (E)": {f"next bet >= {s} s later or stop": {o: E.diff(o, seen(s)) for o in MAIN} for s in (30, 60)},
         "3 placebo": {k: {o: est.diff("pl_" + o) for o in ("raise", "lower", "longer", "safer")}
                       for k, est in (("E", E), ("N", N))},
         "4 lab arms (N)": {"control arms only": {o: N.diff(o, fn["control"].to_numpy()) for o in MAIN},
                            **{st: {o: N.diff(o, (fn["study"] == st).to_numpy()) for o in MAIN}
                               for st in ("speed 2022", "fun stops 2022", "think 2023")},
                            "think 2023, net-gain chance, win = net gain": {o: G.diff(o) for o in MAIN}}}
    C["5 split halves"] = {k: {f"half {i}": est.diff("stop", fr["pid"].map(half).to_numpy() == i) for i in (0, 1)}
                           for k, est, fr in (("E", E, fe), ("N", N, fn))}
    cal = {"E all": E.calib(), **{f"E {b}": E.calib(m) for b, m in bands.items()}, "N all": N.calib(),
           **{f"N {st}": N.calib((fn["study"] == st).to_numpy()) for st in ("speed 2022", "fun stops 2022", "think 2023")},
           "N think 2023 net gain": G.calib()}
    H5 = {}
    for o in MAIN:
        e, n = sig(R["E"]["weighted"][o]), sig(R["N"]["weighted"][o])
        H5[o] = ("carried over" if e == n != "0" else "opposite" if "0" not in (e, n) else
                 "lab only" if n != "0" else "field only" if e != "0" else "neither shown")
    halves_ok = {k: len({sig(r) for r in v.values()} - {"0"}) <= 1 and
                 np.sign(v["half 0"]["effect"]) == np.sign(v["half 1"]["effect"]) for k, v in C["5 split halves"].items()}

    W = {k: R[k]["weighted"] for k in R}
    tg = {"F1": W["E"]["stop"], "F2": W["N"]["stop"], "F3": W["E"]["raise"], "F4": W["N"]["raise"],
          "F5": W["E"]["lower"], "F6": W["N"]["lower"], "F7": W["E"]["longer"], "F8": W["N"]["longer"],
          "F9": H6["long shot p < 0.3"]["stop"], "F10": H6["safe p > 0.7"]["stop"], "F11": R["E"]["bias"]["stop"],
          "F12": H7E["any new session in 30 days (pp)"], "F13": H7E["log(1 + further bets in 30 days) x 100"],
          "F14": H7N["further spins (spins)"]}
    tlab = {"F1": "E stop", "F2": "N stop", "F3": "E go on and raise stake", "F4": "N go on and raise stake",
            "F5": "E go on and lower stake", "F6": "N go on and lower stake", "F7": "E go on with a longer shot",
            "F8": "N go on with a longer shot (fewer numbers)", "F9": "E stop, p < 0.3", "F10": "E stop, p > 0.7",
            "F11": "E bias for stop (naive minus F1)", "F12": "E first bet: any new session in 30 days (pp)",
            "F13": "E first bet: 100 x log(1 + further bets in 30 days)", "F14": "N first spin: further spins (spins)"}
    targets = {k: dict(effect=r["effect"], ci_lo=r["ci_lo"], ci_hi=r["ci_hi"], n_win=r["n_win"], n_loss=r["n_loss"])
               for k, r in tg.items()}
    verd = {"H1": f"E: {says(W['E']['stop'], 'the chance of stopping')}; N: {says(W['N']['stop'], 'the chance of stopping')}",
            "H2": "; ".join(f"{k} {o}: {says(W[k][o], 'the chance to ' + NAMES[o])}" for k in ("E", "N") for o in ("raise", "lower")),
            "H3": "; ".join(f"{k}: {says(W[k]['longer'], 'the chance to go on with a longer shot')}" for k in ("E", "N")),
            "H4": "; ".join(f"{k} {o}: {'material' if R[k]['H4_material'][o] else 'not material'}" for k in ("E", "N")
                            for o in MAIN),
            "H5": "; ".join(f"{o}: {v}" for o, v in H5.items()),
            "H7": "; ".join(f"{k}: {sig(r)}" for k, r in {**H7E, **H7N}.items()),
            "check5_same_sign": halves_ok}

    out = dict(prereg="context/prereg-bet-trials-2026-11-09.md", units="pp (percentage points), WIN minus LOSS, unless noted",
               targets=targets, target_labels=tlab, verdicts=verd, data_E=info_e, data_N=info_n,
               n=dict(E_trial=len(fe), E_players=E.diff("stop")["n_players"], N_trial=len(fn),
                      N_players=N.diff("stop")["n_players"], E_multi_next_share_of_go_on=float(fe["multi_next"][fe["stop"] == 0].mean())),
               results=R, H5=H5, H6=H6, H6_long_minus_safe=H6_diff, H7_E=H7E, H7_N=H7N,
               N_stop_by_balance_after_loss=TER, checks=C, calibration=cal)
    out_dir = OUTPUTS / "analysis"
    with open(out_dir / "bet_trials.json", "w") as f:
        json.dump(clean(out), f, indent=1)

    sr = info_n["simple_rule_2023"]
    md = ["# Bet trials: what a random win does to the next decision\n",
          "Pre-registered in `context/prereg-bet-trials-2026-11-09.md`. Made by `python -m analysis.bet_trials`.\n",
          "**How to read the numbers.** In dice and roulette the player picks the odds, and then luck alone decides "
          "the result. So each bet is a small randomized trial. We weight each bet by 1 / (chance of the result it "
          "got): 1/p for a win, 1/(1-p) for a loss. This is inverse-probability weighting (IPW). It makes winners and "
          "losers stand for the same mix of bets. Each effect is the weighted share after a **win minus** the weighted "
          "share after a **loss**, in percentage points (pp) unless noted. Brackets are 95% intervals from 500 "
          "bootstrap repeats that resample players. 'After loss / after win' gives the two weighted levels. "
          "**E** = Etheroll real-money dice. **N** = Newall lab roulette (gifted bonus).\n",
          f"Samples: E has {len(fe):,} trial bets from {out['n']['E_players']:,} players "
          f"(of {info_e['rows']:,} bets by {info_e['players']:,} players). N has {len(fn):,} trial spins from "
          f"{out['n']['N_players']:,} players (of {info_n['spins']:,} spins by {info_n['players']:,} players).\n",
          "## Forecast targets\n", "| id | what | WIN minus LOSS [95%] | n win / loss |", "|---|---|---|---|",
          *[f"| {k} | {tlab[k]} | {fmt(r)} | {r['n_win']:,} / {r['n_loss']:,} |" for k, r in tg.items()],
          "\n## H1-H3: main effects\n"]
    for k in ("E", "N"):
        md += [f"**{k}, weighted:**\n", *table(R[k]["weighted"]), ""]
    md += ["Secondary rows: log ratio is x 100 (about a percent change); change in p is in points.\n",
           f"**H1 (stop):** {verd['H1']}.\n", f"**H2 (stake):** {verd['H2']}.\n", f"**H3 (odds):** {verd['H3']}.\n",
           "## H4: the naive comparison and its bias\n",
           "Naive = the same difference with no weights. Bias = naive minus weighted. 'Material' = the bias interval "
           "excludes 0 and the bias is at least a quarter of the weighted effect.\n",
           "| data | outcome | naive [95%] | weighted | bias [95%] | material? |", "|---|---|---|---|---|---|"]
    md += [f"| {k} | {NAMES[o]} | {fmt(R[k]['naive'][o])} | {R[k]['weighted'][o]['effect']:+.2f} | {fmt(R[k]['bias'][o])} | "
           f"{'yes' if R[k]['H4_material'][o] else 'no'} |" for k in ("E", "N") for o in MAIN]
    md += ["\n## H5: lab vs real money\n", "| outcome | E | N | verdict |", "|---|---|---|---|",
           *[f"| {NAMES[o]} | {fmt(W['E'][o])} | {fmt(W['N'][o])} | {H5[o]} |" for o in MAIN],
           "\n## H6: size of the win (E, by the odds of the trial bet)\n"]
    for b in bands:
        md += [f"**{b}:**\n", *table(H6[b]), ""]
    md += ["**Long shot minus safe bet:**\n", *table(H6_diff), "",
           "## H7: winning the first bet\n", "**E** (first-ever bet, a trial bet, on or before 2017-11-12, not on the "
           "first day of data or the day after a zero-bet day; outcomes over the next 30 days):\n", *table(H7E),
           "\n**N** (first spin, a trial spin):\n", *table(H7N),
           f"\nVerdict signs (+ / - = interval excludes 0; 0 = includes 0): {verd['H7']}.\n",
           "## Lab: stop effect by balance if the spin loses\n",
           "Terciles of (balance before - stake) over the N trial spins. Balances move in £0.10 steps, so the three "
           "groups are not equal in size.\n", *table(TER),
           "\n## Checks fixed in advance\n"]
    for c, v in C.items():
        md += [f"**Check {c}:**\n"]
        for s, rs in v.items():
            md += [f"*{s}:*\n", *table(rs), ""]
    md += [f"Check 5 same sign for H1 (stop) in both halves: E {halves_ok['E']}, N {halves_ok['N']}.\n",
           "Check 6 (a second, independent implementation) is not part of this script.\n",
           "## Calibration\n", "If only chance decides the result, the win rate matches the mean p, and the mean "
           "weights (won/p and lost/(1-p)) are near 1. z = (wins - sum of p) / its standard deviation.\n",
           "| sample | n | win rate (%) | mean p (%) | difference [95%] | z | mean weight win | mean weight loss |",
           "|---|---|---|---|---|---|---|---|",
           *[f"| {k} | {r['n']:,} | {r['win_rate']:.2f} | {r['mean_p']:.2f} | {fmt(r)} | {r['z']:+.2f} | "
             f"{r['mean_w_win']:.3f} | {r['mean_w_loss']:.3f} |" for k, r in cal.items()],
           "\n## Data notes\n",
           f"- E: zero-bet days {', '.join(info_e['zero_bet_days'])}; data end {info_e['data_end']}. "
           f"{info_e['dropped_window']:,} otherwise-eligible bets dropped because their 30-minute window ran into the "
           f"end or a zero-bet day. Check 1 drops {info_e['script_players']} doubling players and "
           f"{info_e['top1_players']} top-1% players.",
           f"- E: {100 * out['n']['E_multi_next_share_of_go_on']:.1f}% of trial bets that go on have more than one bet "
           "at the next time stamp.",
           f"- N: {100 * info_n['simple_share']:.1f}% of spins are simple. Of simple spins, "
           f"{100 * info_n['kept_after_loss_share_of_simple']:.1f}% keep at least £0.10 after a loss.",
           f"- N 2023 simple-spin rules: both say simple {sr['both']:,}; payoff array only {sr['payoff_only']:,}; "
           f"odds rule only {sr['odds_only']:,}; neither {sr['neither']:,}. Simple spins where the payoff array's count "
           f"of covered numbers differs from total_numbers_bet: {sr['n_mismatch_on_simple']}. Payoff at the winning "
           f"number equals the return on {100 * sr['payoff_array_matches_return']:.2f}% of 2023 spins.",
           "\n## Deviations and choices\n",
           "- E next decision: if several bets share the next time stamp, the 'next bet' is the first of them in the "
           "files' order (each file read oldest first, ties kept in that order).",
           "- E stop: no later bet within 30 minutes, so a gap of exactly 30:00 counts as going on. H7 'new session' "
           "uses a gap of 30 minutes or more, as written.",
           "- E 30-minute window: dropped if (bet time + 30 min) is after the last time stamp in the data, or falls on "
           "a zero-bet day.",
           "- E H7 further stake is reported as log(1 + ETH) x 100, like F13. N H7 further stake is in £ (no log).",
           "- E H7 windows count bets in (first bet, first bet + 30 days], resolved or not.",
           "- Raise / lower: next stake differs from this stake (to 1e-9). Longer / safer: next p lower / higher. "
           "In N the next spin's p is total_numbers_bet / 37 even when that spin is not simple.",
           "- Placebo (check 3): compares this bet with the player's previous bet (any time before; in E, the previous "
           "row in time order), only for bets that have one. Raise, lower, longer and safer all reported.",
           "- Check 1: a doubling = a lost bet followed by a next bet of exactly twice the stake; players with a run "
           "of 5 or more are dropped. Top 1% = players with more bets than the 99th percentile of bets per player. "
           "Equal weight: each player's IPW weights are divided by that player's number of trial bets "
           "(not by their weight total, which depends on the outcomes and biased the first version of this check).",
           "- Check 2 keeps bets with no next bet (stops).",
           "- Check 4 net-gain version: all 2023 spins (simple or not) with net-gain chance 0.02-0.98 and at least "
           "£0.10 left after a loss; p = numbers whose payout beats the stake / 37; longer / safer use that p too.",
           "- N simple rule for 2022 studies: |average_odds - 0.03 - (36/n - 1)| < 0.006. 2023 uses the payoff array "
           "(all covered numbers pay the same).",
           "- N sample filters: speed 2022 progress 'outro' with arm normal/delay; fun stops arms none/yellow/white "
           "minus the authors' two exclusions; 2023 analysed == 1. Control arms: normal, none, 0.",
           "- Bootstrap: players drawn with replacement (multinomial counts), seed 0, one draw set per data set. In N "
           "the player set is the union of the main and net-gain samples.",
           "- H6 bands: middle is 0.3 <= p <= 0.7. Long shot minus safe is added to read H6.",
           "- Lab terciles are cut at the 1/3 and 2/3 quantiles of the trial spins (unweighted).",
           "- Calibration difference: raw win rate minus mean p, with a player bootstrap interval."]
    with open(out_dir / "bet_trials.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
