"""Red team for experiments/agent_reactions.py (issue: "Red team: agent reactions").

Claim under attack: "LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good;
models fit to data reproduce it." Eight checks are fixed in context/prereg-agent-reactions-addendum-2026-11-10.md
(Part B). Checks 2-7 reuse the cached LLM answers and the same fitting code. Checks 1 and 8 make new `claude -p`
calls (laptop, 3 at a time, own cache file so the main cache is never changed).

    python -m experiments.agent_reactions_redteam --llm check1     # 800 Haiku calls, one action each
    python -m experiments.agent_reactions_redteam --llm check8     # 200 Sonnet calls, default effort
    python -m experiments.agent_reactions_redteam                  # fit/load A0-A2, run all checks, write report

Writes outputs/analysis/agent_reactions_redteam.md and .json. Aggregates only: no ids or raw rows.
CPU only. Every range is a 95% range from 500 bootstrap repeats that resample players.
"""
from experiments import agent_reactions as ar          # sets CUDA_VISIBLE_DEVICES="" and the claude-cli backend

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import torch

from agents.llm.client import CLI_DIR, DEEP, PAID_ENV, PRICES, QUICK
from agents.models.gru import GRU
from agents.paths import DATA
from analysis import bet_trials as bt

OUT, CACHE, NL = ar.OUT, ar.CACHE, chr(10)
CLASSES, G = ar.CLASSES, ("E", "N")
RFILE = CACHE / "agent_reactions_redteam_llm.jsonl"
CAP = 9.0                                              # hard stop for new calls (the limit is 10 USD)
N_C1, N_C8 = 200, 50
LAB = ["reverses", "mutes", "reproduces", "overshoots"]
_lock, _stop, _spent = threading.Lock(), [False], [0.0]


# ================================================================== small stats helpers
def pm(bs, v, m, equal=False):
    """(point, 500 bootstrap values) of the mean of v over rows in m. equal=True gives every player the same weight."""
    ok = m & np.isfinite(v)
    s, n = np.bincount(bs.c[ok], v[ok], bs.P), np.bincount(bs.c[ok], None, bs.P).astype(float)
    if equal:
        with np.errstate(invalid="ignore", divide="ignore"):
            s = np.where(n > 0, s / n, 0.0)
        n = (n > 0).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return float(s.sum() / n.sum()), (bs.B @ s) / (bs.B @ n)


def rg(bo):
    return np.nanpercentile(bo, [2.5, 97.5]) if np.isfinite(bo).any() else np.array([np.nan, np.nan])


def R(pt, bo, **kw):
    lo, hi = rg(bo)
    return dict(effect=float(pt), ci_lo=float(lo), ci_hi=float(hi), **kw)


def F1(r, nd=1):
    if r is None or not np.isfinite(r["effect"]):
        return "-"
    return f"{r['effect']:+.{nd}f} [{r['ci_lo']:+.{nd}f}, {r['ci_hi']:+.{nd}f}]"


def lab_of(s):
    return "reverses" if s < 0 else "mutes" if s < 0.5 else "reproduces" if s <= 1.5 else "overshoots"


def share(a, h):
    """a, h = (point, boot) pairs. Share = agent / human with a bootstrap range and the chance of each label."""
    (ap, ab), (hp, hb) = a, h
    with np.errstate(invalid="ignore", divide="ignore"):
        sb = ab / hb
    s = ap / hp
    lo, hi = rg(sb)
    P = {"reverses": float((sb < 0).mean()), "mutes": float(((sb >= 0) & (sb < .5)).mean()),
         "reproduces": float(((sb >= .5) & (sb <= 1.5)).mean()), "overshoots": float((sb > 1.5).mean())}
    hlo, hhi = rg(hb)
    return dict(share=float(s), lo=float(lo), hi=float(hi), label=lab_of(s), p_label=P, firm=bool(lab_of(lo) == lab_of(hi)),
                human_excludes_0=bool(hlo > 0 or hhi < 0), p_below_half=float((sb < .5).mean()),
                p_repro=P["reproduces"])


def FS(d):
    if d is None:
        return "-"
    return f"{d['share']:.2f} [{d['lo']:.2f}, {d['hi']:.2f}] {d['label']}" + ("" if d["firm"] else " (not firm)")


def tbl(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]


# ================================================================== evaluation sets
class Hum:
    """Human weighted effects (bet_trials estimator) on all players or on test players only (paired draws with Ev)."""

    def __init__(self, f, g, test_only):
        t = f[f["trial"]]
        self.t, self.g = (t[t["test"]] if test_only else t).reset_index(drop=True), g
        (self.est,) = bt.setup(self.t)
        self.sub = ar.subsets(self.t, g)

    def eff(self, c, m=None, equal=False, mix=False):
        """(point, boot, info). mix=True: E = 50/50 of middle odds and safe bets, as in the main report."""
        if mix and self.g == "E":
            m0 = np.ones(len(self.t), bool) if m is None else m
            a, b = (self.est.diff(c, m0 & self.sub[k], equal=equal) for k in ("mid", "safe"))
            lv = dict(win_level=.5 * (a["win_level"] + b["win_level"]), loss_level=.5 * (a["loss_level"] + b["loss_level"]))
            return .5 * (a["effect"] + b["effect"]), .5 * (a["boot"] + b["boot"]), lv
        r = self.est.diff(c, m, equal=equal)
        return r["effect"], r["boot"], dict(win_level=r["win_level"], loss_level=r["loss_level"], n_win=r["n_win"], n_loss=r["n_loss"])


class Ev:
    """Rows of one frame scored for one agent family, with a player bootstrap (seed 0, as everywhere in this project)."""

    def __init__(self, f, g, rows):
        self.f, self.g, self.rows = f, g, np.asarray(rows, int)
        self.t = f.iloc[self.rows].reset_index(drop=True)
        self.bs, self.sub = ar.Boot(self.t["pid"].to_numpy()), ar.subsets(self.t, g)

    def d(self, Pw, Pl, c):
        k = CLASSES.index(c)
        return 100 * (Pw[self.rows, k] - Pl[self.rows, k])

    def eff(self, Pw, Pl, c, m=None, equal=False, mix=False):
        v, n = self.d(Pw, Pl, c), len(self.t)
        m0 = np.ones(n, bool) if m is None else m
        if mix and self.g == "E":
            (a, ab), (b, bb) = (pm(self.bs, v, m0 & self.sub[k], equal) for k in ("mid", "safe"))
            return .5 * (a + b), .5 * (ab + bb)
        return pm(self.bs, v, m0, equal)

    def level(self, P, c, m=None):
        k = CLASSES.index(c)
        m0 = np.ones(len(self.t), bool) if m is None else m
        return float(100 * np.nanmean(P[self.rows, k][m0]))


def wcorr(x, y, w):
    w = w / w.sum(-1, keepdims=True)
    mx, my = (w * x).sum(-1, keepdims=True), (w * y).sum(-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (w * (x - mx) * (y - my)).sum(-1) / np.sqrt((w * (x - mx) ** 2).sum(-1) * (w * (y - my) ** 2).sum(-1))


def strength(f):
    """In the history an agent is shown (last 30 bets before the latest, plus the latest stake): raise rate after a
    loss minus raise rate after a win, in points. NaN unless the window holds at least one of each. Past bets only."""
    n, st, win = len(f), f["stake"].to_numpy(float), f["win"].to_numpy(bool)
    r = np.r_[st[1:] > st[:-1] + 1e-9, False].astype(float)               # bet j+1 has a larger stake than bet j
    lost, won = (~win).astype(float), win.astype(float)
    cs = lambda a: np.r_[0.0, np.cumsum(a)]
    cRL, cNL, cRW, cNW = cs(r * lost), cs(lost), cs(r * won), cs(won)
    i = np.arange(n)
    a = np.maximum(f["row_start"].to_numpy(int), i - 30)                   # same window as ar.history(..., 30)
    rl, nl, rw, nw = cRL[i] - cRL[a], cNL[i] - cNL[a], cRW[i] - cRW[a], cNW[i] - cNW[a]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where((nl > 0) & (nw > 0), 100 * (rl / nl - rw / nw), np.nan)


# ================================================================== A0-A2 (refit with the main code, cached)
def models(f, g):
    npz, pt = CACHE / f"redteam_models_{g}.npz", CACHE / f"redteam_gru_{g}.pt"
    if npz.exists() and pt.exists():
        z = np.load(npz)
        return {k: z[k] for k in z.files}
    X, made = ar.three_inputs(f), []

    class Cap(GRU):                                       # lets us keep the model that fit_a2 trains (same code, same seed)
        def __init__(s, *a, **k):
            super().__init__(*a, **k)
            made.append(s)
    ar.GRU = Cap
    try:
        P0 = ar.fit_a0(f)
        P1w, P1l, _ = ar.fit_a1(f, X)
        P2w, P2l, P2a, info = ar.fit_a2(f, X)
    finally:
        ar.GRU = GRU
    torch.save(made[-1].state_dict(), pt)
    d = dict(P0w=P0[0], P0l=P0[1], P1w=P1w, P1l=P1l, P2w=P2w, P2l=P2l, P2a=P2a)
    np.savez(npz, **d)
    return d


# ================================================================== LLM calls (own cache, own spend counter)
def rkey(model, system, user, schema, effort, draw=None):
    """draw=None keeps every old key. A draw index (not part of the prompt) gives repeated identical prompts fresh answers."""
    return hashlib.sha256(json.dumps([model, system, user, schema, effort or "default"] + ([] if draw is None else [draw])).encode()).hexdigest()


def rload():
    c = {}
    if RFILE.exists():
        for line in RFILE.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            c[r["k"]] = r
    _spent[0] = sum(r.get("usd", 0.0) for r in c.values())
    return c


def v_chances(o):
    return {c: float(o[c]) for c in CLASSES} if all(isinstance(o.get(c), (int, float)) for c in CLASSES) and sum(o[c] for c in CLASSES) > 0 else None


def v_action(o):
    return {"action": o["action"]} if o.get("action") in CLASSES else None


def rcall(rc, model, system, user, schema, effort, valid, draw=None):
    """One cached `claude -p` call. effort=None leaves the flag out (the model's default). Same flags as LLMClient."""
    k = rkey(model, system, user, schema, effort, draw)
    if k in rc:
        return rc[k]["out"]
    if _stop[0]:
        return None
    ar.wait_for_ram()
    CLI_DIR.mkdir(exist_ok=True)
    env = {a: b for a, b in __import__("os").environ.items() if a not in PAID_ENV}
    cmd = [shutil.which("claude"), "-p", "--model", model, "--system-prompt", system, "--tools", "", "--setting-sources", "local",
           "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"] + (["--effort", effort] if effort else []) + \
          ["--output-format", "json", "--json-schema", json.dumps(schema)]
    for attempt in range(3):
        try:
            p = subprocess.run(cmd, input=user, capture_output=True, text=True, encoding="utf-8", cwd=CLI_DIR, env=env, timeout=300)
            r = json.loads(p.stdout)
        except Exception:
            time.sleep(3 + 3 * attempt)
            continue
        u = r.get("usage", {})
        pi, po, pr, pw = PRICES.get(model, PRICES[DEEP])
        usd = (u.get("input_tokens", 0) * pi + u.get("output_tokens", 0) * po + u.get("cache_read_input_tokens", 0) * pr +
               u.get("cache_creation_input_tokens", 0) * pw) / 1e6
        with _lock:
            _spent[0] += usd
            if _spent[0] > CAP:
                _stop[0] = True
        o = r.get("structured_output")
        v = valid(o) if (isinstance(o, dict) and not r.get("is_error")) else None
        if v is not None:
            with _lock:
                rc[k] = dict(k=k, model=model, effort=effort or "default", out=v, usd=usd)
                with open(RFILE, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rc[k]) + NL)
            return v
        time.sleep(2 + 3 * attempt)
    return None


# check 1: one action instead of four chances. Only the last instruction (and the matching sentence of the system prompt) changes.
OLD_Q = ("What will this player do next? Give the chance in percent of each option below. The four chances must be whole "
         "numbers that add to 100. Reply with the JSON object only.")
NEW_Q = "What will this player do next? Pick the one option below that this player is most likely to choose. Reply with the JSON object only."
OLD_S = "Predict what this player will do next, as chances in percent. The four chances must add to 100."
NEW_S = "Predict what this player will do next. Pick the single most likely option."


def single_prompt(f, i, g, won):
    u = ar.build_prompt(f, int(i), g, won)
    assert OLD_Q in u and OLD_S in ar.SYSTEM
    return ar.SYSTEM.replace(OLD_S, NEW_S), u.replace(OLD_Q, NEW_Q)


def single_schema(g, i):
    return {"type": "object", "properties": {"action": {"type": "string", "enum": ar.order_for(g, int(i))}},
            "required": ["action"], "additionalProperties": False}


def jobs(F, which):
    S, J = {g: ar.sample(F[g], g) for g in G}, []
    for g in G:
        if which == "check1":
            for i in S[g][:N_C1]:
                for w in (True, False):
                    sy, u = single_prompt(F[g], i, g, w)
                    assert not ar.FORBIDDEN.search(u) and not ar.FORBIDDEN.search(sy)
                    J.append((QUICK, sy, u, single_schema(g, i), "low", v_action))
        else:
            for i in S[g][:N_C8]:
                for w in (True, False):
                    J.append((DEEP, ar.SYSTEM, ar.build_prompt(F[g], int(i), g, w), ar.schema_for(g, int(i)), None, v_chances))
    return J


def run_llm(which):
    F = {g: ar.load(g) for g in G}
    rc, J = rload(), jobs(F, which)
    print(f"{which}: {len(J)} calls, already spent {_spent[0]:.2f} USD", flush=True)
    t0, done = time.time(), [0]

    def one(j):
        o = rcall(rc, *j[:1], *j[1:])
        with _lock:
            done[0] += 1
            if done[0] % 25 == 0:
                print(f"{done[0]}/{len(J)} spent {_spent[0]:.2f} USD, {time.time() - t0:.0f}s", flush=True)
        return o
    if which == "check8":                                  # pilot: 6 calls, project the cost before going on
        with ThreadPoolExecutor(3) as ex:
            list(ex.map(one, J[:6]))
        per = _spent[0] / max(1, len(rc))
        proj = _spent[0] + per * max(0, len(J) - len(rc))
        print(f"pilot: {per:.4f} USD per call, projected total {proj:.2f} USD", flush=True)
        if proj > CAP:
            print("projected spend passes the cap: stopping", flush=True)
            return
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(one, J))
    print(f"done {sum(r is not None for r in res)}/{len(J)}, spent {_spent[0]:.2f} USD, stopped_for_cap {_stop[0]}", flush=True)


def pair_arrays(F, g, idx, kind, rc):
    """(Pw, Pl, done) full-length arrays for the new agents. kind: 'one' (single action, one-hot) or 'deep' (Sonnet, default effort)."""
    f = F[g]
    Pw, Pl = (np.full((len(f), 4), np.nan) for _ in range(2))
    for i in idx:
        got = []
        for w in (True, False):
            if kind == "one":
                sy, u = single_prompt(f, i, g, w)
                o = rc.get(rkey(QUICK, sy, u, single_schema(g, i), "low"))
            else:
                o = rc.get(rkey(DEEP, ar.SYSTEM, ar.build_prompt(f, int(i), g, w), ar.schema_for(g, int(i)), None))
            got.append(o["out"] if o else None)
        if all(got):
            for P, o in zip((Pw, Pl), got):
                if kind == "one":
                    v = np.array([1.0 if c == o["action"] else 0.0 for c in CLASSES])
                else:
                    v = np.array([o[c] for c in CLASSES], float)
                    v = v / v.sum()
                P[i] = v
    return Pw, Pl, np.array([i for i in idx if not np.isnan(Pw[i, 0])], int)


# ================================================================== check 6: code audit (small tests)
NUM = r"(\d+(?:\.\d+)?(?:e[+-]\d+)?)"


def near(a, b, rel=0.012, ab=0.006):
    return abs(a - b) <= max(ab, rel * abs(b))


def derived_independent(f, g):
    """Plain loops: bets so far in the session, result so far, earlier sessions, starting balance, session start row."""
    pid, st, win, netW = f["pid"].to_numpy(), f["stake"].to_numpy(float), f["win"].to_numpy(bool), f["netW"].to_numpy(float)
    n = len(f)
    t = f["t"].to_numpy(float) if g == "E" else None
    ret, bef = (f["ret"].to_numpy(float), f["before"].to_numpy(float)) if g == "N" else (None, None)
    cnt, run, nprev, start, sbal, rs = (np.zeros(n) for _ in range(6))
    c = r = sc = s0 = 0
    b0 = 0.0
    for i in range(n):
        newp = i == 0 or pid[i] != pid[i - 1]
        new = newp or (g == "E" and t[i] - t[i - 1] > 1800)
        if newp:
            sc, b0 = 0, (bef[i] if g == "N" else 0.0)
        elif new:
            sc += 1
        if new:
            c, r, s0 = 0, 0.0, i
        cnt[i], run[i], nprev[i], start[i], sbal[i] = c, r, sc, s0, b0
        r += (ret[i] - st[i]) if g == "N" else (netW[i] if win[i] else -st[i])
        c += 1
    return dict(cnt_before=cnt, run_before=run, nprev=nprev, row_start=start, start_bal=sbal)


def audit(F, M):
    """Returns list of (test name, passed, detail). Every test is small and independent of the main code's own bookkeeping."""
    res, S = [], {g: ar.sample(F[g], g) for g in G}
    IND = {g: derived_independent(F[g], g) for g in G}

    def add(name, ok, detail):
        res.append((name, bool(ok), detail))

    # T1 derived columns of the history agree with an independent loop over all bets
    for g in G:
        f, d = F[g], IND[g]
        gaps = {k: float(np.abs(f[k].to_numpy(float) - d[k]).max()) for k in d if k in f and not (g == "E" and k == "start_bal")}
        add(f"T1 history columns ({g}): bets so far, result so far, sessions, session start, start balance = independent loop",
            max(gaps.values()) < 1e-6, "largest gaps " + ", ".join(f"{k} {v:.1e}" for k, v in gaps.items()))

    # T2 hypothetical win pays what a real win pays
    d = pd.concat([pd.read_csv(DATA / f"dice/etheroll/data/c{i}.csv", sep=";") for i in range(1, 5)], ignore_index=True)
    w = d[d["Result"] == "won"].copy()
    w["pe"] = pd.to_numeric(w["Paid_ETH"].astype(str).str.extract(r"([\d.]+)")[0], errors="coerce")
    w = w[w["pe"] >= 0.5]
    pw_ = (w["Chance"] - 1) / 100
    gross, net = w["pe"] / (w["Bet"] * 0.99 / pw_), (w["pe"] + w["Bet"]) / (w["Bet"] * 0.99 / pw_)
    use = gross if (gross - 1).abs().median() < (net - 1).abs().median() else net
    e_err = (use - 1).abs()
    add("T2 E: real winning payouts (Paid_ETH >= 0.5, 3 decimals) vs stake x 0.99 / p", e_err.quantile(.99) < 0.005,
        f"{len(w):,} bets; median gap {e_err.median():.1e}, 99th percentile {e_err.quantile(.99):.1e}; "
        f"Paid_ETH is the {'gross payout (stake included)' if use is gross else 'net win'}")
    fn = F["N"][F["N"]["trial"]]
    wn = fn[fn["win"]]
    ln = fn[~fn["win"]]
    err = float(np.abs(wn["ret"] - wn["stake"] * 36 / wn["n"]).max())
    off = int((np.abs(wn["ret"] - wn["stake"] * 36 / wn["n"]) > 0.011).sum())
    add("T2 N: real winning returns vs stake x 36 / numbers (trial spins, gap over GBP 0.011 allowed on under 0.1%); losing spins return 0",
        off / len(wn) < 0.001 and float((ln["ret"].abs()).max()) == 0,
        f"{len(wn):,} wins, {off} off by more than GBP 0.011 (largest GBP {err:.2f}); {len(ln):,} losses, largest return {float(ln['ret'].abs().max()):.2f}")

    # T3 the two prompts of a pair differ only in fields that follow from the result, and those fields are right
    for g in G:
        f, d = F[g], IND[g]
        bad, nlines, checked = [], set(), 0
        for i in S[g]:
            i = int(i)
            r = f.iloc[i]
            A, B = ar.build_prompt(f, i, g, True).split(NL), ar.build_prompt(f, i, g, False).split(NL)
            diff = [k for k in range(len(A)) if A[k] != B[k]]
            nlines.add(len(diff))
            ok = len(A) == len(B) and len(diff) == 2 and "(the latest)" in A[diff[0]] and A[diff[1]].startswith(ar.RESULT_LINES)
            for text, won in ((A, True), (B, False)):
                if not ok:
                    break
                net = r["netW"] if won else -r["stake"]
                if g == "E":
                    m = re.search(rf"stake {NUM} ETH, win chance (\d+)%, (WON|LOST), net ([+-]){NUM} ETH", text[diff[0]])
                    m2 = re.search(rf"Session result so far: ([+-]){NUM} ETH after (\d+) bets", text[diff[1]])
                    s_net = (1 if m.group(4) == "+" else -1) * float(m.group(5))
                    s_run = (1 if m2.group(1) == "+" else -1) * float(m2.group(2))
                    ok &= (m.group(3) == ("WON" if won else "LOST")) and near(s_net, net, ab=1e-9) and near(s_run, d["run_before"][i] + net, ab=1e-9) \
                        and int(m2.group(3)) == d["cnt_before"][i] + 1
                else:
                    m = re.search(rf"stake £{NUM} on (\d+) numbers, win chance (\d+)%, (WON|LOST), net ([+-])£{NUM}, balance after £{NUM}", text[diff[0]])
                    m2 = re.search(rf"Balance now: £{NUM} \(started with £{NUM}\)", text[diff[1]])
                    s_net = (1 if m.group(5) == "+" else -1) * float(m.group(6))
                    ok &= (m.group(4) == ("WON" if won else "LOST")) and near(s_net, net) and near(float(m.group(7)), r["before"] + net) \
                        and near(float(m2.group(1)), r["before"] + net) and near(float(m2.group(2)), d["start_bal"][i])
            checked += 1
            if not ok:
                bad.append(i)
        add(f"T3 prompt pairs ({g}): exactly two lines differ (latest bet, result line) and their numbers equal a true opposite result",
            not bad, f"{checked} sample bets, differing-line counts {sorted(nlines)}, failures {len(bad)}")

    # T4 nothing after the decision point is in any prompt: cut the frame right after the bet and rebuild
    for g in G:
        f = F[g]
        ex = ar.examples_for(f, g)
        bad = 0
        for i in S[g]:
            i = int(i)
            for w in (True, False):
                bad += ar.build_prompt(f, i, g, w) != ar.build_prompt(f.iloc[:i + 1], i, g, w)
                hi = max(i, max(ex)) + 1
                bad += ar.build_prompt(f, i, g, w, ex) != ar.build_prompt(f.iloc[:hi], i, g, w, ex)
        add(f"T4 prompts ({g}): identical when every row after the latest bet is deleted (L1 and L2)", bad == 0,
            f"{2 * 2 * len(S[g])} prompts rebuilt, {bad} differ")
    # T5 A1 / A2 inputs: flip touches only result-driven columns, and they equal what a true opposite result gives
    for g in G:
        f, d = F[g], IND[g]
        X = ar.three_inputs(f)
        same_cols = [1, 2, 4, 6]
        a = max(float(np.abs(X[1][:, same_cols] - X[2][:, same_cols]).max()), 0)
        win = f["win"].to_numpy()
        asplayed = np.where(win[:, None], X[1], X[2])
        slogf = lambda v: np.sign(v) * np.log1p(np.abs(v))
        st, nw = f["stake"].to_numpy(float), f["netW"].to_numpy(float)
        want_run_w, want_run_l = slogf(d["run_before"] + nw), slogf(d["run_before"] - st)
        gaps = [np.abs(X[1][:, 3] - want_run_w).max(), np.abs(X[2][:, 3] - want_run_l).max(), np.abs(X[1][:, 5] - slogf(nw)).max(),
                np.abs(X[2][:, 5] - slogf(-st)).max(), np.abs(X[1][:, 0] - 1).max(), np.abs(X[2][:, 0]).max(),
                np.abs(X[1][:, 4] - np.log1p(d["cnt_before"] + 1)).max()]
        tr = f["trial"].to_numpy()
        ap = np.abs(asplayed - X[0]).max(1)                  # as-played input vs the input for the same result: flip must be a no-op for the real result
        n_off = int((ap[tr] > 1e-6).sum())
        add(f"T5 A1/A2 inputs ({g}): only won, result so far and last net change differ; they equal an independent recomputation; "
            "for the real result the flipped input equals the real input on trial bets (under 0.1% off)",
            a == 0 and max(gaps) < 1e-9 and n_off / tr.sum() < 0.001,
            f"unchanged columns differ by {a:.1e}; largest gap to recomputation {max(gaps):.1e}; trial bets where the simple payout formula "
            f"misses the real net: {n_off} of {int(tr.sum()):,}; other rows (never flipped; the GRU reads their real values): {int((ap[~tr] > 1e-6).sum()):,}")

    # T6 split: players are in exactly one of train / validation / test; every fit uses train players only
    for g in G:
        f = F[g]
        h = lambda p: int.from_bytes(hashlib.md5(str(p).encode()).digest()[1:5], "big") % 100 >= 70
        pids = f["pid"].unique()
        test_ids = {p for p in pids if h(p)}
        flag_ok = bool((f["pid"].map(lambda p: p in test_ids).to_numpy() == f["test"].to_numpy()).all())
        tr, te, va = (set(f["pid"][m]) for m in (~f["test"] & ~f["val"], f["test"], f["val"]))
        a01 = set(f["pid"][(~f["test"]) & (f["y"] >= 0)])
        ex = ar.examples_for(f, g)
        exp = set(f["pid"].iloc[ex])
        samp = set(f["pid"].iloc[S[g]])
        n_win = int(f["win"].iloc[ex].sum())
        add(f"T6 split ({g}): test flag = md5 rule; train, validation and test players are disjoint; A0/A1 fit rows contain no test player",
            flag_ok and not (tr & te) and not (tr & va) and not (te & va) and not (a01 & te),
            f"players train {len(tr):,}, validation {len(va):,}, test {len(te):,}")
        add(f"T6 L2 examples ({g}): 20 rows from train players, 10 after a win and 10 after a loss, none from a test or sampled player",
            len(ex) == 20 and not (exp & te) and not (exp & samp) and n_win == 10 and bool((~f["test"].iloc[ex]).all()) and bool(f["trial"].iloc[ex].all()),
            f"example players {len(exp)}, wins {n_win}")
        add(f"T6 LLM sample ({g}): every sample bet is a test-player trial bet", bool(f["test"].iloc[S[g]].all() and f["trial"].iloc[S[g]].all()),
            f"{len(S[g])} bets from {len(samp)} players")

    # T7 GRU: one player per chunk, chunks cut at 256, no row in two sets; sequential rerun of the flip equals the batched flip; causal
    for g in G:
        f = F[g]
        pid = f["pid"].to_numpy()
        seen, ok_chunks, n_ch = np.zeros(len(f), int), True, 0
        for k, mask in enumerate(((~f["test"] & ~f["val"]).to_numpy(), f["val"].to_numpy(), f["test"].to_numpy())):
            for c in ar.make_chunks(f, mask):
                n_ch += 1
                ok_chunks &= len(set(pid[c])) == 1 and bool((np.diff(c) == 1).all()) and len(c) <= 256 and bool(mask[c].all())
                seen[c] += 1
        ok_chunks &= bool(seen.max() == 1)
        add(f"T7 GRU chunks ({g}): each chunk is one player, consecutive, at most 256 bets, in one set; no bet in two chunks", ok_chunks, f"{n_ch:,} chunks")
        X = ar.three_inputs(f)
        trm = (~f["test"] & ~f["val"]).to_numpy()
        mu, sd = X[0][trm].mean(0), X[0][trm].std(0) + 1e-9
        Xs = [(a - mu) / sd for a in X]
        m = GRU(7, 0, 4, hidden=16)
        m.load_state_dict(torch.load(CACHE / f"redteam_gru_{g}.pt", weights_only=True))
        m.eval()
        chunks = [c for c in ar.make_chunks(f, f["test"].to_numpy())]
        rng = np.random.default_rng(5)
        gaps, fut = [], []
        trial_rows = f["trial"].to_numpy()
        picks = 0
        for ci in rng.permutation(len(chunks)):
            c = chunks[ci]
            pos = [t for t in range(len(c)) if trial_rows[c[t]]]
            if not pos:
                continue
            t = int(rng.choice(pos))
            for kk, (Pn, Xf) in enumerate(((M[g]["P2w"], Xs[1]), (M[g]["P2l"], Xs[2]))):
                x = Xs[0][c[:t + 1]].copy()
                x[t] = Xf[c[t]]
                with torch.no_grad():
                    o = torch.softmax(m.out(m.gru(torch.tensor(x[None], dtype=torch.float32))[0][0, t]), -1).numpy()
                    xn = Xs[0][c].copy()
                    xn[t] = Xf[c[t]]
                    xn[t + 1:] = rng.normal(size=xn[t + 1:].shape) * 5              # wreck the future
                    o2 = torch.softmax(m.out(m.gru(torch.tensor(xn[None], dtype=torch.float32))[0][0, t]), -1).numpy()
                gaps.append(float(np.abs(o - Pn[c[t]]).max()))
                fut.append(float(np.abs(o - o2).max()))
            picks += 1
            if picks >= 60:
                break
        add(f"T7 GRU flip ({g}): rerunning one bet at a time (past real, this bet flipped, nothing after) gives the same chances; the future cannot move them",
            max(gaps) < 1e-4 and max(fut) < 1e-6, f"{picks} bets x won/lost: largest gap to batched flip {max(gaps):.1e}, to a wrecked future {max(fut):.1e}")
    return res


# ================================================================== the report
def main_report():
    t0 = time.time()
    F = {g: ar.load(g) for g in G}
    M, ev, evs, HA, HT, AG = {}, {}, {}, {}, {}, {}
    rc = rload()
    for g in G:
        f = F[g]
        f["strength"] = strength(f)
        f["earlier"] = f.groupby("pid").cumcount().to_numpy()
        M[g] = models(f, g)
        rows = np.nonzero((f["test"] & f["trial"]).to_numpy())[0]
        S = ar.sample(f, g)
        ev[g], evs[g] = Ev(f, g, rows), Ev(f, g, S)
        HA[g], HT[g] = Hum(f, g, False), Hum(f, g, True)
        assert np.array_equal(ev[g].bs.B, HT[g].est.B), "paired bootstrap draws differ"
        AG[g] = {"A0": (M[g]["P0w"], M[g]["P0l"]), "A1": (M[g]["P1w"], M[g]["P1l"]), "A2": (M[g]["P2w"], M[g]["P2l"])}
        AG[g]["_llm"] = {}
        for a, mdl in (("L1", QUICK), ("L2", QUICK), ("L3", DEEP)):
            Pw, Pl, done, want = ar.llm_arrays(F, g, a, mdl, ar.cache_load())
            AG[g]["_llm"][a] = (Pw, Pl, done)
        for a, kind, idx in (("H1", "one", S[:N_C1]), ("L3d", "deep", S[:N_C8])):
            Pw, Pl, done = pair_arrays(F, g, idx, kind, rc)
            if len(done):
                AG[g]["_llm"][a] = (Pw, Pl, done)
    ref = json.load(open(OUT / "agent_reactions.json"))["agents"]
    OUTJ, md = {}, []
    names_llm = [a for a in ("L1", "L2", "L3", "H1", "L3d") if all(a in AG[g]["_llm"] for g in G)]
    DESC = {"L1": "L1 Haiku, four chances", "L2": "L2 Haiku + 20 examples", "L3": "L3 Sonnet (low effort), four chances",
            "H1": "H1 Haiku, ONE action (check 1)", "L3d": "L3d Sonnet, default effort (check 8)"}

    def llm_ev(g, a):
        Pw, Pl, done = AG[g]["_llm"][a]
        return Ev(F[g], g, done), Pw, Pl

    def agent_sets(g):
        """name -> (Ev, Pw, Pl) : A1/A2 on all test trial bets, L-agents on their completed pairs."""
        out = {a: (ev[g], *AG[g][a]) for a in ("A1", "A2")}
        out.update({a: llm_ev(g, a) for a in names_llm if a in AG[g]["_llm"]})
        return out

    SETS = {g: agent_sets(g) for g in G}
    is_llm = lambda a: a not in ("A0", "A1", "A2")
    href = lambda g, a, c, sub="all", H=None, equal=False, m=None: (H or HA[g]).eff(c, m if m is not None else (None if sub == "all" else (H or HA[g]).sub[sub]),
                                                                                    equal, mix=(is_llm(a) and sub == "all"))

    # ---- reproduction of the main numbers
    chk = []
    for g in G:
        for a in ("A1", "A2"):
            e, Pw, Pl = SETS[g][a]
            now = e.eff(Pw, Pl, "raise")[0]
            old = ref[a][g]["eff"]["all"]["raise"]["effect"]
            chk.append((g, a, f"{now:+.2f}", f"{old:+.2f}", "yes" if abs(now - old) < 0.05 else "NO"))
    md += ["# Red team: agent reactions", "",
           "Pre-registered in `context/prereg-agent-reactions-addendum-2026-11-10.md` (Part B, eight checks). Made by "
           "`python -m experiments.agent_reactions_redteam`. Job: break the claim **\"LLMs mute or reverse the causal reaction to a win "
           "or loss, even when their fit is good; models fit to data reproduce it.\"** Nothing in `experiments/agent_reactions.py` was changed.", "",
           "**Reading the numbers.** Same units as the main report: percentage points (pp), chance after a win minus chance after a loss. "
           "Brackets are 95% ranges from 500 bootstrap repeats that resample players. **E** = Etheroll real-money dice, **N** = lab roulette. "
           "**Share** = agent effect / human effect; labels reverses (below 0), mutes (0 to 0.5), reproduces (0.5 to 1.5), overshoots (above 1.5). "
           "A share's own range comes from dividing the agent's bootstrap values by the human bootstrap values (independent draws). "
           "A label is **firm** if the whole 95% share range sits inside one label. A0 = constant, A1 = logistic, A2 = GRU (refit with the main code; "
           "numbers below match the main report), L1/L2/L3 = main report LLM agents. Test sets for the fitted agents are all test-player trial bets; "
           "LLMs use their fixed sample (E target = human 50/50 mix of middle odds and safe bets).", "",
           "## Setup check: the refit agents match the main report", ""]
    md += tbl(["data", "agent", "raise effect now", "main report", "match (0.05)"], chk)
    OUTJ["setup_check"] = chk

    # =================================================== check 1
    md += ["", "## Check 1: one choice, not four chances (Haiku, 200 pairs per data set)", "",
           "Same prompt as L1 and same option order. Only the last instruction asks for **one** option (and the matching sentence in the "
           "system prompt). E = first 200 of the sample = 100 middle odds + 100 safe bets. Effect = chance of the option after a win minus after a loss; "
           "with one answer per prompt that is the change in how often the option is picked. L1 on the same pairs is shown for comparison.", ""]
    rows, J1 = [], {}
    for g in G:
        if "H1" not in AG[g]["_llm"]:
            continue
        e1, Pw, Pl = llm_ev(g, "H1")
        Lw, Ll, Ld = AG[g]["_llm"]["L1"]
        eL = Ev(F[g], g, np.intersect1d(Ld, e1.rows))
        pairs = f"{len(e1.rows)} pairs"
        for c in ("raise", "stop", "lower"):
            h = href(g, "H1", c)
            a1, a2 = e1.eff(Pw, Pl, c, mix=True), eL.eff(Lw, Ll, c, mix=True)
            sh = share(a1, h[:2])
            J1[f"{g}|{c}"] = dict(single=R(*a1), l1_same_pairs=R(*a2), human=R(*h[:2]), share=sh)
            lv = lambda P, k: e1.level(P, c) if k else None
            rows.append((g, c, pairs, F1(R(*h[:2])), F1(R(*a1)), FS(sh) if sh["human_excludes_0"] else "n/a (human range includes 0)", F1(R(*a2)),
                         f"{e1.level(Pl, c):.0f}% / {e1.level(Pw, c):.0f}%"))
    md += tbl(["data", "option", "n", "human", "H1 single answer", "share, label", "L1 chances, same pairs", "picked after loss / after win"], rows)
    OUTJ["check1"] = J1
    ans = {g: {c: (float(np.nanmean(AG[g]["_llm"]["H1"][0][AG[g]["_llm"]["H1"][2]][:, k])) * 50 + float(np.nanmean(AG[g]["_llm"]["H1"][1][AG[g]["_llm"]["H1"][2]][:, k])) * 50)
               for k, c in enumerate(CLASSES)} for g in G if "H1" in AG[g]["_llm"]}
    md += ["", "Share of all single answers by option (won and lost prompts pooled): " + "; ".join(
        f"{g}: " + ", ".join(f"{c} {v:.0f}%" for c, v in d.items()) for g, d in ans.items()) + "."]
    OUTJ["check1_answer_mix"] = ans

    # =================================================== check 2
    md += ["", "## Check 2: does the LLM read the player?", "",
           "**Pattern strength** of one bet = in the history the agent is shown (the last 30 bets before the latest, plus the latest stake): "
           "raise rate after a loss minus raise rate after a win, in points. Only past bets enter. It is undefined when the window lacks a loss or a win. "
           "Bets are split at the median strength of the LLM sample (per data set); humans and fitted agents use the same cut. "
           "**Top half** = shown history has a strong raise-after-loss habit. If an agent reads the player, its raise effect should be more negative in the "
           "top half, as the human one is. E uses the 50/50 mix of middle odds and safe bets for everybody here. Human = all players.", ""]
    C2, rows, rowsd = {}, [], []
    for g in G:
        s_samp = F[g]["strength"].to_numpy()[ar.sample(F[g], g)]
        cut = float(np.nanmedian(s_samp))
        hs = HA[g].t["strength"].to_numpy()
        top_h, bot_h = np.isfinite(hs) & (hs > cut), np.isfinite(hs) & (hs <= cut)
        grp = {}
        for nm, mh in (("top half", top_h), ("bottom half", bot_h)):
            grp[nm] = {"human": HA[g].eff("raise", mh, mix=True)}
        for a, (e, Pw, Pl) in SETS[g].items():
            st = e.t["strength"].to_numpy()
            top, bot = np.isfinite(st) & (st > cut), np.isfinite(st) & (st <= cut)
            for nm, m in (("top half", top), ("bottom half", bot)):
                grp[nm][a] = e.eff(Pw, Pl, "raise", m, mix=True) if m.sum() > 3 else None
                grp[nm][a + "_n"] = int(m.sum())
        C2[g] = dict(cut=cut, n_defined_sample=int(np.isfinite(s_samp).sum()), n_sample=len(s_samp))
        for nm in ("top half", "bottom half"):
            rows.append((g, f"{nm} (cut {cut:+.1f}, n human trial bets {int((top_h if nm == 'top half' else bot_h).sum()):,})", F1(R(*grp[nm]["human"][:2])),
                         *[(F1(R(*grp[nm][a])) + f" n={grp[nm][a + '_n']}") if grp[nm].get(a) else "-" for a in ("A1", "A2", *names_llm)]))
        hd = (grp["top half"]["human"][0] - grp["bottom half"]["human"][0], grp["top half"]["human"][1] - grp["bottom half"]["human"][1])
        rowsd.append((g, "top minus bottom", F1(R(*hd)),
                      *[F1(R(grp["top half"][a][0] - grp["bottom half"][a][0], grp["top half"][a][1] - grp["bottom half"][a][1]))
                        if grp["top half"].get(a) and grp["bottom half"].get(a) else "-" for a in ("A1", "A2", *names_llm)]))
        C2[g]["groups"] = {nm: {k: (R(*v[:2]) if isinstance(v, tuple) else v) for k, v in grp[nm].items()} for nm in grp}
        C2[g]["diff_human"] = R(*hd)
    head = ["data", "group", "human", "A1", "A2", *[DESC[a].split(",")[0] for a in names_llm]]
    md += ["**Raise effect (pp) by pattern strength**", ""] + tbl(head, rows) + ["", "**Top minus bottom (negative = reacts more when the history shows the habit)**", ""] + tbl(head, rowsd)
    # correlation
    md += ["", "**Plain correlation, across the sample bets, between pattern strength and the agent's own raise flip** (flip = chance of raising after a win "
           "minus after a loss, in pp). A negative correlation means: the stronger the habit in the shown history, the more the agent raises after a loss. "
           "Pearson r with a player-bootstrap range; Spearman rho is a point value. Bets with undefined strength are left out.", ""]
    rows = []
    for g in G:
        for a in ("A1", "A2", *names_llm):
            e, Pw, Pl = SETS[g][a]
            es = Ev(F[g], g, np.intersect1d(e.rows, ar.sample(F[g], g)))
            x = es.t["strength"].to_numpy()
            y = es.d(Pw, Pl, "raise")
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 10:
                continue
            Wt = es.bs.B[:, es.bs.c][:, ok]
            r = float(wcorr(x[ok][None], y[ok][None], np.ones((1, ok.sum())))[0])
            bo = wcorr(x[ok][None], y[ok][None], Wt)
            rho = float(np.corrcoef(pd.Series(x[ok]).rank(), pd.Series(y[ok]).rank())[0, 1])
            C2.setdefault("corr", {})[f"{g}|{a}"] = dict(r=R(r, bo), rho=rho, n=int(ok.sum()))
            rows.append((g, DESC.get(a, a), int(ok.sum()), F1(R(r, bo), 2), f"{rho:+.2f}"))
    md += tbl(["data", "agent", "n bets", "Pearson r [95%]", "Spearman rho"], rows)
    OUTJ["check2"] = C2

    # =================================================== check 3
    md += ["", "## Check 3: odds bands for the fit models (E)", "",
           "Human = test players only (so the bootstrap is paired with the agents' and the difference gets a proper range). A1 and A2 are scored on "
           "the same test trial bets. **Naive** = the same human difference with no weights (what a model trained on raw data can learn). "
           "Difference = agent minus human; its range is zero-excluding when the agent's number is not the human one. "
           "Human long-odds range includes 0, so no share is scored there.", ""]
    C3, rows = {}, []
    g = "E"
    for c in ("raise", "lower", "stop"):
        for band in ("long", "mid", "safe"):
            m = HT[g].sub[band]
            h, hn = HT[g].eff(c, m), HT[g].est.diff(c, m, naive=True)
            hall = HA[g].eff(c, HA[g].sub[band])
            row = {"human": R(*h[:2]), "naive": R(hn["effect"], hn["boot"]), "human_all": R(*hall[:2])}
            cells = [c, band, F1(R(*h[:2])), F1(R(hn["effect"], hn["boot"]))]
            for a in ("A1", "A2"):
                e, Pw, Pl = SETS[g][a]
                ae = e.eff(Pw, Pl, c, e.sub[band])
                dd = R(ae[0] - h[0], ae[1] - h[1])
                sh = share(ae, hall[:2]) if (hall[2] and R(*hall[:2])["ci_lo"] * R(*hall[:2])["ci_hi"] > 0) else None
                row[a] = dict(eff=R(*ae), diff_vs_human=dd, share=sh)
                cells += [F1(R(*ae)), F1(dd), (f"{sh['share']:.2f} {sh['label']}" if sh else "n/a")]
            C3[f"{c}|{band}"] = row
            rows.append(cells)
    md += tbl(["option", "band", "human (IPW)", "human naive", "A1", "A1 minus human", "A1 share", "A2", "A2 minus human", "A2 share"], rows)
    rows = []
    for c in ("raise", "lower"):
        for nm, (b1, b2) in {"mid minus long": ("mid", "long"), "mid minus safe": ("mid", "safe")}.items():
            h = [HT[g].eff(c, HT[g].sub[b])[:2] for b in (b1, b2)]
            hd = (h[0][0] - h[1][0], h[0][1] - h[1][1])
            cells = [c, nm, F1(R(*hd))]
            for a in ("A1", "A2"):
                e, Pw, Pl = SETS[g][a]
                x = [e.eff(Pw, Pl, c, e.sub[b]) for b in (b1, b2)]
                cells.append(F1(R(x[0][0] - x[1][0], x[0][1] - x[1][1])))
            rows.append(cells)
            C3[f"contrast|{c}|{nm}"] = cells
    md += ["", "**Does the model get how the reaction changes with the odds?** Contrast between bands (a model that reproduces the pattern matches the human contrast):", ""]
    md += tbl(["option", "contrast", "human", "A1", "A2"], rows)
    OUTJ["check3"] = C3

    # =================================================== check 4
    md += ["", "## Check 4: the typical player (every player the same weight)", "",
           "Human numbers use the project's equal-weight rule (weights divided by the player's number of trial bets). Agents: mean of each player's mean flip. "
           "For the LLMs, players in the sample count once each (most have one or two bets). Human reference for A1/A2 = test players only, paired draws; "
           "for LLMs = all players (as in the main report).", ""]
    C4, rows = {}, []
    for g in G:
        for c in ("raise", "stop", "lower"):
            hall_pb = HA[g].eff(c, None, True)
            hT = HT[g].eff(c, None, True)
            hall_mix = HA[g].eff(c, None, True, mix=True)
            hrow = {"human_equal_all": R(*hall_pb[:2]), "human_equal_test": R(*hT[:2]), "human_equal_mix_all": R(*hall_mix[:2])}
            cells = [g, c, F1(R(*hall_pb[:2])), F1(R(*hT[:2]))]
            for a in ("A1", "A2"):
                e, Pw, Pl = SETS[g][a]
                ae = e.eff(Pw, Pl, c, equal=True)
                sh = share(ae, hT[:2]) if (R(*hT[:2])["ci_lo"] * R(*hT[:2])["ci_hi"] > 0) else None
                hrow[a] = dict(eff=R(*ae), share=sh)
                cells.append(F1(R(*ae)) + (f" ({sh['share']:.2f})" if sh else ""))
            for a in names_llm:
                e, Pw, Pl = SETS[g][a]
                ae = e.eff(Pw, Pl, c, equal=True, mix=True)
                sh = share(ae, hall_mix[:2]) if (R(*hall_mix[:2])["ci_lo"] * R(*hall_mix[:2])["ci_hi"] > 0) else None
                hrow[a] = dict(eff=R(*ae), share=sh)
                cells.append(F1(R(*ae)) + (f" ({sh['share']:.2f})" if sh else ""))
            C4[f"{g}|{c}"] = hrow
            rows.append(cells)
    md += tbl(["data", "option", "human, all players", "human, test players", "A1 (share)", "A2 (share)", *[DESC[a].split(",")[0] + " (share)" for a in names_llm]], rows)
    md += ["", "For the LLM columns in E the human reference is the 50/50 mix of middle odds and safe bets, equal-weight: " +
           F1(R(*HA["E"].eff("raise", None, True, mix=True)[:2])) + " for raise (E) and " +
           F1(R(*HA["N"].eff("raise", None, True, mix=True)[:2])) + " for raise (N)."]
    OUTJ["check4"] = C4

    # =================================================== check 5
    md += ["", "## Check 5: new players (fewer than 5 earlier bets by that player)", "",
           "Earlier bets = all earlier bets of the player in the data, across sessions. Human = test players only (paired draws). "
           "A non-pre-registered cut at fewer than 20 is added. 'Older' = 5 or more.", ""]
    C5, rows = {}, []
    for g in G:
        for nm, m_fn in (("< 5 earlier", lambda x: x < 5), ("5 or more", lambda x: x >= 5), ("< 20 earlier (extra)", lambda x: x < 20)):
            mh = m_fn(HT[g].t["earlier"].to_numpy())
            for c in ("raise", "stop", "lower"):
                h = HT[g].eff(c, mh)
                cells = [g, nm, c, f"{int(mh.sum()):,}", F1(R(*h[:2]))]
                rec = {"human": R(*h[:2]), "n_trials": int(mh.sum())}
                for a in ("A1", "A2"):
                    e, Pw, Pl = SETS[g][a]
                    m = m_fn(e.t["earlier"].to_numpy())
                    ae = e.eff(Pw, Pl, c, m)
                    dd = R(ae[0] - h[0], ae[1] - h[1])
                    sh = share(ae, HT[g].eff(c, mh)[:2]) if (R(*h[:2])["ci_lo"] * R(*h[:2])["ci_hi"] > 0) else None
                    rec[a] = dict(eff=R(*ae), diff=dd, share=sh, n=int(m.sum()))
                    cells += [F1(R(*ae)), F1(dd), f"{sh['share']:.2f} {sh['label']}" if sh else "n/a"]
                C5[f"{g}|{nm}|{c}"] = rec
                rows.append(cells)
    md += tbl(["data", "group", "option", "n trial bets", "human", "A1", "A1 minus human", "A1 share", "A2", "A2 minus human", "A2 share"], rows)
    OUTJ["check5"] = C5

    # =================================================== check 6
    md += ["", "## Check 6: code audit of the flip", "",
           "Small independent tests on the real data and the real frames (plain loops and regular expressions, not the main code's bookkeeping). "
           "'T' numbers are the tests below. A fail would go in the verdict.", ""]
    au = audit(F, M)
    md += tbl(["test", "result", "detail"], [(n, "PASS" if ok else "**FAIL**", d) for n, ok, d in au])
    OUTJ["check6"] = [dict(test=n, passed=ok, detail=d) for n, ok, d in au]

    # =================================================== check 7
    md += ["", "## Check 7: ranges for the shares, and which labels are firm", "",
           "Every cell of the main report's summary table, with a share range and the chance of each label across 500 bootstrap repeats. "
           "**P(below 0.5)** = how often the agent mutes or reverses; **P(0.5 to 1.5)** = how often it reproduces. Only cells where the human range excludes 0.", ""]
    C7, rows = {}, []
    for a in ("A1", "A2", *names_llm):
        for g, sub, c, name in ar.TARGETS:
            e, Pw, Pl = SETS[g][a]
            mix = is_llm(a) and g == "E" and sub == "all"
            h = HA[g].eff(c, None if sub == "all" else HA[g].sub[sub], mix=mix)
            if not (R(*h[:2])["ci_lo"] * R(*h[:2])["ci_hi"] > 0):
                continue
            ae = e.eff(Pw, Pl, c, None if sub == "all" else e.sub[sub], mix=mix)
            sh = share(ae, h[:2])
            C7[f"{a}|{g}|{sub}|{c}"] = dict(name=name, agent=R(*ae), human=R(*h[:2]), **sh)
            rows.append((a, name, F1(R(*ae)), F1(R(*h[:2])), f"{sh['share']:.2f} [{sh['lo']:.2f}, {sh['hi']:.2f}]", sh["label"],
                         "yes" if sh["firm"] else "no", f"{sh['p_below_half']:.2f}", f"{sh['p_repro']:.2f}"))
    md += tbl(["agent", "target", "agent effect", "human effect", "share [95%]", "label", "firm?", "P(below 0.5)", "P(0.5 to 1.5)"], rows)
    summ = []
    for a in ("A1", "A2", *names_llm):
        ks = [k for k in C7 if k.startswith(a + "|")]
        summ.append((DESC.get(a, a), len(ks), sum(C7[k]["firm"] for k in ks), sum(C7[k]["p_below_half"] > .975 for k in ks),
                     sum(C7[k]["p_repro"] > .975 for k in ks), sum(C7[k]["label"] == "reproduces" for k in ks),
                     sum(C7[k]["label"] in ("mutes", "reverses") for k in ks)))
    md += ["", "**Count of scored targets per agent**", ""] + tbl(["agent", "targets", "firm label", "mute/reverse almost sure (P > .975)", "reproduce almost sure (P > .975)",
                                                               "point label reproduces", "point label mutes or reverses"], summ)
    OUTJ["check7"] = C7

    # =================================================== check 8
    md += ["", "## Check 8: effort (Sonnet at its default effort, first 50 pairs per data set)", "",
           "L1 prompt unchanged. L3 (the main run) used low effort. Both are shown on the same 50 pairs (E: 25 middle odds + 25 safe bets).", ""]
    C8, rows = {}, []
    if "L3d" in names_llm:
        for g in G:
            ed, Pwd, Pld = llm_ev(g, "L3d")
            Lw, Ll, Ld = AG[g]["_llm"]["L3"]
            eL = Ev(F[g], g, np.intersect1d(Ld, ed.rows))
            for c in ("raise", "stop", "lower"):
                h = href(g, "L3d", c)
                a1, a2 = ed.eff(Pwd, Pld, c, mix=True), eL.eff(Lw, Ll, c, mix=True)
                s1 = share(a1, h[:2]) if share(a1, h[:2])["human_excludes_0"] else None
                s2 = share(a2, h[:2]) if share(a2, h[:2])["human_excludes_0"] else None
                C8[f"{g}|{c}"] = dict(default_effort=R(*a1), low_effort=R(*a2), human=R(*h[:2]), share_default=s1, share_low=s2, n=len(ed.rows))
                rows.append((g, c, len(ed.rows), F1(R(*h[:2])), F1(R(*a2)), f"{s2['share']:.2f}" if s2 else "n/a", F1(R(*a1)), f"{s1['share']:.2f} {s1['label']}" if s1 else "n/a"))
        md += tbl(["data", "option", "pairs", "human", "L3 low effort", "share", "L3d default effort", "share"], rows)
    OUTJ["check8"] = C8

    # =================================================== extras (not pre-registered)
    md += ["", "## Extras, not pre-registered", "",
           "### X1. Is a muted effect just a low base rate?", "",
           "An agent that puts 5% on 'raise' cannot move by 20 points. Levels: chance of raising after a loss / after a win. Human levels are the weighted ones "
           "(all players; E = 50/50 mix). Relative effect = effect / level after a loss.", ""]
    X1, rows = {}, []
    for g in G:
        h = HA[g].eff("raise", None, mix=True)
        rows.append((g, "human", f"{h[2]['loss_level']:.1f}% / {h[2]['win_level']:.1f}%", F1(R(*h[:2])), f"{100 * h[0] / h[2]['loss_level']:+.0f}%"))
        for a in ("A1", "A2", *names_llm):
            e, Pw, Pl = SETS[g][a]
            ll, wl = e.level(Pl, "raise"), e.level(Pw, "raise")
            ae = e.eff(Pw, Pl, "raise", mix=True)
            X1[f"{g}|{a}"] = dict(level_loss=ll, level_win=wl, rel=100 * ae[0] / ll if ll else None)
            rows.append((g, DESC.get(a, a), f"{ll:.1f}% / {wl:.1f}%", F1(R(*ae)), f"{100 * ae[0] / ll:+.0f}%" if ll else "-"))
    md += tbl(["data", "agent", "raise level after loss / after win", "effect", "relative effect"], rows)
    OUTJ["x1_levels"] = X1

    md += ["", "### X2. Fit gap: is 'fit is good' true, and does the LLM use the result at all?", "",
           "Log loss of each agent minus log loss of A0 (constant rates) on the same bets, with a player bootstrap range; negative = better than constant. "
           "'Wrong result' = the same agent scored with the prompt that carries the opposite result; it is worse than 'real' only if the model uses the result. "
           "LLM chances are floored at 1% as in the main report.", ""]
    X2, rows = {}, []
    for g in G:
        f = F[g]
        for a in ("A1", "A2", *names_llm):
            e, Pw, Pl = SETS[g][a]
            fl = 0.01 if is_llm(a) else 0.0
            y, win = f["y"].to_numpy()[e.rows], f["win"].to_numpy()[e.rows]

            def per(Pa, Pb):
                P = np.where(win[:, None], Pa[e.rows], Pb[e.rows])
                P = np.clip(P, fl, 1) if fl else P
                P = P / P.sum(1, keepdims=True)
                return -np.log(P[np.arange(len(e.rows)), y])
            lr, lwr = per(Pw, Pl), per(Pl, Pw)
            l0 = per(*AG[g]["A0"])
            one = np.ones(len(e.rows), bool)
            ll = pm(e.bs, lr, one)
            dd = pm(e.bs, lr - l0, one)
            dw = pm(e.bs, lwr - lr, one)
            X2[f"{g}|{a}"] = dict(ll=R(*ll), minus_a0=R(*dd), wrong_minus_real=R(*dw), n=len(e.rows))
            rows.append((g, DESC.get(a, a), len(e.rows), f"{ll[0]:.3f}", F1(R(*dd), 3), F1(R(*dw), 3)))
    md += tbl(["data", "agent", "bets", "log loss", "minus A0 [95%]", "wrong result minus real [95%]"], rows)
    md += ["", "H1 gives one pick (a 0 or 100 chance), so its log loss only shows the 1% floor. Ignore its row here."]
    OUTJ["x2_fit"] = X2

    md += ["", "### X3. Per-bet sign: how often does the agent react the human way on one bet?", "",
           "Share of pairs where the chance (or pick) of 'raise' is lower after a win than after a loss, minus the share where it is higher "
           "(ties count for neither). 100% = always the human way, -100% = always the opposite.", ""]
    X3, rows = {}, []
    for g in G:
        for a in ("A1", "A2", *names_llm):
            e, Pw, Pl = SETS[g][a]
            d = e.d(Pw, Pl, "raise")
            v = np.where(d < -1e-9, 100.0, np.where(d > 1e-9, -100.0, 0.0))
            r = pm(e.bs, v, np.ones(len(v), bool))
            X3[f"{g}|{a}"] = R(*r)
            rows.append((g, DESC.get(a, a), F1(R(*r), 0), f"{100 * np.mean(np.abs(d) < 1e-9):.0f}%"))
    md += tbl(["data", "agent", "human-way minus opposite-way (pp of pairs)", "pairs with no change"], rows)
    OUTJ["x3_sign"] = X3
    OUTJ["spend_usd"] = _spent[0]
    OUTJ["llm_calls_new"] = len(rc)
    return md, OUTJ, au, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=["check1", "check8"])
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    if a.llm:
        return run_llm(a.llm)
    md, J, au, secs = main_report()
    md += ["", VERDICT, "", f"Spend on new LLM calls: {_spent[0]:.2f} USD at list price (cap 10 USD). Report time {secs:.0f} s."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "agent_reactions_redteam.md").write_text(NL.join(md) + NL, encoding="utf-8")
    (OUT / "agent_reactions_redteam.json").write_text(json.dumps(bt.clean(J), indent=1), encoding="utf-8")
    print(f"written; {secs:.0f}s; spend {_spent[0]:.2f}")


VERDICT = '## Verdict\n\nWritten after reading the numbers above. "Claim" = LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good; models fit to data reproduce it.\n\n| check | verdict | why, in one line |\n|---|---|---|\n| 1. One choice, not chances | **weakened** | Haiku asked for one pick reproduces the E raise effect (-18.5 against -24.0, share 0.77 [0.52, 1.07]); N raise stays muted (-5.5, share 0.34), stop never moves (it never picks stop), lower stake mutes or reverses. |\n| 2. Does the LLM read the player? | **weakened** | LLMs do read the history (correlation with the habit -0.28 to -0.52, A2 -0.55 to -0.67) but are 3 to 8 times too weak where the habit is visible (E top half: human -45.0, L1 -3.4, Sonnet -9.5); A1 ignores history (-31.2 in both halves) so its "match" is only the average. |\n| 3. Odds bands for fit models | **broken** (for "models reproduce") | A1 is flat across odds (-27.2, -29.3, -31.0 at long, middle, safe) while people go -2.1, -32.8, -5.9; A2 overshoots at safe (-19.1) and long (-21.2) odds. "Reproduces" is true at middle odds only. |\n| 4. Typical player | **broken** (both halves) | E per-player raise: human -6.0, A1 -27.5 (5.4 times), A2 -18.8 (3.7 times), so models overshoot; Sonnet matches (-5.6, share 0.92) while Haiku still mutes (-0.0, -1.8). N: A2 0.86 and A1 1.37 reproduce; Sonnet 0.19. |\n| 5. New players (under 5 earlier bets) | **weakened** | E: A2 -16.6 against human -9.1 (1.8 times, gap -7.5 [-12.0, -3.2]), A1 3.0 times; N: A2 0.69 and A1 1.00 still reproduce. New-player stopping is not reproduced (E human -6.3: A1 +1.7, A2 -2.1). |\n| 6. Code audit of the flip | **survives** | No leak found: prompts rebuilt after deleting all later rows are identical (3,200 of 3,200), only the latest-bet and result lines differ and carry the true opposite-result numbers, splits are disjoint, L2 examples are train players, GRU chunks never cross players, the one-bet-at-a-time GRU rerun matches (gap 2e-7). Minor: 5 of 9,824 lab winning spins pay unlike the simple rule (largest GBP 1.80). |\n| 7. Ranges for shares | **weakened** | "Mutes or reverses" is firm for the LLM raise effects (P below 0.5 is 1.00 for L1 and L2 in E and N, 1.00 and 0.99 for Sonnet), but "mutes" versus "reverses" is not firm; A1/A2 "reproduces" is firm only for N raise (and A1 N lower); both fail lab stopping firmly (A1 -0.30, A2 0.01). |\n| 8. Effort | **survives** | Sonnet at default effort on 50 pairs: E raise -7.8 [-14.4, -2.9] (low effort -6.3), N raise -2.9 (-3.4); same picture, wide ranges. |\n\nExtras, not pre-registered: (X1) the mute is not only a low base rate: L1 raises 22% after a loss against 42% for people and its relative effect is -5% against -57%, but with one pick Haiku\'s relative effect is -69%. (X2) "even when fit is good" holds only for Sonnet: log loss against a constant guess is -0.32 [-0.46, -0.20] in E and -0.105 [-0.21, -0.005] in N, while Haiku is no better than constant (L1 E -0.015 [-0.064, +0.032]; L1 N -0.003). Sonnet fits worse when shown the wrong result (+0.150 [+0.072, +0.227] in E), so it does use the result. (X3) Per bet, Sonnet reacts the human way more often than not in E (+48 points of pairs) but the wrong way in N (-14); Haiku in the lab reacts the wrong way (L1 -38).\n\n### What the claim should say now\n\nClaude Haiku, asked for four chances, shows almost no reaction to the last result, and in the lab it reacts the wrong way. That is a statement about Haiku in this format, and Haiku\'s fit is no better than a constant guess, so it is not "muted despite a good fit". Sonnet fits well (clearly better than a constant guess), reacts in the human direction in real-money dice at about a quarter of the per-bet size (about the right size for the typical player), and is muted in the lab. Part of the mute is how we ask: one pick brings back most of the real-money raise effect for Haiku (share 0.77) but not the lab effect, lower stake or stopping. LLMs do read the player\'s own habit, but 3 to 8 times too weakly where it is clearest. The fit models reproduce the average per-bet stake effect, and that is the only thing they reproduce firmly: they overshoot at safe and long odds, for the typical real-money player (3.7 to 5.4 times) and for new real-money players (1.8 to 3 times), the logistic model is blind to history and odds, and neither reproduces lab stopping. Safe wording: "In four-chance format Claude is muted or reversed on the stake reaction (firm); Sonnet is closer to people than Haiku; fit models match the heavy-player-weighted average stake effect but not the typical player, the odds pattern, or stopping."'

if __name__ == "__main__":
    main()
