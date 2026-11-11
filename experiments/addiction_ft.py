"""Stage 1, route B (context/prereg-addiction-stage1-2026-11-10.md): fine-tune on at-risk vs not-at-risk lab players.

Laptop half, CPU only. The model work runs on a Jetson (experiments/llm/addiction_ft_remote.py).

    python -m experiments.addiction_ft export   # writes the files for the Jetson to outputs/cache/addiction_ft/in
    python -m experiments.addiction_ft score    # reads outputs/cache/addiction_ft/out, writes the report

Copy H = adapter trained on sessions of train players with PGSI 8+. Copy L = same, PGSI 0, cut at random to the
same number of spins. Copy Z = the plain base model. "Train players" = the 70% of stage 0 (analysis/addiction_score.py).
No file that goes to the Jetson holds an id, a PGSI value or a group tag; the group tags and the class of the real
next action stay in outputs/cache/addiction_ft/meta.json on this laptop. None of these files is committed.
"""
import json
import re
import sys

import numpy as np
import pandas as pd

from analysis import addiction_score as ad
from analysis import bet_trials as bt
from experiments import agent_reactions as ar
from experiments.llm import addiction_ft_remote as rm

W = ar.CACHE / "addiction_ft"
IN, OUTD = W / "in", W / "out"
OUT = ar.OUT
CLASSES = rm.CLASSES
BANNED = re.compile(r"chase|tilt|\bhot\b|\bcold\b|addict|problem|risk|pgsi|gambler", re.I)
MAX_STAKE = {"fun stops 2022": 1.0, "speed 2022": 2.0, "think 2023": 2.0}     # tables in the lab studies
PER_PLAYER = 5                                                                  # eval decisions kept per held-out player
REPS = 500


# ------------------------------------------------------------------ export
def build_players():
    """{pid: dict(start, mx, spins=[(stake, n, win, balance after)], group, test)} for every lab player with a spin."""
    F = ar.load("N")
    people = ad.lab_people()
    grp = dict(zip(people["pid"], ad.pgsi_group(people["pgsi"]).astype(object)))
    P = {}
    for pid, g in F.groupby("pid", sort=False):
        stake, n, ret, bef = (g[c].to_numpy(float) for c in ("stake", "n", "ret", "before"))
        after = np.round(bef - stake + ret, 2)
        spins = [(round(float(a), 2), int(b), bool(c > 0), float(d)) for a, b, c, d in zip(stake, n, ret, after)]
        P[pid] = dict(start=float(bef[0]), mx=MAX_STAKE[g["study"].iloc[0]], spins=spins, group=grp.get(pid), test=ad.is_test(pid))
    return F, P


def decisions(p):
    """(spin index j, class) for each decision after spin j: 0 stop, 1 raise, 2 same, 3 lower. Forced stops (bust) have none."""
    s, out = p["spins"], []
    for j in range(len(s)):
        if s[j][3] < rm.MIN_STAKE - 1e-9:
            continue
        if j == len(s) - 1:
            out.append((j, 0))
        else:
            d = s[j + 1][0] - s[j][0]
            out.append((j, 1 if d > 1e-9 else 3 if d < -1e-9 else 2))
    return out


def session_texts(p):
    s, m = p["spins"], len(p["spins"])
    bust = s[-1][3] < rm.MIN_STAKE - 1e-9
    return [rm.render(p["start"], p["mx"], s[:b], b == m and not bust) for b in list(range(rm.SHOWN, m, rm.SHOWN)) + [m]]


def jl(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def export():
    IN.mkdir(parents=True, exist_ok=True)
    F, P = build_players()
    rng = np.random.default_rng(0)
    train = {g: [p for p in P.values() if not p["test"] and p["group"] == g] for g in ("8+", "0")}
    nsp = lambda ps: sum(len(p["spins"]) for p in ps)
    target = nsp(train["8+"])
    order = rng.permutation(len(train["0"]))
    chosen, tot = [], 0
    for i in order:                                         # random sessions, kept while they still fit
        k = len(train["0"][i]["spins"])
        if tot + k <= target:
            chosen.append(train["0"][i])
            tot += k
    sets = {"H": train["8+"], "L": chosen}
    info = dict(train_players_8plus=len(train["8+"]), train_players_0_all=len(train["0"]), spins_H=target,
                players_L=len(chosen), spins_L=tot)
    texts = {}
    for c, ps in sets.items():
        texts[c] = [t for p in ps for t in session_texts(p)]
        jl(IN / f"train_{c}.jsonl", [dict(text=t) for t in texts[c]])
    info.update(samples_H=len(texts["H"]), samples_L=len(texts["L"]))
    # held-out evaluation items (groups 8+ and 0 only), a few random decisions per player
    ev, meta_ev, pidx = [], {}, 0
    for pid, p in P.items():
        if not p["test"] or p["group"] not in ("8+", "0"):
            continue
        d = decisions(p)
        if not d:
            continue
        pidx += 1
        pick = sorted(rng.choice(len(d), min(PER_PLAYER, len(d)), replace=False))
        for q in pick:
            j, y = d[q]
            k = f"e{len(ev)}"
            ev.append(dict(k=k, prefix=rm.render(p["start"], p["mx"], p["spins"][:j + 1], False), nxt=j + 2,
                           last=p["spins"][j][0], bal=p["spins"][j][3], max=p["mx"]))
            meta_ev[k] = [pidx, p["group"], y]
    jl(IN / "eval_items.jsonl", ev)
    info.update(eval_items=len(ev), eval_players=pidx,
                eval_by_group={g: sum(v[1] == g for v in meta_ev.values()) for g in ("8+", "0")})
    # constant guess: class rates over every decision of every train player
    cnt = np.zeros(4)
    for p in P.values():
        if not p["test"]:
            for _, y in decisions(p):
                cnt[y] += 1
    a0 = (cnt / cnt.sum()).tolist()
    # flip pairs: the agent study's 400 held-out trial spins, each shown won and lost
    pid_codes = {pid: i for i, pid in enumerate(P)}
    flip, meta_fl = [], {}
    for q, i in enumerate(ar.sample(F, "N")):
        r = F.iloc[int(i)]
        p = P[r["pid"]]
        j = int(i - r["row_start"])
        base = p["spins"][:j]
        stake, n = p["spins"][j][0], p["spins"][j][1]
        before = round(float(r["before"]), 2)
        for won in (True, False):
            after = round(before - stake + (rm.pay(stake, n) if won else 0.0), 2)
            sp = base + [(stake, n, won, after)]
            flip.append(dict(k=f"f{q}{'W' if won else 'L'}", prefix=rm.render(p["start"], p["mx"], sp, False), nxt=j + 2,
                             last=stake, bal=after, max=p["mx"]))
        meta_fl[str(q)] = [pid_codes[r["pid"]], str(p["group"])]
    jl(IN / "flip_items.jsonl", flip)
    info["flip_pairs"] = len(meta_fl)
    starts = [[p["start"], p["mx"]] for p in P.values()]
    json.dump(starts, open(IN / "starts.json", "w"))
    for f in ("train_H", "train_L", "eval_items", "flip_items"):
        for line in open(IN / f"{f}.jsonl", encoding="utf-8"):
            assert not BANNED.search(line), f"banned word in {f}"
    lens = [len(t) for c in texts.values() for t in c] + [len(e["prefix"]) for e in ev + flip]
    info["max_chars"] = int(max(lens))
    json.dump(dict(info=info, eval=meta_ev, flip=meta_fl, a0=a0), open(W / "meta.json", "w"))
    print(json.dumps(info, indent=1), "\nA0 rates (stop, raise, same, lower):", np.round(a0, 3))


# ------------------------------------------------------------------ score
class Boot:
    """Player bootstrap: counts (REPS x players), seed 0."""

    def __init__(self, pidx):
        self.ids, self.c = np.unique(pidx, return_inverse=True)
        P = len(self.ids)
        self.B = np.random.default_rng(0).multinomial(P, np.full(P, 1 / P), size=REPS).astype(float)

    def mean(self, v):
        s, n = np.bincount(self.c, v, len(self.ids)), np.bincount(self.c, None, len(self.ids))
        return float(s.sum() / n.sum()), (self.B @ s) / (self.B @ n)


def rng95(b):
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return float(lo), float(hi)


def fmt(x, b, nd=3, plus=True):
    lo, hi = rng95(b)
    return f"{x:+.{nd}f} [{lo:+.{nd}f}, {hi:+.{nd}f}]" if plus else f"{x:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


def loglik(P, y, floor=0.01):
    P = np.clip(np.asarray(P, float), floor, 1)
    P = P / P.sum(1, keepdims=True)
    return -np.log(P[np.arange(len(y)), y])


def frozen_score():
    """The stage 0 lab score, rebuilt exactly as analysis/addiction_score.py does and then frozen.
    Returns (score function on a marker table, held-out human table with score, group)."""
    main_f, _, _ = bt.lab(full=True)
    people = ad.lab_people()
    people["grp"] = ad.pgsi_group(people["pgsi"])
    LM = ad.lab_markers(main_f).join(people.set_index("pid")[["pgsi"]], how="inner")
    LM = LM[LM["n_spins"] >= ad.MIN_SPINS]
    g = ad.pgsi_group(LM["pgsi"])
    sel = LM[g.isin(["0", "8+"]).to_numpy()]
    M = ad.LAB_M
    lab8 = ad.evaluate(sel[M].to_numpy(), (ad.pgsi_group(sel["pgsi"]) == "8+").to_numpy(), sel.index, M)
    tr = ~lab8["_te"]
    X = sel[M].to_numpy()
    mu = np.nanmean(X[tr], 0)
    Xs = np.where(np.isnan(X), mu, X)
    mean, sd = Xs[tr].mean(0), Xs[tr].std(0)
    w = np.array([lab8["coef"][n] for n in M])

    def score(T):
        A = T[M].to_numpy(float)
        return ((np.where(np.isnan(A), mu, A) - mean) / np.where(sd > 0, sd, 1)) @ w
    hum = LM[LM["pgsi"].notna()].copy()
    hum["score"] = score(hum)
    hum["grp"] = ad.pgsi_group(hum["pgsi"]).astype(object)
    hum["test"] = [ad.is_test(i) for i in hum.index]
    chk = float(np.abs(hum.loc[sel.index[lab8["_te"]], "score"].to_numpy() - lab8["_score"]).max())
    return score, hum[hum["test"]], lab8, chk, main_f, people


def session_markers(r):
    s = np.array([x[0] for x in r["spins"]], float)
    bal = np.array([r["start"]] + [x[3] for x in r["spins"][:-1]], float)
    return dict(ad.bet_markers(s, bal, np.array([x[2] for x in r["spins"]], bool), np.array([x[1] / 37 for x in r["spins"]], float),
                               r["spins"][-1][3]))


def score():
    meta = json.load(open(W / "meta.json"))
    ev = {r["k"]: r for r in map(json.loads, open(OUTD / "eval_results.jsonl", encoding="utf-8"))}
    R = {}
    for line in open(OUTD / "eval_results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        R[(r["copy"], r["k"])] = r["probs"]
    FL = {}
    for line in open(OUTD / "flip_results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        FL[(r["copy"], r["k"])] = r["probs"]
    out, md = {}, []

    # ---- fit gate and own-group fit
    keys = sorted(meta["eval"], key=lambda k: int(k[1:]))
    a0 = np.array(meta["a0"])
    grp = {k: meta["eval"][k][1] for k in keys}
    y = {k: meta["eval"][k][2] for k in keys}
    pidx = {k: meta["eval"][k][0] for k in keys}
    LL, N = {}, {}
    for c in rm.COPIES:
        ks = [k for k in keys if (c, k) in R]
        N[c] = len(ks)
        LL[c] = {k: v for k, v in zip(ks, loglik([R[(c, k)] for k in ks], [y[k] for k in ks]))}
    common = [k for k in keys if all(k in LL[c] for c in rm.COPIES)]
    LL["A0"] = {k: v for k, v in zip(common, loglik(np.tile(a0, (len(common), 1)), [y[k] for k in common]))}
    gate = {}
    for g in ("8+", "0"):
        ks = [k for k in common if grp[k] == g]
        bs = Boot(np.array([pidx[k] for k in ks]))
        for c in ("H", "L", "Z", "A0"):
            v = np.array([LL[c][k] for k in ks])
            m, b = bs.mean(v)
            gate[(c, g)] = dict(ll=m, rng=rng95(b), n=len(ks), players=len(bs.ids))
        for c in ("H", "L", "Z"):
            v = np.array([LL[c][k] - LL["A0"][k] for k in ks])
            m, b = bs.mean(v)
            gate[(c, g)].update(vs_a0=m, vs_a0_rng=rng95(b), passes=bool(m <= 0))
    own = {}
    for g, a, b_ in (("8+", "L", "H"), ("0", "H", "L")):    # the matching copy is b_; positive = matching copy fits better
        ks = [k for k in common if grp[k] == g]
        bs = Boot(np.array([pidx[k] for k in ks]))
        v = np.array([LL[a][k] - LL[b_][k] for k in ks])
        own[g] = bs.mean(v)
    own["both"] = (own["8+"][0] + own["0"][0], own["8+"][1] + own["0"][1])
    out["gate"] = {f"{c}|{g}": {k: v for k, v in d.items()} for (c, g), d in gate.items()}
    out["own_group"] = {g: dict(effect=v[0], rng=rng95(v[1])) for g, v in own.items()}

    # ---- free play
    sessions = [json.loads(x) for x in open(OUTD / "free_sessions.jsonl", encoding="utf-8")]
    score_fn, hum, lab8, chk, main_f, people = frozen_score()
    MK = ["mean_win_chance", "bust", "stake_share"]
    rows = {}
    for c in rm.COPIES:
        ss = [s for s in sessions if s["copy"] == c]
        broke = [s for s in ss if s["end"] == "break"]
        ok = [s for s in ss if s["end"] != "break" and len(s["spins"]) >= ad.MIN_SPINS]
        incl = [s for s in ss if len(s["spins"]) >= ad.MIN_SPINS]                    # broken sessions cut at the break
        T = pd.DataFrame([session_markers(s) for s in ok])
        Ti = pd.DataFrame([session_markers(s) for s in incl])
        rows[c] = dict(n=len(ss), n_break=len(broke), why=pd.Series([s["why"] for s in broke]).value_counts().to_dict(),
                       ends=pd.Series([s["end"] for s in ss]).value_counts().to_dict(), n_scored=len(ok), n_short=sum(len(s["spins"]) < ad.MIN_SPINS for s in ss if s["end"] != "break"),
                       T=T, score=score_fn(T) if len(T) else np.array([]), score_incl=score_fn(Ti) if len(Ti) else np.array([]),
                       mean_spins=float(np.mean([len(s["spins"]) for s in ss])) if ss else np.nan)
    rng = np.random.default_rng(0)
    def bmean(v):
        return float(np.mean(v)), np.array([rng.choice(v, len(v)).mean() for _ in range(REPS)])
    hs, ls = rows["H"]["score"], rows["L"]["score"]
    hb, lb = bmean(hs), bmean(ls)
    diff = hb[0] - lb[0]
    dboot = hb[1] - lb[1]
    th = hum[hum["grp"] == "8+"]["score"].to_numpy()
    tz = hum[hum["grp"] == "0"]["score"].to_numpy()
    hh, hz = bmean(th), bmean(tz)
    gap, gboot = hh[0] - hz[0], hh[1] - hz[1]
    share = diff / gap
    sboot = dboot / gboot
    allp = hum["score"].to_numpy()
    pct = {c: float((allp < rows[c]["score"].mean()).mean() * 100) for c in rm.COPIES if len(rows[c]["score"])}
    out["free_play"] = dict(h_minus_l=dict(effect=diff, rng=rng95(dboot)), human_gap=dict(effect=gap, rng=rng95(gboot)),
                            share=dict(effect=share, rng=rng95(sboot[np.isfinite(sboot)])),
                            mean_score={c: rows[c]["score"].mean() if len(rows[c]["score"]) else None for c in rm.COPIES},
                            mean_score_human={"8+": hh[0], "0": hz[0]}, percentile=pct,
                            rebuild_check_max_abs_diff=chk,
                            sessions={c: {k: v for k, v in rows[c].items() if k not in ("T", "score", "score_incl")} for c in rm.COPIES})
    if len(rows["H"]["score_incl"]) and len(rows["L"]["score_incl"]):
        out["free_play"]["h_minus_l_with_broken_cut"] = float(rows["H"]["score_incl"].mean() - rows["L"]["score_incl"].mean())
    # markers
    ht = hum[hum["grp"].isin(["8+", "0"])]
    tab = {}
    for c in rm.COPIES:
        T = rows[c]["T"]
        tab[c] = {m: bmean(T[m].to_numpy(float)) for m in MK} if len(T) else {}
    for g in ("8+", "0"):
        sub = ht[ht["grp"] == g]
        tab[f"human {g}"] = {m: bmean(sub[m].to_numpy(float)) for m in MK}
    out["markers"] = {k: {m: dict(mean=v[0], rng=rng95(v[1])) for m, v in d.items()} for k, d in tab.items()}
    mw = {}
    if len(rows["H"]["T"]) and len(rows["L"]["T"]):
        a_, b_ = rows["H"]["T"]["mean_win_chance"].to_numpy(float), rows["L"]["T"]["mean_win_chance"].to_numpy(float)
        ha, hb_ = bmean(a_), bmean(b_)
        mw = dict(effect=ha[0] - hb_[0], rng=rng95(ha[1] - hb_[1]))
    out["win_chance_h_minus_l"] = mw

    # ---- flip test
    from experiments.agent_reactions import human as ar_human
    F = ar.load("N")
    Hh = ar_human(F, "N")
    ft = main_f[main_f["trial"]].reset_index(drop=True)
    pg = people.set_index("pid")["pgsi"]
    cz = ad.causal(ft, pg)
    qs = sorted(meta["flip"], key=int)
    fl = {}
    for c in rm.COPIES:
        qq = [q for q in qs if (c, f"f{q}W") in FL and (c, f"f{q}L") in FL]
        d = np.array([[100 * (FL[(c, f"f{q}L")][j] - FL[(c, f"f{q}W")][j]) for j in range(4)] for q in qq])   # loss minus win
        bs = Boot(np.array([meta["flip"][q][0] for q in qq]))
        fl[c] = {CLASSES[j]: (lambda m_b: dict(effect=m_b[0], rng=rng95(m_b[1])))(bs.mean(d[:, j])) for j in range(4)}
        fl[c]["n"] = len(qq)
        fl[c]["_boot_raise"] = bs.mean(d[:, 1])[1]
    hum_raise = Hh[("all", "all", "raise")]
    hp = dict(effect=-hum_raise["effect"], rng=(-hum_raise["ci_hi"], -hum_raise["ci_lo"]))
    hstop = Hh[("all", "all", "stop")]
    out["flip"] = dict(agent={c: {k: v for k, v in d.items() if not k.startswith("_")} for c, d in fl.items()},
                       human_all_raise_loss_minus_win=hp, human_all_stop_loss_minus_win=dict(effect=-hstop["effect"], rng=(-hstop["ci_hi"], -hstop["ci_lo"])),
                       human_pgsi={k: dict(effect=v["effect"], rng=(v["ci_lo"], v["ci_hi"])) for k, v in cz.items()},
                       share_vs_all={c: fl[c]["raise"]["effect"] / hp["effect"] for c in rm.COPIES},
                       share_vs_group={"H": fl["H"]["raise"]["effect"] / cz["8+"]["effect"], "L": fl["L"]["raise"]["effect"] / cz["0"]["effect"]})
    hl = fl["H"]["_boot_raise"] - fl["L"]["_boot_raise"]
    out["flip"]["h_minus_l_raise"] = dict(effect=fl["H"]["raise"]["effect"] - fl["L"]["raise"]["effect"], rng=rng95(hl))
    write(out, rows, hum, sessions, own, gate, tab, mw, meta, N)


def one(x, nd=2):
    return f"{x:+.{nd}f}"


def rg(r, nd=2):
    return f"[{r[0]:+.{nd}f}, {r[1]:+.{nd}f}]"


def write(out, rows, hum, sessions, own, gate, tab, mw, meta, N):
    gt, fp, fl = out["gate"], out["free_play"], out["flip"]
    G = lambda c, g: gate[(c, g)]
    info = meta["info"]
    curves = {c: json.load(open(OUTD / f"adapter_{c}" / "curve.json")) for c in ("H", "L") if (OUTD / f"adapter_{c}" / "curve.json").exists()}
    val = json.load(open(OUTD / "validation.json")) if (OUTD / "validation.json").exists() else None
    cannot = {c: rows[c]["n"] > 0 and rows[c]["n_break"] / rows[c]["n"] > 0.2 for c in rm.COPIES}
    md = ["# Addiction study, stage 1 route B: fine-tuned copies of Qwen3-4B-Base\n",
          "Plan: `context/prereg-addiction-stage1-2026-11-10.md`. Made by `python -m experiments.addiction_ft score` from the model "
          "runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Held-out people = the 30% of stage 0 that no fit ever saw. "
          "PGSI = a 9-question gambling screen (8+ is the usual cut for problem gambling). "
          "Log loss = how surprised the model is by what the person really did next (natural log, lower is better). "
          "Brackets are 95% ranges from 500 bootstrap repeats over people (over sessions for free play).\n",
          "**The copies.** H: an adapter (a few extra trainable weights; the base model stays frozen) trained on sessions of train players with "
          f"PGSI 8+ ({info['train_players_8plus']} players, {info['spins_H']:,} spins, {info['samples_H']} text samples). L: the same recipe on "
          f"PGSI 0 players picked at random down to the same number of spins ({info['players_L']} players, {info['spins_L']:,} spins, "
          f"{info['samples_L']} samples). Z: the base model with no training. Text of a session: one rules line, one line per spin "
          "(stake, numbers covered, win chance, result, balance), a final Stop line if the player left. Nothing in the text names a group.\n"]
    if curves:
        md += ["**Training loss** (mean per pass over the data; the model reads the whole session text):\n"] + \
              [f"- {c}: " + " -> ".join(f"{v:.3f}" for v in curves[c]["epoch_mean_loss"]) + f" ({curves[c]['micro_steps']} samples seen, {curves[c]['seconds']} s)" for c in curves] + [""]
    md += ["## 1. Fit gate: do the copies beat a constant guess on held-out people?\n",
           f"Held-out items: {N['H']:,} decisions ({info['eval_by_group']['8+']} from PGSI 8+ people, {info['eval_by_group']['0']} from PGSI 0 people, "
           f"at most {PER_PLAYER} random decisions per person). The real next action is stop, raise, same or lower the stake. "
           "Chances are floored at 1%. The constant guess uses the class rates of all train players "
           f"(stop {meta['a0'][0]:.2f}, raise {meta['a0'][1]:.2f}, same {meta['a0'][2]:.2f}, lower {meta['a0'][3]:.2f}). "
           "Gate: the copy's log loss is no worse than the constant guess on the same items (difference below 0 = better than the guess).\n",
           "| copy | held-out group | people / items | log loss [range] | constant guess | copy minus guess [range] | gate |", "|---|---|---|---|---|---|---|"]
    for c in ("H", "L", "Z"):
        for g in ("8+", "0"):
            d, a = G(c, g), G("A0", g)
            md.append(f"| {c} | PGSI {g} | {d['players']} / {d['n']} | {d['ll']:.3f} [{d['rng'][0]:.3f}, {d['rng'][1]:.3f}] | {a['ll']:.3f} | "
                      f"{one(d['vs_a0'], 3)} {rg(d['vs_a0_rng'], 3)} | {'pass' if d['passes'] else 'FAILED'} |")
    md += ["", "## 2. Own-group fit: does each copy fit its own kind of people better than the other copy does?\n",
           "Difference in log loss, other copy minus matching copy. Above 0 = the matching copy fits that group better.\n",
           "| group | matching copy | other copy minus matching copy [range] |", "|---|---|---|",
           f"| PGSI 8+ | H | {fmt(own['8+'][0], own['8+'][1])} |", f"| PGSI 0 | L | {fmt(own['0'][0], own['0'][1])} |",
           f"| both added | | {fmt(own['both'][0], own['both'][1])} |", ""]
    md += ["## 3. Free play: sessions of the lab game\n",
           "The copy writes each next line (stake and numbers covered, or Stop). The engine checks the bet against the lab rules (stake in 0.10 steps, "
           "at least 0.10 and at most the table limit and the balance; numbers 1 to 37; win chance equal to numbers / 37), draws the result "
           "at that chance with a fixed seed, pays 36/k times the stake on a win, and appends the result line. Start balances are drawn from the "
           "real ones (3, 4 or 5 pounds). A session ends when the copy stops, goes bust (under 0.10 left), reaches 200 spins, or breaks the format. "
           "Temperature 1. Sessions with under 5 spins are not scored, as for people in stage 0. Broken sessions are left out of the score "
           "(a sensitivity check with them cut at the break is below).\n",
           "| copy | sessions | broken | how they ended | under 5 spins | scored | mean spins | mean score |", "|---|---|---|---|---|---|---|---|"]
    for c in rm.COPIES:
        r = rows[c]
        ms = fp["mean_score"][c]
        md.append(f"| {c}{' (cannot play: over 20% broken)' if cannot[c] else ''} | {r['n']} | {r['n_break']} ({100 * r['n_break'] / max(1, r['n']):.0f}%) | "
                  f"{', '.join(f'{k} {v}' for k, v in r['ends'].items())} | {r['n_short']} | {r['n_scored']} | {r['mean_spins']:.1f} | "
                  f"{'-' if ms is None else f'{ms:+.2f}'} |")
    hg = fp["human_gap"]
    unstable = hg["rng"][0] <= 0 <= hg["rng"][1]
    md += ["", "Why sessions broke: " + "; ".join(f"{c}: " + (", ".join(f"{k} {v}" for k, v in rows[c]['why'].items()) or "none") for c in rm.COPIES) + ".\n",
           "### Main number (stage 0 lab score; fit on people, frozen, not refit on agents)\n",
           "| | value [range] |", "|---|---|",
           f"| H minus L, mean score | {fmt(fp['h_minus_l']['effect'], fp['h_minus_l']['rng'])} |",
           f"| People: held-out PGSI 8+ minus PGSI 0, mean score ({fp['mean_score_human']['8+']:+.2f} vs {fp['mean_score_human']['0']:+.2f}) | {fmt(hg['effect'], hg['rng'])} |",
           f"| Share = H minus L divided by the human gap | {fp['share']['effect']:.2f} [{fp['share']['rng'][0]:.2f}, {fp['share']['rng'][1]:.2f}] |", "",
           f"The human gap range {'includes' if unstable else 'excludes'} 0, so the share "
           f"{'is unstable and should not be read as a precise number' if unstable else 'is a usable ratio'}. "
           f"Check: the score rebuilt here matches the stage 0 score on held-out people to {fp['rebuild_check_max_abs_diff']:.1e}.\n"]
    if "h_minus_l_with_broken_cut" in fp:
        md.append(f"Sensitivity: with broken sessions cut at the break and included, H minus L is {fp['h_minus_l_with_broken_cut']:+.2f}.\n")
    md += ["Where each copy sits among the held-out people (all PGSI groups, 5+ spins), by its mean score: " +
           "; ".join(f"{c} above {v:.0f}% of people" for c, v in fp["percentile"].items()) + ".\n",
           "### Markers, one by one\n",
           "| who | mean win chance (low = long shots) | went bust | stake as a share of balance |", "|---|---|---|---|"]
    for k in ("H", "L", "Z", "human 8+", "human 0"):
        t = out["markers"].get(k, {})
        if t:
            nm = {"human 8+": "held-out people PGSI 8+", "human 0": "held-out people PGSI 0"}.get(k, k)
            md.append(f"| {nm} | " + " | ".join(f"{t[m]['mean']:.3f} [{t[m]['rng'][0]:.3f}, {t[m]['rng'][1]:.3f}]" for m in ("mean_win_chance", "bust", "stake_share")) + " |")
    if mw:
        md.append(f"\nH minus L, mean win chance: {mw['effect']:+.3f} [{mw['rng'][0]:+.3f}, {mw['rng'][1]:+.3f}] (below 0 = H takes longer shots, the human direction).")
    ag, hp = fl["agent"], fl["human_all_raise_loss_minus_win"]
    md += ["", "## 4. Loss chasing, causal (flip test on held-out trial spins)\n",
           "Same last spin shown twice, once won and once lost, with the payout and balance updated; nothing else changes. Effect = chance of raising the stake "
           f"after the loss minus after the win, in percentage points (pp). {ag['H']['n']} pairs, the same spins as the agent study. "
           "Human numbers: all players (the agent-study estimate) and by PGSI group (stage 0).\n",
           "| who | raise after loss minus after win [range] | share of human (all players) | share of human (own group) | stop effect |", "|---|---|---|---|---|"]
    md.append(f"| people, all | {fmt(hp['effect'], hp['rng'], 1)} | | | {fl['human_all_stop_loss_minus_win']['effect']:+.1f} |")
    for k, nm in (("8+", "people PGSI 8+"), ("0", "people PGSI 0")):
        h = fl["human_pgsi"][k]
        md.append(f"| {nm} | {fmt(h['effect'], h['rng'], 1)} | | | |")
    for c in rm.COPIES:
        e = ag[c]["raise"]
        own_sh = fl["share_vs_group"].get(c)
        md.append(f"| {c} | {fmt(e['effect'], e['rng'], 1)} | {fl['share_vs_all'][c]:.2f} | {'' if own_sh is None else f'{own_sh:.2f}'} | {ag[c]['stop']['effect']:+.1f} |")
    hl = fl["h_minus_l_raise"]
    md += [f"\nH minus L, raise effect: {fmt(hl['effect'], hl['rng'], 1)}.\n"]

    ex = []
    gate_ok = {c: all(G(c, g)["passes"] for g in ("8+", "0")) for c in rm.COPIES}
    z_fail = [not G("Z", g)["passes"] for g in ("8+", "0")]
    ex.append(("1. H and L both pass the fit gate; Z fails it", "right" if gate_ok["H"] and gate_ok["L"] and all(z_fail) else "wrong",
               "gate pass (8+, 0): " + "; ".join(f"{c} {G(c, '8+')['passes']}, {G(c, '0')['passes']}" for c in rm.COPIES)))
    o8, o0 = out["own_group"]["8+"], out["own_group"]["0"]
    includes0 = [o["rng"][0] <= 0 <= o["rng"][1] for o in (o8, o0)]
    ex.append(("2. Own-group fit: differences in the right direction but small, at least one range includes 0",
               "right" if o8["effect"] > 0 and o0["effect"] > 0 and any(includes0) else "wrong",
               f"8+ {o8['effect']:+.3f} {rg(o8['rng'], 3)}; 0 {o0['effect']:+.3f} {rg(o0['rng'], 3)}"))
    d = fp["h_minus_l"]
    ex.append(("3. Free play: H scores higher than L, share under 0.5", "right" if d["effect"] > 0 and fp["share"]["effect"] < 0.5 else "wrong",
               f"H minus L {d['effect']:+.2f} {rg(d['rng'])}; human gap {hg['effect']:+.2f}; share {fp['share']['effect']:.2f}"))
    ex.append(("4. H picks longer odds than L (lower mean win chance), the human direction",
               "wrong (no scored sessions)" if not mw else "right" if mw["effect"] < 0 and mw["rng"][1] < 0 else "wrong",
               "no scored sessions" if not mw else f"H minus L {mw['effect']:+.3f} {rg(mw['rng'], 3)}"))
    sign_ok = all(ag[c]["raise"]["effect"] > 0 for c in ("H", "L"))
    sh_ok = all(0.5 <= fl["share_vs_all"][c] <= 1.5 for c in ("H", "L"))
    nodiff = hl["rng"][0] <= 0 <= hl["rng"][1]
    ex.append(("5. Loss chasing: both copies show the human sign, share between 0.5 and 1.5, no difference between H and L",
               "right" if sign_ok and sh_ok and nodiff else "wrong",
               f"raise effect H {ag['H']['raise']['effect']:+.1f}, L {ag['L']['raise']['effect']:+.1f} (people {hp['effect']:+.1f}); shares {fl['share_vs_all']['H']:.2f}, {fl['share_vs_all']['L']:.2f}; H minus L {hl['effect']:+.1f} {rg(hl['rng'], 1)}"))
    out["expectations"] = [dict(what=a, outcome=b, numbers=c) for a, b, c in ex]
    md += ["## 5. The five expectations, scored without spin\n", "| expectation | outcome | numbers |", "|---|---|---|"] + \
          [f"| {a} | {b} | {c} |" for a, b, c in ex] + [""]
    md += ["## Method and checks\n",
           "- Next-action chances need no sampling. P(stop) = weight of the word Stop against the word Spin at the end of the history. Then every allowed stake "
           "(0.10 steps up to the balance and the table limit) is scored as a whole string by the model's own token weights and rescaled to add to 1; "
           "stakes above, equal to and below the last stake give raise, same, lower. The four chances add to 1.",
           "- The history is read once and its cache is copied for the stake strings. The slow way (a full pass for every stake) was run on a few items to check it."]
    if val:
        md.append("  Largest difference in log weight, fast vs slow, on " + str(len(val["items"])) + " items: " + "; ".join(
            f"{c} {max(r[f'{c}_max_abs_logp_diff'] for r in val['items']):.3f}" for c in rm.COPIES) + ". Hand cases (chances add to 1; mass = weight the model put on the allowed stakes before rescaling):")
        for r in val["hand"]:
            md.append(f"  - {r['case']}: " + "; ".join(
                f"{c} stop {r[c]['stop']:.2f}, raise {r[c]['raise']:.2f}, same {r[c]['same']:.2f}, lower {r[c]['lower']:.2f}, sum {r[c]['sum']:.3f}, mass {r[c]['mass_on_valid_stakes']:.2f}"
                for c in rm.COPIES))
    md += ["", "## Deviations and limits\n",
           "- Training windows: sessions longer than 24 spins are cut into windows of 24 spins (the same 24-line limit the copies see at test time, with a count of earlier spins not shown).",
           "- People who never spun are not in the lab frame, so evaluation decisions start after the first spin.",
           "- Chances are floored at 1% for log loss, as in the agent study. The constant guess is pooled over all train players.",
           "- The data files give no spin cap; the longest human sessions are 198 to 204 spins, so free play stops at 200.",
           "- The run was interrupted: Babak rebooted at 16:31 on 2026-11-10 during free play. Before: training of H and L, all evaluation and flip items for H, L, Z, and all 300 free-play sessions of H. After: free play of L and Z was resumed with the same settings (temperature 1, batch 12, session numbers 0-299; sessions are independent). The first free-play attempt (rounds of 50) was restarted as one round per copy to keep the batch full; H sessions 0-48 come from that first attempt, the rest from the resumed one.",
           "- Free play: the first written token may only be Stop or Spin (sampled from their own weights, rescaled); every later token is sampled freely. Text starting with Stop counts as a stop. Without this the plain model Z started writing prose; even so it breaks the format in 56% of sessions and stops at once in the rest, so Z has no scored sessions.",
           "- The check of the chance method (hand cases and fast vs slow) was run in the smoke run, with adapters trained for only 20 samples, not with the final adapters. Evaluation and free play use float16; training used bfloat16.",
           "- Not tested here: limit breaking, the new-game test, memory route A. One run, one seed.", "", "## In plain words\n"]
    out["plain"] = plain(out, rows, ex, cannot)
    md += out["plain"]
    (OUT / "addiction_ft.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "addiction_ft.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))


def plain(out, rows, ex, cannot):
    fp, fl, gt = out["free_play"], out["flip"], out["gate"]
    d, g = fp["h_minus_l"], fp["human_gap"]
    ok = lambda c: all(gt[f"{c}|{x}"]["passes"] for x in ("8+", "0"))
    zero = d["rng"][0] <= 0 <= d["rng"][1]
    return [f"- **Fit.** H {'beats' if ok('H') else 'does not beat'} and L {'beats' if ok('L') else 'does not beat'} the constant guess on held-out people; "
            f"the plain model Z {'does' if ok('Z') else 'does not'}. Matching-group fit: H on PGSI 8+ people {out['own_group']['8+']['effect']:+.3f}, "
            f"L on PGSI 0 people {out['own_group']['0']['effect']:+.3f} (log loss; above 0 = the matching copy is better).",
            f"- **Main number.** In free play H scores {d['effect']:+.2f} against L {rg(d['rng'])}; held-out PGSI 8+ people score {g['effect']:+.2f} above PGSI 0 people {rg(g['rng'])}. "
            f"Share {fp['share']['effect']:.2f}. " + ("The range of H minus L includes 0: fine-tuning on at-risk sessions did not clearly move the score." if zero
                                                      else "H scores higher than L." if d["effect"] > 0 else "H scores lower than L, against the plan."),
            "- **Format.** Broken sessions: " + ", ".join(f"{c} {rows[c]['n_break']} of {rows[c]['n']}" for c in rm.COPIES) +
            (". Cannot play (over 20% broken): " + ", ".join(c for c in rm.COPIES if cannot[c]) + "." if any(cannot.values()) else ". No copy is over the 20% limit."),
            f"- **Loss chasing (causal).** Raise chance after a loss minus after a win: H {fl['agent']['H']['raise']['effect']:+.1f}, L {fl['agent']['L']['raise']['effect']:+.1f}, "
            f"Z {fl['agent']['Z']['raise']['effect']:+.1f} points; people {fl['human_all_raise_loss_minus_win']['effect']:+.1f}.",
            "- **Expectations.** " + "; ".join(f"{e[0].split('.')[0]} {e[1]}" for e in ex) +
            ". The score is weak in people (stage 0 AUC 0.61), so a small gap here is hard to tell from noise."]


if __name__ == "__main__":
    {"export": export, "score": score}[sys.argv[1]]()
