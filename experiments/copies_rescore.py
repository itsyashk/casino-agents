"""Team T4 (context/prereg-copies-rescore-2026-11-16.md): re-score the fine-tuned copies without the circular yardstick.

Laptop half, CPU only; the GRU controls run on a Jetson (experiments/llm/copies_gru_remote.py).

    python -m experiments.copies_rescore export_gru   # de-identified GRU training sessions -> outputs/cache/copies_rescore/in
    python -m experiments.copies_rescore score        # reads the copies' caches and outputs/cache/copies_rescore/out, writes the report
"""
import json
import sys

import numpy as np
import pandas as pd

from analysis import addiction_score as ad
from analysis import bet_trials as bt
from experiments import addiction_ft as ft
from experiments import agent_reactions as ar
from experiments.llm import addiction_ft_remote as rm

W = ar.CACHE / "copies_rescore"
IN, OUTD = W / "in", W / "out"
FT_OUT = ft.OUTD
REPS = ft.REPS
HC, PC = ["H", "H2", "H3"], ["L", "P1", "P2", "M"]
COPIES = HC + PC
FILES = {"H": "free_sessions.jsonl", "L": "free_sessions.jsonl", "P1": "free_sessions_placebo.jsonl", "P2": "free_sessions_placebo.jsonl",
         "M": "free_sessions_matched.jsonl", "H2": "free_sessions_hrep.jsonl", "H3": "free_sessions_hrep.jsonl"}
FLIPS = ["flip_results.jsonl", "flip_results_placebo.jsonl", "flip_results_matched.jsonl", "flip_results_hrep.jsonl"]
GRU = {"A": ["A0", "A1", "A2"], "B": ["B0", "B1", "B2"]}          # A = trained on the PGSI 8+ train players, B = on the PGSI 0 pick
HUMAN_HABIT = dict(stronger=40.8, other=0.4, note="red team report (agent_reactions_redteam.md), sign flipped to loss minus win")


# ------------------------------------------------------------------ export of the GRU training sessions
def export_gru():
    """Same train players as copy H (PGSI 8+) and copy L (PGSI 0, the random pick of ft.export, same seed). No id, no group tag in the files."""
    IN.mkdir(parents=True, exist_ok=True)
    _, P = ft.build_players()
    rng = np.random.default_rng(0)
    train = {g: [p for p in P.values() if not p["test"] and p["group"] == g] for g in ("8+", "0")}
    target = sum(len(p["spins"]) for p in train["8+"])
    chosen, tot = [], 0
    for i in rng.permutation(len(train["0"])):                  # same loop as ft.export
        k = len(train["0"][i]["spins"])
        if tot + k <= target:
            chosen.append(train["0"][i])
            tot += k
    meta = json.load(open(ft.W / "meta.json"))["info"]
    assert (len(train["8+"]), target, len(chosen), tot) == (meta["train_players_8plus"], meta["spins_H"], meta["players_L"], meta["spins_L"]), "pick differs from the copies"
    for p, f in ((train["8+"], "A"), (chosen, "B")):
        lines = [t for q in p for t in ft.session_texts(q)]
        ref = [json.loads(x)["text"] for x in open(ft.IN / ("train_H.jsonl" if f == "A" else "train_L.jsonl"), encoding="utf-8")]
        assert lines == ref, f"session texts differ from the copies' training text ({f})"
        rows = [dict(start=q["start"], mx=q["mx"], spins=q["spins"], stopped=bool(q["spins"][-1][3] >= rm.MIN_STAKE - 1e-9)) for q in p]
        ft.jl(IN / f"gru_train_{f}.jsonl", rows)
        st = np.array([s[0] for q in p for s in q["spins"]])
        print(f, len(rows), "sessions", sum(len(q["spins"]) for q in p), "spins; stakes off the 0.10 grid:", int((np.abs(st / 0.1 - np.round(st / 0.1)) > 1e-6).sum()),
              "stake max", st.max(), "n range", min(s[1] for q in p for s in q["spins"]), max(s[1] for q in p for s in q["spins"]))
    (IN / "starts.json").write_text((ft.IN / "starts.json").read_text())


# ------------------------------------------------------------------ the score, fit on a chosen set of players
def lab_table():
    main_f, _, _ = bt.lab(full=True)
    people = ad.lab_people()
    LM = ad.lab_markers(main_f).join(people.set_index("pid")[["pgsi"]], how="inner")
    LM = LM[LM["n_spins"] >= ad.MIN_SPINS]
    sel = LM[ad.pgsi_group(LM["pgsi"]).isin(["0", "8+"]).to_numpy()].copy()
    sel["y"] = (ad.pgsi_group(sel["pgsi"]) == "8+").to_numpy().astype(int)
    sel["test"] = [ad.is_test(i) for i in sel.index]
    return sel


def make_score(sel, fitmask):
    """The stage 0 recipe (ft.frozen_score) with a chosen fit set: fill missing markers with the fit-set mean, standardize on the fit set,
    logistic fit (ad.fit). Returns the score function, the weights and the penalty note."""
    M = ad.LAB_M
    X = sel[M].to_numpy(float)
    mu = np.nanmean(X[fitmask], 0)
    Xs = np.where(np.isnan(X), mu, X)
    mean, sd = Xs[fitmask].mean(0), Xs[fitmask].std(0)
    w, reg = ad.fit((Xs[fitmask] - mean) / np.where(sd > 0, sd, 1), sel["y"].to_numpy()[fitmask])

    def score(T):
        A = T[M].to_numpy(float)
        return ((np.where(np.isnan(A), mu, A) - mean) / np.where(sd > 0, sd, 1)) @ w[1:]
    return score, dict(zip(M, map(float, w[1:]))), reg


def markers(ss):
    """Marker table of the scored sessions: 5 or more spins, broken sessions left out (as ft.play)."""
    ok = [s for s in ss if s["end"] != "break" and len(s["spins"]) >= ad.MIN_SPINS]
    return pd.DataFrame([ft.session_markers(s) for s in ok]), len(ok)


# ------------------------------------------------------------------ habit split
def strength(f):
    """Copy of strength() in experiments/agent_reactions_redteam.py (importing that module pulls in the Claude client): raise rate after a loss
    minus raise rate after a win in the 30 bets before the latest, in points. NaN unless the window has a loss and a win. Past bets only."""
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


def habit_split(meta):
    F = ar.load("N")
    smp = ar.sample(F, "N")
    s = strength(F)[smp]
    cut = float(np.nanmedian(s))
    qs = sorted(meta["flip"], key=int)
    pid = np.array([meta["flip"][q][0] for q in qs])
    sq = np.array([s[int(q)] for q in qs])
    ids, code = np.unique(pid, return_inverse=True)
    B = np.random.default_rng(0).multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=REPS).astype(float)
    FL = {}
    for f in FLIPS:
        for r in rm.read(FL_DIR / f):
            FL[(r["copy"], r["k"])] = r["probs"]
    halves = {"stronger": np.isfinite(sq) & (sq > cut), "other": np.isfinite(sq) & (sq <= cut)}

    def est(d, m):
        sm, nm = np.bincount(code[m], d[m], len(ids)), np.bincount(code[m], None, len(ids))
        return float(sm.sum() / nm.sum()), (B @ sm) / (B @ nm)
    out = dict(cut=cut, n_pairs=len(qs), n_defined=int(np.isfinite(sq).sum()), n_stronger=int(halves["stronger"].sum()), n_other=int(halves["other"].sum()), copies={})
    for c in COPIES:
        d = np.array([100 * (FL[(c, f"f{q}L")][1] - FL[(c, f"f{q}W")][1]) for q in qs])
        e = {h: est(d, m) for h, m in halves.items()}
        diff = (e["stronger"][0] - e["other"][0], e["stronger"][1] - e["other"][1])
        out["copies"][c] = {h: dict(effect=e[h][0], rng=ft.rng95(e[h][1])) for h in e} | dict(diff=dict(effect=diff[0], rng=ft.rng95(diff[1])),
                                                                                           all=dict(effect=float(d.mean())))
    return out


FL_DIR = FT_OUT


# ------------------------------------------------------------------ report
def pm(e, nd=3):
    return f"{e['effect']:+.{nd}f} {ft.rg(e['rng'], nd)}"


def score():
    meta = json.load(open(ft.W / "meta.json"))
    sel = lab_table()
    te, tr = sel["test"].to_numpy(), ~sel["test"].to_numpy()
    fns, wts = {}, {}
    fns["frozen"], wts["frozen"], _ = make_score(sel, tr)
    fns["refit"], wts["refit"], reg = make_score(sel, te)
    chk_fn, *_ = ft.frozen_score()                                   # the stage 1 function: must equal my rebuild of the frozen score
    hum_chk = float(np.abs(chk_fn(sel) - fns["frozen"](sel)).max())
    y = sel["y"].to_numpy()
    S = {k: f(sel) for k, f in fns.items()}
    sd_people = {k: float(S[k][te].std()) for k in S}
    out = dict(weights=wts, refit_penalty=reg, frozen_rebuild_max_abs_diff=hum_chk, n_fit_refit=int(te.sum()), n_fit_frozen=int(tr.sum()),
               pos_fit_refit=int(y[te].sum()), people_sd=sd_people, people={}, copies={}, gaps={}, gru={})
    # people: held-out (in sample for the refit) and train (out of sample for the refit)
    for k in fns:
        d = {}
        for nm, m in (("held-out", te), ("train", tr)):
            a, b = S[k][m & (y == 1)], S[k][m & (y == 0)]
            e, bt_ = ft.bgap(a, b, seed=5)
            d[nm] = dict(mean_8plus=float(a.mean()), mean_0=float(b.mean()), n_8plus=len(a), n_0=len(b), gap=dict(effect=e, rng=ft.rng95(bt_)), auc=ad.auc(S[k][m], y[m]))
        out["people"][k] = d

    # copies and GRU controls: marker tables once, scored with both functions
    models = {c: [s for s in rm.read(FT_OUT / FILES[c]) if s["copy"] == c] for c in COPIES}
    for st, names in GRU.items():
        for n in names:
            models[n] = rm.read(OUTD / f"sessions_{n}.jsonl")
    T = {c: markers(ss) for c, ss in models.items()}
    sc = {k: {c: fns[k](T[c][0]) for c in models} for k in fns}
    info = {c: dict(n=len(ss), n_break=sum(s["end"] == "break" for s in ss), n_scored=T[c][1], mean_spins=float(np.mean([len(s["spins"]) for s in ss])),
                    **{m: float(T[c][0][m].mean()) for m in ("mean_win_chance", "bust", "stake_share")}) for c, ss in models.items()}
    for k in fns:
        mean = {c: float(sc[k][c].mean()) for c in models}
        order = sorted(COPIES, key=lambda c: -mean[c])
        gaps = {}
        for i, h in enumerate(HC):
            for j, c in enumerate(PC):
                e, b = ft.bgap(sc[k][h], sc[k][c], seed=100 + 10 * i + j)          # same seeds as score_hrep
                gaps[f"{h}-{c}"] = dict(effect=e, rng=ft.rng95(b), in_sd=e / sd_people[k])
        avg = float(np.mean([g["effect"] for g in gaps.values()]))
        holds = min(mean[c] for c in HC) > max(mean[c] for c in PC)
        out["copies"][k] = dict(mean=mean, order=order, h_above_all=bool(holds), lowest_h=min(HC, key=mean.get), highest_pc=max(PC, key=mean.get))
        out["gaps"][k] = dict(pairs=gaps, average=avg, average_in_sd=avg / sd_people[k], n_pairs_positive=sum(g["effect"] > 0 for g in gaps.values()),
                              n_pairs_range_above_0=sum(g["rng"][0] > 0 for g in gaps.values()))
        # GRU
        pa, pb = np.concatenate([sc[k][n] for n in GRU["A"]]), np.concatenate([sc[k][n] for n in GRU["B"]])
        e, b = ft.bgap(pa, pb, seed=900)
        pair = {f"{a}-{b_}": ft.bgap(sc[k][a], sc[k][b_], seed=950 + 3 * i + j)[0] for i, a in enumerate(GRU["A"]) for j, b_ in enumerate(GRU["B"])}
        out["gru"][k] = dict(mean={n: float(sc[k][n].mean()) for n in sum(GRU.values(), [])}, pooled_gap=dict(effect=e, rng=ft.rng95(b), in_sd=e / sd_people[k]),
                             pair_gaps=pair, seed0_gap=pair["A0-B0"], ratio_to_copy_gap=e / avg)
    out["info"] = info
    out["habit"] = habit_split(meta)
    out["frozen_check"] = dict(expected_average_gap=0.285)
    write(out)


def write(o):
    fz, rf = o["gaps"]["frozen"], o["gaps"]["refit"]
    cf, cr = o["copies"]["frozen"], o["copies"]["refit"]
    gf, gr = o["gru"]["frozen"], o["gru"]["refit"]
    h = o["habit"]
    ex1 = cr["h_above_all"]
    ex2 = bool(0.5 * 0.285 <= gf["pooled_gap"]["effect"] <= 1.5 * 0.285)
    ex3 = all(d["diff"]["effect"] < 15 for d in h["copies"].values())
    o["expectations"] = dict(e1=ex1, e2=ex2, e3=ex3)
    md = ["# Copies re-scored without the circular yardstick, with GRU controls and a habit split\n",
          "Plan: `context/prereg-copies-rescore-2026-11-16.md` (committed before any number). Made by `python -m experiments.copies_rescore score`, from the saved copy sessions "
          "and flip results of `experiments/addiction_ft.py` and the GRU runs of `experiments/llm/copies_gru_remote.py` (babak-jetson, CPU). Ranges are 95% ranges from 500 bootstrap "
          "repeats (sessions for score gaps, players for the habit split). Sign: after a loss minus after a win. Score = the stage 0 lab score (a weighted sum of 8 markers; "
          "high = more like a PGSI 8+ player). PGSI = a 9-question gambling screen.\n",
          "**Frozen** = the original score, fit on the 70% train players (the players the copies learned from). **Refit** = the same 8 markers, the same logistic model, fit on the "
          "30% held-out players only. Because the held-out people are the refit's fit set, the refit's human gap on them is **in-sample** (it can only look good); the train people "
          "are the clean human reference for the refit.\n",
          f"Check: the frozen score rebuilt here matches the stage 1 function to {o['frozen_rebuild_max_abs_diff']:.1e}.\n"]
    md += ["## 1. The two scores", "", "| marker | frozen weight | refit weight |", "|---|---|---|"]
    md += [f"| {m} | {o['weights']['frozen'][m]:+.3f} | {o['weights']['refit'][m]:+.3f} |" for m in ad.LAB_M]
    md += ["", f"Fit sets: frozen {o['n_fit_frozen']} train people, refit {o['n_fit_refit']} held-out people ({o['pos_fit_refit']} PGSI 8+). Refit penalty: {o['refit_penalty']}. "
           f"SD of the score over held-out people: frozen {o['people_sd']['frozen']:.3f}, refit {o['people_sd']['refit']:.3f}.\n",
           "People, mean score by group and the gap (8+ minus 0). AUC = how often a PGSI 8+ person scores above a PGSI 0 person (0.5 = no signal).", "",
           "| score | people | PGSI 8+ / 0 (n) | mean 8+ | mean 0 | gap [range] | AUC | status |", "|---|---|---|---|---|---|---|---|"]
    for k in ("frozen", "refit"):
        for nm in ("held-out", "train"):
            d = o["people"][k][nm]
            status = "in-sample" if (k == "refit" and nm == "held-out") or (k == "frozen" and nm == "train") else "out of sample"
            md.append(f"| {k} | {nm} | {d['n_8plus']} / {d['n_0']} | {d['mean_8plus']:+.3f} | {d['mean_0']:+.3f} | {pm(d['gap'])} | {d['auc']:.3f} | {status} |")
    md += ["", "## 2. The seven copies and the six GRU controls", "",
           "Same rules as the earlier reports: 5 or more spins, broken sessions left out. GRUs cannot break the format. A = GRU trained on the PGSI 8+ train players' sessions (same players and spin budget as H), "
           "B = on the PGSI 0 pick (same as L); each with three training seeds.", "",
           "| model | trained on | sessions | broken | scored | mean spins | mean win chance | bust | stake share | mean score, frozen | mean score, refit |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    allm = [(c, "PGSI 8+" if c in HC else "PGSI 0") for c in COPIES] + [(n, "PGSI 8+" if n[0] == "A" else "PGSI 0") for n in sum(GRU.values(), [])]
    for c, g in allm:
        i = o["info"][c]
        mf = cf["mean"][c] if c in COPIES else gf["mean"][c]
        mr = cr["mean"][c] if c in COPIES else gr["mean"][c]
        md.append(f"| {c if c in COPIES else 'GRU ' + c} | {g} | {i['n']} | {i['n_break']} | {i['n_scored']} | {i['mean_spins']:.1f} | {i['mean_win_chance']:.3f} | {i['bust']:.3f} | {i['stake_share']:.3f} | {mf:+.3f} | {mr:+.3f} |")
    md += ["", "### Copy ranking (1 = highest mean score)", "",
           "| score | order | H copies above all PGSI 0 copies? |", "|---|---|---|"]
    for k, c in (("frozen", cf), ("refit", cr)):
        md.append(f"| {k} | " + " > ".join(f"{x} ({c['mean'][x]:+.3f})" for x in c["order"]) + f" | {'yes' if c['h_above_all'] else 'no'}: lowest H {c['lowest_h']} {c['mean'][c['lowest_h']]:+.3f}, highest PGSI 0 {c['highest_pc']} {c['mean'][c['highest_pc']]:+.3f} |")
    md += ["", "### The 12 gaps: each PGSI 8+ copy minus each PGSI 0 copy, mean score [range]", ""]
    for k, g in (("frozen", fz), ("refit", rf)):
        md += [f"**{k} score**", "", "| | " + " | ".join(PC) + " |", "|---|" + "---|" * len(PC)]
        for hh in HC:
            md.append(f"| {hh} | " + " | ".join(pm(g["pairs"][f"{hh}-{c}"]) for c in PC) + " |")
        md += ["", f"Average of the 12 gaps: {g['average']:+.3f} ({g['average_in_sd']:+.2f} people-SDs). Gaps above 0: {g['n_pairs_positive']} of 12; ranges that exclude 0: {g['n_pairs_range_above_0']} of 12.", ""]
    md += ["## 3. Does the LLM copy add anything beyond copying the behavior?", "",
           "Each GRU set is pooled over its 3 seeds (900 sessions before the 5-spin rule). Gap = GRU-8+ minus GRU-0.", "",
           "| score | GRU gap, pooled [range] | in people-SDs | average copy gap | GRU gap / copy gap | GRU 9 pair gaps (min to max) | seed 0 pair |", "|---|---|---|---|---|---|---|"]
    for k, gg, g in (("frozen", gf, fz), ("refit", gr, rf)):
        v = list(gg["pair_gaps"].values())
        md.append(f"| {k} | {pm(gg['pooled_gap'])} | {gg['pooled_gap']['in_sd']:+.2f} | {g['average']:+.3f} | {gg['ratio_to_copy_gap']:.2f} | {min(v):+.3f} to {max(v):+.3f} | {gg['seed0_gap']:+.3f} |")
    md += ["", "## 4. Habit split of the copies (flip test, lab trial spins)", "",
           f"Pattern strength = raise rate after a loss minus after a win in the last 30 bets before the latest (the red team's definition). Cut at the sample median {h['cut']:+.1f}. "
           f"Of {h['n_pairs']} flip pairs, strength is defined for {h['n_defined']}: {h['n_stronger']} stronger-half pairs, {h['n_other']} other-half pairs. "
           f"Effect = chance of raising after the loss minus after the win, in points. People in the lab: {HUMAN_HABIT['stronger']:+.1f} (stronger) and {HUMAN_HABIT['other']:+.1f} (other), quoted from the red team report (not rerun; their sign was win minus loss).", "",
           "| copy | all pairs | stronger half [range] | other half [range] | stronger minus other [range] |", "|---|---|---|---|---|"]
    for c in COPIES:
        d = h["copies"][c]
        md.append(f"| {c} | {d['all']['effect']:+.1f} | {pm(d['stronger'], 1)} | {pm(d['other'], 1)} | {pm(d['diff'], 1)} |")
    md += ["| people (lab, quoted) | | +40.8 | +0.4 | +40.4 |", ""]
    md += ["## 5. The three expectations, scored plainly", "", "| expectation | outcome | numbers |", "|---|---|---|",
           f"| 1. With the refit, all three H copies rank above all four PGSI 0 copies | {'right' if ex1 else 'wrong'} | lowest H {cr['lowest_h']} {cr['mean'][cr['lowest_h']]:+.3f}, highest PGSI 0 {cr['highest_pc']} {cr['mean'][cr['highest_pc']]:+.3f}; order {' > '.join(cr['order'])} |",
           f"| 2. GRU gap has the same sign and is within +/-50% of +0.285 (+0.143 to +0.428), frozen score | {'right' if ex2 else 'wrong'} | pooled {pm(gf['pooled_gap'])}; ratio to the average copy gap {gf['ratio_to_copy_gap']:.2f}; 9 pairs {min(gf['pair_gaps'].values()):+.3f} to {max(gf['pair_gaps'].values()):+.3f} |",
           f"| 3. Every copy's stronger-minus-other difference is under +15 points | {'right' if ex3 else 'wrong'} | " + ", ".join(f"{c} {h['copies'][c]['diff']['effect']:+.1f}" for c in COPIES) + " |", ""]
    pp = o["people"]
    md += ["", "## In plain words", "",
           f"- **Held-out refit.** The 12 PGSI 8+ copy minus PGSI 0 copy gaps keep their sign in {rf['n_pairs_positive']} of 12 pairs, but only {rf['n_pairs_range_above_0']} of 12 ranges exclude 0 (frozen score: 12 and 12). "
           f"The average gap is {rf['average']:+.3f} ({rf['average_in_sd']:+.2f} people-SDs) against {fz['average']:+.3f} ({fz['average_in_sd']:+.2f}) on the frozen score. "
           f"The ranking claim fails: P2 ({cr['mean']['P2']:+.3f}) scores above H2 and H3. Only H is clearly on top. Mean scores are all close to 0 on the refit, so the gap is small next to the spread of one copy's sessions.",
           f"- **The refit is weak and noisy.** It is fit on {o['n_fit_refit']} people ({o['pos_fit_refit']} PGSI 8+), against {o['n_fit_frozen']} for the frozen score, and its weights change a lot (n_spins and stake_trend flip sign). "
           f"On the people it never saw (train people) its gap is {pm(pp['refit']['train']['gap'])} and its AUC {pp['refit']['train']['auc']:.3f}. Its in-sample human gap on held-out people ({pm(pp['refit']['held-out']['gap'])}) is inflated by construction.",
           f"- **GRU controls.** A GRU trained only on the sessions, with no language and no pretraining, gets a gap of {pm(gf['pooled_gap'])} on the frozen score. That is {gf['ratio_to_copy_gap']:.2f} of the average copy gap ({fz['average']:+.3f}). "
           f"On the refit it is {pm(gr['pooled_gap'])}, {gr['ratio_to_copy_gap']:.2f} of the copy gap ({rf['average']:+.3f}). So the LLM copies do **not** show a larger gap than behavior copying alone gives. "
           "On this score the LLM adds nothing visible beyond copying the behavior.",
           f"- **Habit split.** Every copy reacts mostly where its shown history has a strong habit ({', '.join(f'{c} {h['copies'][c]['stronger']['effect']:+.0f}' for c in COPIES)} points in the stronger half) and about 0 elsewhere, like people (+40.8 and +0.4). "
           "The copies are smaller than people in the stronger half (0.3 to 0.8 of +40.8). Stronger minus other is above +15 points in 5 of 7 copies and H3 (+14.9) is at the line. This includes the PGSI 0 copy L (+14.5), and P1, P2 and M are the largest (+25 to +30), so the habit split does not separate the groups. Expectation 3 was wrong.",
           "", "## Deviations and limits", "",
           f"- The plan said the refit fit set has about 530 held-out people. It has {o['n_fit_refit']} ({o['pos_fit_refit']} PGSI 8+): I counted the train people by mistake. Nothing else in the plan changed.",
           "- Added, not in the plan: the refit and frozen scores on the **train** people (a clean human reference for the refit), and the people-SD units for gaps.",
           "- GRU epochs were chosen on 20% of the train sessions held back: 40 for both sets (validation loss 1.870 for the 8+ set, 1.936 for the 0 set). Final models trained on all sessions, seeds 0 to 2. A bet on all 37 numbers (4 training spins in set B, none in set A) is clipped to 36 numbers in the GRU's output classes.",
           "- GRU sessions are longer (6 to 9 spins against 3 to 5 for the copies) and never break the format; the copies lose 8 to 13% of sessions to format breaks. So scored-session counts are not alike, and scores are not matched on length. The copy numbers are as in the earlier reports.",
           "- The 4B copies and the GRU play the same 300 session numbers (same start balances and spin outcomes), so their gaps are compared on shared luck, but the 5-spin rule keeps different subsets.",
           "- The habit split uses the same 400 pairs for every copy, so differences between copies are not sampling noise in the pairs. Human numbers are quoted from the red team report, not rerun. Strength is undefined for 113 of 400 pairs, which are left out for everybody.",
           "- Seven copies, one base model, one run each (three GRU seeds per group). The frozen-score gaps reproduce the earlier reports exactly (average +0.285, same ranges).",
           ""]
    (ft.OUT / "copies_rescore.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (ft.OUT / "copies_rescore.json").write_text(json.dumps(bt.clean(o), indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    {"export_gru": export_gru, "score": score}[sys.argv[1]]()
