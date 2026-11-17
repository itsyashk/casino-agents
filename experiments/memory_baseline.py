"""A3 / A4: the A1 logistic model plus the player's own habit. Pre-registered in context/prereg-memory-baseline-2026-11-16.md.

Reuses the data, split, flip test, habit ("pattern strength") and bootstrap of experiments/agent_reactions.py and
experiments/agent_reactions_redteam.py. CPU only. Sign everywhere here: chance after a LOSS minus chance after a WIN.

    python -m experiments.memory_baseline
"""
import json

import numpy as np
import torch
from torch import nn

from experiments import agent_reactions as ar
from experiments import agent_reactions_redteam as rt

OUT, G = ar.OUT, ("E", "N")
F1, Rn = rt.F1, rt.R


def habit_cols(f, X, kind, edges=None):
    """A1's 5 inputs plus habit inputs. The habit does not depend on the flipped result; only 'won' does."""
    hh = f["strength"].to_numpy()
    d = np.isfinite(hh).astype(float)
    h = np.nan_to_num(hh) / 100
    b = np.where(np.isfinite(hh), 1 + (np.searchsorted(edges, np.nan_to_num(hh)) if kind == "A4" else 0), 0)
    D = np.eye(5)[b][:, 1:]
    out = []
    for x in X:
        won = x[:, 0]
        ex = np.c_[h, d, won * h, won * d] if kind == "A3" else np.c_[D, won[:, None] * D, d]
        out.append(np.c_[x[:, :5], ex])
    return out


def fit_lin(f, X):
    """Same recipe as ar.fit_a1: standardise on train bets, multinomial logistic, L2 1e-3, LBFGS."""
    tr = ((~f["test"]) & (f["y"] >= 0)).to_numpy()
    mu, sd = X[0][tr].mean(0), X[0][tr].std(0) + 1e-9
    z = lambda a: torch.tensor((a - mu) / sd, dtype=torch.float32)
    m, y, zt = nn.Linear(X[0].shape[1], 4), torch.tensor(f["y"].to_numpy()[tr]), z(X[0][tr])
    opt = torch.optim.LBFGS(m.parameters(), max_iter=300, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = nn.functional.cross_entropy(m(zt), y) + 1e-3 * (m.weight ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    with torch.no_grad():
        return [ar.softmax_np(m(z(a)).numpy().astype(float)) for a in X[1:]]


def ll_vec(f, rows, Pw, Pl):
    P = np.where(f["win"].to_numpy()[rows][:, None], Pw[rows], Pl[rows])
    return -np.log(P[np.arange(len(rows)), f["y"].to_numpy()[rows]])


def neg(r):                                              # (point, boot) of win-minus-loss -> loss-minus-win
    return -r[0], -r[1]


def main():
    F, ev, HA, HT, A, J = {}, {}, {}, {}, {}, {}
    old = json.load(open(OUT / "agent_reactions_redteam.json"))["check2"]
    for g in G:
        f = F[g] = ar.load(g)
        f["strength"] = rt.strength(f)
        M = rt.models(f, g)                              # A0, A1, A2 as in the red team (cached on disk)
        ev[g] = rt.Ev(f, g, np.nonzero((f["test"] & f["trial"]).to_numpy())[0])
        HA[g], HT[g] = rt.Hum(f, g, False), rt.Hum(f, g, True)
        assert np.array_equal(ev[g].bs.B, HT[g].est.B)
        X = ar.three_inputs(f)
        tr = ((~f["test"]) & (f["y"] >= 0)).to_numpy()
        edges = np.nanquantile(f["strength"].to_numpy()[tr], [.25, .5, .75])
        A[g] = {"A0": (M["P0w"], M["P0l"]), "A1": (M["P1w"], M["P1l"]), "A2": (M["P2w"], M["P2l"]),
                "A3": tuple(fit_lin(f, habit_cols(f, X, "A3"))), "A4": tuple(fit_lin(f, habit_cols(f, X, "A4", edges)))}
        J[g] = dict(a4_edges=edges.tolist(), train_bets=int(tr.sum()))
    names = ("A1", "A2", "A3", "A4")
    ef = lambda g, a, c="raise", m=None, **k: ev[g].eff(A[g][a][1], A[g][a][0], c, m, **k)     # loss minus win
    cuts = {g: float(np.nanmedian(F[g]["strength"].to_numpy()[ar.sample(F[g], g)])) for g in G}
    md = ["# Memory baseline: does a model that remembers the player find who reacts?", "",
          "Pre-registered in `context/prereg-memory-baseline-2026-11-16.md`. Made by `python -m experiments.memory_baseline`. "
          "**Sign: chance after a LOSS minus chance after a WIN**, percentage points (pp). Older reports store win minus loss, so their numbers have the opposite sign. "
          "Brackets are 95% ranges, 500 bootstrap repeats resampling players. **E** = Etheroll real-money dice, **N** = Newall lab roulette. "
          "Agents are scored on all test-player trial bets. A1 = logistic, A2 = small GRU (both as in the red team), A3 = A1 + the player's own habit and habit x result, "
          "A4 = A1 + habit in 5 bins x result. All fit on train players only. Habit = raise rate after a loss minus raise rate after a win over the player's previous 30 bets "
          "(same session, past bets only). **A3 and A4 are given the habit as an input, so reproducing the habit split is the easy case.**", ""]
    # ---- setup check: A1 and A2 must match the red team
    chk = []
    for g in G:
        st = ev[g].t["strength"].to_numpy()
        for a in ("A1", "A2"):
            for nm, key in (("top half", "stronger"), ("bottom half", "other")):
                c = old[g]["cut"]
                m = np.isfinite(st) & ((st > c) if key == "stronger" else (st <= c))
                now, was = ef(g, a, "raise", m, mix=True)[0], -old[g]["groups"][nm][a]["effect"]
                chk.append((g, a, nm, f"{now:+.2f}", f"{was:+.2f}", "yes" if abs(now - was) < (0.05 if a == "A1" else 0.2) else "NO"))
    md += ["## Setup check: A1 and A2 match the red team (its sign flipped)", ""] + rt.tbl(["data", "agent", "half", "now", "red team x -1", "match (A1 0.05, A2 0.2)"], chk)
    assert all(c[-1] == "yes" for c in chk), "A1/A2 do not reproduce the red team"
    J["setup_check"] = chk
    R_ = {g: {} for g in G}
    # ---- 1 and 2. per bet, per player
    rows1, rows2 = [], []
    for g in G:
        ha, ht = neg(HA[g].eff("raise")[:2]), neg(HT[g].eff("raise")[:2])
        pa, pt = neg(HA[g].eff("raise", None, True)[:2]), neg(HT[g].eff("raise", None, True)[:2])
        pb, pp = {a: ef(g, a) for a in names}, {a: ef(g, a, "raise", None, equal=True) for a in names}
        R_[g]["per_bet"] = dict(people_all=Rn(*ha), people_test=Rn(*ht), **{a: Rn(*pb[a]) for a in names})
        R_[g]["per_player"] = dict(people_all=Rn(*pa), people_test=Rn(*pt), **{a: Rn(*pp[a]) for a in names})
        rows1.append((g, F1(Rn(*ha)), F1(Rn(*ht)), *[F1(Rn(*pb[a])) for a in names]))
        rows2.append((g, F1(Rn(*pa)), F1(Rn(*pt)), *[F1(Rn(*pp[a])) for a in names]))
    head = ["data", "people, all players", "people, test players", *names]
    md += ["", "## 1. Raise effect per bet (every bet the same weight; people use the causal weights)", ""] + rt.tbl(head, rows1)
    md += ["", "## 2. Raise effect per player (every player the same weight)", ""] + rt.tbl(head, rows2)
    # ---- 3. habit halves
    rows3, rows3d = [], []
    for g in G:
        cut, hs, st = cuts[g], HA[g].t["strength"].to_numpy(), ev[g].t["strength"].to_numpy()
        top = lambda s: np.isfinite(s) & (s > cut)
        oth = lambda s: np.isfinite(s) & (s <= cut)
        grp = {}
        for nm, fn in (("stronger-habit half", top), ("other half", oth)):
            grp[nm] = {"people": neg(HA[g].eff("raise", fn(hs), mix=True)[:2]), **{a: ef(g, a, "raise", fn(st), mix=True) for a in names}}
            rows3.append((g, f"{nm} (cut {cut:+.1f})", *[F1(Rn(*grp[nm][a])) for a in ("people", *names)]))
        R_[g]["halves"] = {nm: {a: Rn(*v) for a, v in grp[nm].items()} for nm in grp}
        d = {a: (grp["stronger-habit half"][a][0] - grp["other half"][a][0], grp["stronger-habit half"][a][1] - grp["other half"][a][1]) for a in ("people", *names)}
        R_[g]["top_minus_bottom"] = {a: Rn(*v) for a, v in d.items()}
        rows3d.append((g, *[F1(Rn(*d[a])) for a in ("people", *names)]))
    md += ["", "## 3. By habit (E uses the 50/50 mix of middle odds and safe bets, as in the red team; people = all players)", ""] + rt.tbl(["data", "group", "people", *names], rows3)
    md += ["", "**Stronger-habit half minus other half** (positive = reacts more when the habit is strong)", ""] + rt.tbl(["data", "people", *names], rows3d)
    # ---- 3b. extra (not pre-registered): bets where the habit is undefined (no loss or no win in the last 30 bets)
    rows3b = []
    for g in G:
        mh, ma = ~np.isfinite(HA[g].t["strength"].to_numpy()), ~np.isfinite(ev[g].t["strength"].to_numpy())
        row = {"people": Rn(*neg(HA[g].eff("raise", mh)[:2])), **{a: Rn(*ef(g, a, "raise", ma)) for a in names}, "n_test_bets": int(ma.sum())}
        R_[g]["habit_undefined"] = row
        rows3b.append((g, f"{ma.sum():,}", *[F1(row[a]) for a in ("people", *names)]))
    md += ["", "**Extra, not pre-registered: bets where the habit is undefined** (the last 30 bets hold no loss or no win), per bet, people = all players", ""] + rt.tbl(
        ["data", "test bets", "people", *names], rows3b)
    # ---- 4. odds bands
    rows4 = []
    for g in G:
        R_[g]["bands"] = {}
        for b in ("long", "mid", "safe"):
            mh, ma = (HA[g].t["band"] == b).to_numpy(), (ev[g].t["band"] == b).to_numpy()
            row = {"people": Rn(*neg(HA[g].eff("raise", mh)[:2])), **{a: Rn(*ef(g, a, "raise", ma)) for a in names}, "n_test_bets": int(ma.sum())}
            R_[g]["bands"][b] = row
            rows4.append((g, b, f"{ma.sum():,}", *[F1(row[a]) for a in ("people", *names)]))
    md += ["", "## 4. Raise effect by odds band (people = all players)", ""] + rt.tbl(["data", "band", "test bets", "people", *names], rows4)
    # ---- 5. fit
    rows5 = []
    for g in G:
        f = F[g]
        sets = {"trial bets (as the flip test)": ev[g],
                "all labelled test bets (extra)": rt.Ev(f, g, np.nonzero((f["test"] & (f["y"] >= 0)).to_numpy())[0])}
        R_[g]["fit"] = {}
        for nm, e in sets.items():
            v = {a: ll_vec(f, e.rows, *A[g][a]) for a in ("A0", *names)}
            one = lambda x: Rn(*rt.pm(e.bs, x, np.ones(len(x), bool)))
            r = {"n": len(e.rows), "A0_ll": float(v["A0"].mean()), **{a + "_minus_A0": one(v[a] - v["A0"]) for a in names},
                 "A3_minus_A1": one(v["A3"] - v["A1"]), "A4_minus_A1": one(v["A4"] - v["A1"])}
            R_[g]["fit"][nm] = r
            rows5.append((g, nm, f"{r['n']:,}", f"{r['A0_ll']:.3f}", *[F1(r[a + "_minus_A0"], 3) for a in names], F1(r["A3_minus_A1"], 3)))
    md += ["", "## 5. Fit: log loss minus A0's on the same bets (negative = fits better than a constant guess)", ""] + rt.tbl(
        ["data", "bets", "n", "A0 log loss", *[a + " - A0" for a in names], "A3 - A1"], rows5)
    # ---- expectations
    E, N = R_["E"], R_["N"]
    v = lambda r: r["effect"]
    a, b = v(E["halves"]["stronger-habit half"]["A3"]), v(E["halves"]["other half"]["A3"])
    e2, e3 = v(E["per_player"]["A3"]), E["fit"]["trial bets (as the flip test)"]["A3_minus_A1"]
    gn, ge = v(N["top_minus_bottom"]["A3"]), v(E["top_minus_bottom"]["A3"])
    ex = [("1. E: A3 stronger-habit half >= +35 and other half <= +10", f"{a:+.1f} and {b:+.1f}", a >= 35 and b <= 10),
          ("2. E: A3 per-player raise effect < +15 (people +5.1 test players, A1 +27.5)",
           f"{e2:+.1f} (A1 {v(E['per_player']['A1']):+.1f}, people {v(E['per_player']['people_test']):+.1f})", e2 < 15),
          ("3. E: A3 log loss lower than A1 by >= 0.01", F1(e3, 3), e3["effect"] <= -0.01),
          (f"4. N: A3 habit gap >= 10 and smaller than A3's E gap (people: N {v(N['top_minus_bottom']['people']):+.1f}, E {v(E['top_minus_bottom']['people']):+.1f})",
           f"N {gn:+.1f}, E {ge:+.1f}", gn >= 10 and gn < ge)]
    md += ["", "## Expectations (pre-registered)", ""] + rt.tbl(["expectation", "number", "held?"], [(x, y, "yes" if z else "NO") for x, y, z in ex])
    J["expectations"] = [dict(expectation=x, number=y, held=bool(z)) for x, y, z in ex]
    J.update(results=R_, cuts=cuts, sign="loss minus win, percentage points")
    (OUT / "memory_baseline.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "memory_baseline.json").write_text(json.dumps(J, indent=1, default=float), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
