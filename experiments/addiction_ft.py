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
        P[pid] = dict(start=float(bef[0]), mx=MAX_STAKE[g["study"].iloc[0]], spins=spins, group=grp.get(pid), test=ad.is_test(pid), study=g["study"].iloc[0])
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


def export_placebo():
    """Placebo pair (redteam plan, check A): two random halves of the PGSI 0 train players, no overlap (seed 1),
    each cut at random to the same number of spins as H and L (1,867) or the most both halves can reach."""
    F, P = build_players()
    zero = [p for p in P.values() if not p["test"] and p["group"] == "0"]
    rng = np.random.default_rng(1)
    order = rng.permutation(len(zero))
    halves = [[zero[i] for i in order[:len(zero) // 2]], [zero[i] for i in order[len(zero) // 2:]]]
    cut_orders = [rng.permutation(len(h)) for h in halves]

    def cut(h, o, target):
        chosen, tot = [], 0
        for i in o:                                         # random sessions, kept while they still fit (as for L)
            k = len(h[i]["spins"])
            if tot + k <= target:
                chosen.append(h[i])
                tot += k
        return chosen, tot
    target = 1867
    got = [cut(h, o, target)[1] for h, o in zip(halves, cut_orders)]
    if min(got) < target:
        target = min(got)
    sets = [cut(h, o, target) for h, o in zip(halves, cut_orders)]
    info = dict(half_players=[len(h) for h in halves], half_spins=[sum(len(p["spins"]) for p in h) for h in halves],
                target_spins=target, players=[len(s[0]) for s in sets], spins=[s[1] for s in sets])
    for name, (ps, _) in zip(("P1", "P2"), sets):
        texts = [t for p in ps for t in session_texts(p)]
        jl(IN / f"train_{name}.jsonl", [dict(text=t) for t in texts])
        info[f"samples_{name}"] = len(texts)
        for line in open(IN / f"train_{name}.jsonl", encoding="utf-8"):
            assert not BANNED.search(line), "banned word in " + name
    json.dump(dict(info=info), open(W / "meta_placebo.json", "w"))
    print(json.dumps(info, indent=1))


def export_matched():
    """Study-matched control M (context/prereg-addiction-stage1-matched-2026-11-11.md): PGSI 0 train players, picked at random
    (seed 2) per study, kept while the study's spin count stays at or under H's count for that study. No top-up across studies."""
    F, P = build_players()
    train = lambda g: [p for p in P.values() if not p["test"] and p["group"] == g]
    nsp = lambda ps: sum(len(p["spins"]) for p in ps)
    studies = sorted({p["study"] for p in P.values()})
    h = train("8+")
    rng0 = np.random.default_rng(0)                         # replay the stage 1 pick of L (export(), seed 0, first draw)
    z = train("0")
    l_set, tot = [], 0
    for i in rng0.permutation(len(z)):
        k = len(z[i]["spins"])
        if tot + k <= nsp(h):
            l_set.append(z[i])
            tot += k
    rng = np.random.default_rng(2)
    m_set = []
    for st in studies:
        goal = nsp([p for p in h if p["study"] == st])
        pool = [p for p in z if p["study"] == st]
        got = 0
        for i in rng.permutation(len(pool)):
            k = len(pool[i]["spins"])
            if got + k <= goal:
                m_set.append(pool[i])
                got += k
    mix = lambda ps: {st: dict(players=sum(p["study"] == st for p in ps), spins=nsp([p for p in ps if p["study"] == st])) for st in studies}
    info = dict(H=mix(h), L=mix(l_set), M=mix(m_set), pool_pgsi0_train=mix(z),
                shortfall={st: mix(h)[st]["spins"] - mix(m_set)[st]["spins"] for st in studies}, total_spins_M=nsp(m_set), total_spins_H=nsp(h))
    assert mix(l_set) and nsp(l_set) == 1867, "replay of L does not match stage 1"
    texts = [t for p in m_set for t in session_texts(p)]
    jl(IN / "train_M.jsonl", [dict(text=t) for t in texts])
    for line in open(IN / "train_M.jsonl", encoding="utf-8"):
        assert not BANNED.search(line), "banned word in train_M"
    info["samples_M"] = len(texts)
    json.dump(dict(info=info), open(W / "meta_matched.json", "w"))
    print(json.dumps(info, indent=1))


def export_temp():
    """Temperature ablation: 600 random next-action decisions from PGSI 8+ train players (fit_H) and 600 from PGSI 0 train
    players (fit_L), seed 3. Same item format as the eval items, plus the class of the real next action (y) so the Jetson can
    fit the temperature. No id, group tag or PGSI value in the files."""
    F, P = build_players()
    rng = np.random.default_rng(3)
    info = {}
    for c, g in (("H", "8+"), ("L", "0")):
        pool = [(p, j, y) for p in P.values() if not p["test"] and p["group"] == g for j, y in decisions(p)]
        pick = sorted(rng.choice(len(pool), 600, replace=False))
        items = []
        for q, i in enumerate(pick):
            p, j, y = pool[i]
            items.append(dict(k=f"f{c}{q}", prefix=rm.render(p["start"], p["mx"], p["spins"][:j + 1], False), nxt=j + 2,
                              last=p["spins"][j][0], bal=p["spins"][j][3], max=p["mx"], y=int(y)))
        jl(IN / f"fit_{c}.jsonl", items)
        for line in open(IN / f"fit_{c}.jsonl", encoding="utf-8"):
            assert not BANNED.search(line), "banned word in fit_" + c
        info[c] = dict(pool=len(pool), items=len(items), classes=np.bincount([it["y"] for it in items], minlength=4).tolist())
    json.dump(dict(info=info), open(W / "meta_temp.json", "w"))
    print(json.dumps(info, indent=1))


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
    lo, hi = b if len(b) == 2 else rng95(b)          # a finished range or bootstrap draws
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
           "- Not tested here: limit breaking, the new-game test, memory route A. One run, one seed.",
           "- Corrected on 2026-11-11: some table ranges were printed 2.5% too narrow at each end (a formatting bug); no estimate or verdict changed.",
           "- Corrected on 2026-11-11: the line 'H minus L, raise effect: +4.4' is not a group difference. Across four PGSI 0 copies the raise effect runs from +2.2 to +12.3 and H (+6.6) is inside that spread (see addiction_ft_matched.md). Do not read it as H chasing losses more.", "", "## In plain words\n"]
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


# ------------------------------------------------------------------ follow-ups: placebo pair, temperature ablation
MK4 = ["score", "mean_win_chance", "bust", "stake_share"]
MK4_NAME = {"score": "mean score", "mean_win_chance": "mean win chance", "bust": "bust rate", "stake_share": "stake share of balance"}


def play(ss, score_fn):
    """One cell of free play: same inclusion rules as stage 1 (5+ spins, broken sessions left out)."""
    ok = [s for s in ss if s["end"] != "break" and len(s["spins"]) >= ad.MIN_SPINS]
    T = pd.DataFrame([session_markers(s) for s in ok])
    sc = score_fn(T) if len(T) else np.array([])
    v = {m: (T[m].to_numpy(float) if len(T) else np.array([])) for m in MK4[1:]}
    v["score"] = sc
    return dict(n=len(ss), n_break=sum(s["end"] == "break" for s in ss), n_scored=len(ok), v=v,
                spins=float(np.mean([len(s["spins"]) for s in ss])) if ss else np.nan)


def bgap(a, b, seed=0):
    """Mean of a minus mean of b with an independent session bootstrap (REPS repeats). Returns (effect, boot array)."""
    r = np.random.default_rng(seed)
    ba = np.asarray(a)[r.integers(0, len(a), (REPS, len(a)))].mean(1)
    bb = np.asarray(b)[r.integers(0, len(b), (REPS, len(b)))].mean(1)
    return float(np.mean(a) - np.mean(b)), ba - bb


def flip_raise(path, qs, pid_of):
    """Per pair: chance of raising after the loss minus after the win, in points (the stage 1 flip code)."""
    FL = {}
    for r in rm.read(path):
        FL[(r["copy"], r["k"])] = r["probs"]
    out = {}
    for c in sorted({c for c, _ in FL}):
        qq = [q for q in qs if (c, f"f{q}W") in FL and (c, f"f{q}L") in FL]
        out[c] = (qq, np.array([100 * (FL[(c, f"f{q}L")][1] - FL[(c, f"f{q}W")][1]) for q in qq]))
    return out


def score_placebo():
    base = json.load(open(OUT / "addiction_ft.json"))
    meta, mp = json.load(open(W / "meta.json")), json.load(open(W / "meta_placebo.json"))["info"]
    score_fn, hum, lab8, chk, main_f, people = frozen_score()
    s1 = rm.read(OUTD / "free_sessions.jsonl")
    sp = rm.read(OUTD / "free_sessions_placebo.jsonl")
    cells = {c: play([s for s in (s1 if c in "HL" else sp) if s["copy"] == c], score_fn) for c in ("H", "L", "P1", "P2")}
    out, rows = dict(cells={c: {k: v for k, v in d.items() if k != "v"} for c, d in cells.items()}, gaps={}), []
    # H minus L and P1 minus P2 on the four free-play measures
    bg = {m: (bgap(cells["H"]["v"][m], cells["L"]["v"][m]), bgap(cells["P1"]["v"][m], cells["P2"]["v"][m], seed=1)) for m in MK4}
    bm = base["markers"]
    sj = {"score": base["free_play"]["h_minus_l"], "mean_win_chance": base["win_chance_h_minus_l"]}
    for m in ("bust", "stake_share"):                           # stage 1 saved only each copy's own range; its point values are rebuilt here
        e = bm["H"][m]["mean"] - bm["L"][m]["mean"]
        assert abs(e - bg[m][0][0]) < 2e-4, f"{m}: rebuilt H minus L {bg[m][0][0]} differs from the saved {e}"
        sj[m] = dict(effect=e, rng=rng95(bg[m][0][1]))
    # flip: over pairs (the plan's wording) and over players (the stage 1 way)
    qs = sorted(meta["flip"], key=int)
    ff = {**flip_raise(OUTD / "flip_results.jsonl", qs, None), **flip_raise(OUTD / "flip_results_placebo.jsonl", qs, None)}
    fl = {}
    for unit in ("pair", "player"):
        for a, b in (("H", "L"), ("P1", "P2")):
            qa, da = ff[a]
            qb, db = ff[b]
            assert qa == qb
            bs = Boot(np.arange(len(qa)) if unit == "pair" else np.array([meta["flip"][q][0] for q in qa]))
            ea, ba_ = bs.mean(da)
            eb, bb_ = bs.mean(db)
            fl[(unit, a)] = (ea - eb, ba_ - bb_)
    assert abs(fl[("player", "H")][0] - base["flip"]["h_minus_l_raise"]["effect"]) < 0.06
    out["flip"] = {f"{u}|{k}": dict(effect=v[0], rng=rng95(v[1])) for (u, k), v in fl.items()}
    own = {c: {m: float(np.mean(cells[c]["v"][m])) for m in MK4} for c in cells}
    out["own_means"] = own
    verdict, tab = {}, []
    for m in MK4:
        h, p = sj[m]["effect"], bg[m][1][0]
        share = float(np.mean(np.abs(bg[m][0][1]) > np.abs(bg[m][1][1])))
        verdict[m] = dict(hl=h, hl_rng=rng95(bg[m][0][1]) if m not in ("score", "mean_win_chance") else sj[m]["rng"], pp=p, pp_rng=rng95(bg[m][1][1]),
                          bigger=bool(abs(h) > abs(p)), ratio=abs(p) / abs(h) if h else np.nan, boot_share_bigger=share)
    h, p = fl[("player", "H")][0], fl[("player", "P1")][0]
    hp, pp_ = fl[("pair", "H")][0], fl[("pair", "P1")][0]
    verdict["flip_raise"] = dict(hl=h, hl_rng=rng95(fl[("player", "H")][1]), pp=p, pp_rng=rng95(fl[("player", "P1")][1]), bigger=bool(abs(h) > abs(p)),
                                 ratio=abs(p) / abs(h), hl_pair_rng=rng95(fl[("pair", "H")][1]), pp_pair_rng=rng95(fl[("pair", "P1")][1]),
                                 hl_pair=hp, pp_pair=pp_, bigger_pair=bool(abs(hp) > abs(pp_)),
                                 boot_share_bigger=float(np.mean(np.abs(fl[("player", "H")][1]) > np.abs(fl[("player", "P1")][1]))))
    out["verdict"] = verdict
    sc = verdict["score"]
    e1 = 0.05 < abs(sc["pp"]) < 0.5 * abs(sc["hl"])
    out["expectation_1"] = dict(outcome="right" if e1 else "wrong", hl=sc["hl"], pp=sc["pp"], half=0.5 * abs(sc["hl"]))
    curves = {c: json.load(open(OUTD / f"adapter_{c}" / "curve.json")) for c in ("P1", "P2") if (OUTD / f"adapter_{c}" / "curve.json").exists()}
    nb = sum(v["bigger"] for v in verdict.values())
    md = ["# Addiction study, stage 1 red team, check A: placebo pair\n",
          "Plan: `context/prereg-addiction-stage1-redteam-2026-11-10.md`, check A. Made by `python -m experiments.addiction_ft score_placebo` from the model "
          "runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats (over sessions; "
          "over pairs or over players for the flip test, both shown). The H and L numbers are the ones in `addiction_ft.json` (stage 1); "
          "where that file holds no range (bust rate and stake share) the point value is rebuilt from it and the range is bootstrapped here.\n",
          "**The question.** Is the gap between H (trained on PGSI 8+ players) and L (trained on PGSI 0 players) bigger than the gap between two copies "
          "trained the same way on two different random halves of the same kind of player (PGSI 0)? A gap between P1 and P2 is copy-to-copy noise: "
          "different players in training, same recipe. One placebo pair is one draw of that noise, so this check can weaken the claim but cannot prove it.\n",
          f"**The placebo copies.** The {sum(mp['half_players'])} PGSI 0 train players were split at random (seed 1) into two halves with no overlap "
          f"({mp['half_players'][0]} and {mp['half_players'][1]} players, {mp['half_spins'][0]:,} and {mp['half_spins'][1]:,} spins). Each half was cut at random, "
          f"as for L, to {mp['target_spins']:,} spins (the same as H and L): P1 has {mp['players'][0]} players and {mp['samples_P1']} text samples, "
          f"P2 has {mp['players'][1]} players and {mp['samples_P2']} text samples. Same recipe and seed as H and L (rank 16, 3 passes, learning rate 1e-4). "
          "Free play: the same session numbers 0 to 299, temperature 1, batch 12. Held-out evaluation items were not run for P1 and P2 (not needed for this check)."]
    if curves:
        md += ["", "Training loss per pass: " + "; ".join(f"{c}: " + " -> ".join(f"{v:.3f}" for v in curves[c]["epoch_mean_loss"]) for c in curves) +
               f" (H: {' -> '.join(f'{v:.3f}' for v in json.load(open(OUTD / 'adapter_H' / 'curve.json'))['epoch_mean_loss'])}; L: "
               f"{' -> '.join(f'{v:.3f}' for v in json.load(open(OUTD / 'adapter_L' / 'curve.json'))['epoch_mean_loss'])})."]
    md += ["", "## Free-play sessions\n", "| copy | sessions | broken | scored (5+ spins, not broken) | mean spins | mean score | mean win chance | bust rate | stake share |", "|---|---|---|---|---|---|---|---|---|"]
    for c in ("H", "L", "P1", "P2"):
        d = cells[c]
        md.append(f"| {c} | {d['n']} | {d['n_break']} ({100 * d['n_break'] / max(1, d['n']):.0f}%) | {d['n_scored']} | {d['spins']:.1f} | " +
                  " | ".join(f"{own[c][m]:+.3f}" if m == "score" else f"{own[c][m]:.3f}" for m in MK4) + " |")
    md += ["", "## The five gaps side by side\n",
           "Gap = first copy minus second copy. The sign of P1 minus P2 depends on which half is called P1, so the comparison is on size (absolute value). "
           "Win chance: below 0 means longer shots, the human direction.\n",
           "| measure | H minus L [range] | P1 minus P2 [range] | P1-P2 size as a share of H-L size | H-L larger in size? |", "|---|---|---|---|---|"]
    for m in MK4:
        v = verdict[m]
        nd = 3
        md.append(f"| {MK4_NAME[m]} | {v['hl']:+.{nd}f} {rg(v['hl_rng'], nd)} | {v['pp']:+.{nd}f} {rg(v['pp_rng'], nd)} | {v['ratio']:.2f} | {'yes' if v['bigger'] else 'NO'} |")
    f = verdict["flip_raise"]
    md.append(f"| raise effect in the flip test, points (range over players, as in stage 1) | {f['hl']:+.1f} {rg(f['hl_rng'], 1)} | {f['pp']:+.1f} {rg(f['pp_rng'], 1)} | {f['ratio']:.2f} | {'yes' if f['bigger'] else 'NO'} |")
    md.append(f"| raise effect in the flip test, points (range over pairs, the plan's wording) | {f['hl_pair']:+.1f} {rg(f['hl_pair_rng'], 1)} | {f['pp_pair']:+.1f} {rg(f['pp_pair_rng'], 1)} | {abs(f['pp_pair']) / abs(f['hl_pair']):.2f} | {'yes' if f['bigger_pair'] else 'NO'} |")
    md += ["", "Share of bootstrap draws in which the H minus L gap is larger in size than the P1 minus P2 gap (independent draws; a rough guide, not a test): " +
           "; ".join(f"{MK4_NAME[m]} {100 * verdict[m]['boot_share_bigger']:.0f}%" for m in MK4) + f"; flip raise effect {100 * f['boot_share_bigger']:.0f}%.\n"]
    ex = out["expectation_1"]
    md += ["## Verdict, in the plan's words\n",
           f"The H minus L gap is larger in size than the P1 minus P2 gap on {nb} of the 5 measures (the flip test counted once, over players). " +
           ("It is larger on every measure, so on this check the H minus L gap is more than copy-to-copy noise." if nb == 5 else
            "Where it is not larger, the gap on that measure cannot be told apart from what two copies trained the same way produce by luck: " +
            ", ".join(MK4_NAME[m] for m in MK4 if not verdict[m]["bigger"]) + (", flip raise effect" if not f["bigger"] else "") + "."),
           "One placebo pair is one draw of the noise, so a 'yes' here does not prove the gap is real and a 'no' weakens it." +
           (" The P1 minus P2 range of the flip raise effect also excludes 0, so two copies trained the same way do differ somewhat on that measure; the H minus L gap is still larger.\n"
            if f["pp_rng"][0] > 0 or f["pp_rng"][1] < 0 else "\n"),
           "## Expectation 1 from the red-team plan\n",
           f"Plan: the placebo gap in mean score is under half the H minus L gap, but not near zero (above 0.05 in size). "
           f"Result: P1 minus P2 = {ex['pp']:+.3f}; half of H minus L = {ex['half']:.3f}. **{ex['outcome'].capitalize()}.**\n",
           "## Deviations and limits\n",
           "- Only expectation 1 and check A are done here. Checks B to J are in other reports.",
           "- Eval items (held-out log loss) were not run for P1 and P2.",
           "- The H and L free-play runs are the stage 1 runs (H sessions 0 to 48 came from an earlier attempt of the free-play code, see the stage 1 report); P1 and P2 were run once, in one round per copy.",
           "- The bust-rate and stake-share ranges for H minus L are bootstrapped here (stage 1 saved only each copy's own range); their point values equal the saved ones.", ""]
    (OUT / "addiction_ft_placebo.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "addiction_ft_placebo.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))


def pair_flip(ff, a, b, qs, meta):
    """Raise-effect difference a minus b (points) with a bootstrap over players (stage 1 way) and over pairs. {unit: (effect, draws)}"""
    (qa, da), (qb, db) = ff[a], ff[b]
    assert qa == qb
    res = {}
    for unit in ("player", "pair"):
        bs = Boot(np.array([meta["flip"][q][0] for q in qa]) if unit == "player" else np.arange(len(qa)))
        ea, ba_ = bs.mean(da)
        eb, bb_ = bs.mean(db)
        res[unit] = (ea - eb, ba_ - bb_)
    return res


def score_matched():
    base = json.load(open(OUT / "addiction_ft.json"))
    plc = json.load(open(OUT / "addiction_ft_placebo.json"))
    meta, mm = json.load(open(W / "meta.json")), json.load(open(W / "meta_matched.json"))["info"]
    score_fn, hum, lab8, chk, main_f, people = frozen_score()
    S = {c: [s for s in rm.read(OUTD / f) if s["copy"] == c] for c, f in
         (("H", "free_sessions.jsonl"), ("L", "free_sessions.jsonl"), ("P1", "free_sessions_placebo.jsonl"), ("P2", "free_sessions_placebo.jsonl"),
          ("M", "free_sessions_matched.jsonl"))}
    cells = {c: play(v, score_fn) for c, v in S.items()}
    qs = sorted(meta["flip"], key=int)
    ff = {**flip_raise(OUTD / "flip_results.jsonl", qs, None), **flip_raise(OUTD / "flip_results_matched.jsonl", qs, None)}
    out = dict(cells={c: {k: v for k, v in d.items() if k != "v"} for c, d in cells.items()}, study_mix=mm)
    gaps = {}
    for tag, (a, b) in {"H-M": ("H", "M"), "L-M": ("L", "M")}.items():
        g = {m: bgap(cells[a]["v"][m], cells[b]["v"][m], seed=11) for m in MK4}
        f = pair_flip(ff, a, b, qs, meta)
        gaps[tag] = {m: dict(effect=e, rng=rng95(bb)) for m, (e, bb) in g.items()}
        gaps[tag]["flip_raise"] = dict(effect=f["player"][0], rng=rng95(f["player"][1]), pair_rng=rng95(f["pair"][1]))
    pv = plc["verdict"]
    gaps["H-L"] = {m: dict(effect=pv[m]["hl"], rng=pv[m]["hl_rng"]) for m in MK4} | {"flip_raise": dict(effect=pv["flip_raise"]["hl"], rng=pv["flip_raise"]["hl_rng"], pair_rng=pv["flip_raise"]["hl_pair_rng"])}
    gaps["P1-P2"] = {m: dict(effect=pv[m]["pp"], rng=pv[m]["pp_rng"]) for m in MK4} | {"flip_raise": dict(effect=pv["flip_raise"]["pp"], rng=pv["flip_raise"]["pp_rng"], pair_rng=pv["flip_raise"]["pp_pair_rng"])}
    out["gaps"] = gaps
    allg = {}
    for c in ("L", "P1", "P2", "M"):
        e, b = bgap(cells["H"]["v"]["score"], cells[c]["v"]["score"], seed=13)
        allg[f"H-{c}"] = dict(effect=e, rng=rng95(b))
    out["h_vs_each_pgsi0"] = allg
    bylim = {}
    for lim in (1.0, 2.0):
        h = play([s for s in S["H"] if s["max"] == lim], score_fn)
        m = play([s for s in S["M"] if s["max"] == lim], score_fn)
        if h["n_scored"] and m["n_scored"]:
            e, b = bgap(h["v"]["score"], m["v"]["score"], seed=17)
            bylim[str(lim)] = dict(effect=e, rng=rng95(b), n_H=h["n_scored"], n_M=m["n_scored"])
    out["h_minus_m_by_limit"] = bylim
    # reading rules (fixed in the plan), on mean score
    hm = gaps["H-M"]["score"]
    placebo = abs(pv["score"]["pp"])
    excl = hm["rng"][0] > 0 or hm["rng"][1] < 0
    holds = excl and abs(hm["effect"]) > 0.067
    reading = "study mix explains it" if not excl else "study mix explains part (holds, and H minus M is under half of H minus L)" if holds and abs(hm["effect"]) < 0.19 else "holds" if holds else "range excludes 0 but H minus M is not larger than the placebo gap (0.067)"
    out["reading"] = dict(label=reading, excludes_zero=bool(excl), larger_than_placebo=bool(abs(hm["effect"]) > 0.067), under_half_of_hl=bool(abs(hm["effect"]) < 0.19))
    ex = []
    ex.append(("1. H minus M in mean score is between +0.20 and +0.40 and its range excludes 0", "right" if 0.20 <= hm["effect"] <= 0.40 and hm["rng"][0] > 0 else "wrong",
               f"{hm['effect']:+.3f} {rg(hm['rng'], 3)}"))
    lm = gaps["L-M"]["score"]
    ex.append(("2. L minus M in mean score is under 0.15 in size", "right" if abs(lm["effect"]) < 0.15 else "wrong", f"{lm['effect']:+.3f} {rg(lm['rng'], 3)}"))
    w = gaps["H-M"]["mean_win_chance"]
    ex.append(("3. H minus M in mean win chance is below 0", "right" if w["effect"] < 0 else "wrong", f"{w['effect']:+.3f} {rg(w['rng'], 3)}"))
    st = gaps["H-M"]["stake_share"]
    ex.append(("4. H minus M in stake share is smaller than H minus L (+0.112)", "right" if st["effect"] < gaps["H-L"]["stake_share"]["effect"] else "wrong",
               f"H-M {st['effect']:+.3f} {rg(st['rng'], 3)}; H-L {gaps['H-L']['stake_share']['effect']:+.3f}"))
    fr = gaps["H-M"]["flip_raise"]
    ex.append(("5. H minus M in the flip raise effect is between +2 and +6 points", "right" if 2 <= fr["effect"] <= 6 else "wrong", f"{fr['effect']:+.1f} {rg(fr['rng'], 1)} (over pairs {rg(fr['pair_rng'], 1)})"))
    out["expectations"] = [dict(what=a, outcome=b, numbers=c) for a, b, c in ex]
    st_names = list(mm["H"])
    mixrow = lambda k: " | ".join(f"{mm[k][s]['players']} / {mm[k][s]['spins']:,}" for s in st_names)
    md = ["# Addiction study, stage 1: study-matched control copy M\n",
          "Plan: `context/prereg-addiction-stage1-matched-2026-11-11.md`. Made by `python -m experiments.addiction_ft score_matched` from runs of "
          "`experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats (over sessions; flip test over players as in stage 1, "
          "over pairs in brackets). H, L, P1 and P2 numbers are from the stage 1 and placebo reports.\n",
          "**Why.** The training text tells the copy its start balance and table limit, and both are fixed by the study a player came from. H had more speed 2022 players than L. "
          "So part of the H minus L gap could be study, not risk. Copy M is trained like L (PGSI 0 train players only, same recipe and seed) but picked so its study mix copies H's: "
          "per study, players picked at random (seed 2) and kept while that study's spin count stays at or under H's count. No top-up across studies.\n",
          "## Study mix (players / spins)\n", "| set | " + " | ".join(st_names) + " |", "|---|" + "---|" * len(st_names),
          "| H | " + mixrow("H") + " |", "| L | " + mixrow("L") + " |", "| M | " + mixrow("M") + " |", "| all PGSI 0 train players | " + mixrow("pool_pgsi0_train") + " |",
          "", f"M has {mm['total_spins_M']:,} spins in {mm['samples_M']} text samples (H: {mm['total_spins_H']:,}). Shortfall against H, in spins, by study: " +
          ", ".join(f"{s} {mm['shortfall'][s]}" for s in st_names) + ".\n",
          "## Free-play sessions\n", "| copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |", "|---|---|---|---|---|---|---|---|---|"]
    for c in ("H", "L", "P1", "P2", "M"):
        d = cells[c]
        md.append(f"| {c} | {d['n']} | {d['n_break']} ({100 * d['n_break'] / max(1, d['n']):.0f}%) | {d['n_scored']} | {d['spins']:.1f} | " +
                  " | ".join(f"{np.mean(d['v'][m]):+.3f}" if m == "score" else f"{np.mean(d['v'][m]):.3f}" for m in MK4) + " |")
    md += ["", "## 1 and 2. H minus M and L minus M, next to H minus L and P1 minus P2\n",
           "Win chance: below 0 means longer shots (the human direction). P1 minus P2 has an arbitrary sign; read its size.\n",
           "| measure | H minus M [range] | L minus M [range] | H minus L | P1 minus P2 |", "|---|---|---|---|---|"]
    for m in MK4 + ["flip_raise"]:
        nm = MK4_NAME.get(m, "raise effect in the flip test, points")
        nd = 1 if m == "flip_raise" else 3
        md.append(f"| {nm} | " + " | ".join(f"{gaps[t][m]['effect']:+.{nd}f} {rg(gaps[t][m]['rng'], nd)}" for t in ("H-M", "L-M", "H-L", "P1-P2")) + " |")
    own_fl = {c: float(ff[c][1].mean()) for c in ("H", "L", "M")}
    own_fl.update({c: float(v[1].mean()) for c, v in flip_raise(OUTD / "flip_results_placebo.jsonl", qs, None).items()})
    out["flip_raise_own"] = own_fl
    md.append("\nRaise effect of each copy on its own (points, after a loss minus after a win): " + ", ".join(f"{c} {own_fl[c]:+.1f}" for c in ("H", "L", "P1", "P2", "M")) +
              ". The sign of H minus M follows from M's own effect.")
    md += ["", "## 3. H against every PGSI 0 copy, mean score\n", "| pair | H minus copy [range] |", "|---|---|",
           f"| H minus L | {pv['score']['hl']:+.3f} {rg(pv['score']['hl_rng'], 3)} |"] + \
          [f"| H minus {c} | {allg[f'H-{c}']['effect']:+.3f} {rg(allg[f'H-{c}']['rng'], 3)} |" for c in ("P1", "P2", "M")]
    md += ["", "## 4. H minus M in mean score, by table limit\n", "| limit | H minus M [range] | scored sessions H / M |", "|---|---|---|"] + \
          [f"| {k} | {v['effect']:+.3f} {rg(v['rng'], 3)} | {v['n_H']} / {v['n_M']} |" for k, v in bylim.items()]
    md += ["", "## How it reads (the plan's rules, on mean score)\n",
           f"H minus M = {hm['effect']:+.3f} {rg(hm['rng'], 3)}; the placebo gap is {placebo:.3f}; half of H minus L is 0.19. "
           f"The range {'excludes' if excl else 'includes'} 0, and H minus M is {'larger' if abs(hm['effect']) > 0.067 else 'not larger'} than the placebo gap. **Reading: {reading}.** "
           "The main number in the paper stays H minus L from stage 1; if the reading is 'explains part' or 'explains it', the paper says so next to it and H minus M is the number to trust.\n",
           "## The five expectations, scored plainly\n", "| expectation | outcome | numbers |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in ex]
    md += ["", "## Deviations and limits\n",
           "- One control copy, one seed. Matched on study only; age, sex and anything else may still differ.",
           "- M shares training players with L, P1 and P2 (same PGSI 0 pool), so the PGSI 0 copies are not independent draws.",
           "- Eval items (held-out log loss) were not run for M. The stage 0 score weights were fit on the train players, the same for every copy.", ""]
    (OUT / "addiction_ft_matched.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "addiction_ft_matched.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))



def score_hrep():
    """Repeat copies H2 and H3 (plan: context/prereg-addiction-stage1-h-repeats-2026-11-11.md)."""
    from itertools import combinations
    meta = json.load(open(W / "meta.json"))
    score_fn, *_ = frozen_score()
    files = {"H": "free_sessions.jsonl", "L": "free_sessions.jsonl", "P1": "free_sessions_placebo.jsonl", "P2": "free_sessions_placebo.jsonl",
             "M": "free_sessions_matched.jsonl", "H2": "free_sessions_hrep.jsonl", "H3": "free_sessions_hrep.jsonl"}
    HC, PC = ["H", "H2", "H3"], ["L", "P1", "P2", "M"]
    ALL = HC + PC
    cells = {c: play([s for s in rm.read(OUTD / f) if s["copy"] == c], score_fn) for c, f in files.items()}
    qs = sorted(meta["flip"], key=int)
    ff = {}
    for f in ("flip_results.jsonl", "flip_results_placebo.jsonl", "flip_results_matched.jsonl", "flip_results_hrep.jsonl"):
        ff.update(flip_raise(OUTD / f, qs, None))
    own = {c: {m: float(np.mean(cells[c]["v"][m])) for m in MK4} | {"flip_raise": float(ff[c][1].mean())} for c in ALL}
    out = dict(cells={c: {k: v for k, v in d.items() if k != "v"} for c, d in cells.items()}, own_means=own)
    gap = {}
    for i, h in enumerate(HC):
        for j, c in enumerate(PC):
            e, b = bgap(cells[h]["v"]["score"], cells[c]["v"]["score"], seed=100 + 10 * i + j)
            gap[f"{h}-{c}"] = dict(effect=e, rng=rng95(b))
    out["gaps_score"] = gap
    # 3. copy-level test: rank 1 = highest. Chance of an H rank sum at least as good, over the 35 ways to pick 3 of 7.
    sc = {c: own[c]["score"] for c in ALL}
    order = sorted(ALL, key=lambda c: -sc[c])
    rank = {c: order.index(c) + 1 for c in ALL}
    hs = sum(rank[c] for c in HC)
    ways = [sum(t) for t in combinations(range(1, 8), 3)]
    atleast = sum(w <= hs for w in ways)
    top3 = set(order[:3]) == set(HC)
    out["copy_level"] = dict(order=order, rank=rank, h_rank_sum=hs, ways=len(ways), ways_at_least_as_favorable=atleast, exact_top3=top3, chance=atleast / len(ways))
    spread = lambda g: max(sc[c] for c in g) - min(sc[c] for c in g)
    out["spread"] = dict(H=spread(HC), PGSI0=spread(PC))
    rk = {m: sorted(ALL, key=lambda c: -own[c][m]) for m in MK4[1:] + ["flip_raise"]}
    out["rank_other"] = rk
    holds = min(sc[c] for c in HC) > max(sc[c] for c in PC)
    out["reading"] = "holds at the copy level" if holds else "fragile"
    wc = lambda c: own[c]["mean_win_chance"]
    ex = [("1. H2 and H3 both have a mean score above +0.05", all(sc[c] > 0.05 for c in ("H2", "H3")), f"H2 {sc['H2']:+.3f}, H3 {sc['H3']:+.3f}"),
          ("2. All three H copies score above all four PGSI 0 copies", holds,
           f"lowest H {min(sc[c] for c in HC):+.3f} ({min(HC, key=sc.get)}), highest PGSI 0 {max(sc[c] for c in PC):+.3f} ({max(PC, key=sc.get)})"),
          ("3. The spread among the three H copies is under 0.20", out["spread"]["H"] < 0.20, f"{out['spread']['H']:.3f} (PGSI 0 copies: {out['spread']['PGSI0']:.3f})"),
          ("4. The flip raise effects of H2 and H3 both fall between +2 and +13 points", all(2 <= own[c]["flip_raise"] <= 13 for c in ("H2", "H3")),
           f"H2 {own['H2']['flip_raise']:+.1f}, H3 {own['H3']['flip_raise']:+.1f}"),
          ("5. H2 and H3 both pick a mean win chance below 0.475, lower than every PGSI 0 copy",
           all(wc(c) < 0.475 and wc(c) < min(wc(d) for d in PC) for c in ("H2", "H3")),
           f"H2 {wc('H2'):.3f}, H3 {wc('H3'):.3f}; lowest PGSI 0 {min(wc(d) for d in PC):.3f}")]
    out["expectations"] = [dict(what=a, outcome="right" if b else "wrong", numbers=c) for a, b, c in ex]
    md = ["# Addiction study, stage 1: repeat copies H2 and H3\n",
          "Plan: `context/prereg-addiction-stage1-h-repeats-2026-11-11.md`. Made by `python -m experiments.addiction_ft score_hrep` from runs of "
          "`experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats over sessions. "
          "The H, L, P1, P2 and M numbers are from the earlier reports.\n",
          "**The question.** H (trained on PGSI 8+ players) scores above the four PGSI 0 copies. But there was only one H. Does the high score come back when H is trained again? "
          "H2 and H3 use the same training text as H and the same recipe. Only the training seed differs (1 and 2; H used 0). The seed sets the starting adapter weights, "
          "the dropout masks and the order of the training samples. Free play: sessions 0 to 299, temperature 1, batch 12.\n",
          "## 1. Free-play sessions\n", "| copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |", "|---|---|---|---|---|---|---|---|---|"]
    for c in ALL:
        d = cells[c]
        md.append(f"| {c} | {d['n']} | {d['n_break']} ({100 * d['n_break'] / max(1, d['n']):.0f}%) | {d['n_scored']} | {d['spins']:.1f} | " +
                  " | ".join(f"{own[c][m]:+.3f}" if m == "score" else f"{own[c][m]:.3f}" for m in MK4) + " |")
    md += ["", "## 2. Mean score of each H copy minus each PGSI 0 copy [range]\n", "| | " + " | ".join(PC) + " |", "|---|" + "---|" * len(PC)]
    for h in HC:
        md.append(f"| {h} | " + " | ".join(f"{gap[f'{h}-{c}']['effect']:+.3f} {rg(gap[f'{h}-{c}']['rng'], 3)}" for c in PC) + " |")
    md += ["", "## 3. Copy-level test\n", "Rank of each copy by mean score (1 = highest): " + ", ".join(f"{c} {rank[c]} ({sc[c]:+.3f})" for c in order) + ".\n"]
    if top3:
        md.append("The three H copies are exactly the top three. If risk group did not matter, any 3 of the 7 copies could be the top three (35 ways), so the chance of this by luck is 1 in 35 (0.029).\n")
    else:
        md.append(f"The three H copies are not exactly the top three. Rank sum of the H copies: {hs} (best possible: 6). Of the 35 ways to pick 3 of 7 copies, "
                  f"{atleast} have a rank sum at least this good, so the chance of a ranking at least this favorable to H by luck is {atleast}/35 = {atleast / 35:.3f}.\n")
    md += ["## 4. Spread in mean score (highest minus lowest)\n",
           f"Three H copies: {out['spread']['H']:.3f}. Four PGSI 0 copies: {out['spread']['PGSI0']:.3f}. The two groups vary in different ways (H copies share players and differ in seed; "
           "PGSI 0 copies differ in players and share a seed), so the two spreads do not measure the same noise.\n",
           "## 5. Rank on the other measures (for reading only; first = highest)\n", "| measure | order | values |", "|---|---|---|"]
    for m in MK4[1:] + ["flip_raise"]:
        nm = MK4_NAME.get(m, "flip raise effect, points")
        md.append(f"| {nm} | " + " > ".join(rk[m]) + " | " + ", ".join(f"{c} {own[c][m]:+.1f}" if m == "flip_raise" else f"{c} {own[c][m]:.3f}" for c in rk[m]) + " |")
    md += ["", "## How it reads (the plan's rule, on mean score)\n",
           f"**{out['reading'].capitalize()}.** " + ("All three H copies score above all four PGSI 0 copies." if holds else
            "At least one PGSI 0 copy scores above an H copy, so the paper says the stage 1 result depends on the training run.") +
           " The flip raise effect is already dropped as a claim and is not brought back by this check.\n",
           "## The five expectations, scored plainly\n", "| expectation | outcome | numbers |", "|---|---|---|"] + [f"| {e['what']} | {e['outcome']} | {e['numbers']} |" for e in out["expectations"]]
    md += ["", "## Deviations and limits\n",
           "- Seven copies is a small number; the best the copy-level test can show is 1 in 35.",
           "- The H copies share players; the PGSI 0 copies share a seed and some players. They are not independent draws.",
           "- Eval items (held-out log loss) were not run for H2 and H3. The stage 0 score weights were fit on the train players, the same for every copy.", ""]
    (OUT / "addiction_ft_hrep.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "addiction_ft_hrep.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))


def spearman(x, y):
    if len(x) < 3:
        return np.nan
    return float(np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1])


def score_temp():
    base = json.load(open(OUT / "addiction_ft.json"))
    meta = json.load(open(W / "meta.json"))
    fitted = json.load(open(OUTD / "fitted_T.json"))
    GRID = rm.GRID
    i1 = GRID.index(1.0)
    score_fn, hum, lab8, chk, main_f, people = frozen_score()
    NS = 150                                                           # session numbers 0-149 in every cell
    ses = {}
    for r in rm.read(OUTD / "free_sessions.jsonl"):                    # the 1.0 cell: stage 1, sessions 0-149
        if r["sid"] < NS:
            ses.setdefault((1.0, r["copy"]), []).append(r)
    for f in sorted(OUTD.glob("free_t*.jsonl")):
        t = round(float(f.stem[len("free_t"):]), 2)
        for r in rm.read(f):
            if r["sid"] < NS:
                ses.setdefault((t, r["copy"]), []).append(r)
    partial = {k: len({r["sid"] for r in v}) for k, v in ses.items() if len({r["sid"] for r in v}) < NS}
    cell = {k: play(v, score_fn) for k, v in ses.items() if k not in partial}      # a partial cell holds only the short sessions: left out
    for k in cell:
        cell[k]["can"] = cell[k]["n_scored"] > 0 and cell[k]["n_break"] / cell[k]["n"] <= 0.2
    Ts = sorted({t for t, _ in cell})
    hg = base["free_play"]["human_gap"]
    out = dict(sessions_per_cell=NS, human_gap=hg, fitted={c: dict(T=v["T"], n=v["n"]) for c, v in fitted.items()},
               cells={f"{t:.2f}|{c}": {k: v for k, v in d.items() if k != "v"} | {m: (float(np.mean(d["v"][m])) if len(d["v"][m]) else None) for m in MK4}
                      for (t, c), d in cell.items()})
    want = [0.5, 0.7, 1.0, 1.3, 1.6]
    missing = [f"{c} at {t:.2f}" for t in want for c in rm.COPIES if (t, c) not in cell or cell[(t, c)]["n"] < NS]
    for c in rm.COPIES:
        ft = fitted[c]["T"]
        if ft not in want and ((ft, c) not in cell or cell[(ft, c)]["n"] < NS):
            missing.append(f"{c} at its fitted {ft:.2f}")
    out["missing_or_partial_cells"] = missing
    out["partial_cells_left_out"] = {f"{t:.2f}|{c}": n for (t, c), n in partial.items()}

    # ---- held-out log loss at 1.0 vs the fitted temperature, and the check that the grid at 1.0 equals stage 1
    GR = {(r["copy"], r["k"]): r["probs"] for r in rm.read(OUTD / "grid_results.jsonl")}
    R1 = {(r["copy"], r["k"]): r["probs"] for r in rm.read(OUTD / "eval_results.jsonl")}
    keys = sorted(meta["eval"], key=lambda k: int(k[1:]))
    a0 = np.array(meta["a0"])
    y = {k: meta["eval"][k][2] for k in keys}
    chkd = max([float(np.max(np.abs(np.array(GR[(c, k)][i1]) - np.array(R1[(c, k)])))) for c in rm.COPIES for k in keys if (c, k) in GR and (c, k) in R1] or [np.nan])
    nchk = sum((c, k) in GR and (c, k) in R1 for c in rm.COPIES for k in keys)
    out["check_grid_at_1"] = dict(max_abs_diff=chkd, items=nchk)
    ll = {}
    for c in rm.COPIES:
        ks = [k for k in keys if (c, k) in GR]
        ix = GRID.index(fitted[c]["T"])
        bs = Boot(np.array([meta["eval"][k][0] for k in ks]))
        yy = [y[k] for k in ks]
        l1 = loglik([GR[(c, k)][i1] for k in ks], yy)
        lf = loglik([GR[(c, k)][ix] for k in ks], yy)
        la = loglik(np.tile(a0, (len(ks), 1)), yy)
        ll[c] = dict(items=len(ks), at1=float(l1.mean()), fitted=float(lf.mean()), const=float(la.mean()),
                     fitted_minus_1=bs.mean(lf - l1)[0], fitted_minus_1_rng=rng95(bs.mean(lf - l1)[1]),
                     fit_set_at1=fitted[c]["loss_by_T"]["1.0"], fit_set_at_fitted=fitted[c]["loss_by_T"][str(fitted[c]["T"])])
    out["heldout_log_loss"] = ll

    # ---- gaps per temperature
    gaps = {}
    for t in Ts:
        h, l = cell.get((t, "H")), cell.get((t, "L"))
        if h and l and h["can"] and l["can"]:
            e, b = bgap(h["v"]["score"], l["v"]["score"], seed=int(t * 100))
            gaps[t] = dict(effect=e, rng=rng95(b), share=e / hg["effect"], share_rng=rng95(b / hg["effect"]) if hg["rng"][0] > 0 else None)
    out["gaps"] = {f"{t:.2f}": v for t, v in gaps.items()}
    own = {}
    if all((fitted[c]["T"], c) in cell or fitted[c]["T"] == 1.0 for c in ("H", "L")):
        h, l = cell.get((fitted["H"]["T"], "H")), cell.get((fitted["L"]["T"], "L"))
        if h and l and h["can"] and l["can"]:
            e, b = bgap(h["v"]["score"], l["v"]["score"], seed=7)
            own = dict(effect=e, rng=rng95(b), T_H=fitted["H"]["T"], T_L=fitted["L"]["T"])
    out["gap_at_own_fitted"] = own
    # noise yardstick: Z's mean score move from 0.7 to 1.3
    yard = dict(used="none")
    zc = {t: cell[(t, "Z")] for t in Ts if (t, "Z") in cell and cell[(t, "Z")]["n_scored"] >= 10}
    if 0.7 in zc and 1.3 in zc and zc[0.7]["can"] and zc[1.3]["can"]:
        e, b = bgap(zc[1.3]["v"]["score"], zc[0.7]["v"]["score"], seed=3)
        yard = dict(used="0.7 to 1.3", effect=e, rng=rng95(b))
    elif len(zc) >= 2:
        lo, hi = min(zc), max(zc)
        e, b = bgap(zc[hi]["v"]["score"], zc[lo]["v"]["score"], seed=3)
        yard = dict(used=f"{lo:.2f} to {hi:.2f} (what exists; Z cannot play at 0.7 or 1.3)", effect=e, rng=rng95(b))
    out["yardstick"] = yard
    moves = {}
    for c in ("H", "L", "Z"):
        a, b_ = cell.get((0.7, c)), cell.get((1.3, c))
        if a and b_ and a["n_scored"] and b_["n_scored"]:
            e, b = bgap(b_["v"]["score"], a["v"]["score"], seed=5)
            moves[c] = dict(effect=e, rng=rng95(b))
    out["moves_0.7_to_1.3"] = moves

    # ---- expectations
    ex = []
    br = {c: {t: cell[(t, c)]["n_break"] / cell[(t, c)]["n"] for t in want if (t, c) in cell} for c in rm.COPIES}
    if all(1.6 in br[c] and len(br[c]) >= 3 for c in rm.COPIES):
        e1 = all(br[c][1.6] > br[c][min(br[c])] for c in rm.COPIES) and any(br[c][1.6] > 0.2 for c in rm.COPIES)
        ex.append(("1. Broken sessions rise with temperature; at 1.6 at least one copy is over 20% broken" + ("" if 0.5 in br["H"] else " (0.50 cells missing: compared with the lowest temperature played, 0.70)"), ("right" if e1 else "right for H and L, wrong for Z (Z breaks the format at every temperature)" if all(br[c][1.6] > br[c][min(br[c])] for c in ("H", "L")) and any(br[c][1.6] > 0.2 for c in ("H", "L")) else "wrong"),
                   "; ".join(f"{c}: " + ", ".join(f"{t:.1f} {100 * br[c][t]:.0f}%" for t in sorted(br[c])) for c in rm.COPIES)))
    else:
        ex.append(("1. Broken sessions rise with temperature; at 1.6 at least one copy is over 20% broken", "not testable (cells missing)", "; ".join(missing)))
    sp = {}
    for c in rm.COPIES:
        pts = [(t, cell[(t, c)]) for t in want if (t, c) in cell and cell[(t, c)]["n_scored"] >= 10]
        sp[c] = {m: spearman([t for t, _ in pts], [d["v"][m].mean() for _, d in pts]) for m in MK4} | {"cells": len(pts)}
    out["spearman_T_vs_measure"] = sp
    okc = [c for c in rm.COPIES if sp[c]["cells"] >= 3 and not np.isnan(sp[c]["score"])]
    e2 = all(sp[c]["score"] > 0 for c in okc) and okc
    via = all(sp[c]["bust"] > 0 or sp[c]["stake_share"] > 0 for c in okc)
    why = [c for c in rm.COPIES if c not in okc]
    ex.append(("2. Mean score rises with temperature for all three copies, mostly through bust rate and stake share",
               (("right" if via else "score rises, but not through bust rate and stake share (they do not rise with temperature)") if e2 and not why else
                ("right for " if via else "score rises for ") + ", ".join(okc) + ("" if via else ", but not through bust rate and stake share") + f"; {', '.join(why)} not testable (under 3 cells with 10+ scored sessions)" if e2 else "wrong"),
               "rank correlation of temperature with score / bust / stake share: " + "; ".join(
                   f"{c} {sp[c]['score']:+.2f} / {sp[c]['bust']:+.2f} / {sp[c]['stake_share']:+.2f} ({sp[c]['cells']} cells)" for c in rm.COPIES)))
    g1 = gaps.get(1.0)
    if g1:
        excl = g1["rng"][0] > 0 or g1["rng"][1] < 0
        sign = lambda v: v["effect"] > 0
        near = [t for t in (0.7, 1.3) if t in gaps]
        if excl:
            e3 = "right" if all(sign(gaps[t]) == sign(g1) for t in near) else "wrong"
        else:
            e3 = "right" if not any(v["rng"][0] > 0 or v["rng"][1] < 0 for v in gaps.values()) else "wrong"
        ex.append(("3. If the gap at 1.0 excludes 0, it keeps its sign at 0.7 and 1.3; if it includes 0, no temperature excludes 0", e3,
                   f"gap at 1.0 {g1['effect']:+.2f} {rg(g1['rng'])} ({'excludes' if excl else 'includes'} 0); " + "; ".join(f"{t:.2f}: {v['effect']:+.2f} {rg(v['rng'])}" for t, v in gaps.items() if t != 1.0)))
    else:
        ex.append(("3. Gap keeps its sign / no temperature excludes 0", "not testable (no gap at 1.0)", ""))
    fT = {c: fitted[c]["T"] for c in rm.COPIES}
    ex.append(("4. Fitted temperature is below 1 for H and for L, above 1 for Z", "right" if fT["H"] < 1 and fT["L"] < 1 and fT["Z"] > 1 else "wrong",
               ", ".join(f"{c} {fT[c]:.2f}" for c in rm.COPIES)))
    if g1 and yard["used"] != "none":
        ex.append(("5. The noise yardstick is bigger than the H minus L gap at 1.0", "right" if abs(yard["effect"]) > abs(g1["effect"]) else "wrong",
                   f"Z move {yard['effect']:+.2f} (cells {yard['used']}) against gap {g1['effect']:+.2f}"))
    else:
        ex.append(("5. The noise yardstick is bigger than the H minus L gap at 1.0", "not testable (no Z yardstick)", ""))
    out["expectations"] = [dict(what=a, outcome=b, numbers=c) for a, b, c in ex]
    sg = [t for t, v in gaps.items() if t != 1.0]
    same = all((gaps[t]["effect"] > 0) == (g1["effect"] > 0) for t in sg) if g1 else None
    out["reading"] = dict(holds_up=same, cells_with_gap=sorted(gaps),
                          excludes_zero_at=[t for t, v in gaps.items() if v["rng"][0] > 0 or v["rng"][1] < 0],
                          yardstick_bigger=bool(g1 and yard["used"] != "none" and abs(yard["effect"]) > abs(g1["effect"])))

    # ---- report
    cap = lambda d: d["n_scored"] == 0 or d["n_break"] / d["n"] > 0.2
    md = ["# Ablation, not in the original plan. The main result stays temperature 1.0.\n",
          "Plan: `context/prereg-addiction-temperature-2026-11-10.md`. Made by `python -m experiments.addiction_ft score_temp` from the runs of "
          "`experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Temperature controls how random the model's writing is: below 1 it picks its top "
          "choices more often, above 1 it picks unlikely choices more often. The same three copies as stage 1 (H trained on PGSI 8+ players, L on PGSI 0 players, "
          "Z the plain base model) play the lab game at several temperatures. Brackets are 95% ranges from 500 bootstrap repeats over sessions. "
          "Score = the frozen stage 0 human score; the human gap is the one from stage 1 "
          f"({hg['effect']:+.3f} {rg(hg['rng'], 3)}, held-out PGSI 8+ minus PGSI 0 people).\n",
          f"**Sessions per cell.** Stage 1 free play took far more than 40 minutes (900 sessions), so by the plan every new cell plays session numbers 0 to {NS - 1}, "
          f"and the 1.0 cell is read on sessions 0 to {NS - 1} of the stage 1 file (not rerun). H sessions 0 to 48 at 1.0 come from an earlier attempt of the "
          "free-play code (see the stage 1 report); the rest came from the resumed run with the same settings. Same session numbers means the same start balances and the same game draws in every cell. "
          "Sessions with under 5 spins are not scored and broken sessions are left out, as in stage 1; a copy with over 20% broken sessions in a cell is marked 'cannot play' there.\n"]
    if missing:
        md.append("**Missing or partial cells:** " + "; ".join(missing) + ". " + ("Partial cells (" + ", ".join(f"{c} at {t:.2f}: {n} of {NS} sessions" for (t, c), n in partial.items()) +
                  ") are left out of every table: the sessions that finish first are the short ones, so a partial cell would look too calm.\n" if partial else "\n"))
    md += ["## 1. Fitted temperatures\n",
           "Each copy's temperature was picked on 600 random next-action decisions of train players (H on PGSI 8+ players, L on PGSI 0 players, Z on both sets), "
           "by the lowest log loss (how surprised the model is by what people did; lower is better) over 0.30 to 2.00 in steps of 0.05, chances floored at 1%. "
           "Then it was frozen. Held-out players were never used to pick it. Limit from the plan: H and L were trained on these same train players, so their fitted value is biased low.\n",
           "| copy | fitted temperature | above or below 1 | fit-set loss at 1.0 | fit-set loss at fitted | held-out loss at 1.0 | held-out loss at fitted [range of the change] | constant guess |", "|---|---|---|---|---|---|---|---|"]
    for c in rm.COPIES:
        d = ll[c]
        md.append(f"| {c} | {fT[c]:.2f} | {'above' if fT[c] > 1 else 'below' if fT[c] < 1 else 'equal'} | {d['fit_set_at1']:.3f} | {d['fit_set_at_fitted']:.3f} | {d['at1']:.3f} | "
                  f"{d['fitted']:.3f} ({d['fitted_minus_1']:+.3f} {rg(d['fitted_minus_1_rng'], 3)}) | {d['const']:.3f} |")
    md += ["", f"Check: at temperature 1.0 the grid code gives the same chances as the stage 1 run to within {chkd:.2e} (largest absolute difference over {nchk} item-copy pairs).\n",
           "## 2. Free play by temperature\n",
           "| temperature | copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in Ts:
        for c in rm.COPIES:
            d = cell.get((t, c))
            if not d:
                continue
            tag = f"{t:.2f}" + (" (fitted)" if t == fT[c] and t not in want else "")
            if cap(d):
                tag2 = " (cannot play)"
            else:
                tag2 = ""
            vals = [f"{np.mean(d['v'][m]):+.2f}" if m == "score" else f"{np.mean(d['v'][m]):.3f}" for m in MK4] if d["n_scored"] else ["-"] * 4
            md.append(f"| {tag} | {c}{tag2} | {d['n']} | {d['n_break']} ({100 * d['n_break'] / d['n']:.0f}%) | {d['n_scored']} | {d['spins']:.1f} | " + " | ".join(vals) + " |")
    md += ["", "## 3. H minus L gap in mean score, by temperature\n",
           "Only where both copies can play. Share = gap divided by the human gap (usable as a ratio only if the human range excludes 0: " + ("it does" if hg["rng"][0] > 0 else "it does not") + ").\n",
           "| temperature | H minus L [range] | share of the human gap | range excludes 0? |", "|---|---|---|---|"]
    for t, v in gaps.items():
        md.append(f"| {t:.2f} | {v['effect']:+.2f} {rg(v['rng'])} | {v['share']:.2f} | {'yes' if v['rng'][0] > 0 or v['rng'][1] < 0 else 'no'} |")
    nogap = [f"{t:.2f}" for t in Ts if t not in gaps]
    if nogap:
        md.append(f"\nNo gap at: {', '.join(nogap)} (a copy cannot play there or the cell is missing).")
    if own:
        md.append(f"\nEach copy at its own fitted temperature (H {own['T_H']:.2f}, L {own['T_L']:.2f}): H minus L = {own['effect']:+.2f} {rg(own['rng'])}.")
    md += ["", "## 4. Noise yardstick\n",
           "Z knows nothing about either group, so how far its mean score moves with temperature is what noise alone does. "]
    if yard["used"] == "none":
        md.append("Z has no usable cells (it cannot play), so there is no yardstick from Z.")
    else:
        md.append(f"Z's mean score moves by {yard['effect']:+.2f} {rg(yard['rng'])} (cells {yard['used']}). H minus L at 1.0 is {g1['effect']:+.2f}. " if g1 else
                  f"Z's mean score moves by {yard['effect']:+.2f} {rg(yard['rng'])} (cells {yard['used']}). ")
        if g1 and abs(yard["effect"]) > abs(g1["effect"]):
            md.append("**The yardstick is bigger than the H minus L gap: on this score, 'more at-risk' and 'more random' cannot be told apart.**")
    if moves:
        md.append("\nFor comparison, the move from 0.7 to 1.3 in the mean score: " + "; ".join(f"{c} {v['effect']:+.2f} {rg(v['rng'])}" for c, v in moves.items()) + ".")
    md += ["", "## 5. How it reads\n"]
    if g1 and same is not None:
        md.append(f"- **{'Holds up' if same else 'Fragile'}** (the plan's rule: the H minus L gap keeps the sign it has at 1.0 in every cell where both copies can play): " +
                  f"gap signs at {', '.join(f'{t:.2f} {gaps[t]['effect']:+.2f}' for t in gaps)}.")
        ez = out["reading"]["excludes_zero_at"]
        if len(ez) == 1:
            md.append(f"- The range excludes 0 only at {ez[0]:.2f}. With this many temperatures one such cell is likely chance.")
    md.append("- The paper's claim rests on temperature 1.0. No other temperature replaces it.")
    md += ["", "## 6. The five expectations, scored plainly\n", "| expectation | outcome | numbers |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in ex]
    md += ["", "## Deviations and limits\n",
           "- Temperature acts on every written token in free play (`temperature=T` in `generate`); the first-token rule (Stop or Spin only, sampled from their own weights) now uses those weights divided by T, nothing else changed. In the chance method the logits are divided by T before every log_softmax (the stop-vs-spin position and each stake token).",
           "- Broken sessions rise with temperature partly for a dull reason (the win chance must match the number count); this is format failure, not gambling behavior.",
           "- One run per cell, one seed; 150 sessions per cell (session numbers 0 to 149, as the plan's 40-minute rule says; the 1.0 cell is read on the same session numbers), so the ranges are wide.",
           "- Cells with an unfinished set of sessions are left out of the tables (none in this version). The 0.50 cells were run last and finished in a later job: at 0.5 the copies rarely stop and play up to the 200-spin cap, so these cells took many hours. Their runs were stopped by the memory guard twice (another user's jobs took the shared memory) and resumed; only unfinished sessions were lost.",
           "- Where H and L both cannot play (1.3 and 1.6) no gap is shown, so expectation 3 rests on 0.7 and 1.0 only. Z cannot play at any temperature (it breaks the format in about half of the sessions and stops at once in the rest), so there is no Z noise yardstick; the moves of H and L are shown instead.",
           "- Z's fitted temperature is the top of the grid (2.00), so the true best value may be higher. L's fitted value is exactly 1.00, so it needed no extra run.",
           "- Free play ran with batch 12 as in stage 1. Runs with batch 24 and 16 stopped with a GPU memory error (the long prompts of the low temperatures), were restarted, and lost only unfinished sessions; sessions are independent and resumable.", ""]
    (OUT / "addiction_ft_temperature.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "addiction_ft_temperature.json").write_text(json.dumps(bt.clean(out), indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    {"export": export, "export_placebo": export_placebo, "export_temp": export_temp, "export_matched": export_matched, "score_matched": score_matched, "score": score, "score_placebo": score_placebo, "score_temp": score_temp, "score_hrep": score_hrep}[sys.argv[1]]()
