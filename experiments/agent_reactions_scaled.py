"""The flip test at about 5 times the scale (plan: context/prereg-claude-scale-2026-11-16.md, Job B). Laptop, CPU only.

    python -m experiments.agent_reactions_scaled --llm all    # L1 and H1 on all bets, then L3 on the first 1,000 per data set (cached, resumable)
    python -m experiments.agent_reactions_scaled              # score everything, write outputs/analysis/agent_reactions_scaled.md and .json

Prompts, flip construction, splits and A0-A2 are the old code (agent_reactions.py, agent_reactions_redteam.py), unchanged.
New cache file, so the old results stay intact. Sign everywhere here: after a loss minus after a win. Aggregates only.
"""
from experiments import agent_reactions as ar          # sets CUDA_VISIBLE_DEVICES="" and the claude-cli backend

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from agents.llm.client import DEEP, QUICK
from experiments import agent_reactions_redteam as rt
from experiments import memory_baseline as mb

OUT, CACHE, CLASSES, G = ar.OUT, ar.CACHE, ar.CLASSES, ("E", "N")
rt.RFILE, rt.CAP = CACHE / "agent_reactions_scaled_llm.jsonl", 33.0     # own call cache, 33 USD list-price stop
PER_BAND, N_N, N_SONNET = 667, 2000, 1000
BANDS = ("long", "mid", "safe")
LLM = ["L1", "H1", "L3"]
DESC = {"A0": "A0 constant", "A1": "A1 logistic", "A2": "A2 GRU", "A3": "A3 logistic + habit", "L1": "L1 Haiku, four chances", "H1": "H1 Haiku, one pick", "L3": "L3 Sonnet, four chances"}


# ------------------------------------------------------------------ bets and calls
def order(f, g):
    """Fixed order of test trial bets (seed 0). E: long, middle, safe interleaved (any prefix is balanced); N: one permutation.
    The old sample is inside it (same seed, same draw order for middle and safe)."""
    rng = np.random.default_rng(0)
    t = (f["test"] & f["trial"]).to_numpy()
    if g == "E":
        p = {b: rng.permutation(np.nonzero(t & (f["band"] == b).to_numpy())[0]) for b in ("mid", "safe", "long")}
        o = np.ravel(np.c_[p["long"][:PER_BAND], p["mid"][:PER_BAND], p["safe"][:PER_BAND]])
    else:
        o = rng.permutation(np.nonzero(t)[0])[:N_N]
    old = ar.sample(f, g)
    assert set(old.tolist()) <= set(o.tolist()), "old sample is not inside the new one"
    return o


def spec(f, g, i, won, a):
    if a == "H1":
        sy, u = rt.single_prompt(f, i, g, won)
        return QUICK, sy, u, rt.single_schema(g, i), "low", rt.v_action
    return (QUICK if a == "L1" else DEEP), ar.SYSTEM, ar.build_prompt(f, int(i), g, won), ar.schema_for(g, int(i)), "low", rt.v_chances


def jobs(F, O):
    J = []
    for k in range(max(map(len, O.values()))):                  # Haiku first, both data sets side by side
        for g in G:
            if k < len(O[g]):
                J += [(g, int(O[g][k]), w, a) for a in ("L1", "H1") for w in (True, False)]
    for k in range(N_SONNET):                                    # then Sonnet in the same balanced order
        for g in G:
            J += [(g, int(O[g][k]), w, "L3") for w in (True, False)]
    return J


def run_llm():
    F = {g: ar.load(g) for g in G}
    O = {g: order(F[g], g) for g in G}
    rc, J = rt.rload(), jobs(F, O)
    print(f"{len(J)} calls planned, spent so far {rt._spent[0]:.2f} USD, cap {rt.CAP}", flush=True)
    t0, done = time.time(), [0]

    def one(j):
        g, i, w, a = j
        o = rt.rcall(rc, *spec(F[g], g, i, w, a))
        with rt._lock:
            done[0] += 1
            if done[0] % 200 == 0:
                print(f"{done[0]}/{len(J)} spent {rt._spent[0]:.2f} USD, {time.time() - t0:.0f}s, cached answers {len(rc)}", flush=True)
        return o
    with ThreadPoolExecutor(2) as ex:                           # at most 2 `claude -p` calls at once (laptop memory)
        res = list(ex.map(one, J))
    print(f"done {sum(r is not None for r in res)}/{len(J)}, spent {rt._spent[0]:.2f} USD, stopped_for_cap {rt._stop[0]}", flush=True)


def arrays(f, g, a, idx, rc):
    """Pw, Pl (full length, NaN where missing) and the rows with both answers."""
    Pw, Pl = (np.full((len(f), 4), np.nan) for _ in range(2))
    for i in idx:
        got = []
        for w in (True, False):
            m, sy, u, sc, ef, _ = spec(f, g, i, w, a)
            r = rc.get(rt.rkey(m, sy, u, sc, ef))
            got.append(r["out"] if r else None)
        if all(got):
            for P, o in zip((Pw, Pl), got):
                v = np.array([1.0 if c == o["action"] else 0.0 for c in CLASSES]) if a == "H1" else np.array([o[c] for c in CLASSES], float)
                P[i] = v / v.sum()
    return Pw, Pl, np.array([i for i in idx if not np.isnan(Pw[i, 0])], int)


# ------------------------------------------------------------------ effects, loss minus win
def neg(t):
    return -t[0], -t[1]


def eff(ev, Pw, Pl, c, m=None, equal=False, bands=None):
    k = CLASSES.index(c)
    v = -100 * (Pw[ev.rows, k] - Pl[ev.rows, k])
    m0 = np.ones(len(ev.t), bool) if m is None else m
    if ev.g == "E" and bands:
        parts = [rt.pm(ev.bs, v, m0 & ev.sub[b], equal) for b in bands]
        return np.mean([p[0] for p in parts]), np.mean([p[1] for p in parts], 0)
    return rt.pm(ev.bs, v, m0, equal)


def heff(H, c, m=None, equal=False, bands=None):
    m0 = np.ones(len(H.t), bool) if m is None else m
    if H.g == "E" and bands:
        parts = [neg(H.eff(c, m0 & H.sub[b], equal)[:2]) for b in bands]
        return np.mean([p[0] for p in parts]), np.mean([p[1] for p in parts], 0)
    return neg(H.eff(c, m0, equal)[:2])


def cellr(a, h=None):
    r = rt.R(*a)
    if h is not None:
        s = rt.share(a, h)
        r.update(share=s["share"], share_lo=s["lo"], share_hi=s["hi"], label=s["label"], firm=s["firm"], human_excludes_0=s["human_excludes_0"])
    return r


def txt(r, nd=1, sh=True):
    if r is None:
        return "-"
    t = rt.F1(r, nd)
    if sh and r.get("share") is not None and r.get("human_excludes_0"):
        t += f" ({r['share']:.2f})"
    return t


def table(head, rows):
    return rt.tbl(head, rows)


# ------------------------------------------------------------------ report
def main_report():
    t0 = time.time()
    F, rc = {g: ar.load(g) for g in G}, rt.rload()
    O, M, HA, S = {}, {}, {}, {}
    A = {}
    for g in G:
        f = F[g]
        f["strength"] = rt.strength(f)
        P3w, P3l = mb.fit_lin(f, mb.habit_cols(f, ar.three_inputs(f), "A3"))     # A3 as in memory_baseline.py
        O[g], M[g], HA[g] = order(f, g), rt.models(f, g), rt.Hum(f, g, False)
        ag = {"A0": (M[g]["P0w"], M[g]["P0l"]), "A1": (M[g]["P1w"], M[g]["P1l"]), "A2": (M[g]["P2w"], M[g]["P2l"]), "A3": (P3w, P3l)}
        done = {}
        for a in LLM:
            Pw, Pl, d = arrays(f, g, a, O[g][:N_SONNET] if a == "L3" else O[g], rc)
            ag[a], done[a] = (Pw, Pl), set(d.tolist())
        n2 = [i for i in O[g] if i in done["L1"] and i in done["H1"]]
        n1 = [i for i in O[g][:N_SONNET] if i in done["L1"] and i in done["H1"] and i in done["L3"]]
        S[g] = {"2000": np.array(n2, int), "1000": np.array(n1, int)}
        A[g] = ag
    BA = {"E": BANDS, "N": None}
    EV = {(g, k): rt.Ev(F[g], g, S[g][k]) for g in G for k in ("2000", "1000")}
    names = {"2000": ["A0", "A1", "A2", "A3", "L1", "H1"], "1000": ["A0", "A1", "A2", "A3", "L1", "H1", "L3"]}
    spend = rt._spent[0]
    md = ["# The flip test at about 5 times the scale", "",
          "Plan: `context/prereg-claude-scale-2026-11-16.md` (Job B). Code: `experiments/agent_reactions_scaled.py`; prompts, flip, splits and A0 to A2 are the old code. "
          "Own cache `outputs/cache/agent_reactions_scaled_llm.jsonl`; the old results are untouched.", "",
          "**Reading the numbers.** Percentage points, **after a loss minus after a win** (the older reports store win minus loss, so their -23.0 is +23.0 here). "
          "Brackets are 95% ranges from 500 bootstrap repeats that resample players. **E** = real-money dice, **N** = lab roulette. In brackets after an effect: **share** = agent effect / human effect, shown where the human range excludes 0. "
          "Human = all players, weighted (`bet_trials`), on the same band mix as the sample: E equal thirds of long, middle and safe odds; N all spins. "
          "A0 = constant rates, A1 = logistic, A2 = small GRU (all fit on training players), L1 = Haiku with four chances, H1 = Haiku with one pick, L3 = Sonnet with four chances (low effort). "
          "**Every agent in a table is scored on exactly the same bets**: the '2000' set holds the bets where L1 and H1 both answered both versions; the '1000' set is the first 1,000 bets of the fixed order (balanced by band) where L3 also answered. "
          "Rows with Sonnet always come from the 1000 set.", ""]
    cnt = {}
    for g in G:
        for k in ("2000", "1000"):
            r = S[g][k]
            band = {b: int((F[g]["band"].to_numpy()[r] == b).sum()) for b in BANDS} if g == "E" else {}
            cnt[f"{g}|{k}"] = dict(bets=len(r), players=int(F[g]["pid"].iloc[r].nunique()), **band)
    md += ["## Sample", "", *table(["data", "set", "bets", "players", "long / middle / safe"],
                                  [(g, k, cnt[f"{g}|{k}"]["bets"], cnt[f"{g}|{k}"]["players"],
                                    " / ".join(str(cnt[f"{g}|{k}"][b]) for b in BANDS) if g == "E" else "-") for g in G for k in ("2000", "1000")]), "",
           f"{len(rc)} Claude answers in the new cache, {spend:.2f} USD at list price.", ""]
    J = {"sample": cnt, "usd": spend, "answers": len(rc)}

    # ---- per bet / per player
    for key, equal, title in (("per_bet", False, "Per bet (every bet the same weight; players with many bets count more)"),
                              ("per_player", True, "Per player (every player the same weight)")):
        md += [f"## {title}", ""]
        J[key] = {}
        for k in ("2000", "1000"):
            rows = []
            for who in ["human"] + names[k]:
                cells = []
                for g in G:
                    ev = EV[(g, k)]
                    for c in ("raise", "stop", "lower"):
                        h = heff(HA[g], c, None, equal, BA[g])
                        if who == "human":
                            r = cellr(h)
                        else:
                            r = cellr(eff(ev, *A[g][who], c, None, equal, BA[g]), h)
                        J[key].setdefault(k, {}).setdefault(who, {})[f"{g}|{c}"] = r
                        cells.append(txt(r, 1, who != "human"))
                rows.append((("human, all players" if who == "human" else DESC[who]), *cells))
            md += [f"**{k}-bet set**", "", *table(["who", "E raise", "E stop", "E lower", "N raise", "N stop", "N lower"], rows), ""]

    # ---- odds bands
    md += ["## By odds band (E, real money)", "", "Raise and stop effects. People: weighted, all players. Long shots are new in this sample.", ""]
    J["bands"] = {}
    for k in ("2000", "1000"):
        rows = []
        for who in ["human"] + names[k]:
            cells = []
            for c in ("raise", "stop"):
                for b in BANDS:
                    h = neg(HA["E"].eff(c, HA["E"].sub[b])[:2])
                    r = cellr(h) if who == "human" else cellr(eff(EV[("E", k)], *A["E"][who], c, EV[("E", k)].sub[b]), h)
                    J["bands"].setdefault(k, {}).setdefault(who, {})[f"{c}|{b}"] = r
                    cells.append(txt(r, 1, False))
            rows.append((("human, all players" if who == "human" else DESC[who]), *cells))
        md += [f"**{k}-bet set**", "", *table(["who", *[f"{c} {b}" for c in ("raise", "stop") for b in BANDS]], rows), ""]

    # ---- habit halves
    md += ["## By habit strength (stronger half vs other half)", "",
           "Strength of one bet = in the history the agent is shown (the last 30 bets before the latest, plus the latest stake): raise rate after a loss minus raise rate after a win, in points. "
           "Bets are split at the median strength of the set (per data set); people use the same cut. Stronger half = strength above the cut. Raise effect; E on the band mix. "
           "'Stronger minus other' is the difference of the two halves (positive = reacts more when the history shows the habit).", ""]
    J["habit"] = {}
    for k in ("2000", "1000"):
        rows, rowd = {}, {}
        for g in G:
            ev = EV[(g, k)]
            cut = float(np.nanmedian(ev.t["strength"].to_numpy()))
            hs = HA[g].t["strength"].to_numpy()
            mh = {"stronger": np.isfinite(hs) & (hs > cut), "other": np.isfinite(hs) & (hs <= cut)}
            ms = {n: (np.isfinite(ev.t["strength"].to_numpy()) & ((ev.t["strength"].to_numpy() > cut) if n == "stronger" else (ev.t["strength"].to_numpy() <= cut))) for n in mh}
            for who in ["human"] + names[k]:
                parts = {}
                for n in ("stronger", "other"):
                    parts[n] = heff(HA[g], "raise", mh[n], False, BA[g]) if who == "human" else eff(ev, *A[g][who], "raise", ms[n], False, BA[g])
                d = (parts["stronger"][0] - parts["other"][0], parts["stronger"][1] - parts["other"][1])
                rr = {n: cellr(parts[n]) for n in parts}
                rr["diff"] = cellr(d)
                rr["n_bets"] = {n: int(ms[n].sum()) if who != "human" else int(mh[n].sum()) for n in mh}
                rr["cut"] = cut
                J["habit"].setdefault(k, {}).setdefault(who, {})[g] = rr
                rows.setdefault(who, []).extend([txt(rr["stronger"], 1, False), txt(rr["other"], 1, False), txt(rr["diff"], 1, False)])
        md += [f"**{k}-bet set**", "", *table(["who", "E stronger", "E other", "E stronger minus other", "N stronger", "N other", "N stronger minus other"],
                                             [(("human, all players" if w == "human" else DESC[w]), *rows[w]) for w in ["human"] + names[k]]), ""]

    # ---- fit minus A0
    md += ["## Fit minus A0 (same bets)", "",
           "Log loss of the agent minus log loss of A0 (constant rates) on the same bets, with a player-bootstrap range. Negative = fits better than constant rates. "
           "The chances of the language models are floored at 1% as in the main report. H1 gives one pick (a 0 or 100 chance), so only the floor shows: no fit is reported for it. "
           "'Wrong result' = the agent's chances for the opposite result, scored on the real outcome; it is worse than the real one only if the agent uses the result.", ""]
    J["fit"] = {}
    for k in ("2000", "1000"):
        rows = []
        for g in G:
            ev, f = EV[(g, k)], F[g]
            y, win = f["y"].to_numpy()[ev.rows], f["win"].to_numpy()[ev.rows]
            one = np.ones(len(ev.t), bool)

            def per(Pw, Pl, fl, wrong=False):
                P = np.where((win != wrong)[:, None], Pw[ev.rows], Pl[ev.rows])
                P = np.clip(P, fl, 1) if fl else P
                P = P / P.sum(1, keepdims=True)
                return -np.log(P[np.arange(len(ev.rows)), y])
            l0 = per(*A[g]["A0"], 0.0)
            for a in names[k]:
                if a in ("A0", "H1"):
                    continue
                fl = 0.01 if a == "L1" or a == "L3" else 0.0
                lr = per(*A[g][a], fl)
                lw = per(*A[g][a], fl, True)
                d, w = rt.R(*rt.pm(ev.bs, lr - l0, one)), rt.R(*rt.pm(ev.bs, lw - lr, one))
                ll = float(lr.mean())
                J["fit"].setdefault(k, {})[f"{g}|{a}"] = dict(log_loss=ll, minus_a0=d, wrong_minus_real=w, n=len(ev.rows))
                rows.append((g, DESC[a], len(ev.rows), f"{ll:.3f}", rt.F1(d, 3), rt.F1(w, 3)))
        md += [f"**{k}-bet set**", "", *table(["data", "agent", "bets", "log loss", "fit minus A0 [95%]", "wrong result minus real [95%]"], rows), ""]

    # ---- old vs new
    md += ["## Old against new", "",
           "Old numbers are from `agent_reactions.md` / `agent_reactions_redteam.md` (400 bets per data set, Sonnet 100, H1 200; real money had no long shots), signs flipped to loss minus win. "
           "**New, same bets** = the new answers on exactly the old bets (they sit inside the new sample; same prompts, a fresh draw from the model). "
           "**New, full sample** = the headline table above. For E the old target was the 50/50 mix of middle and safe odds, the new full-sample target is thirds including long shots, so those two columns are not the same thing. "
           "L2 (20 examples) was not rerun. Sonnet's old 100 bets are not all inside the new 1,000, so for L3 only old against the new full sample is shown.", ""]
    oj, rj = json.load(open(OUT / "agent_reactions.json"))["agents"], json.load(open(OUT / "agent_reactions_redteam.json"))["check1"]
    rows, J["old_new"] = [], []
    for a in ("L1", "H1", "L3"):
        for g in G:
            f = F[g]
            old = ar.sample(f, g)
            if a == "H1":
                old = old[:rt.N_C1]
            oldrows = np.array([i for i in old if i in set(S[g]["2000"].tolist())], int)
            ev_old = rt.Ev(f, g, oldrows) if len(oldrows) and a != "L3" else None
            bm = ("mid", "safe") if g == "E" else None
            for c, sub in (("raise", "all"), ("stop", "all"), ("lower", "all")) + ((("stop", "mid"), ("stop", "safe")) if g == "E" and a == "L1" else ()):
                if a == "H1":
                    if sub != "all":
                        continue
                    o = rj[f"{g}|{c}"]["single"]
                    ov = -o["effect"], -o["ci_hi"], -o["ci_lo"]
                else:
                    o = oj[a][g]["eff"][sub][c]
                    ov = -o["effect"], -o["ci_hi"], -o["ci_lo"]
                newfull = J["per_bet"]["1000" if a == "L3" else "2000"][a][f"{g}|{c}"] if sub == "all" else None
                if sub != "all":
                    newfull = cellr(eff(EV[(g, "2000")], *A[g][a], c, EV[(g, "2000")].sub[sub]))
                same = None
                if ev_old is not None:
                    if sub != "all":
                        same = cellr(eff(ev_old, *A[g][a], c, ev_old.sub[sub]))
                    else:
                        same = cellr(eff(ev_old, *A[g][a], c, None, False, bm))
                row = dict(agent=a, data=g, option=c, sub=sub, old=dict(effect=ov[0], lo=ov[1], hi=ov[2], n=o.get("n")), new_same_bets=same, new_full=newfull)
                J["old_new"].append(row)
                rows.append((DESC[a], g, c + ("" if sub == "all" else f", {sub}"), f"{ov[0]:+.1f} [{ov[1]:+.1f}, {ov[2]:+.1f}]",
                             rt.F1(same) if same else "-", rt.F1(newfull)))
    md += table(["agent", "data", "option", "old", "new, same bets", "new, full sample"], rows) + [""]

    # ---- expectations
    pb = J["per_bet"]
    hb = J["bands"]
    hab = J["habit"]
    b1 = pb["2000"]["L1"]["E|raise"]
    b3 = pb["1000"]["L3"]["E|raise"]
    long_h = hb["1000"]["human"]["raise|long"]["effect"]
    long_set = {a: hb["1000" if a == "L3" else "2000"][a]["raise|long"]["effect"] for a in ("A0", "A2", "L1", "H1", "L3")}
    b2 = all(abs(v - long_h) <= 5 for v in long_set.values())
    b4v = hab["1000"]["L3"]["E"]["stronger"]["effect"]
    h4 = hab["1000"]["human"]["E"]["stronger"]["effect"]
    fit = J["fit"]["1000"]
    b5 = fit["E|A2"]["log_loss"] < fit["E|L3"]["log_loss"]
    ex = [("B1. Haiku four-chance (L1) is muted in real money: share of the human per-bet raise effect under 0.3", b1["share"] < 0.3,
           f"share {b1['share']:.2f} [{b1['share_lo']:.2f}, {b1['share_hi']:.2f}], effect {rt.F1(b1)} against people {pb['2000']['human']['E|raise']['effect']:+.1f}"),
          ("B2. On long shots people show about +2 and every agent except A1 is within 5 points of that", b2,
           f"people (all players, band long) {long_h:+.1f}; " + ", ".join(f"{a} {v:+.1f}" for a, v in long_set.items()) + f"; A1 {hb['2000']['A1']['raise|long']['effect']:+.1f}"),
          ("B3. Sonnet's per-bet raise share in real money stays between 0.1 and 0.5", 0.1 <= b3["share"] <= 0.5,
           f"share {b3['share']:.2f} [{b3['share_lo']:.2f}, {b3['share_hi']:.2f}], effect {rt.F1(b3)}"),
          ("B4. Sonnet's stronger-habit-half raise effect in real money stays under +15 (people +45.0)", b4v < 15,
           f"Sonnet {b4v:+.1f}; people {h4:+.1f} on this cut"),
          ("B5. On the same bets, A2 fits better than Sonnet in real money (lower log loss)", b5,
           f"E, 1000 set: A2 {fit['E|A2']['log_loss']:.3f}, Sonnet {fit['E|L3']['log_loss']:.3f} (minus A0: A2 {rt.F1(fit['E|A2']['minus_a0'], 3)}, Sonnet {rt.F1(fit['E|L3']['minus_a0'], 3)})")]
    J["expectations"] = [dict(text=t, right=bool(ok), numbers=n) for t, ok, n in ex]
    md += ["## Expectations (from the plan)", ""] + [f"- {t}: **{'right' if ok else 'wrong'}** ({n})" for t, ok, n in ex]
    md += ["", "## Notes and limits", "",
           "- Fresh draws: the Haiku and Sonnet answers are new calls, so 'new, same bets' also shows how much one model's answer moves between runs.",
           "- LLM flips are one pair (won / lost) per bet. Many players have only a few bets in the sample; per-player rows weight each player once.",
           "- Human ranges and agent ranges come from separate bootstraps, so a share's range is wider than a paired one would be.",
           "- The Sonnet set is smaller than the Haiku set; ranges are wider. Anything that compares Sonnet to another agent uses the 1000 set.",
           "- Deviations: (1) The Job B stop was lowered from 37 to 33 USD (Job A needed more than planned, see the plan's addendum); it was not reached. (2) At most 2 calls at once instead of 3, and a wait while free commit memory was under 2000 MB, at the coordinator's request. "
           "(3) B2 is judged on all of A0, A2, L1, H1 and L3 as the plan says; it fails only because of A2 (about +20 at long odds), the other four are within 5 points of the human value.",
           "(4) A3 (A1 plus the player's habit and habit times result, from memory_baseline.py, fit on training players) was added after the run and was not in the plan. It is a fitted model, so it needs no Claude calls.",
           "- Nothing here uses the player ids or raw rows; aggregates only."]
    (OUT / "agent_reactions_scaled.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "agent_reactions_scaled.json").write_text(json.dumps(J, indent=1, default=float), encoding="utf-8")
    print("\n".join(md[md.index("## Expectations (from the plan)"):]))
    print(f"written in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=["all"])
    a = ap.parse_args()
    run_llm() if a.llm else main_report()
