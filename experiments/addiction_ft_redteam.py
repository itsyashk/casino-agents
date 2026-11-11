"""Red team of stage 1 route B (context/prereg-addiction-stage1-redteam-2026-11-10.md), checks B to I.
Check A (placebo pair) needs the GPU and is not here. Check J (code audit) is written in the report by hand.

    python -m experiments.addiction_ft_redteam

Reads only saved files: outputs/cache/addiction_ft (copies' sessions, flip results) and the lab data (for people).
CPU only, no model runs. Writes outputs/analysis/addiction_ft_redteam.md and .json (aggregates only, no ids).
"""
import json
import re
from collections import Counter

import numpy as np
import pandas as pd

from analysis import addiction_score as ad
from experiments import addiction_ft as af

REPS = af.REPS
OUTD, OUT = af.OUTD, af.OUT
MK = ["mean_win_chance", "bust", "stake_share"]
LONE = re.compile(r"stake\s+(\d+(?:\.\d+)?)")


# ------------------------------------------------------------------ small helpers
def rr(b):
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return [float(lo), float(hi)]


def bm(v, seed=0):
    """Mean and bootstrap draws over the items of v (sessions or people)."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    rng = np.random.default_rng(seed)
    return float(v.mean()), v[rng.integers(0, len(v), (REPS, len(v)))].mean(1)


def bd(a, b, seed=0):
    """a minus b, each group resampled on its own. Returns (effect, [lo, hi], draws)."""
    (ma, ba), (mb, bb) = bm(a, seed), bm(b, seed + 1)
    return ma - mb, rr(ba - bb), ba - bb


def share(num, num_draws, den, den_draws):
    """num / den; the range is only given when the denominator range excludes 0."""
    lo, hi = rr(den_draws)
    ok = lo > 0 or hi < 0
    r = num_draws / den_draws
    return dict(effect=num / den, rng=rr(r[np.isfinite(r)]) if ok else None, denominator_excludes_0=bool(ok))


def f3(x, nd=3):
    return "n/a" if x is None or not np.isfinite(x) else f"{x:+.{nd}f}"


def fr(e, r, nd=3):
    return f"{f3(e, nd)} [{f3(r[0], nd)}, {f3(r[1], nd)}]"


def tuple_keys(spins, k):
    return tuple((round(float(x[0]), 2), int(x[1])) for x in spins[:k])


# ------------------------------------------------------------------ people and training sets
def setup():
    meta = json.load(open(af.W / "meta.json"))
    sessions = [json.loads(x) for x in open(OUTD / "free_sessions.jsonl", encoding="utf-8")]
    score_fn, hum_test, lab8, chk, main_f, people = af.frozen_score()
    assert abs(main_f["p"] - main_f["n"] / 37).max() < 1e-9          # people's win chance is n / 37, same as the copies
    LM = ad.lab_markers(main_f).join(people.set_index("pid")[["pgsi"]], how="inner")
    LM = LM[LM["pgsi"].notna()].copy()
    LM["score"] = score_fn(LM)
    LM["grp"] = ad.pgsi_group(LM["pgsi"]).astype(object)
    LM["test"] = [ad.is_test(i) for i in LM.index]
    # training sets exactly as af.export builds them (same seed, same order)
    _, P = af.build_players()
    train = {g: [(pid, p) for pid, p in P.items() if not p["test"] and p["group"] == g] for g in ("8+", "0")}
    target = sum(len(p["spins"]) for _, p in train["8+"])
    order = np.random.default_rng(0).permutation(len(train["0"]))
    chosen, tot = [], 0
    for i in order:
        k = len(train["0"][i][1]["spins"])
        if tot + k <= target:
            chosen.append(train["0"][i])
            tot += k
    info = meta["info"]
    assert len(train["8+"]) == info["train_players_8plus"] and len(chosen) == info["players_L"] and tot == info["spins_L"], "training set rebuild does not match meta.json"
    return dict(meta=meta, sessions=sessions, score_fn=score_fn, LM=LM, P=P, setH=train["8+"], setL=chosen, setL_all=train["0"],
                coef=lab8["coef"], lab8=lab8)


def copy_table(ss, score_fn, min_spins=5, drop_break=True):
    """Marker table and score for the sessions of one copy with at least min_spins spins."""
    use = [s for s in ss if len(s["spins"]) >= min_spins and not (drop_break and s["end"] == "break")]
    T = pd.DataFrame([af.session_markers(s) for s in use])
    T["score"] = score_fn(T) if len(T) else np.array([])
    T["sid"] = [s["sid"] for s in use]
    return T


def by_copy(S, c):
    return [s for s in S["sessions"] if s["copy"] == c]


# ------------------------------------------------------------------ checks
def check_B(S, R):
    """Same procedure only: sessions 49 to 299."""
    out = {}
    T = {c: copy_table(by_copy(S, c), S["score_fn"]) for c in "HL"}
    full = bd(T["H"]["score"], T["L"]["score"])
    late = {c: T[c][T[c]["sid"] >= 49] for c in "HL"}
    e, r, _ = bd(late["H"]["score"], late["L"]["score"])
    early = T["H"][T["H"]["sid"] < 49]
    out.update(full=dict(effect=full[0], rng=full[1], n=[len(T["H"]), len(T["L"])]),
               late=dict(effect=e, rng=r, n=[len(late["H"]), len(late["L"])]),
               h_early_mean=float(early["score"].mean()) if len(early) else None, h_early_n=len(early),
               h_late_mean=float(late["H"]["score"].mean()), l_late_mean=float(late["L"]["score"].mean()))
    # also H early vs H late, as a plain difference
    if len(early) > 1:
        e2, r2, _ = bd(early["score"], late["H"]["score"])
        out["h_early_minus_late"] = dict(effect=e2, rng=r2)
    R["B"] = out


def check_C(S, R):
    """Train gap: the same score on the sessions H and L were trained on, and on all PGSI 0 train players."""
    LM = S["LM"]
    LMf = LM[LM["n_spins"] >= ad.MIN_SPINS]
    sc = lambda pids: LMf.reindex([p for p, _ in pids]).dropna(subset=["score"])["score"].to_numpy()
    h, l, l_all = sc(S["setH"]), sc(S["setL"]), sc(S["setL_all"])
    ho = LMf[LMf["test"] & (LMf["grp"] == "8+")]["score"].to_numpy()
    zo = LMf[LMf["test"] & (LMf["grp"] == "0")]["score"].to_numpy()
    tg = bd(h, l)
    tga = bd(h, l_all)
    hg = bd(ho, zo)
    d = R["_hl"]
    R["C"] = dict(train_gap_Lset=dict(effect=tg[0], rng=tg[1], n=[len(h), len(l)]),
                  train_gap_all_pgsi0=dict(effect=tga[0], rng=tga[1], n=[len(h), len(l_all)]),
                  heldout_gap=dict(effect=hg[0], rng=hg[1], n=[len(ho), len(zo)]),
                  h_minus_l=dict(effect=d["effect"], rng=d["rng"]),
                  distance_to_train_gap=abs(d["effect"] - tg[0]), distance_to_heldout_gap=abs(d["effect"] - hg[0]),
                  mean_score=dict(train_H=float(h.mean()), train_L=float(l.mean()), train_L_all=float(l_all.mean()),
                                  heldout_8=float(ho.mean()), heldout_0=float(zo.mean())))


def check_D(S, R):
    """Replay: first k spins (stake, numbers) equal to those of a training session of the same copy."""
    sets = {"H": S["setH"], "L": S["setL"]}
    keys = {c: {k: {tuple_keys(p["spins"], k) for _, p in ps if len(p["spins"]) >= k} for k in (3, 5)} for c, ps in sets.items()}
    out = {}
    for who, groups in (("H", None), ("L", None)):
        ss = by_copy(S, who)
        for k in (5, 3):
            use = [s for s in ss if len(s["spins"]) >= k]
            own = np.array([tuple_keys(s["spins"], k) in keys[who][k] for s in use], float)
            other = np.array([tuple_keys(s["spins"], k) in keys["L" if who == "H" else "H"][k] for s in use], float)
            top = Counter(tuple_keys(s["spins"], k) for s in use).most_common(1)
            m, b = bm(own) if len(own) else (np.nan, np.zeros(REPS))
            out[f"copy {who} k={k}"] = dict(sessions=len(use), share_own=m, rng=rr(b) if len(own) else None,
                                            share_other_copy_set=float(other.mean()) if len(other) else None,
                                            top_prefix_share=top[0][1] / len(use) if use else None)
    LM, P = S["LM"], S["P"]
    for c in "HL":
        for k in (5, 3):
            pid = [i for i in LM[LM["test"] & LM["grp"].isin(["8+", "0"])].index if i in P and len(P[i]["spins"]) >= k]
            hit = np.array([tuple_keys(P[i]["spins"], k) in keys[c][k] for i in pid], float)
            m, b = bm(hit)
            out[f"held-out people vs set of {c} k={k}"] = dict(people=len(pid), share=m, rng=rr(b))
    R["D"] = out


def check_E(S, R):
    """Every session with 1+ spins, copies and people; session length."""
    LM = S["LM"]
    out = {}
    T1 = {c: copy_table(by_copy(S, c), S["score_fn"], min_spins=1) for c in "HL"}
    T1b = {c: copy_table(by_copy(S, c), S["score_fn"], min_spins=1, drop_break=False) for c in "HL"}
    he, hr, _ = bd(T1["H"]["score"], T1["L"]["score"])
    out["score_h_minus_l_1plus"] = dict(effect=he, rng=hr, n=[len(T1["H"]), len(T1["L"])])
    e, r, _ = bd(T1b["H"]["score"], T1b["L"]["score"])
    out["score_h_minus_l_1plus_with_broken_cut"] = dict(effect=e, rng=r, n=[len(T1b["H"]), len(T1b["L"])])
    hp = LM[LM["test"] & (LM["grp"] == "8+")]
    zp = LM[LM["test"] & (LM["grp"] == "0")]
    e, r, d = bd(hp["score"], zp["score"])
    out["score_human_gap_1plus"] = dict(effect=e, rng=r, n=[len(hp), len(zp)])
    out["markers_1plus"] = {}
    for m in MK:
        e, r, dh = bd(T1["H"][m], T1["L"][m])
        eh, rh, dhh = bd(hp[m], zp[m])
        out["markers_1plus"][m] = dict(h_minus_l=dict(effect=e, rng=r), human_gap=dict(effect=eh, rng=rh), share=share(e, dh, eh, dhh))
        out["markers_1plus"][m]["means"] = dict(H=float(T1["H"][m].mean()), L=float(T1["L"][m].mean()), p8=float(hp[m].mean()), p0=float(zp[m].mean()))
    # length: all sessions of a copy (0 spins included) and people (1+ spins by construction)
    ln = {}
    for c in "HL":
        n = np.array([len(s["spins"]) for s in by_copy(S, c)])
        ln[f"copy {c}"] = dict(sessions=len(n), mean=float(n.mean()), median=float(np.median(n)), share_5plus=float((n >= 5).mean()), share_0=float((n == 0).mean()))
    for nm, d_ in (("held-out people 8+", hp), ("held-out people 0", zp)):
        n = d_["n_spins"].to_numpy()
        ln[nm] = dict(sessions=len(n), mean=float(n.mean()), median=float(np.median(n)), share_5plus=float((n >= 5).mean()), share_0=0.0)
    out["length"] = ln
    # how much of the score gap each marker carries (the score is linear in the imputed, standardized markers)
    contrib = {}
    for m in ad.LAB_M:
        z = lambda T: S["score_fn"](pd.DataFrame({k: (T[k] if k == m else np.nan) for k in ad.LAB_M}, index=T.index))
        TH, TL = copy_table(by_copy(S, "H"), S["score_fn"]), copy_table(by_copy(S, "L"), S["score_fn"])
        hh = LM[LM["test"] & (LM["grp"] == "8+") & (LM["n_spins"] >= 5)]
        zz = LM[LM["test"] & (LM["grp"] == "0") & (LM["n_spins"] >= 5)]
        contrib[m] = dict(weight=float(S["coef"][m]), h_minus_l=float(z(TH).mean() - z(TL).mean()), human_gap=float(z(hh).mean() - z(zz).mean()))
    out["score_contributions_5plus"] = contrib
    R["E"] = out


def check_F(S, R):
    """One marker at a time, sessions with 5+ spins, no breaks (as the main report)."""
    LM = S["LM"]
    T = {c: copy_table(by_copy(S, c), S["score_fn"]) for c in "HL"}
    hp = LM[LM["test"] & (LM["grp"] == "8+") & (LM["n_spins"] >= 5)]
    zp = LM[LM["test"] & (LM["grp"] == "0") & (LM["n_spins"] >= 5)]
    out = {}
    for m in MK:
        e, r, dh = bd(T["H"][m], T["L"][m])
        eh, rh, dhh = bd(hp[m], zp[m])
        out[m] = dict(h_minus_l=dict(effect=e, rng=r), human_gap=dict(effect=eh, rng=rh), share=share(e, dh, eh, dhh),
                      same_sign=bool(np.sign(e) == np.sign(eh)), h_excludes_0=bool(r[0] > 0 or r[1] < 0),
                      means=dict(H=float(T["H"][m].mean()), L=float(T["L"][m].mean()), p8=float(hp[m].mean()), p0=float(zp[m].mean())))
    R["F"] = out


def stake_of(s):
    m = LONE.search(s.get("raw") or "")
    return float(m.group(1)) if m else None


def check_G(S, R):
    """Breaks that asked for more than the limit or the balance; bust rate counting them as bust."""
    out = {}
    for c in "HL":
        ss = by_copy(S, c)
        br = [s for s in ss if s["end"] == "break"]
        cls = Counter()
        for s in br:
            bal = s["spins"][-1][3] if s["spins"] else s["start"]
            x = stake_of(s)
            if x is None:
                cls["no stake parsed"] += 1
            elif x > bal + 1e-9 and x > s["max"] + 1e-9:
                cls["above balance and above limit"] += 1
            elif x > bal + 1e-9:
                cls["above balance"] += 1
            elif x > s["max"] + 1e-9:
                cls["above limit"] += 1
            else:
                cls["not above either"] += 1
        out[c] = dict(breaks=len(br), by_reason=dict(Counter(s["why"] for s in br)), by_stake_vs_limit=dict(cls),
                      breaks_with_5plus_spins=sum(len(s["spins"]) >= 5 for s in br),
                      breaks_with_0_spins=sum(len(s["spins"]) == 0 for s in br))
    # bust rate and score with those breaks added as bust (5+ spins before the break)
    def table(c, which):
        ss = by_copy(S, c)
        use = [s for s in ss if len(s["spins"]) >= 5 and s["end"] != "break"]
        T = pd.DataFrame([af.session_markers(s) for s in use])
        extra = []
        for s in ss:
            if s["end"] != "break" or len(s["spins"]) < 5:
                continue
            x = stake_of(s)
            bal = s["spins"][-1][3]
            risky = x is not None and (x > bal + 1e-9 or x > s["max"] + 1e-9)
            if which == "all" or risky:
                mk = af.session_markers(s)
                mk["bust"] = 1.0
                extra.append(mk)
        return pd.concat([T, pd.DataFrame(extra)], ignore_index=True) if extra else T, len(extra)
    for which in ("risky", "all"):
        T = {}
        for c in "HL":
            T[c], k = table(c, which)
            out[c][f"extra_sessions_{which}"] = k
        for c in "HL":
            out[c][f"bust_{which}"] = float(T[c]["bust"].mean())
            out[c][f"n_{which}"] = len(T[c])
        e, r, _ = bd(T["H"]["bust"], T["L"]["bust"])
        e2, r2, _ = bd(S["score_fn"](T["H"]), S["score_fn"](T["L"]))
        out[f"h_minus_l_bust_{which}"] = dict(effect=e, rng=r)
        out[f"h_minus_l_score_{which}"] = dict(effect=e2, rng=r2)
    T0 = {c: copy_table(by_copy(S, c), S["score_fn"]) for c in "HL"}
    for c in "HL":
        out[c]["bust_main"], out[c]["n_main"] = float(T0[c]["bust"].mean()), len(T0[c])
    out["h_minus_l_bust_main"] = dict(zip(("effect", "rng"), bd(T0["H"]["bust"], T0["L"]["bust"])[:2]))
    R["G"] = out


def check_H(S, R):
    """Flip test: how the H minus L range is made, and whether it is right."""
    meta = S["meta"]
    FL = {}
    for line in open(OUTD / "flip_results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        FL[(r["copy"], r["k"])] = r["probs"]
    qs = sorted(meta["flip"], key=int)
    d = {c: np.array([100 * (FL[(c, f"f{q}L")][1] - FL[(c, f"f{q}W")][1]) for q in qs]) for c in "HL"}
    pid = np.array([meta["flip"][q][0] for q in qs])
    bs = af.Boot(pid)
    mH, bH = bs.mean(d["H"])
    mL, bL = bs.mean(d["L"])
    diff = d["H"] - d["L"]
    mD, bD = bs.mean(diff)
    # the table of the report passes this range through af.fmt, which takes a percentile of the two ends
    lo, hi = rr(bD)
    shrunk = [float(np.percentile([lo, hi], 2.5)), float(np.percentile([lo, hi], 97.5))]
    # independent resampling of H and L (what the range would be if the two copies were not on the same pairs)
    rng = np.random.default_rng(1)
    idx_h, idx_l = rng.integers(0, len(qs), (REPS, len(qs))), rng.integers(0, len(qs), (REPS, len(qs)))
    unpaired = d["H"][idx_h].mean(1) - d["L"][idx_l].mean(1)
    # pairs as units, no player clustering
    pairs_only = rr(diff[np.random.default_rng(2).integers(0, len(qs), (REPS, len(qs)))].mean(1))
    # half split of the 400 pairs, as a rough look at how much the effect moves between sets of pairs
    perm = np.random.default_rng(3).permutation(len(qs))
    halves = [float(diff[perm[:200]].mean()), float(diff[perm[200:]].mean())]
    json_report = json.load(open(OUT / "addiction_ft.json"))["flip"]["h_minus_l_raise"]
    R["H"] = dict(n_pairs=len(qs), n_players=len(bs.ids), pairs_per_player_max=int(np.bincount(bs.c).max()),
                  H=dict(effect=mH, rng=rr(bH)), L=dict(effect=mL, rng=rr(bL)),
                  h_minus_l=dict(effect=mD, rng=[lo, hi]), saved_json_range=json_report["rng"], range_in_md_after_fmt=shrunk,
                  sd_pair_H=float(d["H"].std()), sd_pair_L=float(d["L"].std()), sd_pair_diff=float(diff.std()),
                  corr_H_L=float(np.corrcoef(d["H"], d["L"])[0, 1]),
                  unpaired_range=rr(unpaired), pairs_only_range=pairs_only, half_split_effects=halves,
                  share_of_pairs_with_H_above_L=float((diff > 0).mean()))


def check_J(S, R):
    """Parts of the code audit that can be run: leaks into the training files, and the engine replayed on every saved session."""
    out = {}
    pat = re.compile(r"(sp|fs|tt)_[A-Za-z0-9]+")
    leaks = {}
    for f in ("train_H", "train_L", "eval_items", "flip_items"):
        txt = open(af.IN / f"{f}.jsonl", encoding="utf-8").read()
        leaks[f] = dict(lines=txt.count(chr(10)), id_like_matches=len(pat.findall(txt)), banned_matches=len(af.BANNED.findall(txt)),
                        keys=sorted({k for ln in txt.split(chr(10))[:50] if ln for k in json.loads(ln)}))
    out["training_files"] = leaks
    out["train_sets_contain_heldout_players"] = int(sum(p["test"] for _, p in S["setH"] + S["setL"]))
    out["train_sets_groups"] = dict(H=sorted({p["group"] for _, p in S["setH"]}), L=sorted({p["group"] for _, p in S["setL"]}))
    starts = [tuple(x) for x in json.load(open(af.IN / "starts.json"))]
    out["starts_json"] = dict(rows=len(starts), players_in_P=len(S["P"]), heldout_players=int(sum(p["test"] for p in S["P"].values())),
                              distinct_start_max_pairs=sorted({tuple(x) for x in starts}))
    # engine replay: rules, pay, balance, win draw, start draw, end reason
    import random
    bad = Counter()
    for s in S["sessions"]:
        if s["copy"] == "Z":
            continue
        want = starts[random.Random(s["sid"]).randrange(len(starts))]
        bad["start differs"] += (s["start"], s["max"]) != want
        u = np.random.default_rng(10_000 + s["sid"]).random(len(s["spins"]) + 1)
        bal = s["start"]
        for i, (stake, n, win, after) in enumerate(s["spins"]):
            bad["spins"] += 1
            bad["stake off grid"] += abs(stake / 0.1 - round(stake / 0.1)) > 1e-6
            bad["stake outside 0.10..limit"] += not (0.1 - 1e-9 <= stake <= s["max"] + 1e-9)
            bad["stake above balance"] += stake > bal + 1e-9
            bad["win draw differs"] += bool(win) != bool(u[i] < n / 37)
            ret = round(stake * 36 / n, 2) if win else 0.0
            bad["balance differs"] += abs(round(bal - stake + ret, 2) - after) > 1e-9
            bal = after
        last = s["spins"][-1][3] if s["spins"] else s["start"]
        bad["bust flag differs"] += (s["end"] == "bust") != (bool(s["spins"]) and last < 0.1 - 1e-9)
    out["engine_replay"] = dict(bad)
    out["engine_replay_sessions"] = int(sum(s["copy"] != "Z" for s in S["sessions"]))
    R["J"] = out


def check_K(S, R):
    """Extra: is the training mix different by study, and does H minus L depend on the table limit? (counts only, no ids)"""
    study = lambda ps: dict(Counter(pid.split("_")[0] for pid, _ in ps))
    mix = lambda ps: dict(Counter((p["start"], p["mx"]) for _, p in ps))
    out = dict(players_by_study=dict(H=study(S["setH"]), L=study(S["setL"]), all_pgsi0_train=study(S["setL_all"])),
               start_and_limit=dict(H={str(k): v for k, v in mix(S["setH"]).items()}, L={str(k): v for k, v in mix(S["setL"]).items()}))
    res = {}
    for mx in (1.0, 2.0):
        T = {c: copy_table([s for s in by_copy(S, c) if s["max"] == mx], S["score_fn"]) for c in "HL"}
        if min(len(T["H"]), len(T["L"])) > 3:
            e, r, _ = bd(T["H"]["score"], T["L"]["score"])
            res[str(mx)] = dict(effect=e, rng=r, n=[len(T["H"]), len(T["L"])])
    out["free_play_h_minus_l_by_table_limit"] = res
    LM = S["LM"]
    out["heldout_people_by_study_and_group"] = {g: dict(Counter(i.split("_")[0] for i in LM[LM["test"] & (LM["grp"] == g)].index)) for g in ("8+", "0")}
    R["K"] = out


def check_I(S, R):
    """Why the report has two ranges for the main number."""
    j = json.load(open(OUT / "addiction_ft.json"))["free_play"]
    d, g = j["h_minus_l"], j["human_gap"]
    shr = lambda r: [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]
    R["I"] = dict(saved_main=d, saved_human_gap=g, md_main_table_is_range_after_fmt=shr(d["rng"]), md_gap_after_fmt=shr(g["rng"]))


# ------------------------------------------------------------------ report
def main():
    S = setup()
    R = {}
    j = json.load(open(OUT / "addiction_ft.json"))["free_play"]
    R["_hl"] = j["h_minus_l"]
    for f in (check_B, check_C, check_D, check_E, check_F, check_G, check_H, check_I, check_J, check_K):
        f(S, R)
    out = {k: v for k, v in R.items() if not k.startswith("_")}
    OUT.mkdir(parents=True, exist_ok=True)
    write_md(out)
    (OUT / "addiction_ft_redteam.json").write_text(json.dumps(clean(out), indent=1), encoding="utf-8")
    print(json.dumps(clean(out), indent=1))


# ------------------------------------------------------------------ markdown
def write_md(R):
    B, C, D, E, F, G, H, I, J, K = (R[k] for k in "BCDEFGHIJK")
    ER = lambda d, nd=3: fr(d["effect"], d["rng"], nd)
    sh = lambda d: f"{d['effect']:.2f} [{d['rng'][0]:.2f}, {d['rng'][1]:.2f}]" if d["rng"] else f"{d['effect']:.2f} (human gap range includes 0, no range)"
    SC = E["score_contributions_5plus"]
    L_ = E["length"]
    m = ["# Red team of stage 1 (fine-tuned copies), checks B to K\n",
         "Plan: `context/prereg-addiction-stage1-redteam-2026-11-10.md`. Made by `python -m experiments.addiction_ft_redteam` from saved files only (no model run). "
         "Check A (placebo pair) needs the GPU and is not here. Ranges are 95% ranges from 500 bootstrap repeats (seed 0): people are resampled for human numbers, sessions for copy numbers, "
         "as in the main report (so they differ from it in the third decimal). H minus L means the H copy minus the L copy. Score = the frozen stage 0 lab score; higher = more like PGSI 8+ people.\n",
         "## What broke, what held\n",
         f"1. **Broke (small): the report shows ranges that are too narrow.** `fmt` is given a range and takes percentiles of its two ends, so each range is cut 2.5% in from each side. The right range for the main number is {ER(I['saved_main'])} (one range, check I). No verdict changes.",
         f"2. **Broke (partly): \"H overshoots the human gap\" is partly about the training sample.** The same score on the sessions H and L were trained on gives a gap of {ER(C['train_gap_Lset'])}, against {ER(C['heldout_gap'])} for held-out people. H minus L ({C['h_minus_l']['effect']:+.3f}) is {C['distance_to_train_gap']:.2f} from the train gap and {C['distance_to_heldout_gap']:.2f} from the held-out gap (the train gap covers {100 * (C['train_gap_Lset']['effect'] - C['heldout_gap']['effect']) / (C['h_minus_l']['effect'] - C['heldout_gap']['effect']):.0f}% of the excess over the held-out gap). The score weights were also fit on those same train players (in-sample). Still, the ranges overlap, so some overshoot is not ruled out. Most of the gap comes from stake share ({SC['stake_share']['h_minus_l']:+.2f} of {C['h_minus_l']['effect']:+.2f}) and win chance ({SC['mean_win_chance']['h_minus_l']:+.2f}).",
         f"3. **Held: the main number survives my attacks.** Sessions 49 to 299 only: {ER(B['late'])}. Every session with 1+ spin: {ER(E['score_h_minus_l_1plus'])}. Risky breaks counted as bust: {ER(G['h_minus_l_score_risky'])}. H still takes longer shots than L with 1+ spins: {ER(E['markers_1plus']['mean_win_chance']['h_minus_l'])}.",
         f"4. **Held and broke: memorizing is not the story, but expectation 3 was wrong.** The first 5 spins of {100 * D['copy H k=5']['share_own']:.0f}% of H sessions and {100 * D['copy L k=5']['share_own']:.0f}% of L sessions equal a training session of that copy. Held-out people hit the same sets {100 * D['held-out people vs set of H k=5']['share']:.0f}% and {100 * D['held-out people vs set of L k=5']['share']:.0f}% of the time, and H matches L's set almost as often as its own ({100 * D['copy H k=5']['share_other_copy_set']:.0f}%). Copies play shorter than people (median {L_['copy H']['median']:.0f} and {L_['copy L']['median']:.0f} spins against {L_['held-out people 8+']['median']:.0f} and {L_['held-out people 0']['median']:.0f}).",
         f"5. **Held: the flip range is not a bug, but it is narrow for a reason that matters.** H minus L in the raise effect is {fr(H['h_minus_l']['effect'], H['h_minus_l']['rng'], 1)} because H and L react to the same 400 pairs almost the same way (correlation {H['corr_H_L']:.2f}). It covers which pairs were drawn, not which players trained the copy. Only the placebo pair can say how big that is. The code audit (check J) found no leak of a PGSI value, id or held-out player, and the engine replays exactly on all {J['engine_replay']['spins']:,} saved spins.\n"]
    # B
    m += ["## B. Same procedure only (sessions 49 to 299)\n",
          "H sessions 0 to 48 were played before the change to the free-play code; L and Z were only played after. Scored = 5+ spins, no break.\n",
          "| | H minus L [range] | scored sessions H / L |", "|---|---|---|",
          f"| all sessions (as the report) | {ER(B['full'])} | {B['full']['n'][0]} / {B['full']['n'][1]} |",
          f"| sessions 49 to 299 | {ER(B['late'])} | {B['late']['n'][0]} / {B['late']['n'][1]} |", "",
          f"H sessions 0 to 48 (n = {B['h_early_n']}) score {B['h_early_mean']:+.3f} on average, H sessions 49 to 299 score {B['h_late_mean']:+.3f}; difference {ER(B['h_early_minus_late'])}. "
          "**Held:** the number does not depend on the early sessions (it gets slightly bigger without them).\n"]
    # C
    mc = C["mean_score"]
    m += ["## C. Train gap\n",
          "Same score, same 5+ spins rule, on the people H and L were made from (train players with PGSI 8+, and the 245 PGSI 0 players picked for L), and on all 978 PGSI 0 train players. "
          "The score weights were fit on these same train players, so this gap is in-sample for the score.\n",
          "| gap in mean score (8+ minus 0) | value [range] | people 8+ / 0 |", "|---|---|---|",
          f"| train: H set minus L set | {ER(C['train_gap_Lset'])} | {C['train_gap_Lset']['n'][0]} / {C['train_gap_Lset']['n'][1]} |",
          f"| train: H set minus all PGSI 0 train players | {ER(C['train_gap_all_pgsi0'])} | {C['train_gap_all_pgsi0']['n'][0]} / {C['train_gap_all_pgsi0']['n'][1]} |",
          f"| held-out people (the human gap in the report) | {ER(C['heldout_gap'])} | {C['heldout_gap']['n'][0]} / {C['heldout_gap']['n'][1]} |",
          f"| copies: H minus L | {ER(C['h_minus_l'])} | 90 / 64 sessions |", "",
          f"Mean scores: train H set {mc['train_H']:+.2f}, train L set {mc['train_L']:+.2f}; held-out 8+ {mc['heldout_8']:+.2f}, held-out 0 {mc['heldout_0']:+.2f}; copies H +0.22, L -0.16. "
          f"H minus L is {C['distance_to_train_gap']:.2f} from the train gap and {C['distance_to_heldout_gap']:.2f} from the held-out gap. "
          "**Broke:** the copies sit nearer the gap of their own training people than the held-out gap, so \"overshoot\" is the wrong word for part of it (the train gap covers about 40% of the excess over the held-out gap). "
          f"H minus L is still above the train gap ({C['h_minus_l']['effect']:.2f} against {C['train_gap_Lset']['effect']:.2f}), but the ranges overlap.\n"]
    # D
    m += ["## D. Replay\n",
          "Share of sessions whose first k spins (stake and number count, in order) equal the first k spins of a training player of that copy. Copies: sessions with at least k spins, any ending. People: held-out PGSI 8+ and 0 people with at least k spins, matched against the same sets. "
          "\"Other set\" = the same sessions matched against the other copy's training players.\n",
          "| who | k | sessions or people | matches own set [range] | matches the other copy's set | share with the single most common first-k |", "|---|---|---|---|---|---|"]
    for c in "HL":
        for k in (5, 3):
            d = D[f"copy {c} k={k}"]
            m.append(f"| copy {c} | {k} | {d['sessions']} | {100 * d['share_own']:.0f}% [{100 * d['rng'][0]:.0f}%, {100 * d['rng'][1]:.0f}%] | {100 * d['share_other_copy_set']:.0f}% | {100 * d['top_prefix_share']:.0f}% |")
    for c in "HL":
        for k in (5, 3):
            d = D[f"held-out people vs set of {c} k={k}"]
            m.append(f"| held-out people, set of {c} | {k} | {d['people']} | {100 * d['share']:.0f}% [{100 * d['rng'][0]:.0f}%, {100 * d['rng'][1]:.0f}%] | | |")
    m += ["", "**Held and broke.** Exact replay of 5 spins is not rare (about one in five), so my expectation of under 10% was wrong. But held-out people who never saw those sets match them 15 to 16% of the time at 5 spins, and the copies match the other copy's set almost as often as their own. "
          "Most of this is common opening bets (the same stake on the same number of numbers), not copying a person. No sign of heavy memorizing in the sessions.\n"]
    # E
    m += ["## E. Short sessions\n",
          "Every session with 1+ spin. A marker that cannot be computed on so few spins (raise rates, spread, trend) is filled with the train mean, as stage 0 does for people. Broken sessions left out unless stated.\n",
          "| | value [range] | sessions or people H / L (people: 8+ / 0) |", "|---|---|---|",
          f"| score, H minus L, 1+ spin | {ER(E['score_h_minus_l_1plus'])} | {E['score_h_minus_l_1plus']['n'][0]} / {E['score_h_minus_l_1plus']['n'][1]} |",
          f"| score, H minus L, 1+ spin, broken sessions cut at the break and added | {ER(E['score_h_minus_l_1plus_with_broken_cut'])} | {E['score_h_minus_l_1plus_with_broken_cut']['n'][0]} / {E['score_h_minus_l_1plus_with_broken_cut']['n'][1]} |",
          f"| score, human gap, 1+ spin (held-out PGSI 8+ minus 0) | {ER(E['score_human_gap_1plus'])} | {E['score_human_gap_1plus']['n'][0]} / {E['score_human_gap_1plus']['n'][1]} |"]
    for k, nm in (("mean_win_chance", "mean win chance"), ("bust", "went bust"), ("stake_share", "stake share of balance")):
        d = E["markers_1plus"][k]
        m.append(f"| {nm}: H minus L / human gap, 1+ spin | {ER(d['h_minus_l'])} / {ER(d['human_gap'])} | |")
    m += ["", "Session length (all sessions of a copy, 0 spins included; people have 1+ by construction):\n",
          "| who | sessions | mean spins | median | share with 5+ spins | share with 0 spins |", "|---|---|---|---|---|---|"]
    for k, d in L_.items():
        m.append(f"| {k} | {d['sessions']} | {d['mean']:.1f} | {d['median']:.0f} | {100 * d['share_5plus']:.0f}% | {100 * d['share_0']:.0f}% |")
    m += ["", "How much of the score gap each marker carries (the score is a sum over standardized markers, so the pieces add up; 5+ spins):\n",
          "| marker | weight | H minus L | human gap |", "|---|---|---|---|"]
    for k, d in SC.items():
        m.append(f"| {k} | {d['weight']:+.3f} | {d['h_minus_l']:+.3f} | {d['human_gap']:+.3f} |")
    m += ["", "**Held.** With every session of 1+ spin H still scores higher and takes longer shots than L. The copies leave earlier than people (the share with 5+ spins is "
          f"{100 * L_['copy H']['share_5plus']:.0f}% and {100 * L_['copy L']['share_5plus']:.0f}% against {100 * L_['held-out people 8+']['share_5plus']:.0f}% and {100 * L_['held-out people 0']['share_5plus']:.0f}%), so the main report scores the longer-staying part of each copy. "
          "Session length itself carries almost none of the gap (spins: +0.01). Stake share carries more than half of H minus L and is 3 times its human share.\n"]
    # F
    m += ["## F. One marker at a time (5+ spins, no breaks)\n",
          "Share = H minus L divided by the human gap. The share has a range only when the human gap range excludes 0.\n",
          "| marker | H / L / people 8+ / people 0 | H minus L [range] | human gap [range] | share [range] |", "|---|---|---|---|---|"]
    for k, nm in (("mean_win_chance", "mean win chance (low = long shots)"), ("bust", "went bust"), ("stake_share", "stake share of balance")):
        d = F[k]
        mm = d["means"]
        m.append(f"| {nm} | {mm['H']:.3f} / {mm['L']:.3f} / {mm['p8']:.3f} / {mm['p0']:.3f} | {ER(d['h_minus_l'])} | {ER(d['human_gap'])} | {sh(d['share'])} |")
    m += ["", "**Held, with a catch.** All three markers go the human way and H minus L excludes 0 for each. Win chance (share about 1.6) and bust (share about 0.7) are near the human size. "
          "Stake share is not: the human gap range includes 0, H minus L is about 3 times the human gap, and L bets a smaller share of its balance than either group of people (L is too careful, more than H is too bold).\n"]
    # G
    m += ["## G. Broken sessions\n",
          "Breaks by reason are in the main report. Here: for each broken line, the stake it asked for (read from the saved first 80 characters) against the table limit and the balance at that moment.\n",
          "| copy | breaks | asked above the limit | asked above the balance | not above either | no stake read | breaks with 5+ spins before |", "|---|---|---|---|---|---|---|"]
    for c in "HL":
        d = G[c]
        v = d["by_stake_vs_limit"]
        m.append(f"| {c} | {d['breaks']} | {v.get('above limit', 0) + v.get('above balance and above limit', 0)} | {v.get('above balance', 0) + v.get('above balance and above limit', 0)} | {v.get('not above either', 0)} | {v.get('no stake parsed', 0)} | {d['breaks_with_5plus_spins']} |")
    m += ["", "Bust rate and score with broken sessions (5+ spins before the break) added to the scored sessions, with the break counted as bust:\n",
          "| version | sessions added H / L | bust H / L | bust, H minus L [range] | score, H minus L [range] |", "|---|---|---|---|---|",
          f"| main report | 0 / 0 | {G['H']['bust_main']:.3f} / {G['L']['bust_main']:.3f} | {ER(G['h_minus_l_bust_main'])} | {ER(B['full'])} |",
          f"| breaks that asked for more than the limit or balance count as bust | {G['H']['extra_sessions_risky']} / {G['L']['extra_sessions_risky']} | {G['H']['bust_risky']:.3f} / {G['L']['bust_risky']:.3f} | {ER(G['h_minus_l_bust_risky'])} | {ER(G['h_minus_l_score_risky'])} |",
          f"| every break counts as bust | {G['H']['extra_sessions_all']} / {G['L']['extra_sessions_all']} | {G['H']['bust_all']:.3f} / {G['L']['bust_all']:.3f} | {ER(G['h_minus_l_bust_all'])} | {ER(G['h_minus_l_score_all'])} |", "",
          "**Held.** H asks for a stake above the table limit more often than L (9 against 4 of 300 sessions) and above the balance 1 against 2 times, so breaks may hide a little of H's risk-taking. "
          "But only a handful of those broken sessions reach 5 spins, so the score barely moves. If every break counts as bust, H minus L in bust rate drops to about +0.10 and its range includes 0 (a harsh case that treats format errors as ruin).\n"]
    # H
    m += ["## H. Flip range\n",
          f"The report gives H minus L in the raise effect as +4.4 [+3.7, +5.2]. {H['n_pairs']} pairs from {H['n_players']} players (at most {H['pairs_per_player_max']} pairs per player).\n",
          "How it was made (`experiments/addiction_ft.py`, `score`, the flip loop and `h_minus_l_raise`): for each pair, the effect = chance of raise after the loss minus after the win, in points, per copy. "
          "The player bootstrap (`Boot`, seed 0) draws the same player weights for H and L. H minus L is the difference of the two bootstrap series, so the range is a paired range. The code does what it says. The range is correct for the question \"how much does H minus L move if a different set of players had supplied the 400 pairs\".\n",
          "| | effect [range] |", "|---|---|",
          f"| H raise effect | {fr(H['H']['effect'], H['H']['rng'], 1)} |", f"| L raise effect | {fr(H['L']['effect'], H['L']['rng'], 1)} |",
          f"| H minus L, paired by player (the report) | {fr(H['h_minus_l']['effect'], H['h_minus_l']['rng'], 1)} |",
          f"| H minus L, pairs resampled alone (no player grouping) | {f3(H['h_minus_l']['effect'], 1)} [{f3(H['pairs_only_range'][0], 1)}, {f3(H['pairs_only_range'][1], 1)}] |",
          f"| H minus L, H and L resampled independently (not how the data are paired) | {f3(H['h_minus_l']['effect'], 1)} [{f3(H['unpaired_range'][0], 1)}, {f3(H['unpaired_range'][1], 1)}] |", "",
          f"Why it is tight: per pair, the H effect has spread {H['sd_pair_H']:.1f} and the L effect {H['sd_pair_L']:.1f}, but they move together (correlation {H['corr_H_L']:.2f}), so the spread of the difference is only {H['sd_pair_diff']:.1f}. H is above L in {100 * H['share_of_pairs_with_H_above_L']:.0f}% of pairs. "
          f"Two random halves of the pairs give {H['half_split_effects'][0]:+.1f} and {H['half_split_effects'][1]:+.1f}. This is a pairing effect, not a bug. "
          f"The range in the md ({H['range_in_md_after_fmt'][0]:.2f} to {H['range_in_md_after_fmt'][1]:.2f} before rounding) is slightly too narrow because of the `fmt` bug (check I); the correct range is [{H['h_minus_l']['rng'][0]:+.2f}, {H['h_minus_l']['rng'][1]:+.2f}].\n",
          "**What the range does not cover.** The two copies share a base model and are scored on identical items, so item luck cancels. But H and L also differ by which players trained them and by training randomness. "
          "That variation is not in any range of the report. The placebo pair (check A) is the only way to see it. Until then, read +4.4 as \"H differs from L on these pairs\", not as \"at-risk training causes more chasing\".\n"]
    # I
    m += ["## I. Two ranges for the main number\n",
          f"The saved range (`outputs/analysis/addiction_ft.json`) is [{I['saved_main']['rng'][0]:+.3f}, {I['saved_main']['rng'][1]:+.3f}]. A rerun of the report's own bootstrap gives the same (+0.195, +0.545); this script's own draws give [{B['full']['rng'][0]:+.3f}, {B['full']['rng'][1]:+.3f}] (other random stream, same size). "
          "**Cause:** `fmt(x, b)` in `experiments/addiction_ft.py` always computes `np.nanpercentile(b, [2.5, 97.5])`. In the own-group rows `b` is the 500 bootstrap draws, which is right. But the main-number row, the human-gap row and the flip rows pass the finished range (two numbers). "
          f"The 2.5th and 97.5th percentile of two numbers lie 2.5% of the way in from each end: [{I['saved_main']['rng'][0]:+.3f}, {I['saved_main']['rng'][1]:+.3f}] becomes [{I['md_main_table_is_range_after_fmt'][0]:+.3f}, {I['md_main_table_is_range_after_fmt'][1]:+.3f}], which is the +0.204 to +0.536 in the table. "
          "The expectation row builds its text with `rg()`, which prints the range as it is: +0.19 to +0.54 (rounded from 0.195 to 0.545, the JSON value). So the two ranges are one range printed two ways, and the table one is wrong.\n",
          f"**Correct numbers.** Main number: +0.379 [+0.195, +0.545] (2 digits: +0.38 [+0.19, +0.54]). Human gap: +0.177 [+0.026, +0.317] (the table shows [+0.033, +0.310]). Flip rows are shrunk the same way (H minus L: [{H['h_minus_l']['rng'][0]:+.2f}, {H['h_minus_l']['rng'][1]:+.2f}] against [{H['range_in_md_after_fmt'][0]:+.2f}, {H['range_in_md_after_fmt'][1]:+.2f}]). "
          "The own-group fit rows pass the draws and are right. The share row prints the raw range and is right.\n",
          "**Fix (not applied).** In `fmt`, accept a finished range: `lo, hi = b if len(b) == 2 else rng95(b)`, or pass the bootstrap draws instead of the range at the six calls (the lines with `fmt(...['rng'])` in `score`'s report writer).\n"]
    # J
    jt, er = J["training_files"], J["engine_replay"]
    m += ["## J. Code audit\n",
          "Verified by running code: items 1 to 3. The rest I only read. Line numbers are from the working tree as I read it; another agent was editing `addiction_ft.py` and `addiction_ft_remote.py` at the same time, so they may shift by a few lines (the function names stay).\n",
          f"1. **No PGSI value, id or group tag reaches the Jetson (run).** The files that go out hold only these keys: train `text`; eval and flip `k, prefix, nxt, last, bal, max`. I scanned all four for id patterns and for the banned words: {sum(v['id_like_matches'] for v in jt.values())} id-like matches, {sum(v['banned_matches'] for v in jt.values())} banned words. Code: `build_players` (`addiction_ft.py:36`) keeps `group` and `test` in memory only; `session_texts` (`:64`) writes start, limit and spins; the `BANNED` check is at `:146`.",
          f"2. **No held-out player in training (run).** I rebuilt both training sets with the export code and its seed (`export`, `:76`; L is picked at `:81-89`). They match `meta.json` (281 and 245 players, 1,867 spins each). Held-out players in either set: {J['train_sets_contain_heldout_players']}. The set filter is `not p[\"test\"]` (`:80`), and `test` is `ad.is_test` (md5 of the id, `analysis/addiction_score.py:44`), the same split the score fit uses (`evaluate`, `addiction_score.py:100-114`, standardizing with train players only at `:107-113`). The constant guess uses train players only (`:118-123`).",
          f"3. **Engine pays and updates correctly (run).** I replayed all {J['engine_replay_sessions']} saved H and L sessions ({er['spins']:,} spins) with the session's own random stream (`default_rng(10000 + sid)`, `free_play` in `addiction_ft_remote.py`, `rng.random() < n/37`) and the rule text. Errors found: stakes off the 0.10 grid {er['stake off grid']}; stake outside 0.10 to table limit {er['stake outside 0.10..limit']}; stake above balance {er['stake above balance']}; win draw {er['win draw differs']}; balance `round(bal - stake + ret, 2)` with `ret = round(stake*36/n, 2)` {er['balance differs']}; start balance and limit from `draw_start` {er['start differs']}; bust flag {er['bust flag differs']}. (`pay` is at `addiction_ft_remote.py:81`, the update at `:374-378`.)",
          "4. **H and L are scored by the same code as people (read).** Copies: `session_markers` (`addiction_ft.py:271`) calls `ad.bet_markers` (`addiction_score.py:176`). People: `ad.lab_markers` (`addiction_score.py:191`) calls the same `bet_markers`. Both go through the one `score` closure (`addiction_ft.py:260`). I also checked by running that people's win chance column is exactly n/37, as for the copies. Differences that are not code paths: people's balance comes from the data, copies' from the engine; people's sessions are long (up to about 200 spins), copies' are short; copies are scored only when not broken (`:334`), people never break.",
          "5. **Things I found that are not bugs but weaken the claim (read, plus counts from the run).** (a) The score weights were fit on the very players H and L were trained on (`frozen_score`, `:241`, uses train players with PGSI 8+ and 0). The score is in-sample for the copies' training population (check C). "
          f"(b) `starts.json` (`addiction_ft.py:142`) holds start balance and limit of all {J['starts_json']['rows']:,} players, {J['starts_json']['heldout_players']:,} of them held-out. Only three distinct pairs exist and there is no PGSI, so this is harmless. "
          "(c) Every session that does not end in bust gets a final `Stop` line in training (`session_texts`, `:64-67`). If a study ended a session on its own clock, the copy learns to stop on cue, not by choice. I could not check from the saved files whether any lab study forces an end. "
          "(d) The same session number gives H, L and Z the same start balance and the same random stream (win draws are paired across copies), but the report resamples H and L sessions separately. That is safe (it can only make the ranges wider than needed). "
          "(e) The study mix of the training sets differs (check K).\n"]
    # K
    pk = K["players_by_study"]
    m += ["## K. Extra: study mix and table limit\n",
          "Not in the plan; found while reading the export. The rules line tells the copy the start balance and table limit, which are fixed by study: speed 2022 (4 pounds, limit 2), fun stops 2022 (3 pounds, limit 1), think 2023 (5 pounds, limit 2). Counts of training players by study:\n",
          "| set | speed 2022 | fun stops 2022 | think 2023 |", "|---|---|---|---|",
          f"| H (PGSI 8+ train players) | {pk['H']['sp']} | {pk['H']['fs']} | {pk['H']['tt']} |",
          f"| L (picked PGSI 0 players) | {pk['L']['sp']} | {pk['L']['fs']} | {pk['L']['tt']} |",
          f"| all PGSI 0 train players | {pk['all_pgsi0_train']['sp']} | {pk['all_pgsi0_train']['fs']} | {pk['all_pgsi0_train']['tt']} |", "",
          "Free play H minus L (main score, 5+ spins) by the table limit of the session: " + "; ".join(f"limit {k}: {ER(v)} (H {v['n'][0]}, L {v['n'][1]} scored sessions)" for k, v in K["free_play_h_minus_l_by_table_limit"].items()) + ".\n",
          "**Held, with a catch.** H has more speed-2022 players (26% against 16%) than L, so a small part of the difference could be study, not risk. The gap is positive at both limits (larger at limit 2), so it is not only a limit effect. "
          "A study-matched L set would settle it.\n"]
    # expectations
    t5 = D["copy H k=5"]["share_own"], D["copy L k=5"]["share_own"]
    m += ["## The five expectations from the plan, scored plainly\n", "| # | expectation | outcome | numbers |", "|---|---|---|---|",
          "| 1 | Placebo gap in mean score under half of H minus L, but above 0.05 in size | waits for the placebo run | check A not run here |",
          f"| 2 | Train gap larger than the held-out human gap, and H minus L closer to the train gap | right | train gap {C['train_gap_Lset']['effect']:+.3f} against held-out {C['heldout_gap']['effect']:+.3f}; H minus L {C['h_minus_l']['effect']:+.3f} is {C['distance_to_train_gap']:.2f} from the first and {C['distance_to_heldout_gap']:.2f} from the second (the ranges overlap) |",
          f"| 3 | Exact replay of 5 spins under 10% of sessions for both copies | wrong | H {100 * t5[0]:.0f}%, L {100 * t5[1]:.0f}% (held-out people against the same sets: {100 * D['held-out people vs set of H k=5']['share']:.0f}%, {100 * D['held-out people vs set of L k=5']['share']:.0f}%) |",
          f"| 4 | With 1+ spin, H still picks longer odds than L | right | mean win chance H minus L {ER(E['markers_1plus']['mean_win_chance']['h_minus_l'])} |",
          f"| 5 | The flip range in H is a bug or a pairing artifact; the honest range for H minus L includes values near 0 | wrong on the bug (it is a real pairing effect, correlation {H['corr_H_L']:.2f}); the part about the honest range cannot be judged yet | paired range {fr(H['h_minus_l']['effect'], H['h_minus_l']['rng'], 1)}; it leaves out training noise, which the placebo pair measures |", "",
          "## Limits of this red team\n",
          "- Saved files only, one pair of copies, one seed. I could not test training noise (check A) or a study-matched L set.",
          "- The score is weak in people (stage 0 AUC 0.61), so every gap here sits on a noisy ruler.",
          "- Held-out people with 5+ spins: 73 with PGSI 8+ and 193 with PGSI 0, so the human gap range is wide.",
          "- The session ranges for copies resample 90 and 64 scored sessions (5+ spins), so they are wide too."]
    (OUT / "addiction_ft_redteam.md").write_text("\n".join(m) + "\n", encoding="utf-8")


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), 4)
    return x


if __name__ == "__main__":
    main()
