"""Where does the SPF-style panel's accuracy come from? Ablations, probes and closed-loop sessions.

Reads the prob-framing runs written by experiments.llm.panel (see ARMS there) and compares every arm with
`full` on the same held-out decisions. 95% CIs resample players (player bootstrap, 1000 draws).
  - factorial: all 8 on/off mixes of traits, real-time spins and crowd -> each input's Shapley share
  - splits: crowd stop rate vs crowd stakes, PGSI with/without its cutoff label, last spin vs summary
  - probes: PGSI shuffled / fixed at 0, 8, 20; crowd stop rate scaled; last spin flipped loss<->win
    (the same flips are run through the GRU, which never saw PGSI)
  - other: 10 raw matched training decisions instead of crowd stats, a second sample, Sonnet
  - interventions: intervention-arm players with vs without a sentence describing the intervention
  - closed loop: whole sessions (spin returns drawn from training players' real spins), LLM vs GRU vs humans
  - recalibration and an LLM+GRU blend, fit on validation players, scored on test players

  python -m experiments.llm.ablation --closed      # simulate sessions (claude -p for the LLM), resumable
  python -m experiments.llm.ablation               # -> outputs/llm/ablation.md
"""
import argparse
import functools
import json
import re
import threading
import time
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import combinations
from math import factorial

import numpy as np
from scipy.stats import rankdata, spearmanr

from agents import features as F
from agents.data import load_task
from agents.data.common import by_split
from experiments.llm import panel as P
from agents.llm.client import QUICK, LLMClient
from experiments.llm.replay import OUT, decisions, guard

CELLS = {(1, 1, 1): "full", (0, 1, 1): "generic", (1, 0, 1): "no_rt", (0, 0, 1): "crowd_only",
         (1, 1, 0): "traits_no_crowd", (0, 1, 0): "rt_only", (1, 0, 0): "traits_only", (0, 0, 0): "bare"}
INPUTS = ["traits", "real-time spins", "crowd"]
CHIP, CAP = 0.10, 100  # sessions stop after CAP spins


def load(arm, frame="prob"):
    path = OUT / f"panel_{frame}_{arm}.jsonl"
    return {(r := json.loads(l))["key"]: r for l in path.open(encoding="utf-8")} if path.exists() else {}


def auc(y, p):
    """Chance the model ranks a random real stop above a random real bet (0.5 = no better than a coin)."""
    n1 = y.sum()
    n0 = len(y) - n1
    if not n1 or not n0:
        return np.nan
    r = rankdata(p)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


class Boot:
    """Player bootstrap over a fixed list of decision keys: ci(fn) where fn takes an index array."""
    def __init__(self, keys, pid, reps=1000):
        g = defaultdict(list)
        for i, k in enumerate(keys):
            g[pid[k]].append(i)
        groups = [np.array(v) for v in g.values()]
        rng = np.random.default_rng(0)
        self.draws = [np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
                      for _ in range(reps)]

    def ci(self, fn):
        return np.nanpercentile([fn(i) for i in self.draws], [2.5, 97.5])


def _logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def _logfit(X, y, ridge=1e-3):
    """Logistic regression weights [intercept, *coefs] by Newton's method (tiny ridge for stability)."""
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        H = X.T @ (X * (p * (1 - p))[:, None]) + ridge * np.eye(len(w))
        w -= np.linalg.solve(H, X.T @ (p - y) + ridge * w)
    return w


def fmt(v, ci=None, d=4):
    s = f"{v:+.{d}f}" if ci is not None else f"{v:.{d}f}"
    return s + (f" [{ci[0]:+.{d}f}, {ci[1]:+.{d}f}]" if ci is not None else "")


# ---------- GRU on any history (so it can face the same counterfactuals) ----------

class Gru:
    def __init__(self):
        import torch
        from agents import models
        self.torch, self.models = torch, models
        self.model, self.ck = models.load("roulette", "gru")

    def dist(self, history, start):
        """P(quit), P(k chips) for k = 1..20 at the decision after `history`."""
        xs, ss, bank = [], [], start
        for i in range(len(history) + 1):
            x, s = F.roulette(history[:i], bank, start, CHIP)
            xs.append(x), ss.append(s)
            if i < len(history):
                bank += history[i]["net"]
        with self.torch.no_grad():
            lg = self.model(self.torch.tensor([xs], dtype=self.torch.float32), self.torch.tensor([ss]))[0]
            return self.torch.softmax(self.models.split_heads(lg, self.ck["task"]["heads"])[0], -1)[-1].numpy()


# ---------- closed loop ----------

def _players(tr):
    return [p for p in by_split(load_task("roulette"), "test") if p["pid"] in tr and p["rounds"]]


def _legal(bank):
    bets = [round(k * CHIP, 2) for k in range(1, 21) if k * CHIP <= bank + 1e-9]
    return {"bets": bets, "min_bet": CHIP, "max_bet": bets[-1]} if bets else None


@functools.cache
def _returns():
    return np.array(load_task("roulette")["meta"]["returns"])


def session(p, decide, win=None, cap=CAP):
    """One simulated session: the real first stake, then `decide(d)` -> (p_stop 0-1, stake) each spin.
    Each spin pays stake x a return drawn from training players' real spins (their real mix of bets),
    or, with `win`, is an even-money bet won with that chance (the edge matrix)."""
    wheel = np.random.default_rng(zlib.crc32(f"wheel:{p['pid']}".encode()))   # same spins for every brain
    coin = np.random.default_rng(zlib.crc32(f"coin:{p['pid']}".encode()))
    h, bank, stake, steps = [], p["start"], p["rounds"][0]["bet"], []
    while True:
        if win is None:
            net = round(stake * (_returns()[wheel.integers(len(_returns()))] - 1), 2)
        else:
            net = stake if wheel.random() < win else -stake
        bank = round(bank + net, 2)
        h.append({"bet": stake, "net": net, "outcome": "win" if net > 0 else "loss"})
        legal = _legal(bank)
        if legal is None:
            return {"end": "bust", "spins": len(h), "final": bank, "steps": steps}
        if len(h) >= cap:
            return {"end": "cap", "spins": len(h), "final": bank, "steps": steps}
        cum = sum(r["net"] for r in h)
        d = {"key": f"closed:{zlib.crc32(str(p['pid']).encode())}:{len(h)}", "pid": p["pid"], "t": len(h),
             "history": list(h), "bankroll": bank, "legal": legal,
             "stratum": f"{h[-1]['outcome']}/{'up' if cum >= 0 else 'down'}"}
        ps, s = decide(d)
        quit = coin.random() < ps
        steps.append({"p": ps, "last": h[-1]["outcome"], "cum": cum, "stake": s, "prev": stake, "quit": quit})
        if quit:
            return {"end": "quit", "spins": len(h), "final": bank, "steps": steps}
        stake = min(max(round(round(s / CHIP) * CHIP, 2), CHIP), legal["max_bet"])


def closed(workers=10):
    tr, cr = P.traits(), P.crowd()
    players, gru = _players(tr), Gru()

    def gru_decide(p):
        def f(d):
            pr = gru.dist(d["history"], p["start"])
            k = int(np.argmax(pr[1:])) + 1
            return float(pr[0]), k * CHIP
        return f

    path = OUT / "closed_gru.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for p in players:
            f.write(json.dumps({"player": zlib.crc32(str(p["pid"]).encode())} | session(p, gru_decide(p))) + "\n")
    print(f"gru: {len(players)} sessions -> {path}")

    guard()
    llm = LLMClient(max_calls_per_session=10 ** 9)
    system = P.FRAMES["prob"]["system"]

    def llm_decide(d):
        r = _ask(llm, QUICK, system, P.prompt(d, tr[d["pid"]], cr, "full", "prob"), P.PROB_SCHEMA)
        return min(max(float(r["p_stop"]), 0.0), 100.0) / 100, float(r["stake"])

    _sessions(OUT / "closed_llm.jsonl", players, lambda p: session(p, llm_decide), workers)


EDGE = {"against": 0.45, "with": 0.55}   # real chance to win an even-money spin: -10% / +10% per spin
EDGE_PLAYERS, EDGE_CAP = 50, 40


def edge(workers=10):
    """2x2: told edge (against / with) x real edge (against / with), whole sessions. LLM in both framings
    ("act" plays, "prob" predicts a human); the GRU cannot read the told edge, so it shows the real one only."""
    tr, cr = P.traits(), P.crowd()
    players = _players(tr)
    players = [players[i] for i in sorted(np.random.default_rng(0).choice(len(players), EDGE_PLAYERS, replace=False))]
    gru = Gru()
    for real, w in EDGE.items():
        path = OUT / f"edge_gru_{real}.jsonl"
        with path.open("w", encoding="utf-8") as f:
            for p in players:
                def dec(d, p=p):
                    pr = gru.dist(d["history"], p["start"])
                    return float(pr[0]), (int(np.argmax(pr[1:])) + 1) * CHIP
                f.write(json.dumps({"player": zlib.crc32(str(p["pid"]).encode())} | session(p, dec, w, EDGE_CAP)) + "\n")
    guard()
    for frame in ("prob", "act"):
        system = P.FRAMES[frame]["system"]
        for told in EDGE:
            arm = f"edge_told_{told}"
            for real, w in EDGE.items():
                llm = LLMClient(max_calls_per_session=10 ** 9)

                def dec(d, frame=frame, arm=arm, llm=llm):
                    user = P.prompt(d, tr[d["pid"]], cr, arm, frame)
                    r = _ask(llm, QUICK, system, user, P.PROB_SCHEMA if frame == "prob" else P.SCHEMA)
                    if frame == "prob":
                        return min(max(float(r["p_stop"]), 0.0), 100.0) / 100, float(r["stake"])
                    return float(r["kind"] == "quit"), float(r["amount"])
                _sessions(OUT / f"edge_{frame}_{told}_{real}.jsonl", players,
                          lambda p, dec=dec, w=w: session(p, dec, w, EDGE_CAP), workers)


def _ask(llm, *a):
    """llm.ask with 3 tries (30 s apart): one glitchy reply must not stop a whole run of sessions."""
    for _ in range(3):
        if r := llm.ask(*a):
            return r
        time.sleep(30)
    raise RuntimeError(llm.last_error)


def _sessions(path, players, run, workers):
    """Run `run(p)` for every player not yet in `path`, in parallel; append one JSON row per session."""
    done = {json.loads(l)["player"] for l in path.open(encoding="utf-8")} if path.exists() else set()
    todo = [p for p in players if zlib.crc32(str(p["pid"]).encode()) not in done]
    print(f"{path.name}: {len(done)} done, {len(todo)} to go", flush=True)
    lock = threading.Lock()
    with path.open("a", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(run, p): p for p in todo}
        for i, fu in enumerate(as_completed(futs), 1):
            try:
                s = fu.result()
            except RuntimeError as e:
                ex.shutdown(cancel_futures=True)
                raise SystemExit(f"stopped: claude -p call failed ({e}); rerun to resume")
            with lock:
                f.write(json.dumps({"player": zlib.crc32(str(futs[fu]["pid"]).encode())} | s) + "\n")
                f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f"  {path.name} {i}/{len(todo)}", flush=True)


# ---------- report ----------

def _sess_row(name, ss, pg):
    """One markdown row of session outcomes (closed loop and edge matrix tables)."""
    sp = np.array([s["spins"] for s in ss])
    st = [x for s in ss for x in s["steps"]]

    def rate(f):
        v = [x["quit"] for x in st if f(x)]
        return 100 * np.mean(v) if v else np.nan
    rho = spearmanr([pg[s["player"]] for s in ss], sp)[0]
    return (f"| {name} | {len(ss)} | {np.median(sp):.0f} | {sp.mean():.1f} | "
            f"{100 * np.mean([s['end'] == 'quit' for s in ss]):.0f} | {100 * np.mean([s['end'] == 'bust' for s in ss]):.0f} | "
            f"{100 * np.mean([s['end'] == 'cap' for s in ss]):.0f} | {np.mean([s['final'] for s in ss]):.2f} | "
            f"{rate(lambda x: x['last'] == 'win') - rate(lambda x: x['last'] == 'loss'):+.1f} | "
            f"{rate(lambda x: x['cum'] < 0) - rate(lambda x: x['cum'] >= 0):+.1f} | {rho:+.2f} |")


def report():
    tr, cr = P.traits(), P.crowd()
    dec = {d["key"]: d for d in decisions("roulette") if d["pid"] in tr}
    pid = {k: d["pid"] for k, d in dec.items()}
    gru = P.model_stop("gru")
    arms = {a: r for a in P.ARMS if (r := load(a))}
    full = arms["full"]
    out = ["# Where does the panel's accuracy come from? (ablations and probes)", "",
           "SPF-style panel (Hansen et al. 2026) on Newall roulette, held-out test players, prob framing (the "
           "model gives a stop chance and a stake). Haiku 5.5 unless noted. Every arm is compared with `full` on "
           "the same decisions. Brackets are 95% player-bootstrap CIs. Brier = mean squared error of the stop "
           "chance (lower is better). AUC = chance a real stop gets a higher stop chance than a real bet "
           "(0.5 = coin flip). Stake error = mean absolute gap to the real stake when both the player and the "
           "model bet (the model's stop is sampled from its stop chance, seeded per decision). "
           "Code: `experiments/llm/ablation.py`, arms in `experiments/llm/panel.py`.", ""]

    def arrays(rows, keys):
        y = np.array([dec[k]["human"]["kind"] == "quit" for k in keys], float)
        p = np.array([rows[k]["p_stop"] for k in keys]) / 100
        # a sampled stop stores no stake, so stake error counts decisions where both the human and the model bet
        bet = np.array([dec[k]["human"]["kind"] == rows[k]["llm"]["kind"] == "bet" for k in keys])
        err = np.array([abs(rows[k]["llm"]["amount"] - dec[k]["human"]["amount"]) for k in keys])
        return y, p, bet, err

    def brier(y, p):
        return lambda i: np.mean((p[i] - y[i]) ** 2)

    # 1. factorial
    if all(a in arms for a in CELLS.values()):
        keys = sorted(set.intersection(*(set(arms[a]) for a in CELLS.values())))
        bt = Boot(keys, pid)
        A = {c: arrays(arms[a], keys) for c, a in CELLS.items()}
        y = A[(0, 0, 0)][0]
        metrics = {"Brier": lambda c, i: np.mean((A[c][1][i] - y[i]) ** 2),
                   "AUC": lambda c, i: auc(y[i], A[c][1][i]),
                   "stake error £": lambda c, i: np.mean(A[c][3][i][A[c][2][i]])}
        out += ["## 1. Full factorial: all 8 mixes of the three inputs", "",
                f"{len(keys)} decisions, {len({pid[k] for k in keys})} players. "
                f"Real stop rate {100 * y.mean():.1f}%.", "",
                "| traits | spins | crowd | arm | Brier | AUC | stake error £ | mean stop chance % |",
                "|---|---|---|---|---|---|---|---|"]
        alli = np.arange(len(keys))
        for c, a in CELLS.items():
            out.append(f"| {'yes' if c[0] else '–'} | {'yes' if c[1] else '–'} | {'yes' if c[2] else '–'} | {a} | "
                       f"{metrics['Brier'](c, alli):.4f} | {metrics['AUC'](c, alli):.3f} | "
                       f"{metrics['stake error £'](c, alli):.3f} | {100 * A[c][1].mean():.1f} |")
        ga = np.array([gru[k] for k in keys])
        cra = np.array([cr[P._bin(dec[k]["t"])]["quit"] / 100 for k in keys])
        out += [f"| | | | GRU (data-fit) | {np.mean((ga - y) ** 2):.4f} | {auc(y, ga):.3f} | – | {100 * ga.mean():.1f} |",
                f"| | | | crowd rate alone | {np.mean((cra - y) ** 2):.4f} | {auc(y, cra):.3f} | – | "
                f"{100 * cra.mean():.1f} |", ""]

        def shapley(m, i):
            v = {c: m(c, i) for c in CELLS}
            phi = []
            for j in range(3):
                s = 0.0
                for size in range(3):
                    for S in combinations([k for k in range(3) if k != j], size):
                        w = factorial(size) * factorial(3 - size - 1) / factorial(3)
                        a = tuple(1 if k in S else 0 for k in range(3))
                        b = tuple(1 if (k in S or k == j) else 0 for k in range(3))
                        s += w * (v[b] - v[a])
                phi.append(s)
            return phi
        out += ["Shapley share of each input: its average effect when added to every mix of the other two "
                "(the three shares add up to full minus bare). Negative Brier or stake error = helps; "
                "positive AUC = helps.", "", "| input | " + " | ".join(metrics) + " |", "|---|---|---|---|"]
        cis = {m: [bt.ci(lambda i, j=j, f=f: shapley(f, i)[j]) for j in range(3)] for m, f in metrics.items()}
        vals = {m: shapley(f, alli) for m, f in metrics.items()}
        for j, name in enumerate(INPUTS):
            out.append(f"| {name} | " + " | ".join(fmt(vals[m][j], cis[m][j], 4 if m == "Brier" else 3)
                                                     for m in metrics) + " |")
        out.append("")

    # 2. every arm vs full on its own decisions
    out += ["## 2. Every arm vs `full` on the same decisions", "",
            "| arm | n | Brier arm | Brier full | Δ Brier (arm − full) | AUC arm / full | stake error arm / full "
            "| mean stop chance % arm / full | Brier GRU |", "|---|---|---|---|---|---|---|---|---|"]
    for a, rows in arms.items():
        if a == "full":
            continue
        if a == "flip_last":
            continue  # the flipped decision is not the real one: no human answer to score against
        keys = sorted(k for k in rows if k in full and k in gru)
        if not keys:
            continue  # intervention arms: other players, reported in section 8
        y, p, bet, err = arrays(rows, keys)
        _, pf, _, errf = arrays(full, keys)
        bt = Boot(keys, pid)
        d = brier(y, p)(np.arange(len(y))) - brier(y, pf)(np.arange(len(y)))
        ci = bt.ci(lambda i: np.mean((p[i] - y[i]) ** 2) - np.mean((pf[i] - y[i]) ** 2))
        ga = np.array([gru[k] for k in keys])
        out.append(f"| {a} | {len(keys)} | {np.mean((p - y) ** 2):.4f} | {np.mean((pf - y) ** 2):.4f} | {fmt(d, ci)} | "
                   f"{auc(y, p):.3f} / {auc(y, pf):.3f} | {err[bet].mean():.3f} / {errf[bet].mean():.3f} | "
                   f"{100 * p.mean():.1f} / {100 * pf.mean():.1f} | {np.mean((ga - y) ** 2):.4f} |")
    out.append("")

    # 3. PGSI probes
    sw = [a for a in ("pgsi_0", "pgsi_8", "pgsi_20") if a in arms]
    if sw:
        keys = sorted(set.intersection(set(full), *(set(arms[a]) for a in sw)))
        bt = Boot(keys, pid)
        out += ["## 3. PGSI probes", "",
                f"**Dose sweep.** The same {len(keys)} decisions with PGSI shown as 0, 8 or 20 (everything else "
                "real). The GRU never sees PGSI, so its line is flat by design.", "",
                "| shown PGSI | mean stop chance % | mean stake £ |", "|---|---|---|"]
        P0 = {a: (np.array([arms[a][k]["p_stop"] for k in keys]), np.array([arms[a][k]["llm"]["amount"] for k in keys]))
              for a in sw}
        for a in sw:
            out.append(f"| {a.split('_')[1]} | {P0[a][0].mean():.1f} | {P0[a][1].mean():.2f} |")
        if "pgsi_0" in P0 and "pgsi_20" in P0:
            dp, ds = P0["pgsi_20"][0] - P0["pgsi_0"][0], P0["pgsi_20"][1] - P0["pgsi_0"][1]
            out += ["", f"PGSI 20 minus PGSI 0, same decisions: stop chance {fmt(dp.mean(), bt.ci(lambda i: dp[i].mean()), 1)} "
                        f"points, stake {fmt(ds.mean(), bt.ci(lambda i: ds[i].mean()), 3)} £."]
        out += ["", "Real players by PGSI band (every test decision):", "",
                "| band | decisions | players | stop % | mean stake £ when betting |", "|---|---|---|---|---|"]
        for name, lo, hi in [("0", 0, 0), ("1-2", 1, 2), ("3-7", 3, 7), ("8+", 8, 27)]:
            b = [d for d in dec.values() if lo <= tr[d["pid"]]["pgsi"] <= hi]
            bets = [d["human"]["amount"] for d in b if d["human"]["kind"] == "bet"]
            out.append(f"| {name} | {len(b)} | {len({d['pid'] for d in b})} | "
                       f"{100 * np.mean([d['human']['kind'] == 'quit' for d in b]):.1f} | {np.mean(bets):.2f} |")
        out.append("")
    if "pgsi_shuffle" in arms:
        shown = P.shuffled(tr)
        rows = arms["pgsi_shuffle"]
        per = defaultdict(list)
        for k, r in rows.items():
            if r["llm"]["kind"] == "bet":
                per[pid[k]].append(r["llm"]["amount"])
        ps = list(per)
        m = [np.mean(per[q]) for q in ps]
        rt, rs = spearmanr([tr[q]["pgsi"] for q in ps], m)[0], spearmanr([tr[shown[q]]["pgsi"] for q in ps], m)[0]
        out += [f"**Shuffled PGSI.** Each player shown another player's score. Model mean stake per player vs the "
                f"*true* PGSI: rho {rt:+.2f}. vs the *shown* (fake) PGSI: rho {rs:+.2f}. If the model used real "
                "signal, the true score would still line up; if it just reads the label, the fake one does. "
                "Brier change vs full is in section 2.", ""]

    # 4. crowd anchoring
    lv = [(x, a) for x, a in ((0.5, "crowd_x0.5"), (1, "full"), (2, "crowd_x2"), (4, "crowd_x4")) if a in arms]
    if len(lv) > 2:
        keys = sorted(set.intersection(*(set(arms[a]) for _, a in lv)))
        y = np.array([dec[k]["human"]["kind"] == "quit" for k in keys], float)
        sh0 = np.array([cr[P._bin(dec[k]["t"])]["quit"] for k in keys])
        out += ["## 4. Crowd anchoring: the shown crowd stop rate scaled, nothing else changed", "",
                f"{len(keys)} decisions. Pass-through = how much of the change in the shown rate shows up in the "
                "model's stop chance (1 = copies it, 0 = ignores it).", "",
                "| shown rate × | mean shown % | mean stop chance % | Brier | pass-through vs ×1 |", "|---|---|---|---|---|"]
        base = np.array([arms["full"][k]["p_stop"] for k in keys])
        for x, a in lv:
            sh = np.minimum(100, sh0 * x)
            p = np.array([arms[a][k]["p_stop"] for k in keys])
            pt = (p.mean() - base.mean()) / (sh.mean() - sh0.mean()) if x != 1 else np.nan
            out.append(f"| {x} | {sh.mean():.1f} | {p.mean():.1f} | {np.mean((p / 100 - y) ** 2):.4f} | "
                       f"{'–' if x == 1 else f'{pt:.2f}'} |")
        out.append("")

    # 5. flip the last spin
    if "flip_last" in arms:
        g = Gru()
        start = {p["pid"]: p["start"] for p in by_split(load_task("roulette"), "test")}
        keys = sorted(k for k in arms["flip_last"] if k in full)
        dp, ds, dg, sign = [], [], [], []
        for k in keys:
            d, fl = dec[k], arms["flip_last"][k]
            s = 1 if d["history"][-1]["outcome"] == "loss" else -1   # +: (win version) − (loss version)
            v = P.view(d, tr, cr, "flip_last")[0]
            dp.append(s * (fl["p_stop"] - full[k]["p_stop"]))
            ds.append(s * (fl["llm"]["amount"] - full[k]["llm"]["amount"]))
            dg.append(s * 100 * (g.dist(v["history"], start[d["pid"]])[0] - g.dist(d["history"], start[d["pid"]])[0]))
            sign.append(s)
        dp, ds, dg = map(np.array, (dp, ds, dg))
        bt = Boot(keys, pid)
        em = [d for d in dec.values() if abs(abs(d["history"][-1]["net"]) - d["history"][-1]["bet"]) < 1e-9]
        hq = {o: 100 * np.mean([d["human"]["kind"] == "quit" for d in em if d["history"][-1]["outcome"] == o])
              for o in ("win", "loss")}
        out += ["## 5. Flip the last spin (loss <-> win), everything before it real", "",
                f"{len(keys)} decisions whose last spin was even money. Effect = (last spin won) − (last spin lost) "
                "for the same decision. The balance moves by twice the stake with it, as it would in real play.", "",
                "| who | stop chance, win − loss (points) | stake, win − loss (£) |", "|---|---|---|",
                f"| LLM (prob/full) | {fmt(dp.mean(), bt.ci(lambda i: dp[i].mean()), 1)} | "
                f"{fmt(ds.mean(), bt.ci(lambda i: ds[i].mean()), 3)} |",
                f"| GRU (data-fit) | {fmt(dg.mean(), bt.ci(lambda i: dg[i].mean()), 1)} | – |",
                f"| real players (not paired: after-win vs after-loss decisions) | {hq['win'] - hq['loss']:+.1f} | – |", ""]

    # 6. second sample
    if "rep2" in arms:
        keys = sorted(set(arms["rep2"]) & set(full))
        y, p2, _, _ = arrays(arms["rep2"], keys)
        _, p1, _, _ = arrays(full, keys)
        avg = (p1 + p2) / 2
        out += ["## 6. Same prompt, second sample", "",
                f"{len(keys)} decisions. Correlation of the two stop chances: {np.corrcoef(p1, p2)[0, 1]:.2f}. "
                f"Mean gap: {100 * np.mean(np.abs(p1 - p2)):.1f} points. Brier first / second / average of both: "
                f"{np.mean((p1 - y) ** 2):.4f} / {np.mean((p2 - y) ** 2):.4f} / {np.mean((avg - y) ** 2):.4f}.", ""]

    # 7. act framing with Sonnet
    act = load("sonnet", "act")
    if act:
        q = 100 * np.mean([r["llm"]["kind"] == "quit" for r in act.values()])
        hq = 100 * np.mean([r["human"]["kind"] == "quit" for r in act.values()])
        out += ["## 7. Playing the gambler with a bigger model", "",
                f"Sonnet 5.5, act framing (\"you are a participant\"), full prompt, {len(act)} decisions: it stopped "
                f"{q:.0f}% of the time (real players {hq:.0f}%; Haiku stopped 100%).", ""]
    # 7b. does a full character make the act framing gamble? (issue #28)
    pa = {a: load(a, "act") for a in ("full", "persona", "persona_fluff", "persona_risk")}
    if all(pa.values()):
        pid = {d["key"]: d["pid"] for d in decisions("roulette")}
        risk = defaultdict(list)  # 0 = told "you love taking risks", 1 = "you avoid risks" (same draw as panel.persona)
        for k, r in pa["persona_risk"].items():
            rng = np.random.default_rng(zlib.crc32(pid[k].encode()))
            rng.integers(6)
            risk[int(rng.integers(2))].append(r["llm"]["kind"] == "quit")
        stop = lambda rs: 100 * np.mean([r["llm"]["kind"] == "quit" for r in rs])
        out += ["Haiku, act framing, the same 200 test decisions with a full character (issue #28):", "",
                "| prompt | decisions | stopped % |", "|---|---|---|"]
        out += [f"| {a} | {len(rs)} | {stop(rs.values()):.1f} |" for a, rs in pa.items()]
        out += [f"| persona_risk, told \"you love taking risks\" | {len(risk[0])} | {100 * np.mean(risk[0]):.1f} |",
                f"| persona_risk, told \"you avoid risks\" | {len(risk[1])} | {100 * np.mean(risk[1]):.1f} |",
                f"| real players | {len(pa['full'])} | "
                f"{100 * np.mean([r['human']['kind'] == 'quit' for r in pa['full'].values()]):.1f} |", ""]

    # 8. interventions the data-fit models never saw
    ints = [k for k in P.NOTES if f"int_{k}" in arms and f"int_{k}_none" in arms]
    if ints:
        g = Gru()
        ctrl = defaultdict(lambda: [0, 0])  # (study prefix, bin) -> [stops, decisions], all control players
        for sp in ("train", "val", "test"):
            for d in decisions("roulette", sp):
                c = ctrl[(d["pid"][:3], P._bin(d["t"]))]
                c[0] += d["human"]["kind"] == "quit"
                c[1] += 1
        out += ["## 8. Interventions no model was fit on", "",
                "Players from the studies' intervention arms, teacher-forced as before. Each decision is asked twice: "
                "with one sentence describing the intervention, and without it. Predicted effect = stop chance with "
                "the sentence − without (same decisions). Real effect = the arm players' stop rate − the same "
                "study's control players' stop rate at the same spin count. The papers: the 60-second speed limit "
                "cut spending (Newall 2022); the \"take time to think\" banner and pop-up had no credible effect "
                "(Newall 2023).", "",
                "| intervention | decisions | real effect (points) | LLM predicted effect (points) | Brier with / "
                "without sentence | Brier GRU | Brier control rate |", "|---|---|---|---|---|---|---|"]
        for k in ints:
            w, wo = arms[f"int_{k}"], arms[f"int_{k}_none"]
            keys = sorted(set(w) & set(wo))
            ad = {d["key"]: d for d in decisions("roulette", k)}
            start = {p["pid"]: p["start"] for p in by_split(load_task("roulette"), k)}
            y = np.array([ad[q]["human"]["kind"] == "quit" for q in keys], float)
            pw, po = (np.array([a[q]["p_stop"] for q in keys]) / 100 for a in (w, wo))
            cb = np.array([(lambda c: c[0] / c[1])(ctrl[(ad[q]["pid"][:3], P._bin(ad[q]["t"]))]) for q in keys])
            pg = np.array([g.dist(ad[q]["history"], start[ad[q]["pid"]])[0] for q in keys])
            bt = Boot(keys, {q: ad[q]["pid"] for q in keys})
            real, pred = y - cb, pw - po
            out.append(f"| {k} | {len(keys)} | {fmt(100 * real.mean(), bt.ci(lambda i: 100 * real[i].mean()), 1)} | "
                       f"{fmt(100 * pred.mean(), bt.ci(lambda i: 100 * pred[i].mean()), 1)} | "
                       f"{np.mean((pw - y) ** 2):.4f} / {np.mean((po - y) ** 2):.4f} | {np.mean((pg - y) ** 2):.4f} | "
                       f"{np.mean((cb - y) ** 2):.4f} |")
        out.append("")

    # 9. closed loop
    cl = {w: [json.loads(l) for l in (OUT / f"closed_{w}.jsonl").open(encoding="utf-8")]
          for w in ("llm", "gru") if (OUT / f"closed_{w}.jsonl").exists()}
    if cl:
        players = _players(tr)
        hum = []
        for p in players:
            steps = [{"last": p["rounds"][t - 1]["outcome"], "cum": sum(r["net"] for r in p["rounds"][:t]),
                      "quit": t == len(p["rounds"])} for t in range(1, len(p["rounds"]) + 1)
                     if t < len(p["rounds"]) or p["quit"]]
            hum.append({"player": zlib.crc32(str(p["pid"]).encode()), "spins": len(p["rounds"]),
                        "end": "quit" if p["quit"] else "bust",
                        "final": round(p["start"] + sum(r["net"] for r in p["rounds"]), 2), "steps": steps})
        cl = {"real players": hum} | cl
        pg = {zlib.crc32(str(p["pid"]).encode()): tr[p["pid"]]["pgsi"] for p in players}
        out += ["## 9. Closed loop: whole sessions", "",
                "Each test player's session starts from their real first stake. Each spin pays the stake times a "
                "return drawn from training players' real spins (so the real mix of bet types). The brain decides "
                f"every spin until it stops, goes bust, or hits {CAP} spins. The LLM and the GRU get the same "
                "draws. The real players' sessions are what they actually did: a reference, not a pairing.", "",
                "| who | sessions | median spins | mean spins | stopped % | bust % | hit cap % | mean final £ "
                "| stop after win − after loss (points) | stop when down − up (points) | rho(PGSI, spins) |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        out += [_sess_row(w, ss, pg) for w, ss in cl.items()] + [""]

    # 12. edge matrix
    em = {(f, t, r): [json.loads(l) for l in pth.open(encoding="utf-8")]
          for f in ("prob", "act") for t in EDGE for r in EDGE if (pth := OUT / f"edge_{f}_{t}_{r}.jsonl").exists()}
    if em:
        pg = {zlib.crc32(str(p["pid"]).encode()): tr[p["pid"]]["pgsi"] for p in _players(tr)}
        out += ["## 10. Edge matrix: what the screen says about the odds × what the odds really are", "",
                f"Whole sessions for {EDGE_PLAYERS} test players (seeded pick), even-money spins, at most "
                f"{EDGE_CAP} spins. Told: the prompt says the game pays back £0.90 (house edge) or £1.10 (player "
                "edge) per £1. Real: the simulated wheel wins 45% (−10% per spin) or 55% (+10%). \"act\" = the "
                "model plays the participant; \"prob\" = the model predicts a real participant. The GRU cannot read "
                "what the screen says, so it shows the effect of the real edge alone. Same wheel draws in every cell.",
                "", "| who | sessions | median spins | mean spins | stopped % | bust % | hit cap % | mean final £ "
                "| stop after win − after loss (points) | stop when down − up (points) | rho(PGSI, spins) |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for (f, t, r), ss in em.items():
            out.append(_sess_row(f"{f}: told {t}, really {r}", ss, pg))
        for r in EDGE:
            if (pth := OUT / f"edge_gru_{r}.jsonl").exists():
                out.append(_sess_row(f"GRU: really {r}", [json.loads(l) for l in pth.open(encoding="utf-8")], pg))
        out.append("")

    # 11. recalibrate and blend, fit on validation players only
    if "val_full" in arms:
        g = Gru()

        def feats(split, rows):
            ds = {d["key"]: d for d in decisions("roulette", split)}
            start = {p["pid"]: p["start"] for p in by_split(load_task("roulette"), split)}
            keys = sorted(k for k in rows if k in ds)
            y = np.array([ds[k]["human"]["kind"] == "quit" for k in keys], float)
            zl = _logit(np.array([rows[k]["p_stop"] for k in keys]) / 100)
            zg = _logit(np.array([gru[k] if k in gru else g.dist(ds[k]["history"], start[ds[k]["pid"]])[0]
                                  for k in keys]))
            return keys, y, zl, zg
        _, yv, lv_, gv = feats("val", arms["val_full"])
        keys, y, zl, zg = feats("test", full)
        fits = {"LLM as is": 1 / (1 + np.exp(-zl)), "GRU as is": 1 / (1 + np.exp(-zg))}
        for name, xv, xt in (("LLM recalibrated", [lv_], [zl]), ("GRU recalibrated", [gv], [zg]),
                             ("LLM + GRU blend", [lv_, gv], [zl, zg])):
            w = _logfit(np.column_stack(xv), yv)
            fits[name] = 1 / (1 + np.exp(-(w[0] + np.column_stack(xt) @ w[1:])))
        bt = Boot(keys, pid)
        ref = fits["GRU recalibrated"]
        out += ["## 11. Can the LLM add to the data-fit model? (fit on validation players, scored on test)", "",
                f"Recalibration = a 2-number logistic fix of the stop chance; blend = logistic mix of the LLM and GRU "
                f"stop chances. Fit on {len(yv)} validation-player decisions (LLM run with the full prompt), scored "
                f"on {len(keys)} test decisions. If the blend beats the recalibrated GRU, the LLM carries signal the "
                "GRU lacks.", "", "| model | Brier | AUC | Δ Brier vs recalibrated GRU |", "|---|---|---|---|"]
        for name, p in fits.items():
            dd = np.mean((p - y) ** 2) - np.mean((ref - y) ** 2)
            ci = bt.ci(lambda i, p=p: np.mean((p[i] - y[i]) ** 2) - np.mean((ref[i] - y[i]) ** 2))
            out.append(f"| {name} | {np.mean((p - y) ** 2):.4f} | {auc(y, p):.3f} | "
                       f"{'–' if p is ref else fmt(dd, ci)} |")
        out.append("")

    # 10. what the model says it used
    cues = {"crowd / base rate": r"\d+%|base rate|group|earlier players|stop rate|others",
            "PGSI / problem gambling": r"pgsi|problem gambl|gambling problem|risk",
            "balance / up or down": r"balance|up £|down £|ahead|behind|profit|net [+-]|gain",
            "last spin / streak": r"last spin|just (won|lost)|recent (win|loss)|streak|after (a|the) (win|loss)",
            "house edge / expected value": r"house edge|expected value|negative ev|\bev\b|odds"}
    out += ["## 12. What the model says it used", "",
            "Share of the one-sentence reasons that mention each cue (simple word match, so a rough guide).", "",
            "| arm | n | " + " | ".join(cues) + " |", "|---|---|" + "---|" * len(cues)]
    for a in ("full", "generic", "traits_no_crowd", "no_rt", "sonnet", "examples", "int_delay", "int_banner"):
        if a in arms:
            th = [r["thought"].lower() for r in arms[a].values()]
            out.append(f"| {a} | {len(th)} | " + " | ".join(
                f"{100 * np.mean([bool(re.search(c, t)) for t in th]):.0f}%" for c in cues.values()) + " |")
    out.append("")

    path = OUT / "ablation.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\n-> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--closed", action="store_true", help="simulate whole sessions (LLM calls via claude -p)")
    ap.add_argument("--edge", action="store_true", help="run the told-edge x real-edge session matrix")
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.closed:
        return closed(args.workers)
    if args.edge:
        return edge(args.workers)
    report()


if __name__ == "__main__":
    main()
