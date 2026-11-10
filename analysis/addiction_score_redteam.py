"""Red team of Stage 0 (context/prereg-addiction-2026-11-10.md, analysis/addiction_score.py). Not pre-registered.

Tries to break two claims:
  A  "a score built from play logs separates at-risk people from others on held-out players"
  B  "loss chasing does not mark problem gambling in the lab"
Reuses analysis/addiction_score.py (A) and analysis/bet_trials.py (bt) by import and changes neither.
All ranges: 95% percentile range, 500 bootstrap repeats over players (seed 0). Aggregates only: no ids, no per-player rows.

    python -m analysis.addiction_score_redteam            # all checks, writes outputs/analysis/addiction_score_redteam.md/.json
    python -m analysis.addiction_score_redteam 1 2 8      # only these checks (prints, writes nothing)
"""
import hashlib
import json
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

from analysis import addiction_score as A
from analysis import bet_trials as bt
from agents.paths import OUTPUTS

REPS = 500
SALTS = 100
Z80 = 1.96 + 0.8416                                   # (1.96 + 0.84) x standard error = smallest effect found with 80% power
LAB_M, SESS_M, DAY_M = A.LAB_M, A.SESS_M, A.DAY_M
LAB_VOL = ["n_spins", "log_mean_stake", "log_total_stake"]
SESS_VOL = ["n_sessions", "session_minutes", "log_total_stake", "log_mean_session_stake", "log_total_rounds"]
DAY_VOL = ["n_days", "bets_per_day", "stake_per_day"]
GROUPS = ["0", "1-2", "3-7", "8+"]


# ------------------------------------------------------------------ small tools
def auc(s, y):
    s, y = np.asarray(s, float), np.asarray(y, int)
    if y.sum() in (0, len(y)):
        return np.nan
    return A.auc(s, y)


def hm_se(a, n1, n0):
    """Hanley-McNeil standard error of an AUC (used only for the fast pass count over 100 splits)."""
    q1, q2 = a / (2 - a), 2 * a * a / (1 + a)
    return float(np.sqrt((a * (1 - a) + (n1 - 1) * (q1 - a * a) + (n0 - 1) * (q2 - a * a)) / (n1 * n0)))


def strat_auc(s, y, k):
    """AUC that only compares players inside the same stratum (study, arm): pooled over strata by number of pairs."""
    num = den = 0.0
    for v in np.unique(k):
        m = k == v
        n1 = int(y[m].sum())
        n0 = int(m.sum()) - n1
        if n1 and n0:
            num += auc(s[m], y[m]) * n1 * n0
            den += n1 * n0
    return num / den if den else np.nan


class Boot:
    """One set of resample indices over n players, reused for every statistic so differences get a paired range."""

    def __init__(self, n, seed=0):
        self.idx = np.random.default_rng(seed).integers(0, n, (REPS, n))

    def ci(self, fn):
        v = np.array([fn(i) for i in self.idx], float)
        v = v[np.isfinite(v)]
        return [float(x) for x in np.percentile(v, [2.5, 97.5])] if len(v) > 20 else [np.nan, np.nan]

    def auc(self, s, y, k=None):
        s, y = np.asarray(s, float), np.asarray(y, int)
        a = auc(s, y) if k is None else strat_auc(s, y, k)
        lo, hi = self.ci(lambda i: auc(s[i], y[i]) if k is None else strat_auc(s[i], y[i], k[i]))
        return dict(auc=float(a), lo=lo, hi=hi)

    def diff(self, s1, s2, y):
        """AUC(s1) - AUC(s2) on the same players, same resamples."""
        s1, s2, y = np.asarray(s1, float), np.asarray(s2, float), np.asarray(y, int)
        d = auc(s1, y) - auc(s2, y)
        lo, hi = self.ci(lambda i: auc(s1[i], y[i]) - auc(s2[i], y[i]))
        return dict(diff=float(d), lo=lo, hi=hi)


def f3(r):
    return f"{r['auc']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]"


def real_test(ids):
    return np.array([A.is_test(i) for i in ids])


def salted_test(ids, salt):
    return np.array([int.from_bytes(hashlib.md5(f"{salt}|{i}".encode()).digest()[1:5], "big") % 100 >= 70 for i in ids])


def zscore(M, te, g=None):
    """Same imputation and standardization as A.evaluate (train-player means), optionally inside groups."""
    M = np.asarray(M, float)
    g = np.zeros(len(M), int) if g is None else np.asarray(g)
    Z = np.zeros_like(M)
    for k in np.unique(g):
        m, tr = g == k, (g == k) & ~te
        mu = np.nanmean(M[tr], 0)
        X = np.where(np.isnan(M[m]), mu, M[m])
        mu2, sd = X[~te[m]].mean(0), X[~te[m]].std(0)
        Z[m] = (X - mu2) / np.where(sd > 0, sd, 1)
    return Z


def fit_score(M, y, te, g=None):
    """Held-out score of the A.fit logistic model. Returns score (test players), weights, standardized matrix."""
    Z = zscore(M, te, g)
    w, _ = A.fit(Z[~te], np.asarray(y, int)[~te])
    return Z[te] @ w[1:], w, Z


def held(M, y, ids, g=None, te=None):
    """AUC with bootstrap range on the real split, markers M (players x markers)."""
    te = real_test(ids) if te is None else te
    s, w, _ = fit_score(M, y, te, g)
    return Boot(int(te.sum())).auc(s, np.asarray(y)[te]), s, te


def clean(x):
    return A.clean(x)


# ------------------------------------------------------------------ data
def lab_arms():
    """arm of every lab participant, same id prefixes as A.lab_people. Control = normal, none, 0."""
    from agents.data import newall_2022, newall_2023, newall_funstops
    out = {}
    p = pd.read_csv(newall_2022.D / "participants_anon.csv")
    p = p[(p["progress"] == "outro") & p["exp_cond"].isin(["normal", "delay"])]
    out.update({"sp_" + str(i): "speed:" + c for i, c in zip(p["ppt_id"], p["exp_cond"])})
    p = pd.read_csv(newall_funstops.D / "participants_anon.csv")
    p = p[p["exp_cond"].isin(list(newall_funstops.ARMS)) & ~p["ppt_id"].isin(newall_funstops.EXCLUDE)]
    out.update({"fs_" + str(i): "stops:" + c for i, c in zip(p["ppt_id"], p["exp_cond"])})
    p = pd.read_csv(newall_2023.D / "participants_conditions.csv")
    p = p[p["analysed"] == 1]
    out.update({"tt_" + str(i): "think:" + str(c) for i, c in zip(p["ppt_id"], p["expt_cond"])})
    return pd.Series(out)


CONTROL = ("speed:normal", "stops:none", "think:0")


def lab_winback():
    """Self-report of the PGSI item 'go back another day to win back money lost' (0-3) per participant."""
    from agents.data import newall_2022, newall_2023, newall_funstops
    out = {}
    for pre, D, col in (("sp_", newall_2022.D, "PGSI.WinBack"), ("fs_", newall_funstops.D, "PGSI.WinBack")):
        q = pd.read_csv(D / "questions_anon.csv").drop_duplicates("ppt_id").set_index("ppt_id")
        out.update({pre + str(i): v for i, v in q[col].map(A.PGSI_MAP).items()})
    q = pd.read_csv(newall_2023.D / "raw/data/post_questionnaire_2022-04-08.csv", encoding="utf-8-sig").drop_duplicates("ppt_id").set_index("ppt_id")
    out.update({"tt_" + str(i): v for i, v in q["player.win_back_losses"].map(A.PGSI_MAP).items()})
    return pd.Series(out)


def ban_extras():
    rows = []
    for game, f in A.GAMES.items():
        d = pd.read_csv(A.BJ / f, usecols=["player_id", "session_start", "session_stake", "session_dur_round_num"])
        d["t"] = pd.to_datetime(d["session_start"], utc=True)
        g = d.groupby("player_id")
        e = pd.DataFrame({"total_stake": g["session_stake"].sum(), "total_rounds": g["session_dur_round_num"].sum(),
                          "mean_session_stake": g["session_stake"].mean(), "first": g["t"].min(), "last": g["t"].max()})
        e["pid"] = f"{game}:" + e.index.astype(str)
        rows.append(e)
    e = pd.concat(rows).set_index("pid")
    e["log_total_stake"] = np.log1p(e["total_stake"])
    e["log_mean_session_stake"] = np.log1p(e["mean_session_stake"])
    e["log_total_rounds"] = np.log1p(e["total_rounds"])
    return e


def bwin_build(dem, rg, day, products, lag=0):
    """Same as A.bwin_markers, with a choice of products and a gap of `lag` days before the alert.
    Returns markers (every player with 1+ active day), all pairs (with window length), and a leak check."""
    p, stats, d = A.bwin_pairs(dem, rg)
    dd = day[day["ProductType"].isin(products)].copy()
    dd["Date"] = pd.to_datetime(dd["Date"])
    dd = dd.groupby(["UserID", "Date"], as_index=False)[["Turnover", "Hold", "NumberofBets"]].sum()
    dd = dd[dd["NumberofBets"] > 0].merge(p, on="UserID")
    dd = dd[dd["Date"] < dd["cutoff"] - pd.Timedelta(days=lag)].sort_values(["UserID", "Date"])
    rows = [dict(pid=int(u), case=int(g["case"].iloc[0]), **A.day_markers(g)) for u, g in dd.groupby("UserID")]
    M = pd.DataFrame(rows)
    leak = int((dd["Date"] >= dd["cutoff"]).sum())
    dep = d.set_index("UserID")["dep"]
    p = p.assign(pid=p["UserID"].astype(int), window=(p["cutoff"] - p["UserID"].map(dep)).dt.days)
    ev = d.set_index("UserID")["Event_type_first"]
    p["event"] = p["UserID"].map(ev).where(p["case"] == 1)
    return M, p, leak


def build():
    t0 = time.time()
    D = {}
    people = A.lab_people()
    people["grp"] = A.pgsi_group(people["pgsi"])
    arms = lab_arms()
    people["arm"] = people["pid"].map(arms)
    main_f, _, _ = bt.lab(full=True)
    g = main_f.groupby("pid")
    last = main_f.groupby("pid").tail(1).set_index("pid")
    ext = pd.DataFrame({"mean_stake": g["stake"].mean(), "total_stake": g["stake"].sum(), "start_bal": g["before"].first(),
                        "last_after": last["before"] - last["stake"] + last["ret"], "n_all": g["stake"].size(),
                        "trial_n": g["trial"].sum()})
    ext["log_mean_stake"], ext["log_total_stake"] = np.log(ext["mean_stake"]), np.log1p(ext["total_stake"])
    LM_all = A.lab_markers(main_f).join(ext).join(people.set_index("pid")[["pgsi", "study", "arm"]], how="inner")
    LM = LM_all[LM_all["n_spins"] >= A.MIN_SPINS]
    grp = A.pgsi_group(LM["pgsi"])
    sel = LM[grp.isin(["0", "8+"]).to_numpy()]
    sel3 = LM[grp.isin(["0", "3-7", "8+"]).to_numpy()]
    y8 = (A.pgsi_group(sel["pgsi"]) == "8+").to_numpy().astype(int)
    D["lab"] = dict(sel=sel, y=y8, te=real_test(sel.index), people=people, LM_all=LM_all, main_f=main_f)
    D["lab3"] = dict(sel=sel3, y=(sel3["pgsi"] >= 3).to_numpy().astype(int))
    # trial frame with extra next-spin / previous-spin columns, for the chasing checks
    f = main_f
    pid = f["pid"].to_numpy()
    same_next = np.r_[pid[1:] == pid[:-1], False]
    same_prev = np.r_[False, pid[1:] == pid[:-1]]
    nxt = lambda a: np.r_[a[1:], np.nan]
    prv = lambda a: np.r_[np.nan, a[:-1]]
    st, bf, p, win = f["stake"].to_numpy(float), f["before"].to_numpy(float), f["p"].to_numpy(float), f["win"].to_numpy(float)
    go = f["go"].to_numpy(bool)
    f["dstake_gbp"] = np.where(go, nxt(st) - st, np.nan)
    f["raise_given_go"] = np.where(go, f["raise"].to_numpy(float), np.nan)
    f["prev_win"] = np.where(same_prev, prv(win), np.nan)
    f["prev_p"] = np.where(same_prev, prv(p), np.nan)
    f["prev_trial"] = np.where(same_prev, prv(f["trial"].to_numpy(float)), np.nan)
    f["behind"] = bf < g["before"].transform("first").to_numpy() - 1e-9
    f["pgsi"] = f["pid"].map(people.set_index("pid")["pgsi"])
    ft = f[f["trial"]].reset_index(drop=True)
    D["ft"] = ft
    D["f_all"] = f
    D["grp_ft"] = A.pgsi_group(ft["pgsi"]).astype(str).to_numpy()
    (D["E"],) = bt.setup(ft)
    # other data sets
    SM = A.slots_markers()
    gs = A.pgsi_group(SM["pgsi"])
    ssel = SM[gs.isin(["0", "3-7"]).to_numpy()]
    D["palmer"] = dict(sel=ssel, y=(ssel["pgsi"] >= 3).to_numpy().astype(int))
    ban = A.banerjee().merge(ban_extras(), left_on="pid", right_index=True, how="left")
    D["ban"] = ban
    dem, rg, day = A.bwin_load()
    BM0, _ = A.bwin_markers(dem, rg, day)
    M1, pairs, leak = bwin_build(dem, rg, day, A.CASINO)
    assert len(M1) == len(BM0) and np.allclose(M1.sort_values("pid")["stake_per_day"], BM0.sort_values("pid")["stake_per_day"]), "bwin rebuild differs"
    D["bw"] = dict(dem=dem, rg=rg, day=day, M=M1, pairs=pairs, leak=leak)
    # the data sets used by checks 1 and 2: name -> (markers, label, ids, groups, strata for label shuffles)
    S = {}
    S["lab PGSI 8+ vs 0 (primary)"] = (sel[LAB_M].to_numpy(), y8, sel.index, None, sel["study"].to_numpy())
    S["lab PGSI 3+ vs 0"] = (sel3[LAB_M].to_numpy(), D["lab3"]["y"], sel3.index, None, sel3["study"].to_numpy())
    S["palmer slots PGSI 3+ vs 0"] = (ssel[A.SLOT_M].to_numpy(), D["palmer"]["y"], ssel.index, None, None)
    for game in A.GAMES:
        k = ban[(ban["game"] == game) & (ban["n_sessions"] >= A.MIN_SESSIONS)]
        S[f"casino {game}"] = (k[SESS_M].to_numpy(), k["high"].to_numpy().astype(int), k["pid"], None, None)
    k = ban[ban["n_sessions"] >= A.MIN_SESSIONS]
    S["casino pooled"] = (k[SESS_M].to_numpy(), k["high"].to_numpy().astype(int), k["pid"], k["game"].to_numpy(), k["game"].to_numpy())
    kb = M1[M1["n_days"] >= A.MIN_DAYS]
    S["bwin"] = (kb[DAY_M].to_numpy(), kb["case"].to_numpy().astype(int), kb["pid"], None, None)
    D["sets"] = S
    print(f"data built in {time.time() - t0:.0f} s", flush=True)
    return D


# ------------------------------------------------------------------ 1. split luck
def s1(D):
    out = {}
    for name, (M, y, ids, g, _) in D["sets"].items():
        te = real_test(ids)
        s, _, _ = fit_score(M, y, te, g)
        a0 = auc(s, y[te])
        a, ok = [], []
        for salt in range(SALTS):
            te = salted_test(ids, salt)
            s, _, _ = fit_score(M, y, te, g)
            yt = y[te]
            v = auc(s, yt)
            a.append(v)
            ok.append(bool(v >= A.PASS_AUC and v - 1.96 * hm_se(v, yt.sum(), len(yt) - yt.sum()) > 0.5))
        a = np.array(a)
        out[name] = dict(real_split_auc=float(a0), mean=float(np.nanmean(a)), sd=float(np.nanstd(a)),
                         p2_5=float(np.nanpercentile(a, 2.5)), median=float(np.nanmedian(a)), p97_5=float(np.nanpercentile(a, 97.5)),
                         min=float(np.nanmin(a)), max=float(np.nanmax(a)), share_auc_ge_060=float(np.nanmean(a >= A.PASS_AUC)),
                         share_pass=float(np.mean(ok)), real_split_percentile=float(100 * np.mean(a < a0)))
        print("s1", name, round(a0, 3), round(out[name]["mean"], 3), flush=True)
    return out


# ------------------------------------------------------------------ 2. permutation test
def s2(D):
    out = {}
    rng = np.random.default_rng(1)
    for name, (M, y, ids, g, strata) in D["sets"].items():
        te = real_test(ids)
        s, _, _ = fit_score(M, y, te, g)
        a0 = auc(s, y[te])
        idx = [np.where(strata == v)[0] for v in np.unique(strata)] if strata is not None else [np.arange(len(y))]
        null = []
        for _ in range(REPS):
            yp = y.copy()
            for ix in idx:
                yp[ix] = y[rng.permutation(ix)]
            s, _, _ = fit_score(M, yp, te, g)
            null.append(auc(s, yp[te]))
        null = np.array(null)
        out[name] = dict(real_auc=float(a0), null_mean=float(np.nanmean(null)), null_sd=float(np.nanstd(null)),
                         null_p95=float(np.nanpercentile(null, 95)), null_p99=float(np.nanpercentile(null, 99)),
                         p_value=float((1 + np.sum(null >= a0)) / (1 + len(null))),
                         real_percentile=float(100 * np.mean(null < a0)), shuffled_within="study" if name.startswith("lab") else ("game" if name == "casino pooled" else "all players"))
        print("s2", name, round(a0, 3), round(out[name]["p_value"], 4), flush=True)
    return out


# ------------------------------------------------------------------ 3 and 4. study and arm confounds
def dummies(k):
    u = np.unique(k)
    return np.stack([(k == v).astype(float) for v in u[1:]], 1)


def confound(D, key, label):
    """Study (key='study') or arm (key='arm') as confounder for the primary 8+ vs 0 lab score."""
    L = D["lab"]
    sel, y, te = L["sel"], L["y"], L["te"]
    M = sel[LAB_M].to_numpy()
    k = sel[key].to_numpy()
    kt, yt = k[te], y[te]
    B = Boot(int(te.sum()))
    r = {}
    r["mix"] = {v: dict(n=int((k == v).sum()), at_risk=int(y[k == v].sum()), share_at_risk=float(y[k == v].mean()),
                        test_n=int((kt == v).sum()), test_at_risk=int(yt[kt == v].sum())) for v in np.unique(k)}
    s_main, w, _ = fit_score(M, y, te)
    r["primary"] = B.auc(s_main, yt)
    s_key, _, _ = fit_score(dummies(k), y, te)
    r[f"{key}_alone"] = B.auc(s_key, yt)
    r["primary_within_stratum_pooled"] = B.auc(s_main, yt, kt)
    per = {}
    for v in np.unique(k):
        m = kt == v
        if yt[m].sum() >= 3 and (1 - yt[m]).sum() >= 3:
            sub = Boot(int(m.sum()))
            per[v] = dict(**sub.auc(s_main[m], yt[m]), n_test=int(m.sum()), at_risk=int(yt[m].sum()))
        else:
            per[v] = dict(auc=float(auc(s_main[m], yt[m])), lo=np.nan, hi=np.nan, n_test=int(m.sum()), at_risk=int(yt[m].sum()))
    r["primary_by_stratum"] = per
    # fixed effects: markers plus dummies. Report the markers-only part and the full score.
    Maug = np.c_[M, dummies(k)]
    s_full, w2, Z = fit_score(Maug, y, te)
    s_mk = Z[te][:, :len(LAB_M)] @ w2[1:len(LAB_M) + 1]
    r["fixed_effects_full_score"] = B.auc(s_full, yt)
    r["fixed_effects_markers_only"] = B.auc(s_mk, yt)
    r["fixed_effects_markers_only_within_stratum"] = B.auc(s_mk, yt, kt)
    r["fixed_effects_coef"] = dict(zip(LAB_M, map(float, w2[1:len(LAB_M) + 1])))
    # markers standardized inside each stratum
    s_w, w3, _ = fit_score(M, y, te, g=k)
    r["standardized_within"] = B.auc(s_w, yt)
    r["standardized_within_within_stratum"] = B.auc(s_w, yt, kt)
    # single markers inside strata, all selected players (no fit needed)
    one = {}
    for n_ in ("mean_win_chance", "stake_share", "bust", "stake_trend", "n_spins"):
        j = LAB_M.index(n_)
        one[n_] = dict(pooled=float(auc(M[:, j], y)), within=float(strat_auc(M[:, j], y, k)),
                       by_stratum={v: float(auc(M[k == v, j], y[k == v])) for v in np.unique(k)})
    r["single_marker_auc_all_selected"] = one
    return r


def s3(D):
    r = confound(D, "study", "study")
    L = D["lab"]
    sel, y, te = L["sel"], L["y"], L["te"]
    st = sel["study"].to_numpy()
    r["pgsi_mix_all_participants"] = {s: dict(n=int(len(g)), **{k: int((g["grp"] == k).sum()) for k in GROUPS})
                                      for s, g in L["people"].groupby("study")}
    # a model fitted inside one study only (small): held-out AUC
    ws = {}
    for v in np.unique(st):
        m = st == v
        M = sel[LAB_M].to_numpy()[m]
        yy, tt = y[m], te[m]
        s, _, _ = fit_score(M, yy, tt)
        ws[v] = dict(**Boot(int(tt.sum())).auc(s, yy[tt]), n_train=int((~tt).sum()), n_test=int(tt.sum()), at_risk_test=int(yy[tt].sum()))
    r["fitted_inside_each_study"] = ws
    return r


def s4(D):
    r = confound(D, "arm", "arm")
    L = D["lab"]
    sel, y, te = L["sel"], L["y"], L["te"]
    M = sel[LAB_M].to_numpy()
    ctrl = sel["arm"].isin(CONTROL).to_numpy()
    r["control_arms"] = CONTROL
    # fit and test inside control arms only
    s, _, _ = fit_score(M[ctrl], y[ctrl], te[ctrl])
    r["control_only_refit"] = dict(**Boot(int(te[ctrl].sum())).auc(s, y[ctrl][te[ctrl]]), n_train=int((~te[ctrl]).sum()), n_test=int(te[ctrl].sum()),
                                  at_risk_train=int(y[ctrl][~te[ctrl]].sum()), at_risk_test=int(y[ctrl][te[ctrl]].sum()))
    # the primary score (fit on everyone) read on control-arm held-out players only
    s_main, _, _ = fit_score(M, y, te)
    r["primary_score_on_control_test"] = Boot(int((te & ctrl).sum())).auc(s_main[ctrl[te]], y[te & ctrl])
    r["primary_score_on_other_arms_test"] = Boot(int((te & ~ctrl).sum())).auc(s_main[~ctrl[te]], y[te & ~ctrl])
    s, _, _ = fit_score(M[~ctrl], y[~ctrl], te[~ctrl])
    r["other_arms_only_refit"] = dict(**Boot(int(te[~ctrl].sum())).auc(s, y[~ctrl][te[~ctrl]]), n_test=int(te[~ctrl].sum()), at_risk_test=int(y[~ctrl][te[~ctrl]].sum()))
    # how much play is lost by arm: players with 5+ spins / all participants in the arm
    P = L["people"]
    P = P[P["grp"].isin(["0", "8+"])]
    n_all = P.groupby("arm").size()
    n_sel = sel.groupby("arm").size()
    r["kept_share_by_arm"] = {a: dict(participants_pgsi_0_or_8plus=int(n_all[a]), with_5_spins=int(n_sel.get(a, 0)), share=float(n_sel.get(a, 0) / n_all[a]),
                                      median_spins=float(sel[sel["arm"] == a]["n_spins"].median())) for a in n_all.index}
    return r


# ------------------------------------------------------------------ 5. volume baseline
def volume_one(M_df, y, ids, V, orig, extra, g=None):
    """Volume-only vs original score vs original + extra volume markers; paired bootstrap of the gain."""
    te = real_test(ids)
    yt = np.asarray(y)[te]
    F = list(dict.fromkeys(list(orig) + list(extra)))
    B = Boot(int(te.sum()))
    sV, _, _ = fit_score(M_df[V].to_numpy(), y, te, g)
    sO, _, _ = fit_score(M_df[orig].to_numpy(), y, te, g)
    sF, _, _ = fit_score(M_df[F].to_numpy(), y, te, g)
    nonvol = [c for c in orig if c not in V]
    sB, _, _ = fit_score(M_df[nonvol].to_numpy(), y, te, g)
    return dict(volume_markers=V, volume_only=B.auc(sV, yt), original_score=B.auc(sO, yt), volume_plus_all=B.auc(sF, yt),
                behavior_only=B.auc(sB, yt), behavior_markers=nonvol,
                gain_original_minus_volume=B.diff(sO, sV, yt), gain_volume_plus_all_minus_volume=B.diff(sF, sV, yt),
                n_test=int(te.sum()), at_risk_test=int(yt.sum()))


def s5(D):
    out = {}
    L = D["lab"]
    out["lab PGSI 8+ vs 0"] = volume_one(L["sel"], L["y"], L["sel"].index, LAB_VOL, LAB_M, LAB_VOL)
    ban = D["ban"]
    for game in A.GAMES:
        k = ban[(ban["game"] == game) & (ban["n_sessions"] >= A.MIN_SESSIONS)]
        out[f"casino {game}"] = volume_one(k, k["high"].to_numpy().astype(int), k["pid"], SESS_VOL, SESS_M, SESS_VOL)
    k = ban[ban["n_sessions"] >= A.MIN_SESSIONS]
    out["casino pooled"] = volume_one(k, k["high"].to_numpy().astype(int), k["pid"], SESS_VOL, SESS_M, SESS_VOL, g=k["game"].to_numpy())
    kb = D["bw"]["M"]
    kb = kb[kb["n_days"] >= A.MIN_DAYS]
    out["bwin casino"] = volume_one(kb, kb["case"].to_numpy().astype(int), kb["pid"], DAY_VOL, DAY_M, DAY_M)
    return out


# ------------------------------------------------------------------ 6. Banerjee label
def s6(D):
    ban = D["ban"]
    out = {"variants": {}, "volume_vs_score": {}, "zero_by_calendar": {}}
    V2 = ["n_sessions", "session_minutes"]

    def run(k, y, name, g=None):
        te = real_test(k["pid"])
        yt = y[te]
        B = Boot(int(te.sum()))
        s, _, _ = fit_score(k[SESS_M].to_numpy(), y, te, g)
        sv, _, _ = fit_score(k[V2].to_numpy(), y, te, g)
        sv2, _, _ = fit_score(k[SESS_VOL].to_numpy(), y, te, g)
        return dict(n_test=int(te.sum()), at_risk_test=int(yt.sum()), n_train=int((~te).sum()), at_risk_train=int(y[~te].sum()),
                    score=B.auc(s, yt), volume_only=B.auc(sv, yt), volume_only_with_stakes=B.auc(sv2, yt),
                    gain_vs_volume=B.diff(s, sv, yt))

    for game in list(A.GAMES) + ["pooled"]:
        k = ban[ban["n_sessions"] >= A.MIN_SESSIONS] if game == "pooled" else ban[(ban["game"] == game) & (ban["n_sessions"] >= A.MIN_SESSIONS)]
        gg = k["game"].to_numpy() if game == "pooled" else None
        sc = k["score"].to_numpy()
        v = {}
        v["base: High vs rest (as in the report)"] = run(k, (sc >= 3).astype(int), "base", gg)
        for name, keep, yy in (("(a) drop score 0: High vs 0<score<3", sc > 0, None),
                               ("(b) High vs clearly low and positive (0<score<=1)", (sc >= 3) | ((sc > 0) & (sc <= 1)), None),
                               ("(c) High vs score exactly 0", (sc >= 3) | (sc == 0), None)):
            kk = k[keep]
            if (kk["score"] >= 3).sum() < 20 or (kk["score"] < 3).sum() < 20:
                v[name] = None
                continue
            v[name] = run(kk, (kk["score"].to_numpy() >= 3).astype(int), name, kk["game"].to_numpy() if game == "pooled" else None)
        v["(d) any operator score (score>0) vs 0, all players with 3+ sessions"] = run(k, (sc > 0).astype(int), "has score", gg)
        out["variants"][game] = v
    # operator score against volume (all players with 1+ session)
    for game, d in ban.groupby("game", sort=False):
        o = {}
        for lab, m in (("all players", np.ones(len(d), bool)), ("score > 0 only", (d["score"] > 0).to_numpy())):
            x = d[m]
            o[lab] = {c: float(spearmanr(x[c], x["score"]).statistic) for c in ("n_sessions", "total_rounds", "total_stake", "mean_session_stake", "session_minutes", "stake_cv")
                      if x[c].notna().sum() > 10}
        out["volume_vs_score"][game] = o
        # zero share by calendar month of last session (does the score exist only for people active after some date?)
        q = d.copy()
        q["last_q"] = q["last"].dt.tz_localize(None).dt.to_period("Q").astype(str)
        q["first_q"] = q["first"].dt.tz_localize(None).dt.to_period("Q").astype(str)
        out["zero_by_calendar"][game] = dict(
            by_last_quarter={k_: dict(n=int(len(g)), zero_share=float((g["score"] == 0).mean())) for k_, g in q.groupby("last_q") if len(g) >= 30},
            by_first_quarter={k_: dict(n=int(len(g)), zero_share=float((g["score"] == 0).mean())) for k_, g in q.groupby("first_q") if len(g) >= 30})
        # how well do volume variables alone predict the score among scored players (linear, train/test by hash)
        x = d[d["score"] > 0].dropna(subset=["n_sessions", "total_rounds", "log_total_stake", "log_mean_session_stake", "session_minutes"])
        te = real_test(x["pid"])
        Mv = np.c_[np.log1p(x["n_sessions"]), np.log1p(x["total_rounds"]), x["log_total_stake"], x["log_mean_session_stake"], np.log1p(x["session_minutes"])]
        Z = zscore(Mv, te)
        A_ = np.c_[np.ones(len(Z)), Z]
        beta = np.linalg.lstsq(A_[~te], x["score"].to_numpy()[~te], rcond=None)[0]
        pred = A_[te] @ beta
        out["volume_vs_score"][game]["volume_only_linear_predicts_score_in_test"] = dict(
            spearman=float(spearmanr(pred, x["score"].to_numpy()[te]).statistic), n_test=int(te.sum()),
            r2=float(1 - np.var(x["score"].to_numpy()[te] - pred) / np.var(x["score"].to_numpy()[te])))
    out["note"] = "The released files hold one mean score per player, no snapshot dates, so a before/after-heavy-session check of the score cannot be run."
    return out


# ------------------------------------------------------------------ 7. bwin
def bwin_all(M, pairs, names, label):
    """Held-out AUC (players with 5+ active days) and the same score on ALL held-out pairs, nobody dropped
    (players without 5+ active days get the lowest score)."""
    k = M[M["n_days"] >= A.MIN_DAYS]
    te = real_test(k["pid"])
    sc, w, Z = fit_score(k[names].to_numpy(), k["case"].to_numpy().astype(int), te)
    yt = k["case"].to_numpy()[te].astype(int)
    B = Boot(int(te.sum()))
    r = dict(n_analysed=dict(cases=int(k["case"].sum()), controls=int((1 - k["case"]).sum())), n_test=int(te.sum()), at_risk_test=int(yt.sum()),
             auc_players_with_5_days=B.auc(sc, yt))
    # score every held-out player of every pair: map fitted score to players, others lowest
    mu = np.nanmean(k[names].to_numpy()[~te], 0)
    X = np.where(np.isnan(k[names].to_numpy()), mu, k[names].to_numpy())
    mu2, sd = X[~te].mean(0), X[~te].std(0)
    allscore = pd.Series(((X - mu2) / np.where(sd > 0, sd, 1)) @ w[1:], index=k["pid"].to_numpy())
    pt = pairs[real_test(pairs["pid"])]
    s_all = pt["pid"].map(allscore).fillna(allscore.min() - 1).to_numpy()
    yy = pt["case"].to_numpy().astype(int)
    r["n_all_pairs_test"] = dict(cases=int(yy.sum()), controls=int((1 - yy).sum()))
    r["auc_all_pairs_nonplayers_lowest"] = Boot(len(yy)).auc(s_all, yy)
    has1 = pairs["pid"].isin(M["pid"]).to_numpy().astype(float)
    r["indicator_has_any_active_day_all_pairs"] = Boot(len(pairs)).auc(has1, pairs["case"].to_numpy().astype(int))
    r["indicator_has_any_active_day_test_pairs"] = Boot(len(yy)).auc(pt["pid"].isin(M["pid"]).to_numpy().astype(float), yy)
    r["share_with_any_day"] = dict(cases=float(has1[pairs["case"].to_numpy() == 1].mean()), controls=float(has1[pairs["case"].to_numpy() == 0].mean()))
    # volume-only on the same split
    sv, _, _ = fit_score(k[DAY_VOL].to_numpy(), k["case"].to_numpy().astype(int), te)
    r["volume_only_players_with_5_days"] = B.auc(sv, yt)
    r["gain_vs_volume"] = B.diff(sc, sv, yt)
    # window length: is the time before the alert the same for cases and their controls?
    kk = k.merge(pairs[["pid", "window"]], on="pid")
    r["window_days_auc_players_with_5_days"] = float(auc(kk["window"], kk["case"]))
    r["window_days_median"] = dict(cases=float(kk[kk["case"] == 1]["window"].median()), controls=float(kk[kk["case"] == 0]["window"].median()))
    r["_k"], r["_sc"], r["_te"] = k, sc, te
    return r


def s7(D):
    W = D["bw"]
    out = {"leak_rows_on_or_after_alert_casino": W["leak"]}
    allp = [1, 2, 4, 8, 17] + list(range(3, 30))
    ALL = sorted(set(int(x) for x in W["day"]["ProductType"].dropna().unique()))
    pr = W["pairs"]
    base = bwin_all(W["M"], pr, DAY_M, "casino")
    ev = pr.set_index("pid")["event"]
    k, sc, te = base.pop("_k"), base.pop("_sc"), base.pop("_te")
    # by first event type: held-out cases of that type against all held-out controls (score from the one model above)
    kt = k[te]
    et = kt["pid"].map(ev).to_numpy()
    cs = kt["case"].to_numpy()
    by = {}
    for e_ in (2, 4, 9, 10, 11):
        m = (cs == 0) | (et == e_)
        by[int(e_)] = dict(n_cases=int((et == e_).sum()), **Boot(int(m.sum())).auc(sc[m], cs[m]))
    base["by_first_event_type_cases_vs_all_controls"] = by
    out["casino_products"] = base
    for name, prods, lag in (("all products", ALL, 0), ("Gray et al. products 1,2,4,8,17", [1, 2, 4, 8, 17], 0),
                             ("casino, last 14 days before the alert dropped", A.CASINO, 14), ("casino, last 30 days before the alert dropped", A.CASINO, 30),
                             ("all products, last 14 days before the alert dropped", ALL, 14), ("all products, last 30 days before the alert dropped", ALL, 30)):
        M, p2, leak = bwin_build(W["dem"], W["rg"], W["day"], prods, lag)
        r = bwin_all(M, p2, DAY_M, name)
        for key_ in ("_k", "_sc", "_te"):
            r.pop(key_)
        r["leak_rows"] = leak
        out[name] = r
        print("s7", name, round(r["auc_players_with_5_days"]["auc"], 3), flush=True)
    return out


# ------------------------------------------------------------------ 8. claim B
def ch(E, y, mask=None, scale=100):
    """Chasing effect = after a loss minus after a win (positive = chasing), with its player-bootstrap draws."""
    r = E.diff(y, mask, scale=scale)
    return dict(effect=-r["effect"], boot=-r["boot"], n_loss=r["n_loss"], n_win=r["n_win"], n_players=r["n_players"],
                after_loss=r.get("loss_level"), after_win=r.get("win_level"))


def sub(a, b):
    return dict(effect=a["effect"] - b["effect"], boot=a["boot"] - b["boot"], n_players=a["n_players"] + b["n_players"])


def summ(r):
    lo, hi = np.nanpercentile(r["boot"], [2.5, 97.5])
    se = float(np.nanstd(r["boot"]))
    o = dict(effect=float(r["effect"]), lo=float(lo), hi=float(hi), se=se, mde80=float(Z80 * se), n_players=r.get("n_players"),
             n_loss=r.get("n_loss"), n_win=r.get("n_win"))
    if r.get("after_loss") is not None:
        o["after_loss"], o["after_win"] = float(r["after_loss"]), float(r["after_win"])
    return o


def adj(E, y, ma, mb, strata, scale=100):
    """(a minus b) chasing difference computed inside strata and averaged with weights = a's loss+win trial spins per stratum."""
    pts, bts, wts = [], [], []
    for v in np.unique(strata):
        m = strata == v
        a, b = ch(E, y, ma & m, scale), ch(E, y, mb & m, scale)
        d = sub(a, b)
        if np.isfinite(d["effect"]):
            pts.append(d["effect"])
            bts.append(d["boot"])
            wts.append(a["n_loss"] + a["n_win"])
    w = np.array(wts, float)
    bts = np.array(bts).T
    ok = np.isfinite(bts)
    bw = np.nansum(np.where(ok, bts, 0) * w, 1) / np.sum(ok * w, 1)
    return dict(effect=float(np.dot(pts, w) / w.sum()), boot=bw, n_players=0)


def moderator(E, ft, y, pg, scale=100):
    """IPW weighted regression y ~ loss + z + loss*z (z = PGSI/10, centred at 0), player bootstrap of the loss*z term."""
    L = (~E.win).astype(float)
    z = pg / 10
    X = np.stack([np.ones(len(L)), L, z, L * z], 1)
    w = E.ipw
    ok = np.isfinite(y)
    X, yy, w, c = X[ok], y[ok], w[ok], E.c[ok]
    P = E.P
    S = np.zeros((P, 16))
    T = np.zeros((P, 4))
    for i in range(4):
        for j in range(4):
            S[:, 4 * i + j] = np.bincount(c, w * X[:, i] * X[:, j], P)
        T[:, i] = np.bincount(c, w * X[:, i] * yy, P)

    def solve(s, t):
        return np.linalg.solve(s.reshape(4, 4), t)

    pt = solve(S.sum(0), T.sum(0))
    bs = E.B @ S
    bt_ = E.B @ T
    bo = np.array([solve(bs[r], bt_[r]) for r in range(len(bs))])
    return dict(loss_effect_at_pgsi0=float(scale * pt[1]), per_10_pgsi_points=summ(dict(effect=scale * pt[3], boot=scale * bo[:, 3])))


def s8(D):
    E, ft, grp = D["E"], D["ft"], D["grp_ft"]
    m8, m0, m1, m3 = grp == "8+", grp == "0", grp == "1-2", np.isin(grp, ["3-7", "8+"])
    m37 = grp == "3-7"
    out = {}
    h = ch(E, "raise", m8), ch(E, "raise", m0)
    d = sub(*h)
    out["reproduce_claim"] = dict(pgsi_8plus=summ(h[0]), pgsi_0=summ(h[1]), diff=summ(d))
    out["a_power"] = dict(se_of_diff=out["reproduce_claim"]["diff"]["se"], mde80=out["reproduce_claim"]["diff"]["mde80"],
                          note="Smallest true difference between PGSI 8+ and PGSI 0 that this data finds (two-sided 5%) with 80% power = 2.80 x bootstrap SE.",
                          pooled_chase_effect=summ(ch(E, "raise"))["effect"])
    # b: other groupings, continuous moderator, by study
    b = {}
    b["pgsi_group_gradient"] = {k: summ(ch(E, "raise", grp == k)) for k in GROUPS}
    b["3+ minus 0"] = summ(sub(ch(E, "raise", m3), ch(E, "raise", m0)))
    b["3-7 minus 0"] = summ(sub(ch(E, "raise", m37), ch(E, "raise", m0)))
    b["8+ minus 3-7"] = summ(sub(ch(E, "raise", m8), ch(E, "raise", m37)))
    b["3+ effect"] = summ(ch(E, "raise", m3))
    b["moderator_pgsi_continuous"] = moderator(E, ft, ft["raise"].to_numpy(float), ft["pgsi"].to_numpy(float))
    study = ft["study"].to_numpy()
    b["by_study"] = {}
    for s_ in np.unique(study):
        ms = study == s_
        r = dict(pgsi_8plus=summ(ch(E, "raise", m8 & ms)), pgsi_0=summ(ch(E, "raise", m0 & ms)),
                 diff_8plus_minus_0=summ(sub(ch(E, "raise", m8 & ms), ch(E, "raise", m0 & ms))),
                 diff_3plus_minus_0=summ(sub(ch(E, "raise", m3 & ms), ch(E, "raise", m0 & ms))))
        b["by_study"][s_] = r
    b["study_adjusted_8plus_minus_0"] = summ(adj(E, "raise", m8, m0, study))
    b["study_adjusted_3plus_minus_0"] = summ(adj(E, "raise", m3, m0, study))
    bal = ft["before"].to_numpy(float)
    ter = np.digitize(bal, np.quantile(bal, [1 / 3, 2 / 3]))
    b["study_and_balance_tercile_adjusted_8plus_minus_0"] = summ(adj(E, "raise", m8, m0, np.char.add(study.astype(str), ter.astype(str))))
    ew = lambda m: (lambda r: dict(effect=-r["effect"], boot=-r["boot"], n_players=0))(E.diff("raise", m, equal=True))
    b["equal_weight_per_player_8plus_minus_0"] = summ(sub(ew(m8), ew(m0)))
    out["b_other_groupings"] = b
    # c: other definitions of chasing (all: after loss minus after win; positive = chasing)
    c = {}

    def three(name, y, mask=None, scale=100, est=E, g=grp):
        mm = np.ones(len(g), bool) if mask is None else mask
        a, z = ch(est, y, (g == "8+") & mm, scale), ch(est, y, (g == "0") & mm, scale)
        c[name] = dict(pgsi_8plus=summ(a), pgsi_0=summ(z), diff=summ(sub(a, z)),
                       diff_3plus_minus_0=summ(sub(ch(est, y, np.isin(g, ["3-7", "8+"]) & mm, scale), z)))

    three("raise the stake yes/no (the claim; a stop counts as no raise)", "raise")
    three("raise yes/no, only players who go on", ft["raise_given_go"].to_numpy(float))
    three("stop playing (pp)", "stop")
    three("size of the stake change: 100 x log(next / this stake), who go on", "log_ratio")
    three("size of the stake change in pence, who go on", ft["dstake_gbp"].to_numpy(float))
    three("longer shot next spin yes/no (fewer numbers covered)", "longer")
    three("change in win chance, points, who go on (negative = longer shot)", "dp", scale=1)
    three("raise after a loss, only spins where the player is behind the starting balance", "raise", mask=ft["behind"].to_numpy(bool))
    three("raise, only spins where the previous spin also lost", "raise", mask=(ft["prev_win"].to_numpy(float) == 0))
    # two losses in a row against two wins in a row: both spins must be trial spins; chance of 'two wins' given 'two wins or two losses'
    f2 = ft[(ft["prev_trial"] == 1) & (ft["prev_win"].notna())].copy()
    pp, p_ = f2["prev_p"].to_numpy(float), f2["p"].to_numpy(float)
    ww = (f2["prev_win"].to_numpy(float) == 1) & f2["win"].to_numpy(bool)
    ll = (f2["prev_win"].to_numpy(float) == 0) & ~f2["win"].to_numpy(bool)
    f2 = f2[ww | ll].reset_index(drop=True)
    pp, p_ = f2["prev_p"].to_numpy(float), f2["p"].to_numpy(float)
    f2["p"] = pp * p_ / (pp * p_ + (1 - pp) * (1 - p_))
    f2["win"] = (f2["prev_win"].to_numpy(float) == 1)
    (E2,) = bt.setup(f2)
    g2 = A.pgsi_group(f2["pgsi"]).astype(str).to_numpy()
    three("raise after two losses in a row, against after two wins in a row", f2["raise"].to_numpy(float), est=E2, g=g2)
    out["c_other_definitions"] = c
    # d: is PGSI 8+ selected into the trial spins?
    P = D["lab"]["people"].copy()
    LM = D["lab"]["LM_all"]
    P = P.merge(LM[["n_all", "trial_n", "last_after", "mean_stake"]], left_on="pid", right_index=True, how="left")
    P["n_all"], P["trial_n"] = P["n_all"].fillna(0), P["trial_n"].fillna(0)
    d_ = {}
    for k in GROUPS:
        g = P[P["grp"] == k]
        sp = g[g["n_all"] > 0]
        t = ft[grp == k]
        d_[k] = dict(participants=int(len(g)), share_1plus_spin=float((g["n_all"] > 0).mean()), share_5plus_spins=float((g["n_all"] >= 5).mean()),
                     share_1plus_trial_spin=float((g["trial_n"] > 0).mean()), mean_spins_all_participants=float(g["n_all"].mean()),
                     median_spins_spinners=float(sp["n_all"].median()), mean_trial_spins_per_trial_player=float(g[g["trial_n"] > 0]["trial_n"].mean()),
                     bust_share_of_spinners=float((sp["last_after"] < 0.10 - 1e-9).mean()), trial_spins=int(len(t)),
                     mean_balance_before_trial_spin=float(t["before"].mean()), mean_stake_trial_spin=float(t["stake"].mean()),
                     mean_stake_share_trial_spin=float((t["stake"] / t["before"]).mean()), stop_share_after_trial_spin=float(t["stop"].mean()))
    out["d_selection"] = d_
    out["d_trial_player_share_8plus_vs_0_diff"] = dict(
        share_8plus=d_["8+"]["share_1plus_trial_spin"], share_0=d_["0"]["share_1plus_trial_spin"])
    return out


# ------------------------------------------------------------------ 9. other threats (not pre-registered)
def s9(D):
    out = {}
    L = D["lab"]
    LM = L["LM_all"]
    grp = A.pgsi_group(LM["pgsi"])
    ids_all = LM[grp.isin(["0", "8+"]).to_numpy()]
    thr = {}
    for t in (1, 3, 5, 10, 20):
        k = ids_all[ids_all["n_spins"] >= t]
        y = (A.pgsi_group(k["pgsi"]) == "8+").to_numpy().astype(int)
        r, _, _ = held(k[LAB_M].to_numpy(), y, k.index)
        thr[t] = dict(**r, n=int(len(k)), at_risk=int(y.sum()))
    out["min_spins_sensitivity_lab"] = thr
    # one marker against eight
    sel, y, te = L["sel"], L["y"], L["te"]
    M = sel[LAB_M].to_numpy()
    mu = np.nanmean(M[~te], 0)
    X = np.where(np.isnan(M), mu, M)
    out["single_marker_vs_full_lab"] = {}
    B = Boot(int(te.sum()))
    s_full, _, _ = fit_score(M, y, te)
    for n_ in ("mean_win_chance", "stake_share", "bust"):
        j = LAB_M.index(n_)
        raw = auc(X[te, j], y[te])
        sgn = 1 if raw >= 0.5 else -1                       # direction taken from the fit players, to stay honest
        sgn = 1 if auc(X[~te, j], y[~te]) >= 0.5 else -1
        s1_ = sgn * X[te, j]
        out["single_marker_vs_full_lab"][n_] = dict(direction_from_fit_players=sgn, single=B.auc(s1_, y[te]), diff_full_minus_single=B.diff(s_full, s1_, y[te]))
    # self-reported chasing (PGSI item 'win back losses') against behaviour
    wb = lab_winback()
    E, ft = D["E"], D["ft"]
    w = ft["pid"].map(wb).to_numpy(float)
    never, some = (w == 0), (w >= 1)
    a, z = ch(E, "raise", some), ch(E, "raise", never)
    out["self_reported_chasing_item"] = dict(item_some=summ(a), item_never=summ(z), diff=summ(sub(a, z)),
                                             share_of_trial_spins_some=float(some.mean()),
                                             share_of_pgsi_8plus_with_item_some=float((wb.reindex(L["people"].loc[L["people"]["grp"] == "8+", "pid"]) >= 1).mean()),
                                             share_of_pgsi_0_with_item_some=float((wb.reindex(L["people"].loc[L["people"]["grp"] == "0", "pid"]) >= 1).mean()))
    # PGSI without the chasing item: 8+ would need 8 of 24
    return out


# ------------------------------------------------------------------ report
def fa(d):
    if not d or d.get("auc") is None:
        return "n/a"
    lo, hi = d.get("lo"), d.get("hi")
    return f"{d['auc']:.3f}" + (f" [{lo:.3f}, {hi:.3f}]" if lo is not None else "")


def fd(d):
    return f"{d['diff']:+.3f} [{d['lo']:+.3f}, {d['hi']:+.3f}]"


def fe(d):
    return f"{d['effect']:+.1f} [{d['lo']:+.1f}, {d['hi']:+.1f}]"


def tab(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def write(R):
    md = ["# Red team of the stage 0 addiction score (not pre-registered)\n",
          "Made by `python -m analysis.addiction_score_redteam`. It imports `analysis/addiction_score.py` and `analysis/bet_trials.py` and changes neither. "
          "Aim: break claim A (the score separates at-risk players on held-out players) and claim B (loss chasing does not mark problem gambling in the lab). "
          "AUC = the chance the score ranks a random at-risk player above a random other player (0.5 is a coin flip). "
          "All ranges are 95% percentile ranges from 500 bootstrap repeats over players (seed 0). Aggregates only. The bwin data stay local.\n"]
    md += verdict(R)
    # 1
    r = R["1"]
    md += ["\n## 1. Split luck: the 70/30 split repeated with 100 different hash salts\n",
           "Each row re-splits players 100 times (md5 of salt + id), refits, and scores the held-out 30%. Pass = AUC >= 0.60 and the 95% range above 0.50 "
           "(range here from the Hanley-McNeil formula, not 500 bootstraps, to keep 100 splits fast).\n"]
    md += tab(["data set", "reported split", "mean over 100 splits", "sd", "2.5% / median / 97.5%", "min / max", "share AUC >= 0.60", "share that pass", "reported split sits above this share of splits"],
              [[k, f"{v['real_split_auc']:.3f}", f"{v['mean']:.3f}", f"{v['sd']:.3f}", f"{v['p2_5']:.3f} / {v['median']:.3f} / {v['p97_5']:.3f}", f"{v['min']:.3f} / {v['max']:.3f}",
                f"{100 * v['share_auc_ge_060']:.0f}%", f"{100 * v['share_pass']:.0f}%", f"{v['real_split_percentile']:.0f}%"] for k, v in r.items()])
    # 2
    r = R["2"]
    md += ["\n## 2. Permutation test (500 label shuffles, real split kept)\n",
           "Labels are shuffled among all players (lab: inside each study; pooled casino: inside each game). The score is refit each time. p = share of shuffles with AUC at least the real one (plus one).\n"]
    md += tab(["data set", "real AUC", "shuffled mean / sd", "shuffled 95th / 99th pct", "p", "real AUC beats this share of shuffles", "shuffled within"],
              [[k, f"{v['real_auc']:.3f}", f"{v['null_mean']:.3f} / {v['null_sd']:.3f}", f"{v['null_p95']:.3f} / {v['null_p99']:.3f}", f"{v['p_value']:.3f}", f"{v['real_percentile']:.1f}%", v["shuffled_within"]] for k, v in r.items()])
    # 3 / 4
    for key, title, what in (("3", "3. Study confound (lab)", "study"), ("4", "4. Experimental arms (lab)", "arm")):
        r = R[key]
        md += [f"\n## {title}\n"]
        if key == "3":
            md += ["The three Newall studies differ in start balance (3, 4 and 5 pounds), arms and PGSI mix. PGSI mix of all participants:\n"]
            md += tab(["study", "all participants", "PGSI 0", "1-2", "3-7", "8+"], [[s, v["n"], v["0"], v["1-2"], v["3-7"], v["8+"]] for s, v in r["pgsi_mix_all_participants"].items()])
            md += ["", "Players in the 8+ vs 0 analysis (5+ spins):\n"]
        md += tab([what, "players in analysis", "at risk (8+)", "share at risk", "held-out players / at risk"],
                  [[s, v["n"], v["at_risk"], f"{100 * v['share_at_risk']:.0f}%", f"{v['test_n']} / {v['test_at_risk']}"] for s, v in r["mix"].items()])
        md += ["", *tab(["model (held-out AUC)", "AUC [95%]"],
                        [["primary score, as reported", fa(r["primary"])], [f"{what} id alone (no markers)", fa(r[f"{what}_alone"])],
                         [f"primary score, only comparing players inside the same {what}", fa(r["primary_within_stratum_pooled"])],
                         [f"refit with {what} fixed effects: whole score incl. {what} dummies", fa(r["fixed_effects_full_score"])],
                         ["refit with fixed effects: markers part only", fa(r["fixed_effects_markers_only"])],
                         [f"refit with fixed effects: markers part only, compared inside same {what}", fa(r["fixed_effects_markers_only_within_stratum"])],
                         [f"markers standardized inside each {what}", fa(r["standardized_within"])],
                         [f"markers standardized inside each {what}, compared inside same {what}", fa(r["standardized_within_within_stratum"])]])]
        md += [f"\nPrimary score inside each {what} (held-out players only):\n",
               *tab([what, "held-out players / at risk", "AUC [95%]"], [[s, f"{v['n_test']} / {v['at_risk']}", fa(v)] for s, v in r["primary_by_stratum"].items()])]
        md += [f"\nSingle-marker AUC inside each {what} (all analysed players, no fitting; raw direction, below 0.5 = at-risk players score lower):\n",
               *tab(["marker", "pooled", f"only comparing inside the same {what}", f"by {what}"],
                    [[n, f"{v['pooled']:.3f}", f"{v['within']:.3f}", "; ".join(f"{s} {x:.2f}" for s, x in v["by_stratum"].items())] for n, v in r["single_marker_auc_all_selected"].items()])]
        if key == "3":
            md += ["\nScore fitted inside one study only (small samples):\n",
                   *tab(["study", "train players", "held-out players / at risk", "AUC [95%]"], [[s, v["n_train"], f"{v['n_test']} / {v['at_risk_test']}", fa(v)] for s, v in r["fitted_inside_each_study"].items()])]
        else:
            md += ["\nControl arms (speed normal, stops none, think 0) against the rest:\n",
                   *tab(["model", "held-out players / at risk", "AUC [95%]"],
                        [["fit and tested on control arms only", f"{r['control_only_refit']['n_test']} / {r['control_only_refit']['at_risk_test']}", fa(r["control_only_refit"])],
                         ["primary score (fit on all) read on control-arm held-out players", "", fa(r["primary_score_on_control_test"])],
                         ["primary score read on other-arm held-out players", "", fa(r["primary_score_on_other_arms_test"])],
                         ["fit and tested on other arms only", f"{r['other_arms_only_refit']['n_test']} / {r['other_arms_only_refit']['at_risk_test']}", fa(r["other_arms_only_refit"])]]),
                   "\nHow many players each arm keeps after the 5-spin minimum (PGSI 0 or 8+ participants):\n",
                   *tab(["arm", "participants", "with 5+ spins", "share", "median spins of kept"], [[s, v["participants_pgsi_0_or_8plus"], v["with_5_spins"], f"{100 * v['share']:.0f}%", v["median_spins"]] for s, v in r["kept_share_by_arm"].items()])]
    # 5
    r = R["5"]
    md += ["\n## 5. Volume baseline: is the score more than how much someone plays or stakes?\n",
           "Volume markers: lab = spins, mean stake, total stake; casino = sessions, session minutes, total stake, mean stake per session, total rounds; bwin = active days, bets per day, stake per day. "
           "'Original' = the markers in the report. 'Volume + original' adds the volume markers the original lacks. Gain = AUC difference on the same held-out players and the same resamples. "
           "'Behaviour only' = the original markers without the volume ones.\n"]
    md += tab(["data set", "held-out / at risk", "volume only", "original score", "volume + original", "behaviour only", "gain: original minus volume", "gain: volume + original minus volume"],
              [[k, f"{v['n_test']} / {v['at_risk_test']}", fa(v["volume_only"]), fa(v["original_score"]), fa(v["volume_plus_all"]), fa(v["behavior_only"]), fd(v["gain_original_minus_volume"]), fd(v["gain_volume_plus_all_minus_volume"])] for k, v in r.items()])
    # 6
    r = R["6"]
    md += ["\n## 6. Banerjee label: players with no operator score were set to 0\n",
           "(a) drops every player with score exactly 0, so High (3+) is compared with 0 < score < 3 (low but positive). (b) is a sharper contrast: High against 0 < score <= 1. "
           "(c) High against score exactly 0 (the largest gap; mixes real zeros with never-scored). (d) asks whether the markers predict having any score at all. "
           "Players need 3+ sessions as before. Volume-only here = sessions, session minutes, total stake, mean stake, total rounds.\n"]
    rows = []
    for g, v in r["variants"].items():
        for n, x in v.items():
            if x:
                rows.append([g, n, f"{x['n_test']} / {x['at_risk_test']}", fa(x["score"]), fa(x["volume_only_with_stakes"]), fd(x["gain_vs_volume"])])
    md += tab(["game", "label", "held-out / positives", "score AUC", "volume-only AUC", "gain: score minus (sessions + minutes only)"], rows)
    md += ["\nSpearman of the operator score with volume (first row per game: all players with 1+ session; second: only players with score > 0):\n"]
    rows = []
    for g, v in r["volume_vs_score"].items():
        for lab_ in ("all players", "score > 0 only"):
            x = v[lab_]
            rows.append([g, lab_] + [f"{x[c]:+.2f}" for c in ("n_sessions", "total_rounds", "total_stake", "mean_session_stake", "session_minutes")])
    md += tab(["game", "players", "sessions", "rounds", "total stake", "mean session stake", "session minutes"], rows)
    md += ["\nA volume-only linear model fitted on scored players, predicting the score of held-out scored players:\n",
           *tab(["game", "held-out players", "Spearman", "R squared"], [[g, v["volume_only_linear_predicts_score_in_test"]["n_test"], f"{v['volume_only_linear_predicts_score_in_test']['spearman']:+.2f}", f"{v['volume_only_linear_predicts_score_in_test']['r2']:.3f}"] for g, v in r["volume_vs_score"].items()])]
    md += ["\nShare of players with score exactly 0, by the quarter of their LAST session (a score that only exists after a start date would show many zeros for people who stopped early):\n"]
    qs = sorted({q for v in r["zero_by_calendar"].values() for q in v["by_last_quarter"]})
    md += tab(["game"] + qs, [[g] + [f"{100 * v['by_last_quarter'][q]['zero_share']:.0f}%" if q in v["by_last_quarter"] else "" for q in qs] for g, v in r["zero_by_calendar"].items()])
    md += [f"\n{r['note']} The authors' code takes each player's mean over all snapshots (no date filter), so snapshots after the sessions are in the label.\n"]
    # 7
    r = R["7"]
    md += ["\n## 7. bwin\n",
           f"Rows used on or after the alert date (casino build): {r['leak_rows_on_or_after_alert_casino']}. Dates are whole days and the filter is strictly before the alert date, so the alert day is out. The day before the alert is in (see the 14 and 30 day gaps below).\n"]
    keys = [k for k in r if isinstance(r[k], dict)]
    rows = []
    for k in keys:
        v = r[k]
        rows.append([k.replace("casino_products", "casino products 4, 8, 17 (as reported)"), f"{v['n_analysed']['cases']} / {v['n_analysed']['controls']}", fa(v["auc_players_with_5_days"]), fa(v["volume_only_players_with_5_days"]), fd(v["gain_vs_volume"]),
                     fa(v["auc_all_pairs_nonplayers_lowest"]), fa(v["indicator_has_any_active_day_all_pairs"]),
                     f"{100 * v['share_with_any_day']['cases']:.0f}% / {100 * v['share_with_any_day']['controls']:.0f}%"])
    md += tab(["build", "players with 5+ days: cases / controls", "score AUC (5+ days)", "volume-only AUC", "gain over volume", "score AUC on ALL held-out pairs (others ranked lowest)", "AUC of has-any-active-day alone, all pairs", "share with any active day: cases / controls"], rows)
    c = r["casino_products"]
    md += ["\nCasino build, held-out cases of each first alert type against all held-out controls (first event: 2 closure/reopen, 4 deposit-limit change, 9 partial block, 10 problem reported, 11 higher-limit request):\n",
           *tab(["first alert type", "held-out cases", "AUC [95%]"], [[k, v["n_cases"], fa(v)] for k, v in c["by_first_event_type_cases_vs_all_controls"].items()]),
           f"\nWindow length (days from first deposit to the alert date used) as a single marker among players with 5+ casino days: AUC {c['window_days_auc_players_with_5_days']:.3f}; median {c['window_days_median']['cases']:.0f} days for cases, {c['window_days_median']['controls']:.0f} for controls. "
           "Below 0.5 means kept cases have shorter windows than kept controls: the pairing by rank is imperfect and the kept groups are not balanced on time.\n"]
    # 8
    r = R["8"]
    md += ["\n## 8. Claim B: loss chasing\n", "Effect = raise rate after a loss minus after a win, in percentage points (positive = chasing), weighted by 1/chance as in `bet_trials.py`, trial spins only. "
           "SE = bootstrap standard error. MDE = smallest true difference found with 80% power (two-sided 5%) = 2.80 x SE.\n"]
    rc = r["reproduce_claim"]
    md += ["### Reproduction and power (a)\n", *tab(["group", "effect [95%]", "SE", "players"], [["PGSI 8+", fe(rc["pgsi_8plus"]), f"{rc['pgsi_8plus']['se']:.1f}", rc["pgsi_8plus"]["n_players"]], ["PGSI 0", fe(rc["pgsi_0"]), f"{rc['pgsi_0']['se']:.1f}", rc["pgsi_0"]["n_players"]], ["8+ minus 0", fe(rc["diff"]), f"{rc['diff']['se']:.1f}", ""]]),
           f"\nSE of the difference {r['a_power']['se_of_diff']:.1f} pp, so the **MDE is {r['a_power']['mde80']:.1f} pp**. The average chasing effect over all players is {r['a_power']['pooled_chase_effect']:.1f} pp. "
           f"So the data can only prove that 8+ players differ from PGSI 0 if the gap is about {100 * r['a_power']['mde80'] / r['a_power']['pooled_chase_effect']:.0f}% of the whole chasing effect. The upper end of the range ({rc['diff']['hi']:+.1f}) does rule out 8+ players chasing much more than PGSI 0 players.\n"]
    b = r["b_other_groupings"]
    md += ["### Other groupings (b)\n", *tab(["group", "chasing effect [95%]", "SE"], [[k, fe(v), f"{v['se']:.1f}"] for k, v in b["pgsi_group_gradient"].items()] + [["PGSI 3+", fe(b["3+ effect"]), f"{b['3+ effect']['se']:.1f}"]])]
    pm = b["moderator_pgsi_continuous"]["per_10_pgsi_points"]
    md += ["", *tab(["difference", "effect [95%]", "SE", "MDE (80% power)"], [
        ["PGSI 8+ minus 0 (claim)", fe(rc["diff"]), f"{rc['diff']['se']:.1f}", f"{rc['diff']['mde80']:.1f}"],
        ["PGSI 3+ minus 0", fe(b["3+ minus 0"]), f"{b['3+ minus 0']['se']:.1f}", f"{b['3+ minus 0']['mde80']:.1f}"],
        ["PGSI 3-7 minus 0", fe(b["3-7 minus 0"]), f"{b['3-7 minus 0']['se']:.1f}", f"{b['3-7 minus 0']['mde80']:.1f}"],
        ["PGSI 8+ minus 3-7", fe(b["8+ minus 3-7"]), f"{b['8+ minus 3-7']['se']:.1f}", f"{b['8+ minus 3-7']['mde80']:.1f}"],
        ["per 10 PGSI points (weighted regression of raise on loss, PGSI and loss x PGSI; the loss x PGSI term)", fe(pm), f"{pm['se']:.1f}", f"{pm['mde80']:.1f}"],
        ["8+ minus 0, adjusted within study", fe(b["study_adjusted_8plus_minus_0"]), f"{b['study_adjusted_8plus_minus_0']['se']:.1f}", f"{b['study_adjusted_8plus_minus_0']['mde80']:.1f}"],
        ["3+ minus 0, adjusted within study", fe(b["study_adjusted_3plus_minus_0"]), f"{b['study_adjusted_3plus_minus_0']['se']:.1f}", f"{b['study_adjusted_3plus_minus_0']['mde80']:.1f}"],
        ["8+ minus 0, adjusted within study and balance third", fe(b["study_and_balance_tercile_adjusted_8plus_minus_0"]), f"{b['study_and_balance_tercile_adjusted_8plus_minus_0']['se']:.1f}", f"{b['study_and_balance_tercile_adjusted_8plus_minus_0']['mde80']:.1f}"],
        ["8+ minus 0, every player weighted equally", fe(b["equal_weight_per_player_8plus_minus_0"]), f"{b['equal_weight_per_player_8plus_minus_0']['se']:.1f}", f"{b['equal_weight_per_player_8plus_minus_0']['mde80']:.1f}"]])]
    md += [f"\nThe regression gives a chasing effect of {b['moderator_pgsi_continuous']['loss_effect_at_pgsi0']:+.1f} pp at PGSI 0.\n", "Per study:\n",
           *tab(["study", "8+", "0", "8+ minus 0", "3+ minus 0"], [[s, fe(v["pgsi_8plus"]), fe(v["pgsi_0"]), fe(v["diff_8plus_minus_0"]), fe(v["diff_3plus_minus_0"])] for s, v in b["by_study"].items()])]
    md += ["\n### Other definitions of chasing (c)\n", "Each row is after-loss minus after-win. For stop, a positive number means more stopping after a loss. A raise counts only if the player goes on, except in the first row, where a stop counts as no raise. "
           "Not shown: raise as a share of balance, which rises after any loss by arithmetic (the balance fell).\n",
           *tab(["definition", "PGSI 8+", "PGSI 0", "8+ minus 0", "3+ minus 0"], [[k, fe(v["pgsi_8plus"]), fe(v["pgsi_0"]), fe(v["diff"]), fe(v["diff_3plus_minus_0"])] for k, v in r["c_other_definitions"].items()])]
    md += ["\n### Is PGSI 8+ selected into the trial spins? (d)\n",
           *tab(["PGSI", "participants", "1+ spin", "5+ spins", "1+ trial spin", "mean spins (all, zeros in)", "bust share of spinners", "trial spins", "mean balance before a trial spin", "mean stake", "mean stake / balance", "stop share after a trial spin"],
                [[k, v["participants"], f"{100 * v['share_1plus_spin']:.0f}%", f"{100 * v['share_5plus_spins']:.0f}%", f"{100 * v['share_1plus_trial_spin']:.0f}%", f"{v['mean_spins_all_participants']:.1f}", f"{100 * v['bust_share_of_spinners']:.0f}%", v["trial_spins"],
                  f"{v['mean_balance_before_trial_spin']:.2f}", f"{v['mean_stake_trial_spin']:.2f}", f"{v['mean_stake_share_trial_spin']:.2f}", f"{100 * v['stop_share_after_trial_spin']:.1f}%"] for k, v in r["d_selection"].items()])]
    # 9
    r = R["9"]
    md += ["\n## 9. Other threats (not pre-registered)\n", "### Minimum spins for the lab score\n",
           *tab(["minimum spins", "players", "at risk", "held-out AUC [95%]"], [[k, v["n"], v["at_risk"], fa(v)] for k, v in r["min_spins_sensitivity_lab"].items()]),
           "\n### One marker against eight (lab)\n", "Direction of each single marker is taken from the fit players. Gain = full model minus the single marker.\n",
           *tab(["single marker", "AUC [95%]", "full model minus single marker"], [[k, fa(v["single"]), fd(v["diff_full_minus_single"])] for k, v in r["single_marker_vs_full_lab"].items()])]
    sc = r["self_reported_chasing_item"]
    md += ["\n### Self-reported chasing (PGSI item: go back another day to win back money lost)\n",
           *tab(["group", "behavioural chasing effect [95%]", "players"], [["answers Sometimes or more", fe(sc["item_some"]), sc["item_some"]["n_players"]], ["answers Never", fe(sc["item_never"]), sc["item_never"]["n_players"]], ["difference", fe(sc["diff"]), ""]]),
           f"\n{100 * sc['share_of_pgsi_8plus_with_item_some']:.0f}% of PGSI 8+ players and {100 * sc['share_of_pgsi_0_with_item_some']:.0f}% of PGSI 0 players say they chase on this item (PGSI 0 means all items are Never, so this contrast is close to the PGSI contrast).\n"]
    md += ["\n### Things that cannot be checked here\n",
           "- The three Newall studies recruited on Prolific. The same person may be in more than one study, and ids cannot be linked, so a person can sit in both the fit and held-out halves.",
           "- The bwin pair ids are not released, so pairing is by rank (as in the report).",
           "- Operator score snapshots are not released with dates.",
           "- The 8+ vs 0 sample is a minority of each group (PGSI 0: 617 of 1,882 have 5+ spins; 8+: 202 of 483). The result is for people who played 5+ spins in a free-money task."]
    OUT = OUTPUTS / "analysis"
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "addiction_score_redteam.json", "w") as f:
        json.dump(R, f, indent=1)
    with open(OUT / "addiction_score_redteam.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("wrote", OUT / "addiction_score_redteam.md")


def verdict(R):
    s1_, s2_, s3_, s4_, s5_, s6_, s7_, s8_, s9_ = (R[k] for k in "123456789")
    lab = s1_["lab PGSI 8+ vs 0 (primary)"]
    c7 = s7_["casino_products"]
    ap = s7_["all products"]
    pb = s6_["variants"]
    rc = s8_["reproduce_claim"]
    b = s8_["b_other_groupings"]
    c = s8_["c_other_definitions"]
    sel = s8_["d_selection"]
    vol = s5_["lab PGSI 8+ vs 0"]
    A_ = "(a) drop score 0: High vs 0<score<3"
    rows = [
        ["1 split luck", "survives, thin", f"lab AUC over 100 splits: mean {lab['mean']:.3f}, 95% of splits {lab['p2_5']:.3f} to {lab['p97_5']:.3f}; the reported 0.609 is typical, but only {100 * lab['share_pass']:.0f}% of splits pass the 0.60 mark. Palmer slots is luck (mean {s1_['palmer slots PGSI 3+ vs 0']['mean']:.2f}). Casino blackjack and roulette pass in {100 * s1_['casino blackjack']['share_pass']:.0f}% and {100 * s1_['casino roulette']['share_pass']:.0f}% of splits, so their reported fail was bad luck."],
        ["2 permutation", "survives", f"shuffled-label AUC averages {s2_['lab PGSI 8+ vs 0 (primary)']['null_mean']:.3f} (95th pct {s2_['lab PGSI 8+ vs 0 (primary)']['null_p95']:.3f}); real 0.609 beats {s2_['lab PGSI 8+ vs 0 (primary)']['real_percentile']:.1f}% of shuffles (p {s2_['lab PGSI 8+ vs 0 (primary)']['p_value']:.3f}). Palmer p {s2_['palmer slots PGSI 3+ vs 0']['p_value']:.2f}, blackjack p {s2_['casino blackjack']['p_value']:.2f}."],
        ["3 study confound", "survives", f"study id alone {fa(s3_['study_alone'])}; score compared only inside the same study {fa(s3_['primary_within_stratum_pooled'])}; study fixed effects, markers part {fa(s3_['fixed_effects_markers_only'])}; every study above 0.55."],
        ["4 arms", "weakened", f"arm fixed effects keep {fa(s4_['fixed_effects_markers_only'])}, but control arms only give {fa(s4_['control_only_refit'])} (range includes 0.50, only {s4_['control_only_refit']['n_test']} held-out players). The primary score on control-arm held-out players: {fa(s4_['primary_score_on_control_test'])}; on the other arms {fa(s4_['primary_score_on_other_arms_test'])}. The delay arm keeps only 20% of players."],
        ["5a volume, lab", "weakened", f"spins plus stake size alone reach {fa(vol['volume_only'])}; gain of the score {fd(vol['gain_original_minus_volume'])} (includes 0). The report's spins-only baseline (0.457) was too weak a baseline. Behaviour markers alone: {fa(vol['behavior_only'])}."],
        ["5b volume, casino", "broken in 3 of 4 games", "volume-only AUC (sessions, minutes, stakes, rounds) vs original score: " + ", ".join(f"{g} {s5_['casino ' + g]['volume_only']['auc']:.3f} vs {s5_['casino ' + g]['original_score']['auc']:.3f}" for g in ("blackjack", "roulette", "slots", "dice (Mystery Arena)")) + f". Only dice has a clear gain ({fd(s5_['casino dice (Mystery Arena)']['gain_original_minus_volume'])}); pooled gain {fd(s5_['casino pooled']['gain_original_minus_volume'])}."],
        ["5c volume, bwin", "broken", f"volume-only {fa(s5_['bwin casino']['volume_only'])} vs score {fa(s5_['bwin casino']['original_score'])}; gain {fd(s5_['bwin casino']['gain_original_minus_volume'])}."],
        ["6 Banerjee label", "weakened", f"dropping score-0 players: pooled {fa(pb['pooled'][A_]['score'])}, slots {pb['slots'][A_]['score']['auc']:.3f}, dice {pb['dice (Mystery Arena)'][A_]['score']['auc']:.3f} hold; blackjack {pb['blackjack'][A_]['score']['auc']:.3f} and roulette {pb['roulette'][A_]['score']['auc']:.3f} drop to coin flips. The zeros follow the calendar (slots: {100 * s6_['zero_by_calendar']['slots']['by_last_quarter']['2020Q1']['zero_share']:.0f}% zero for players last seen 2020Q1, {100 * s6_['zero_by_calendar']['slots']['by_last_quarter']['2021Q2']['zero_share']:.0f}% for 2021Q2), so a 0 often means never scored. Whether the score is built from the same sessions cannot be tested (no snapshot dates)."],
        ["7a bwin: has any casino play", "broken", f"has-any-casino-day-before-the-alert alone gives AUC {fa(c7['indicator_has_any_active_day_all_pairs'])} on all pairs ({100 * c7['share_with_any_day']['cases']:.0f}% of cases, {100 * c7['share_with_any_day']['controls']:.0f}% of controls). The score is {fa(c7['auc_players_with_5_days'])} on the kept players and {fa(c7['auc_all_pairs_nonplayers_lowest'])} on all held-out pairs."],
        ["7b bwin: all products", "volume, not behaviour", f"all products: score {fa(ap['auc_players_with_5_days'])}, volume-only {fa(ap['volume_only_players_with_5_days'])}, gain {fd(ap['gain_vs_volume'])}. No row on or after the alert date is used (0 rows); dropping the last 14 or 30 days keeps the casino AUC at {s7_['casino, last 14 days before the alert dropped']['auc_players_with_5_days']['auc']:.3f} and {s7_['casino, last 30 days before the alert dropped']['auc_players_with_5_days']['auc']:.3f}."],
        ["8a claim B power", "weakened", f"MDE {s8_['a_power']['mde80']:.1f} pp at 80% power (SE {s8_['a_power']['se_of_diff']:.1f}); the average chasing effect is {s8_['a_power']['pooled_chase_effect']:.0f} pp. The range {fe(rc['diff'])} rules out 8+ chasing more than {rc['diff']['hi']:.1f} pp above PGSI 0, but cannot rule out 8+ chasing up to {-rc['diff']['lo']:.0f} pp less."],
        ["8b claim B groupings", "survives", f"3+ minus 0 {fe(b['3+ minus 0'])}; per 10 PGSI points {fe(b['moderator_pgsi_continuous']['per_10_pgsi_points'])}; study-adjusted 8+ minus 0 {fe(b['study_adjusted_8plus_minus_0'])}. By study the 8+ minus 0 difference runs from {min(v['diff_8plus_minus_0']['effect'] for v in b['by_study'].values()):+.0f} to {max(v['diff_8plus_minus_0']['effect'] for v in b['by_study'].values()):+.0f} pp, all ranges include 0."],
        ["8c claim B definitions", "weakened", f"size of stake change {fe(c['size of the stake change: 100 x log(next / this stake), who go on']['diff'])}, longer shots {fe(c['longer shot next spin yes/no (fewer numbers covered)']['diff'])}, after two losses {fe(c['raise after two losses in a row, against after two wins in a row']['diff'])}: all include 0. But when the player is behind the start balance, 8+ minus 0 is {fe(c['raise after a loss, only spins where the player is behind the starting balance']['diff'])}, the range only just includes 0."],
        ["8d selection of 8+", "survives", f"PGSI 8+ do not spin less: {100 * sel['8+']['share_5plus_spins']:.0f}% have 5+ spins against {100 * sel['0']['share_5plus_spins']:.0f}% for PGSI 0, and {100 * sel['8+']['share_1plus_trial_spin']:.0f}% reach a trial spin against {100 * sel['0']['share_1plus_trial_spin']:.0f}%. They do bust more ({100 * sel['8+']['bust_share_of_spinners']:.0f}% vs {100 * sel['0']['bust_share_of_spinners']:.0f}%). Weighting players equally gives {fe(b['equal_weight_per_player_8plus_minus_0'])}."],
        ["9 other (not pre-registered)", "weakened", f"the score fades with more play: min 10 spins {fa(s9_['min_spins_sensitivity_lab']['10'])}, min 20 spins {fa(s9_['min_spins_sensitivity_lab']['20'])}. One marker (mean win chance, longer shots) alone reaches {fa(s9_['single_marker_vs_full_lab']['mean_win_chance']['single'])}, as good as all eight. The PGSI self-report chasing item does not predict behavioural chasing ({fe(s9_['self_reported_chasing_item']['diff'])})."],
    ]
    md = ["## Verdict table\n", *tab(["check", "verdict", "why"], rows)]
    md += ["\n**Bugs.** No bug found in `analysis/addiction_score.py`. The reported AUCs for every data set were reproduced exactly with an independent fitting path, and the rebuilt bwin markers equal the original ones. "
           "Two weaknesses of design, not bugs: the volume baseline in the report (spins only) is weaker than real volume (spins and stakes), and the bwin pairing by rank leaves kept cases with shorter windows than kept controls.\n",
           "## What the claims should say now\n",
           f"**A.** In the lab, a score built from play logs separates PGSI 8+ from PGSI 0 only weakly: held-out AUC about 0.61 (0.609 reported; mean {lab['mean']:.3f} over 100 re-splits, 95% of splits between {lab['p2_5']:.2f} and {lab['p97_5']:.2f}), above chance by a permutation test, and not caused by study or arm mix. "
           "It is not clearly better than one marker (choosing longer shots), not clearly better than stake size and spins, it fails the pass mark on about a third of splits, and it fades among players with 10 or more spins. "
           "In the casino sessions and bwin the score mostly tracks how much and how long people play (and, for bwin, whether they played casino at all), and the operator labels have calendar and zero-filling problems. "
           "So: a weak lab signal, and no evidence of a behaviour pattern specific to risk beyond volume and long shots.\n",
           f"**B.** In this lab roulette game everyone raises the stake after a loss (about {s8_['a_power']['pooled_chase_effect']:.0f} points), and PGSI 8+ players do not raise more than PGSI 0 players ({fe(rc['diff'])}). "
           f"The data rule out a much stronger chase in PGSI 8+ players (upper end {rc['diff']['hi']:+.1f}) but cannot see differences smaller than about {s8_['a_power']['mde80']:.0f} points, or 8+ chasing less. "
           "The result holds for 3+ vs 0, for PGSI as a number, and inside each study. One definition chosen after the fact (chasing when behind the start balance) hints at more chasing in PGSI 8+. "
           "Say \"no evidence that lab loss chasing is larger in problem gamblers, with limited power\", not \"loss chasing does not mark problem gambling\".\n"]
    return md


SECTIONS = {"1": s1, "2": s2, "3": s3, "4": s4, "5": s5, "6": s6, "7": s7, "8": s8, "9": s9}


def main():
    want = sys.argv[1:] or list(SECTIONS)
    D = build()
    R = {}
    for k in want:
        t = time.time()
        R[k] = SECTIONS[k](D)
        print(f"section {k} done in {time.time() - t:.0f} s", flush=True)
    R = json.loads(json.dumps(clean(R)))
    if len(want) < len(SECTIONS):
        print(json.dumps(R, indent=1)[:200000])
        return
    write(R)


if __name__ == "__main__":
    main()
