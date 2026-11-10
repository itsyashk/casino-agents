"""Stage 0 of context/prereg-addiction-2026-11-10.md: build and check a human "addiction score".

Four data sets, each with a risk label:
  lab    Newall lab roulette (3 studies), every spin. Label: PGSI (9-question gambling screen), 8+ vs 0.
  slots  Palmer slots Study 3 (extra, small), every spin. Label: PGSI 3+ vs 0 (the sample was screened to PGSI <= 7).
  casino Banerjee eCasino sessions (4 games). Label: operator score >= 3 ("High-involvement") vs the rest.
  bwin   Transparency Project bwin "RG case vs control" (Gray et al. 2012), daily casino totals. Label: case vs control.

Per player: the markers listed in the prereg -> logistic model on standardized markers, fit on 70% of players
(md5 hash of the id), checked on the other 30%. Held-out AUC with a 95% range from 500 bootstrap repeats over
held-out players. Pass mark: AUC >= 0.60 and the range excludes 0.50.
Also: the causal loss-chasing effect in the lab (IPW weights and player bootstrap from analysis/bet_trials.py).

Writes outputs/analysis/addiction_score.md and .json. Aggregates only: no ids and no per-player rows are saved.

    python -m analysis.addiction_score
"""
import hashlib
import json

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

from analysis import bet_trials as bt
from agents.paths import DATA, OUTPUTS

REPS = 500
MIN_SPINS, MIN_SESSIONS, MIN_DAYS = 5, 3, 5          # fixed before any AUC was computed
PASS_AUC = 0.60
PGSI_MAP = {"Never": 0, "Sometimes": 1, "MostTime": 2, "Most of the time": 2, "Always": 3, "Almost always": 3}
LAB_M = ["raise_after_loss", "raise_after_win", "stake_share", "stake_cv", "n_spins", "mean_win_chance", "bust",
         "stake_trend"]
SLOT_M = ["raise_after_loss", "raise_after_win", "stake_share", "stake_cv", "stake_trend"]   # the rest are constant in Palmer
SESS_M = ["stake_trend", "stake_chg_loss_minus_win", "log_gap_loss_minus_win", "session_minutes", "n_sessions",
          "stake_cv"]
DAY_M = ["bets_per_day", "stake_per_day", "stake_per_day_cv", "stake_trend30", "loss_per_day", "n_days",
         "stake_chg_loss_minus_win"]
BJ = DATA / "sessions/banerjee-2026-return/CDA_Code/data_preprocessing/data"
BW = DATA / "sessions/bwin-rg-2012"
CASINO = [4, 8, 17]                                    # bwin product ids: casino boss media 2, casino chartwell, mobile casino


def is_test(pid):
    """Same split as experiments/agent_reactions.py: md5 of the id, 70% fit and 30% held out."""
    h = hashlib.md5(str(pid).encode()).digest()
    return int.from_bytes(h[1:5], "big") % 100 >= 70


def slope(y):
    y = np.asarray(y, float)
    x = np.arange(len(y), dtype=float)
    ok = np.isfinite(y)
    if ok.sum() < 3 or np.ptp(x[ok]) == 0:
        return np.nan
    x, y = x[ok] - x[ok].mean(), y[ok]
    return float((x * (y - y.mean())).sum() / (x * x).sum())


def cv(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return float(v.std() / v.mean()) if len(v) > 1 and v.mean() > 0 else np.nan


def mean_or_nan(v):
    return float(np.mean(v)) if len(v) else np.nan


# ------------------------------------------------------------------ model
def auc(score, y):
    r = rankdata(score)
    n1 = int(y.sum())
    n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def logit(X, y, lam=0.0):
    n, k = X.shape
    A = np.c_[np.ones(n), X]
    R = lam * np.eye(k + 1)
    R[0, 0] = 0
    w = np.zeros(k + 1)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(A @ w, -30, 30)))
        step = np.linalg.solve((A * (p * (1 - p))[:, None]).T @ A + R + 1e-8 * np.eye(k + 1), A.T @ (p - y) + R @ w)
        w -= step
        if np.abs(step).max() < 1e-8:
            return w, True
    return w, False


def fit(X, y):
    w, ok = logit(X, y)
    if ok and np.abs(w[1:]).max() < 15:
        return w, "none"
    return logit(X, y, lam=1.0)[0], "L2 penalty 1.0 (the plain fit did not converge or split the groups perfectly)"


def evaluate(M, y, ids, names, seed=0, groups=None):
    """M: players x markers (NaN allowed); y: 0/1; ids: ids for the split. Fit on train, score the held-out players.
    groups: optional array; markers are then standardized inside each group using that group's train players."""
    M = np.asarray(M, float)
    y = np.asarray(y, int)
    te = np.array([is_test(i) for i in ids])
    g = np.zeros(len(y), int) if groups is None else np.asarray(groups)
    Z = np.zeros_like(M)
    for k in np.unique(g):
        m, tr = g == k, (g == k) & ~te
        mu = np.nanmean(M[tr], 0)
        X = np.where(np.isnan(M[m]), mu, M[m])
        mu2, sd = X[~te[m]].mean(0), X[~te[m]].std(0)
        Z[m] = (X - mu2) / np.where(sd > 0, sd, 1)
    w, reg = fit(Z[~te], y[~te])
    s = Z[te] @ w[1:]
    yt = y[te]
    est = auc(s, yt)
    rng = np.random.default_rng(seed)
    boot = []
    for idx in rng.integers(0, len(yt), (REPS, len(yt))):
        if 0 < yt[idx].sum() < len(idx):
            boot.append(auc(s[idx], yt[idx]))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    single = {n: auc(Z[te][:, j], yt) for j, n in enumerate(names)}
    top = sorted(names, key=lambda n: -abs(single[n] - 0.5))
    return dict(n_train=int((~te).sum()), n_test=int(te.sum()), pos_train=int(y[~te].sum()), pos_test=int(yt.sum()),
                auc=est, lo=float(lo), hi=float(hi), passed=bool(est >= PASS_AUC and lo > 0.5), regularization=reg,
                single_auc=single, top3=top[:3], coef=dict(zip(names, map(float, w[1:]))),
                nan_share={n: float(np.isnan(M[:, j]).mean()) for j, n in enumerate(names)},
                _score=s, _te=te, _Z=Z)


def spearman(res, ref):
    """Spearman of the fitted score with a reference number, over held-out players."""
    r = spearmanr(res["_score"], np.asarray(ref, float)[res["_te"]])
    return float(r.statistic)


# ------------------------------------------------------------------ lab roulette
def lab_people():
    """Every participant that analysis/bet_trials.py keeps (same exclusions), with the PGSI total (NaN if an item is missing)."""
    from agents.data import newall_2022, newall_2023, newall_funstops
    out = []

    def add(pre, ids, q, cols, study):
        q = q.drop_duplicates("ppt_id").set_index("ppt_id")
        v = pd.DataFrame({c: q[c].map(PGSI_MAP) for c in cols}).reindex(ids)
        out.append(pd.DataFrame({"pid": pre + pd.Series(ids).astype(str).to_numpy(), "study": study,
                                 "pgsi": v.sum(axis=1, skipna=False).to_numpy()}))

    D = newall_2022.D
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[(p["progress"] == "outro") & p["exp_cond"].isin(["normal", "delay"])]
    q = pd.read_csv(D / "questions_anon.csv")
    add("sp_", p["ppt_id"].tolist(), q, [c for c in q.columns if c.startswith("PGSI.")], "speed 2022")
    D = newall_funstops.D
    p = pd.read_csv(D / "participants_anon.csv")
    p = p[p["exp_cond"].isin(list(newall_funstops.ARMS)) & ~p["ppt_id"].isin(newall_funstops.EXCLUDE)]
    q = pd.read_csv(D / "questions_anon.csv")
    add("fs_", p["ppt_id"].tolist(), q, [c for c in q.columns if c.startswith("PGSI.")], "fun stops 2022")
    D = newall_2023.D
    p = pd.read_csv(D / "participants_conditions.csv")
    p = p[p["analysed"] == 1]
    q = pd.read_csv(D / "raw/data/post_questionnaire_2022-04-08.csv", encoding="utf-8-sig")
    cols = ["player." + c for c in ("afford_to_lose", "larger_amounts", "win_back_losses", "borrowed_money",
                                    "subjective_gambling_problem", "health_problems", "external_gambling_problem",
                                    "financial_problem", "guilt")]
    add("tt_", p["ppt_id"].tolist(), q, cols, "think 2023")
    return pd.concat(out, ignore_index=True)


def pgsi_group(v):
    return pd.cut(v, [-1, 0, 2, 7, 27], labels=["0", "1-2", "3-7", "8+"])


def bet_markers(s, before, win, p, after_last):
    """Prereg bet-level markers for one player. s: stakes, before: balance before each spin, win: bool,
    p: win chance of each spin (or None), after_last: balance after the last spin (or None)."""
    n = len(s)
    nxt = s[1:] > s[:-1] + 1e-9
    w = win[:-1]
    m = dict(raise_after_loss=mean_or_nan(nxt[~w]), raise_after_win=mean_or_nan(nxt[w]),
             stake_share=float(np.mean(s / before)), stake_cv=cv(s), n_spins=float(n),
             stake_trend=slope(np.log(s)))
    if p is not None:
        m["mean_win_chance"] = float(np.mean(p))
        m["bust"] = float(after_last < 0.10 - 1e-9)
    return m


def lab_markers(f):
    rows = []
    for pid, g in f.groupby("pid", sort=False):
        s, b = g["stake"].to_numpy(float), g["before"].to_numpy(float)
        after = b[-1] - s[-1] + g["ret"].to_numpy(float)[-1]
        rows.append(dict(pid=pid, **bet_markers(s, b, g["win"].to_numpy(bool), g["p"].to_numpy(float), after)))
    return pd.DataFrame(rows).set_index("pid")


def slots_markers():
    d = pd.read_csv(DATA / "slots/palmer-2024-near-miss/Study 3 Data.csv", encoding="utf-8-sig")
    d = d.sort_values(["PID", "Trial Number"])
    d["Round Bet"] = d.groupby("PID")["Round Bet"].ffill()
    rows = []
    for pid, g in d.groupby("PID"):
        s = g["Round Bet"].to_numpy(float)
        win = (g["Trial.Outcome"] == "W").to_numpy()
        net = np.where(win, 4 * s, -s)                     # a win pays 5x the bet (agents/features.py SLOT_WIN_RETURN)
        before = 500 + np.r_[0, np.cumsum(net)[:-1]]
        rows.append(dict(pid=pid, pgsi=float(g["PGSI_Total"].iloc[0]),
                         **{k: v for k, v in bet_markers(s, before, win, None, None).items() if k in SLOT_M}))
    return pd.DataFrame(rows).set_index("pid")


def causal(ftrial, pgsi):
    """Loss chasing: raise rate after a loss minus after a win (percentage points), by PGSI group, with the
    bet_trials weighting. bet_trials reports WIN minus LOSS, so the sign is flipped here."""
    (E,) = bt.setup(ftrial)
    g = pgsi_group(ftrial["pid"].map(pgsi))
    flip = lambda r: dict(effect=-r["effect"], ci_lo=-r["ci_hi"], ci_hi=-r["ci_lo"], boot=-r["boot"],
                          after_loss=r.get("loss_level"), after_win=r.get("win_level"), n_win=r["n_win"], n_loss=r["n_loss"],
                          n_players=r.get("n_players"))
    out = {k: flip(E.diff("raise", (g == k).to_numpy())) for k in ("8+", "0")}
    out["diff"] = flip(bt.dif(E.diff("raise", (g == "8+").to_numpy()), E.diff("raise", (g == "0").to_numpy())))
    out["diff"]["n_players"] = out["8+"]["n_players"] + out["0"]["n_players"]
    return out


# ------------------------------------------------------------------ Banerjee casino sessions
GAMES = {"blackjack": "blackjack/session_df.csv", "roulette": "roulette/session_df.csv",
         "slots": "slots/session_df_final.csv", "dice (Mystery Arena)": "mystery_arena/session_df.csv"}
SCOLS = ["player_id", "session_start", "addiction_score", "group_levels", "session_gap_hr", "session_stake",
         "net_outcome", "session_duration_min", "session_dur_round_num"]


def session_markers(g):
    st = g["session_stake"].to_numpy(float)
    rd = g["session_dur_round_num"].to_numpy(float)
    net = g["net_outcome"].to_numpy(float)
    gap = g["session_gap_hr"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        stake = np.where((st > 0) & (rd > 0), st / rd, np.nan)       # mean stake per round
        ls = np.log(stake)
        lg = np.log(gap)
    lose, win = net[:-1] < 0, net[:-1] > 0
    d = ls[1:] - ls[:-1]
    ok = np.isfinite(d)
    lgn = lg[1:]
    okg = np.isfinite(lgn)
    a = lambda v, m: mean_or_nan(v[m])
    return dict(stake_trend=slope(ls), stake_chg_loss_minus_win=a(d, ok & lose) - a(d, ok & win),
                log_gap_loss_minus_win=a(lgn, okg & lose) - a(lgn, okg & win),
                session_minutes=float(np.nanmean(g["session_duration_min"])), n_sessions=float(len(g)),
                stake_cv=cv(stake))


def banerjee():
    rows = []
    for game, f in GAMES.items():
        d = pd.read_csv(BJ / f, usecols=SCOLS).sort_values(["player_id", "session_start"], kind="stable")
        for pid, g in d.groupby("player_id", sort=False):
            rows.append(dict(game=game, pid=f"{game}:{pid}", score=float(g["addiction_score"].iloc[0]),
                             high=g["group_levels"].iloc[0] == "High-involvement", **session_markers(g)))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ bwin
def bwin_load():
    import pyreadstat
    rd = lambda n: pyreadstat.read_sav(str(BW / n))[0]
    dem = rd("Raw_Datset_I.Demographics_Gray_LaPlante_PAB_2012.sav").rename(columns={"USERID": "UserID"})
    rg = rd("Raw_Datset_III.Responsible_gambling_details_Gray_LaPlante_PAB_2012.sav")
    day = rd("Raw_Datset_II.Daily_aggregates_Gray_LaPlante_PAB_2012.sav")
    return dem, rg, day


def bwin_pairs(dem, rg):
    """Controls were matched to cases on first-deposit day (codebook). The files hold no pair id, so within each
    first-deposit day, cases and controls are sorted by user id and paired in order. A control gets the first-alert
    date of its paired case. Cases with no first-alert date (3) or no control (2) are dropped."""
    d = dem.merge(rg[["UserID", "RGFirst_Date", "Event_type_first"]], on="UserID", how="left")
    d["dep"] = pd.to_datetime(d["First_Deposit_Date"])
    d["alert"] = pd.to_datetime(d["RGFirst_Date"])
    d = d.sort_values(["dep", "UserID"])
    out, stats = [], dict(cases=int((d["RG_case"] == 1).sum()), controls=int((d["RG_case"] == 0).sum()))
    for _, g in d.groupby("dep"):
        c, k = g[g["RG_case"] == 1], g[g["RG_case"] == 0]
        m = min(len(c), len(k))
        c, k = c.iloc[:m], k.iloc[:m]
        out.append(pd.DataFrame({"UserID": np.r_[c["UserID"], k["UserID"]], "case": np.r_[np.ones(m), np.zeros(m)],
                                 "cutoff": np.r_[c["alert"], c["alert"]]}))
    p = pd.concat(out, ignore_index=True)
    stats["pairs_before_missing_date"] = int(p["case"].sum())
    p = p[p["cutoff"].notna()]
    return p, stats, d


def day_markers(g):
    t, h, b = g["Turnover"].to_numpy(float), g["Hold"].to_numpy(float), g["NumberofBets"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ls = np.log(t)
    ls = np.where(t > 0, ls, np.nan)
    lose, win = h[:-1] > 0, h[:-1] < 0
    d = ls[1:] - ls[:-1]
    ok = np.isfinite(d)
    return dict(bets_per_day=float(b.mean()), stake_per_day=float(t.mean()), stake_per_day_cv=cv(t),
                stake_trend30=slope(ls[:30]), loss_per_day=float(h.mean()), n_days=float(len(g)),
                stake_chg_loss_minus_win=mean_or_nan(d[ok & lose]) - mean_or_nan(d[ok & win]))


def bwin_markers(dem, rg, day):
    p, stats, d = bwin_pairs(dem, rg)
    day = day[day["ProductType"].isin(CASINO)].copy()
    day["Date"] = pd.to_datetime(day["Date"])
    day = day.groupby(["UserID", "Date"], as_index=False)[["Turnover", "Hold", "NumberofBets"]].sum()
    day = day[day["NumberofBets"] > 0].merge(p, on="UserID")
    day = day[day["Date"] < day["cutoff"]].sort_values(["UserID", "Date"])     # only days before the first alert
    rows = []
    for uid, g in day.groupby("UserID"):
        rows.append(dict(pid=int(uid), case=int(g["case"].iloc[0]), **day_markers(g)))
    M = pd.DataFrame(rows)
    stats["with_casino_days_before_alert"] = {"cases": int(M["case"].sum()), "controls": int((1 - M["case"]).sum())}
    stats["paired_players"] = {"cases": int(p["case"].sum()), "controls": int((1 - p["case"]).sum())}
    stats["first_event_type_cases"] = d[d["RG_case"] == 1]["Event_type_first"].value_counts().sort_index().to_dict()
    return M, stats


# ------------------------------------------------------------------ report helpers
def r3(x):
    return f"{x:.3f}"


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items() if not str(k).startswith("_") and k != "boot"}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 4)
    return x


def model_rows(name, r, rho=None):
    verdict = "PASS" if r["passed"] else "FAIL"
    s = f"| {name} | {r['n_train']:,} / {r['pos_train']:,} | {r['n_test']:,} / {r['pos_test']:,} | " \
        f"{r3(r['auc'])} [{r3(r['lo'])}, {r3(r['hi'])}] | {verdict} | {', '.join(r['top3'])} |"
    return s + (f" {rho:+.2f} |" if rho is not None else " |")


MHEAD = ["| model | train players / at-risk | held-out players / at-risk | held-out AUC [95% range] | pass mark | top 3 markers (single-marker AUC, farthest from 0.5) | Spearman with reference |",
         "|---|---|---|---|---|---|---|"]


def marker_table(r):
    t = ["| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |", "|---|---|---|---|"]
    for n in sorted(r["single_auc"], key=lambda n: -abs(r["single_auc"][n] - 0.5)):
        t.append(f"| {n} | {r3(r['single_auc'][n])} | {r['coef'][n]:+.3f} | {100 * r['nan_share'][n]:.0f}% |")
    return t


def main():
    R, md = {}, []
    # ---------------- STEP 0: labels, described before any marker or effect is computed
    people = lab_people()
    people["grp"] = pgsi_group(people["pgsi"])
    s0_lab = {st: g["grp"].value_counts().reindex(["0", "1-2", "3-7", "8+"]).astype(int).to_dict() | {"missing": int(g["pgsi"].isna().sum()), "all": len(g)}
              for st, g in people.groupby("study")}
    s0_lab["all three"] = people["grp"].value_counts().reindex(["0", "1-2", "3-7", "8+"]).astype(int).to_dict() | {
        "missing": int(people["pgsi"].isna().sum()), "all": len(people)}
    pal = pd.read_csv(DATA / "slots/palmer-2024-near-miss/Study 3 Data.csv", encoding="utf-8-sig").groupby("PID")["PGSI_Total"].first()
    s0_pal = pgsi_group(pal).value_counts().reindex(["0", "1-2", "3-7", "8+"]).astype(int).to_dict() | {"all": len(pal)}
    # Banerjee
    ban = banerjee()
    s0_ban = {}
    for game, g in ban.groupby("game", sort=False):
        s0_ban[game] = dict(players=len(g), score_zero_share=float((g["score"] == 0).mean()),
                            q=np.quantile(g["score"], [.25, .5, .75, .9]).round(2).tolist(), high=int(g["high"].sum()),
                            high_matches_score_ge_3=bool((g["high"] == (g["score"] >= 3)).all()),
                            sessions_median=float(g["n_sessions"].median()))
    bw_ok = (BW / "Raw_Datset_II.Daily_aggregates_Gray_LaPlante_PAB_2012.sav").exists()
    if bw_ok:
        dem, rg, day = bwin_load()
        BM, s0_bw = bwin_markers(dem, rg, day)
    R["step0"] = dict(lab=s0_lab, palmer=s0_pal, banerjee=s0_ban, bwin=s0_bw if bw_ok else None)

    # ---------------- lab roulette
    main_f, _, info = bt.lab(full=True)                     # every spin, with the trial flag
    LM = lab_markers(main_f)
    LM = LM.join(people.set_index("pid")[["pgsi", "study"]], how="inner")
    lab_all = LM.copy()
    LM = LM[LM["n_spins"] >= MIN_SPINS]
    drops_lab = {k: dict(before=int((people["grp"] == k).sum()), spun=int((pgsi_group(lab_all["pgsi"]) == k).sum()),
                         after=int((pgsi_group(LM["pgsi"]) == k).sum())) for k in ["0", "1-2", "3-7", "8+"]}
    g = pgsi_group(LM["pgsi"])
    sel = LM[g.isin(["0", "8+"]).to_numpy()]
    lab8 = evaluate(sel[LAB_M].to_numpy(), (pgsi_group(sel["pgsi"]) == "8+").to_numpy(), sel.index, LAB_M)
    sel3 = LM[g.isin(["0", "3-7", "8+"]).to_numpy()]
    lab3 = evaluate(sel3[LAB_M].to_numpy(), (sel3["pgsi"] >= 3).to_numpy(), sel3.index, LAB_M)
    # primary score (fit on 8+ vs 0) applied to every labelled held-out player, for 3+ vs 0 and the correlation
    allp = LM[LM["pgsi"].notna()]
    Zall = np.zeros((len(allp), len(LAB_M)))
    mu = np.nanmean(sel[LAB_M].to_numpy()[~lab8["_te"]], 0)
    Xs = np.where(np.isnan(sel[LAB_M].to_numpy()), mu, sel[LAB_M].to_numpy())
    mean, sd = Xs[~lab8["_te"]].mean(0), Xs[~lab8["_te"]].std(0)
    wts = np.array([lab8["coef"][n] for n in LAB_M])
    Xa = allp[LAB_M].to_numpy()
    Xa = (np.where(np.isnan(Xa), mu, Xa) - mean) / np.where(sd > 0, sd, 1)
    sc_all = Xa @ wts
    te_all = np.array([is_test(i) for i in allp.index])
    ga = pgsi_group(allp["pgsi"]).to_numpy()
    m30 = te_all & np.isin(ga, ["0", "3-7", "8+"])
    y30 = (allp["pgsi"].to_numpy()[m30] >= 3).astype(int)
    auc_8score_on_3 = auc(sc_all[m30], y30)
    rho_lab = float(spearmanr(sc_all[te_all], allp["pgsi"].to_numpy()[te_all]).statistic)
    # simple baseline: spins alone on the 8+ vs 0 held-out players
    R["lab"] = dict(primary=lab8, pgsi3_vs_0=lab3, primary_score_auc_on_3plus_vs_0=auc_8score_on_3,
                    spearman_score_pgsi_total=rho_lab, n_for_spearman=int(te_all.sum()), min_spins_drops=drops_lab)
    # causal
    pg = people.set_index("pid")["pgsi"]
    ft = main_f[main_f["trial"]].reset_index(drop=True)
    cz = causal(ft, pg)
    R["causal"] = cz
    # ---------------- Palmer slots (extra, small)
    SM = slots_markers()
    gs = pgsi_group(SM["pgsi"])
    ssel = SM[gs.isin(["0", "3-7"]).to_numpy()]      # PGSI is 0-6 here: 3+ is the 3-7 band
    sl = evaluate(ssel[SLOT_M].to_numpy(), (ssel["pgsi"] >= 3).to_numpy(), ssel.index, SLOT_M)
    sl_rho = float(spearmanr(sl["_score"], ssel["pgsi"].to_numpy()[sl["_te"]]).statistic)
    R["palmer"] = dict(result=sl, spearman_score_pgsi=sl_rho, groups=s0_pal)
    # ---------------- Banerjee
    ban_ok = ban[ban["n_sessions"] >= MIN_SESSIONS]
    R["banerjee"] = {}
    drops_ban = {}
    for game, g in ban.groupby("game", sort=False):
        k = g[g["n_sessions"] >= MIN_SESSIONS]
        drops_ban[game] = dict(high_before=int(g["high"].sum()), high_after=int(k["high"].sum()),
                               rest_before=int((~g["high"]).sum()), rest_after=int((~k["high"]).sum()))
        r = evaluate(k[SESS_M].to_numpy(), k["high"].to_numpy(), k["pid"], SESS_M)
        R["banerjee"][game] = dict(result=r, spearman_score=spearman(r, k["score"]))
    r = evaluate(ban_ok[SESS_M].to_numpy(), ban_ok["high"].to_numpy(), ban_ok["pid"], SESS_M, groups=ban_ok["game"].to_numpy())
    R["banerjee"]["pooled (markers standardized within game)"] = dict(result=r, spearman_score=spearman(r, ban_ok["score"]))
    R["banerjee_drops"] = drops_ban
    # share of scored-zero by number of sessions (how much the zero depends on volume): descriptive, after the model
    ban["bin"] = pd.cut(ban["n_sessions"], [0, 1, 2, 4, 9, 29, 1e9], labels=["1", "2", "3-4", "5-9", "10-29", "30+"])
    R["banerjee_zero_by_sessions"] = {g: d.groupby("bin", observed=True)["score"].apply(lambda s: float((s == 0).mean())).round(3).to_dict()
                                      for g, d in ban.groupby("game", sort=False)}
    R["banerjee_corr_sessions_score"] = {g: float(spearmanr(d["n_sessions"], d["score"]).statistic) for g, d in ban.groupby("game", sort=False)}
    # ---------------- bwin
    games0 = list(GAMES)
    if bw_ok:
        k = k_bw = BM[BM["n_days"] >= MIN_DAYS]
        r = evaluate(k[DAY_M].to_numpy(), k["case"].to_numpy(), k["pid"], DAY_M)
        R["bwin"] = dict(result=r, drops=dict(cases_before=s0_bw["with_casino_days_before_alert"]["cases"], cases_after=int(k["case"].sum()),
                                                controls_before=s0_bw["with_casino_days_before_alert"]["controls"], controls_after=int((1 - k["case"]).sum())),
                         spearman_score_case=spearman(r, k["case"]))

    # volume-only models: how far "how much someone plays" alone gets (diagnostic; same split, same pass rule)
    V = {}
    V["lab (spins only)"] = evaluate(sel[["n_spins"]].to_numpy(), (pgsi_group(sel["pgsi"]) == "8+").to_numpy(), sel.index, ["n_spins"])
    for game, g in ban.groupby("game", sort=False):
        k = g[g["n_sessions"] >= MIN_SESSIONS]
        V[f"casino {game} (sessions, session minutes)"] = evaluate(k[["n_sessions", "session_minutes"]].to_numpy(), k["high"].to_numpy(), k["pid"], ["n_sessions", "session_minutes"])
    if bw_ok:
        vm = ["n_days", "bets_per_day", "stake_per_day"]
        V["bwin (active days, bets per day, stake per day)"] = evaluate(k_bw[vm].to_numpy(), k_bw["case"].to_numpy(), k_bw["pid"], vm)
    R["volume_only"] = V
    full = {"lab (spins only)": lab8["auc"], **{f"casino {g} (sessions, session minutes)": R["banerjee"][g]["result"]["auc"] for g in games0}}
    if bw_ok:
        full["bwin (active days, bets per day, stake per day)"] = R["bwin"]["result"]["auc"]
    # ---------------- expectations (numbers in the prereg list: 1 lab AUC, 2 share of balance, 3 causal, 4 casino > lab,
    # 6 bwin AUC, 5 sessions strongest; the file lists 6 before 5, all six are scored)
    E = {}
    la = lab8
    E["1"] = dict(text="Lab held-out AUC between 0.55 and 0.65.", value=r3(la["auc"]), right=0.55 <= la["auc"] <= 0.65)
    E["2"] = dict(text="Stake as a share of balance is the strongest single lab marker.", value=f"top marker: {la['top3'][0]}",
                  right=la["top3"][0] == "stake_share")
    d8, d0, dd = cz["8+"], cz["0"], cz["diff"]
    E["3"] = dict(text="Loss chasing is larger for PGSI 8+ than PGSI 0, and the range of the difference includes 0.",
                  value=f"8+ {d8['effect']:+.1f} pp, 0 {d0['effect']:+.1f} pp, difference {dd['effect']:+.1f} [{dd['ci_lo']:+.1f}, {dd['ci_hi']:+.1f}]",
                  right=bool(dd["effect"] > 0 and dd["ci_lo"] <= 0 <= dd["ci_hi"]))
    games = [k for k in R["banerjee"] if not k.startswith("pooled")]
    mean_ban = float(np.mean([R["banerjee"][k]["result"]["auc"] for k in games]))
    E["4"] = dict(text="The casino score reaches a higher AUC than the lab one (judged on the mean of the four per-game AUCs).",
                  value=f"casino mean {r3(mean_ban)} vs lab {r3(la['auc'])}", right=bool(mean_ban > la["auc"]))
    top_sess = [k for k in games if R["banerjee"][k]["result"]["top3"][0] == "n_sessions"]
    E["5"] = dict(text="Number of sessions is the strongest casino marker (judged: top single marker in at least 3 of the 4 games).",
                  value=f"top marker is n_sessions in {len(top_sess)} of 4 games", right=len(top_sess) >= 3)
    if bw_ok:
        b = R["bwin"]["result"]
        E["6"] = dict(text="bwin held-out AUC between 0.60 and 0.70, strongest single marker is bets per active day or number of active days.",
                      value=f"AUC {r3(b['auc'])}, top marker {b['top3'][0]}",
                      right=bool(0.60 <= b["auc"] <= 0.70 and b["top3"][0] in ("bets_per_day", "n_days")))
    R["expectations"] = E

    # ================================================================ report
    md += ["# Addiction score, stage 0: build it on people and check it on held-out people\n",
           "Pre-registered in `context/prereg-addiction-2026-11-10.md`. Made by `python -m analysis.addiction_score`. "
           "AUC = the chance that the score ranks a random at-risk player above a random other player (0.5 is a coin flip). "
           "PGSI = Problem Gambling Severity Index, a 9-question self-report (0-27; 8+ is the usual cut for problem gambling).\n",
           "## Step 0: what each label is (written before any marker or effect was computed)\n",
           "### (a) Lab roulette: PGSI\n",
           "PGSI total = sum of the 9 items (Never 0, Sometimes 1, Most of the time 2, Almost always 3), after the same "
           "participant filters as `analysis/bet_trials.py`. Participants with any item missing get no PGSI. "
           "Includes people who never spun.\n",
           "| study | PGSI 0 | 1-2 | 3-7 | 8+ | no PGSI | all |", "|---|---|---|---|---|---|---|"]
    md += [f"| {k} | {v['0']} | {v['1-2']} | {v['3-7']} | {v['8+']} | {v['missing']} | {v['all']} |" for k, v in s0_lab.items()]
    md += [f"\nPalmer slots Study 3 (extra): PGSI 0: {s0_pal['0']}, 1-2: {s0_pal['1-2']}, 3-7: {s0_pal['3-7']}, 8+: {s0_pal['8+']} "
           f"(everyone was screened to PGSI 7 or less), all {s0_pal['all']}. Lab money was a gift of 3 to 5 pounds, so even PGSI 8+ people played with free money.\n",
           "### (b) Banerjee casino: `addiction_score` and `group_levels`\n",
           "What the files say (code `CDA_Code/data_preprocessing/code/03` to `05`, the paper's Rmd):\n",
           "- `addiction_score` is **not made by the authors**. It comes from a separate table the operator supplied (`addiction_score.parquet`, "
           "columns `gaming_id`, `score_date`, `addict_gaming_score`). The code calls it \"the mean addiction score assigned to the player by the operator\".",
           "- The operator table holds dated snapshots, written once a day at 01:00 or 02:00 (a batch job). In roulette the score stayed the same "
           "from one snapshot to the next 99.7% of the time. The authors take each player's **mean over snapshots**. Range 0 to 5.",
           "- **Not every player has a score.** The code comments say 2,027 of 2,832 blackjack players and 1,431 of 1,939 roulette players have one. "
           "The authors give everyone else a score of **0** (\"attributed as low addiction score of 0\"). So a 0 can mean \"scored low\" or \"never scored\".",
           "- `group_levels` is **High-involvement** if the mean score is 3 or more, otherwise Low-involvement.",
           "- **How the operator computes the score is not in any file** (no read-me, codebook or code says). So I cannot say it is built from the same play data. "
           "I also cannot say it is external: an operator risk score is most likely computed from play, and the daily batch fits that. "
           "Treat it as a **probably play-based, undocumented operator risk flag**, and see the check at the end for how much it follows how much people play.",
           "- All four game files are used (blackjack, roulette, slots, Mystery Arena dice); player ids are per game and never linked.\n",
           "| game | players | score is 0 | score 25% / 50% / 75% / 90% | High (score 3+) | median sessions per player |", "|---|---|---|---|---|---|"]
    md += [f"| {k} | {v['players']:,} | {100 * v['score_zero_share']:.0f}% | {' / '.join(f'{x:g}' for x in v['q'])} | {v['high']:,} ({100 * v['high'] / v['players']:.0f}%) | {v['sessions_median']:g} |"
           for k, v in s0_ban.items()]
    md += [f"\n`group_levels` equals (score >= 3) for every player in every game: {all(v['high_matches_score_ge_3'] for v in s0_ban.values())}.\n",
           "### (c) bwin: operator responsible-gambling (RG) alert\n"]
    if bw_ok:
        md += [f"Transparency Project \"RG case vs control\" (Gray, LaPlante & Shaffer 2012). {s0_bw['cases']:,} players had an RG event between Nov 2008 and Nov 2009 "
               f"(cases) and {s0_bw['controls']:,} controls made a first deposit on the same day as a case and had none. "
               "The label is the alert, **not a diagnosis**. The first event of the cases was (event id: count) "
               + ", ".join(f"{int(k)}: {v}" for k, v in s0_bw["first_event_type_cases"].items())
               + " (2 closure or reopening for problem gambling, 4 manual deposit-limit change, 9 partial block for problem gambling, 10 problem reported, "
               "11 request for a higher limit, 6 fair-play complaint, 1 third-person contact, 3 cancelled withdrawal, 7 block of a payment method, 8 minor).\n",
               "Files: the codebook gives the alert date per case (`RGFirst_Date`, raw set III; 3 cases have none). **It does not give a pair id**: the "
               "match was on first-deposit day. Casino = product ids 4, 8, 17 (the ones Gray et al. use for casino, with valid stakes).\n"]
    md += ["## Choices fixed before any AUC was looked at\n",
           f"- Minimum play to compute markers: **{MIN_SPINS} spins** (lab), **{MIN_SESSIONS} sessions** (Banerjee), **{MIN_DAYS} active casino days before the alert** (bwin). Palmer: everyone has 60 spins.",
           "- A marker that cannot be computed for a player (for example raise rate after a win when the player never won and then bet again) is set to the "
           "mean of the fit players for that marker. The share missing is in each marker table.",
           "- Split: md5 of the id, 70% fit and 30% held out (same formula as `experiments/agent_reactions.py`). Lab ids carry the study prefix; Banerjee ids are game plus player id.",
           f"- Model: logistic regression on markers standardized with fit-player means, written in numpy (sklearn is not installed). No penalty unless the plain fit failed "
           f"(regularization used is stated per model). Bootstrap: {REPS} repeats over held-out players, seed 0, percentile range.",
           f"- Pass mark: AUC >= {PASS_AUC:.2f} and the 95% range excludes 0.50.",
           "- Raise = next stake larger than this stake. Win (lab) = the spin paid something back (as in `bet_trials.py`); (slots) = outcome W; Banerjee loss session = net outcome below 0; bwin loss day = hold above 0.",
           "- Banerjee stake = mean stake per round in the session (sessions with stake 0 skipped for stake markers). Hours until next session is on the log scale (mean of log hours after a loss minus after a win), because the gaps are very skewed.",
           "- bwin markers use casino days (products 4, 8, 17) with at least one bet, summed over the three products by day, strictly before the case's first alert date. Controls get the alert date of the case paired with them.",
           "- Single-marker AUC: raw direction (below 0.5 means the at-risk players score lower). \"Top 3\" = farthest from 0.5.\n",
           "## Lab roulette (three Newall studies)\n"]
    md += MHEAD + [model_rows("PGSI 8+ vs 0 (primary)", lab8, rho_lab),
                   model_rows("PGSI 3+ vs 0 (separate fit)", lab3, float(spearmanr(lab3["_score"], sel3["pgsi"].to_numpy()[lab3["_te"]]).statistic))]
    md += [f"\nSpearman column: each score against the PGSI total (8+ row: over all {R['lab']['n_for_spearman']:,} held-out players with PGSI, all groups; 3+ row: over its own held-out players). "
           f"The primary score (fit on 8+ vs 0) applied to held-out 3+ vs 0: AUC {r3(auc_8score_on_3)}. Regularization (primary): {lab8['regularization']}.\n",
           "Players dropped by the minimum of 5 spins, by PGSI group (before is after the study filters, including never-spinners):\n",
           "| PGSI | before | with 1+ spin | with 5+ spins | dropped |", "|---|---|---|---|---|"]
    md += [f"| {k} | {v['before']:,} | {v['spun']:,} | {v['after']:,} | {v['before'] - v['after']:,} |" for k, v in drops_lab.items()]
    md += ["\nMarkers, primary model (held-out players):\n", *marker_table(lab8),
           "\n### Causal loss chasing (lab trial spins, bet_trials weighting)\n",
           "Raise the stake after a loss minus after a win, in percentage points (pp), win and loss weighted by 1/chance as in `bet_trials.py`. "
           "Positive = more raising after a loss (chasing). 95% range from 500 bootstrap repeats over players (seed 0, same draws for both groups).\n",
           "| group | after loss minus after win [95%] | raise rate after loss / after win | n loss / win spins | players |", "|---|---|---|---|---|"]
    for k, nm in (("8+", "PGSI 8+"), ("0", "PGSI 0"), ("diff", "8+ minus 0")):
        c = cz[k]
        lv = f"{c['after_loss']:.1f} / {c['after_win']:.1f}" if "after_loss" in c and k != "diff" else ""
        md.append(f"| {nm} | {c['effect']:+.1f} [{c['ci_lo']:+.1f}, {c['ci_hi']:+.1f}] | {lv if k != 'diff' else ''} | {c['n_loss']:,} / {c['n_win']:,} | {c['n_players']:,} |")
    md += ["\n## Palmer slots Study 3 (extra, small)\n",
           "Markers that vary in this task: raise after loss, raise after win, stake share of balance (500 credits to start, a win pays 5x the bet), stake spread, stake trend. "
           "Spins (60), win chance (not chosen), and bust (impossible) are constant, so they are left out. PGSI is 0 to 6 here: label is PGSI 3+ vs 0; 8+ cannot be tested. "
           "The win/loss order is fixed by the experiment, not drawn by chance per bet, so no causal test is run.\n"]
    md += MHEAD + [model_rows("PGSI 3+ vs 0 (extra, small)", sl, sl_rho)]
    md += ["", *marker_table(sl)]
    md += ["\n## Banerjee casino sessions\n", "Label: High-involvement (operator score 3+) vs the rest. Reference for Spearman: the operator score itself, over held-out players.\n"]
    md += MHEAD + [model_rows(k, v["result"], v["spearman_score"]) for k, v in R["banerjee"].items()]
    md += ["\nPlayers dropped by the minimum of 3 sessions:\n", "| game | High before | High with 3+ sessions | rest before | rest with 3+ sessions |", "|---|---|---|---|---|"]
    md += [f"| {k} | {v['high_before']:,} | {v['high_after']:,} | {v['rest_before']:,} | {v['rest_after']:,} |" for k, v in drops_ban.items()]
    for k, v in R["banerjee"].items():
        md += [f"\nMarkers, {k}:\n", *marker_table(v["result"])]
    md += ["\nCheck on how the operator score follows volume (descriptive, all players with at least 1 session): share with score 0 by number of sessions, "
           "and Spearman of the score with number of sessions.\n", "| game | 1 | 2 | 3-4 | 5-9 | 10-29 | 30+ | Spearman |", "|---|---|---|---|---|---|---|---|"]
    for k, v in R["banerjee_zero_by_sessions"].items():
        md.append(f"| {k} | " + " | ".join(f"{100 * v.get(b, float('nan')):.0f}%" for b in ["1", "2", "3-4", "5-9", "10-29", "30+"]) + f" | {R['banerjee_corr_sessions_score'][k]:+.2f} |")
    if bw_ok:
        b = R["bwin"]
        md += ["\n## bwin RG cases vs controls (casino days before the first alert)\n",
               f"Pairs: {s0_bw['paired_players']['cases']:,} cases and {s0_bw['paired_players']['controls']:,} controls were paired on first-deposit day "
               f"({s0_bw['cases'] - s0_bw['paired_players']['cases']:,} cases dropped: no control or no alert date). Of these, "
               f"{s0_bw['with_casino_days_before_alert']['cases']:,} cases and {s0_bw['with_casino_days_before_alert']['controls']:,} controls have any casino day before the alert.\n"]
        md += MHEAD + [model_rows("RG case vs control", b["result"], b["spearman_score_case"])]
        d = b["drops"]
        md += [f"\nPlayers dropped by the minimum of 5 active days: cases {d['cases_before']:,} -> {d['cases_after']:,}; controls {d['controls_before']:,} -> {d['controls_after']:,}.\n",
               "Markers:\n", *marker_table(b["result"])]
    md += ["\n## How far \"how much someone plays\" alone gets (diagnostic)\n",
           "Same split and pass rule, but the model sees only volume markers (lab: spins; casino: sessions and session minutes; "
           "bwin: active days, bets per day, stake per day). Compare with the full model on the same players. "
           "Below 0.5 means the direction learned on the fit players did not hold on the held-out players.\n",
           "| volume-only model | held-out AUC [95% range] | full model AUC |", "|---|---|---|"]
    md += [f"| {k} | {r3(v['auc'])} [{r3(v['lo'])}, {r3(v['hi'])}] | {r3(full[k])} |" for k, v in V.items()]
    md += ["\n## The six expectations (prereg numbering; the file lists 6 before 5)\n", "| # | expectation | result | verdict |", "|---|---|---|---|"]
    for k in ("1", "2", "3", "4", "5", "6"):
        if k in E:
            md.append(f"| {k} | {E[k]['text']} | {E[k]['value']} | **{'right' if E[k]['right'] else 'wrong'}** |")
    md += ["\n## Deviations and limits\n",
           "- No pair id in the bwin files: pairing is by rank of user id inside each first-deposit day (see Choices). Two cases with no control and three with no alert date are dropped.",
           "- bwin controls are cut at the alert date of their paired case. A control who has no casino play in that window is dropped like a case would be.",
           "- Lab markers use all spins of a player, not only the trial spins; the causal test uses only trial spins (as in `bet_trials.py`).",
           "- Palmer: all 219 posted participants used (the paper's exclusion cannot be reproduced from the file).",
           "- Session-level hours until next session is on the log scale (see Choices).",
           "- Held-out ranges describe luck in which players landed in the held-out 30%. They do not cover the choice of markers or of the split.",
           "- Nothing here is clinical: PGSI is self-report, the casino score is an undocumented operator flag, the bwin label is a company alert.\n"]
    b8, vl = R["causal"]["8+"], R["causal"]["0"]
    vb = V["bwin (active days, bets per day, stake per day)"] if bw_ok else None
    plain = ["\n## In plain words\n",
             f"- **Lab: a weak signal.** The score ranks a PGSI 8+ player above a PGSI 0 player about {100 * lab8['auc']:.0f}% of the time (range {100 * lab8['lo']:.0f}% to {100 * lab8['hi']:.0f}%). "
             f"That just clears the pass mark. It does not carry to PGSI 3+ vs 0 ({r3(lab3['auc'])}, fail). The best single clues are choosing longer shots and betting a larger share of the balance, not how long people play (a spins-only model gets {r3(V['lab (spins only)']['auc'])}, no signal).",
             f"- **Casino: it partly measures how much someone plays.** Number of sessions is the top marker in roulette and slots. Sessions plus session length alone get "
             + ", ".join(f"{r3(V[f'casino {g} (sessions, session minutes)']['auc'])}" for g in games0)
             + f" (blackjack, roulette, slots, dice) against the full model's " + ", ".join(r3(R['banerjee'][g]['result']['auc']) for g in games0)
             + ". Blackjack and roulette are the weakest, and fail the pass mark.",
             "- **The casino label is a black box.** `addiction_score` is an operator number, not documented, and half of blackjack and roulette players have a 0 that may mean \"never scored\". "
             "In slots the share of zeros falls from 60% to 9% as sessions go up; in dice it does not move. So the score is not a clean ruler for addiction, and it may be built from the same play.",
             f"- **bwin: money and days per player carry it.** AUC {r3(R['bwin']['result']['auc']) if bw_ok else 'n/a'}, led by stake per day and number of active days; volume markers alone reach {r3(vb['auc']) if vb else 'n/a'}. "
             "The label is a company alert, which heavy play can trigger by itself. Only a small part of the matched pairs has casino play before the alert.",
             f"- **Loss chasing does not separate the groups.** After a loss, PGSI 8+ players raise the stake {b8['effect']:+.0f} points more than after a win, and PGSI 0 players {vl['effect']:+.0f}. The difference is {cz['diff']['effect']:+.1f} "
             f"[{cz['diff']['ci_lo']:+.1f}, {cz['diff']['ci_hi']:+.1f}], so people at all PGSI levels chase a little in this lab game. None of these scores measures addiction itself: they measure a self-report, an operator flag and a company alert."]
    md += plain
    out_dir = OUTPUTS / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    R["volume_only"] = V
    with open(out_dir / "addiction_score.json", "w") as f:
        json.dump(clean({k: v for k, v in R.items()}), f, indent=1)
    with open(out_dir / "addiction_score.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
