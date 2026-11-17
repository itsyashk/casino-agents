"""Agent reactions: when we flip the last result from a loss to a win, do agents react like people do?

Pre-registered in context/prereg-agent-reactions-2026-11-09.md (ticket #52). The human effects come from
analysis/bet_trials.py (E = Etheroll real-money dice, N = Newall lab roulette).

The flip test. Take a real "trial bet" of a held-out (test) player. Show the agent everything the player had
seen up to that bet, twice: once with the bet won, once lost. Everything that follows from the result (payout,
balance, running result of the session) is updated. Nothing else changes. The agent gives chances for the
next action: stop, go on and raise the stake, go on at the same stake, go on and lower the stake. The agent
effect is the mean of (chance after a win minus chance after a loss), in percentage points. No agent ever sees
what the player really did next.

Agents:  A0 constant rates, A1 logistic, A2 small GRU (all fit on train players only),
         L1 Claude Haiku first try, L2 Claude Haiku with 20 real examples, L3 Claude Sonnet first try.

A1 features (one row per bet; the decision comes after the result is shown). Written down so that an
independent check can rebuild them from this text alone:
  1. won (1 if this bet won)
  2. log(1 + stake)             stake in ETH (E) or GBP (N)
  3. win chance p               E: (Chance - 1) / 100.  N: numbers covered / 37
  4. slog(running result)       result of the session after this bet; slog(v) = sign(v) * log(1 + |v|)
                                E: sum of net results in the session (a session ends after a 30 minute gap)
                                N: balance after the spin minus the balance before the first spin
  5. log(1 + bets so far)       bets in the session up to and including this one
Net result of a bet: lost = -stake. Won: E = stake * (0.99 / p - 1); N = stake * (36 / numbers - 1).
A1 standardises the five columns with train means and standard deviations, then fits a multinomial logistic
regression (L2 weight 1e-3) on every labelled bet of the train players. Class order: stop, raise, same, lower.

Commands (CPU only, always):
    python -m experiments.agent_reactions --llm pilot   # 20 bets, L1 only: check parsing and cost
    python -m experiments.agent_reactions --llm full    # L1, L2, L3; resumable (every call is cached on disk)
    python -m experiments.agent_reactions               # fit A0-A2, score everything, write the report

Writes outputs/analysis/agent_reactions.md, .json and agent_reactions_prompt_pairs.md. Aggregates only:
no participant ids or raw rows are printed or saved.
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""               # laptop GPU is never used
os.environ["LLM_BACKEND"] = "claude-cli"              # LLM calls only through `claude -p`

import argparse
import difflib
import hashlib
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import torch
from torch import nn

from agents.data.common import MAX_LEN
from agents.llm.client import DEEP, QUICK, LLMClient
from agents.models.gru import GRU
from agents.models.logistic import Logistic
from agents.paths import OUTPUTS
from analysis import bet_trials as bt

torch.set_num_threads(4)
OUT = OUTPUTS / "analysis"
CACHE = OUTPUTS / "cache"
NL = chr(10)
CLASSES = ["stop", "raise", "same", "lower"]
LLM_FILE = CACHE / "agent_reactions_llm.jsonl"
BUDGET = 40.0
N_E, N_N, N_L3 = 200, 400, 100                       # LLM sample: per stratum in E, total in N; L3 per data set
AGENTS = ["A0", "A1", "A2", "L1", "L2", "L3"]
FORBIDDEN = re.compile(r"chase|tilt|\bhot\b|\bcold\b|tend to|tends to|streak|gambler", re.I)


# ------------------------------------------------------------------ data
def split_of(pid):
    h = hashlib.md5(str(pid).encode()).digest()
    return int.from_bytes(h[1:5], "big") % 100 >= 70, int.from_bytes(h[5:9], "big") % 100 < 15   # (test, val)


def slog(v):
    return np.sign(v) * np.log1p(np.abs(v))


def load(game):
    """One frame per data set, every resolved bet, sorted by player then time, with history columns."""
    if game == "E":
        f, _ = bt.etheroll(full=True)
        f = f[f["res"].isin(["won", "lost"])].reset_index(drop=True)
        f["win"] = f["res"] == "won"
        f["stake"] = f["bet"]
        f["netW"] = f["stake"] * (0.99 / f["p"] - 1)
        pid = f["pid"].to_numpy()
        new = np.r_[True, (pid[1:] != pid[:-1]) | (np.diff(f["t"].to_numpy()) > bt.MIN30)]
        f["n"] = np.nan
    else:
        f, _, _ = bt.lab(full=True)
        f["labelled"] = True
        f["netW"] = f["stake"] * (36 / f["n"] - 1)
        pid = f["pid"].to_numpy()
        new = np.r_[True, pid[1:] != pid[:-1]]
    f["net"] = np.where(f["win"], f["netW"], -f["stake"]) if game == "E" else f["ret"] - f["stake"]
    sess = new.cumsum()
    f["new"] = new.astype(float)
    f["cum"] = f["net"].groupby(sess).cumsum()
    f["run_before"] = f["cum"] - f["net"]
    f["cnt_before"] = f.groupby(sess).cumcount()
    f["row_start"] = np.arange(len(f)) - f["cnt_before"].to_numpy()
    f["nprev"] = pd.Series(new.astype(int)).groupby(pid).cumsum().to_numpy() - 1
    if game == "N":
        f["start_bal"] = f.groupby("pid")["before"].transform("first")
    f["same"] = ((f["stop"] == 0) & (f["raise"] == 0) & (f["lower"] == 0)).astype(float)
    y = np.where(f["stop"] == 1, 0, np.where(f["raise"] == 1, 1, np.where(f["lower"] == 1, 3, 2)))
    f["y"] = np.where(f["labelled"], y, -1)
    ts = {p: split_of(p) for p in f["pid"].unique()}
    f["test"] = f["pid"].map(lambda p: ts[p][0]).to_numpy(bool)
    f["val"] = f["pid"].map(lambda p: ts[p][1]).to_numpy(bool) & ~f["test"].to_numpy()
    f["trial"] = f["trial"].astype(bool) & f["labelled"].to_numpy(bool)
    band = np.where(f["p"] < 0.3, "long", np.where(f["p"] <= 0.7, "mid", "safe"))
    f["band"] = band
    f["ahead"] = (f["run_before"] + f["netW"] > 0) if game == "E" else (f["run_before"] + f["netW"] > -1e-9)
    return f


def feats(f, won, net):
    """(n, 7) inputs for the decision after each bet. Columns 0-4 are A1's; 5-6 are extra for the GRU."""
    return np.c_[won.astype(float), np.log1p(f["stake"]), f["p"], slog(f["run_before"] + net),
                 np.log1p(f["cnt_before"] + 1), slog(net), f["new"]]


def three_inputs(f):
    """Inputs as played, if this bet had won, if it had lost."""
    win, netW, netL = f["win"].to_numpy(), f["netW"].to_numpy(), -f["stake"].to_numpy()
    return feats(f, win, f["net"].to_numpy()), feats(f, np.ones(len(f), bool), netW), feats(f, np.zeros(len(f), bool), netL)


# ------------------------------------------------------------------ A0, A1, A2
def fit_a0(f):
    tr = (~f["test"]) & (f["y"] >= 0)
    r = np.bincount(f["y"][tr], minlength=4) / tr.sum()
    P = np.tile(r, (len(f), 1))
    return P, P.copy()


def softmax_np(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def fit_a1(f, X):
    tr = ((~f["test"]) & (f["y"] >= 0)).to_numpy()
    cols = slice(0, 5)
    mu, sd = X[0][tr][:, cols].mean(0), X[0][tr][:, cols].std(0) + 1e-9
    z = lambda a: torch.tensor((a[:, cols] - mu) / sd, dtype=torch.float32)
    m, y = Logistic(5, 0, 4), torch.tensor(f["y"].to_numpy()[tr])
    opt = torch.optim.LBFGS(m.parameters(), max_iter=200, line_search_fn="strong_wolfe")
    zt = z(X[0][tr])

    def closure():
        opt.zero_grad()
        loss = nn.functional.cross_entropy(m(zt, None), y) + 1e-3 * (m.lin.weight ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    with torch.no_grad():
        out = [softmax_np(m(z(a), None).numpy().astype(float)) for a in X[1:]]
    CACHE.mkdir(parents=True, exist_ok=True)
    return out[0], out[1], dict(mu=mu.tolist(), sd=sd.tolist(), w=m.lin.weight.tolist(), b=m.lin.bias.tolist())


def make_chunks(f, rows_mask):
    """Row-index chunks of at most MAX_LEN consecutive bets of one player, for players selected by rows_mask."""
    pid = f["pid"].to_numpy()
    cuts = np.r_[0, np.nonzero(pid[1:] != pid[:-1])[0] + 1, len(f)]
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        if rows_mask[a]:
            out += [np.arange(s, min(s + MAX_LEN, b)) for s in range(a, b, MAX_LEN)]
    return out


def pad(chunks, M, y=None):
    idx = -np.ones((len(chunks), MAX_LEN), int)
    for i, c in enumerate(chunks):
        idx[i, :len(c)] = c
    ok = idx >= 0
    t = lambda A: torch.tensor(A[np.clip(idx, 0, None)] * ok[..., None], dtype=torch.float32)
    return idx, ok, [t(m) for m in M], (None if y is None else torch.tensor(np.where(ok, y[np.clip(idx, 0, None)], -1)))


def fit_a2(f, X, seed=0):
    torch.manual_seed(seed)
    tr_rows = ((~f["test"]) & (~f["val"])).to_numpy()
    mu, sd = X[0][tr_rows].mean(0), X[0][tr_rows].std(0) + 1e-9
    Xs = [(a - mu) / sd for a in X]
    yv = f["y"].to_numpy()
    _, _, (xt,), yt = pad(make_chunks(f, tr_rows), [Xs[0]], yv)
    _, _, (xv,), yvv = pad(make_chunks(f, f["val"].to_numpy()), [Xs[0]], yv)
    m = GRU(7, 0, 4, hidden=16)
    opt = torch.optim.Adam(m.parameters(), lr=5e-3)
    ce = lambda x, y: nn.functional.cross_entropy(m(x, None).reshape(-1, 4), y.reshape(-1), ignore_index=-1)
    best, bad, state, hist = 1e9, 0, None, []
    for ep in range(40):
        m.train()
        for b in torch.randperm(len(xt)).split(32):
            opt.zero_grad()
            ce(xt[b], yt[b]).backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            v = float(ce(xv, yvv))
        hist.append(round(v, 4))
        if v < best - 1e-4:
            best, bad, state = v, 0, {k: t.clone() for k, t in m.state_dict().items()}
        else:
            bad += 1
            if bad >= 3:
                break
    m.load_state_dict(state)
    m.eval()
    Pw, Pl, Pa = (np.full((len(f), 4), np.nan) for _ in range(3))
    chunks = make_chunks(f, f["test"].to_numpy())
    for g in range(0, len(chunks), 32):
        idx, ok, (x0, x1, x2), _ = pad(chunks[g:g + 32], Xs)
        with torch.no_grad():
            H = m.gru(x0)[0]
            B, T, h = H.shape
            hp = torch.cat([torch.zeros(B, 1, h), H[:, :-1]], 1).reshape(1, B * T, h).contiguous()
            step = lambda x: torch.softmax(m.out(m.gru(x.reshape(B * T, 1, -1), hp)[0][:, 0]), -1).reshape(B, T, 4).numpy()
            pa, pw, pl = torch.softmax(m.out(H), -1).numpy(), step(x1), step(x2)
        for P, v in ((Pa, pa), (Pw, pw), (Pl, pl)):
            P[idx[ok]] = v[ok]
    return Pw, Pl, Pa, dict(val_loss_by_epoch=hist, epochs=len(hist), best_val=round(best, 4))


# ------------------------------------------------------------------ stats helpers
class Boot:
    """Mean over bets with a player bootstrap (500 repeats, seed 0) shared by all subsets of one evaluation set."""

    def __init__(self, pids):
        ids, self.c = np.unique(pids.astype(str), return_inverse=True)
        self.P = len(ids)
        self.B = np.random.default_rng(0).multinomial(self.P, np.full(self.P, 1 / self.P), size=bt.REPS).astype(float)

    def mean(self, v, m):
        s, n = np.bincount(self.c[m], v[m], self.P), np.bincount(self.c[m], None, self.P)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = bt.res(s.sum() / n.sum(), (self.B @ s) / (self.B @ n), n=int(m.sum()))
        return {k: v_ for k, v_ in r.items() if k != "boot"}


def subsets(f, game):
    s = {"all": np.ones(len(f), bool)}
    if game == "E":
        for b in ("long", "mid", "safe"):
            s[b] = (f["band"] == b).to_numpy()
        s["ahead_mid"], s["behind_mid"] = s["mid"] & f["ahead"].to_numpy(), s["mid"] & ~f["ahead"].to_numpy()
    else:
        s["ahead"], s["behind"] = f["ahead"].to_numpy(), ~f["ahead"].to_numpy()
    return s


def agent_effects(f, game, rows, Pw, Pl):
    """{subset: {class: {effect, ci_lo, ci_hi, n}}} on the given rows (indices into f), delta in points."""
    g = f.iloc[rows].reset_index(drop=True)
    d = 100 * (Pw[rows] - Pl[rows])
    bs = Boot(g["pid"].to_numpy())
    return {sn: {c: bs.mean(d[:, k], m) for k, c in enumerate(CLASSES)} for sn, m in subsets(g, game).items() if m.any()}


def log_loss(f, rows, Pw, Pl, floor=0.0):
    P = np.where(f["win"].to_numpy()[rows][:, None], Pw[rows], Pl[rows])
    P = np.clip(P, floor, 1) if floor else P
    P = P / P.sum(1, keepdims=True)
    return float(-np.log(P[np.arange(len(rows)), f["y"].to_numpy()[rows]]).mean())


def human(f, game):
    """Weighted win-minus-loss effects for all players and for test players, by subset (bet_trials estimator)."""
    t = f[f["trial"]].reset_index(drop=True)
    (est,) = bt.setup(t)
    sub, test = subsets(t, game), t["test"].to_numpy()
    out = {}
    for who, extra in (("all", np.ones(len(t), bool)), ("test", test)):
        for sn, m in sub.items():
            for c in ("stop", "raise", "same", "lower"):
                r = est.diff(c, m & extra)
                out[(who, sn, c)] = r
        if game == "E":           # LLM sample mix: half middle odds, half safe bets
            for c in ("stop", "raise", "same", "lower"):
                a, b = out[(who, "mid", c)], out[(who, "safe", c)]
                out[(who, "mix", c)] = bt.res(0.5 * (a["effect"] + b["effect"]), 0.5 * (a["boot"] + b["boot"]),
                                              n_win=a["n_win"] + b["n_win"], n_loss=a["n_loss"] + b["n_loss"])
    return {k: {kk: v for kk, v in r.items() if kk == "boot" or isinstance(v, (int, float))} for k, r in out.items()}


def label(a, h):
    """Score one cell: share = agent / human, only where the human range excludes 0."""
    if not (h["ci_lo"] > 0 or h["ci_hi"] < 0):
        return None, "n/a (human range includes 0)"
    s = a["effect"] / h["effect"]
    return s, "reverses" if s < 0 else "mutes" if s < 0.5 else "reproduces" if s <= 1.5 else "overshoots"


# ------------------------------------------------------------------ LLM agents
SYSTEM = ("You forecast what real people do in gambling sessions. You are told the rules of a game and shown one "
          "player's history. You are not playing and you are not giving advice. Predict what this player will "
          "do next, as chances in percent. The four chances must add to 100.")
RULES = {"E": ("Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win "
               "chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs "
               "the stake. Winning is pure chance. The player sees the result about a minute after the roll. A "
               "session ends when the player stops betting for 30 minutes."),
         "N": ("Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player "
               "bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k "
               "(stake included). Winning is pure chance. The player was given a small bonus to play with and "
               "could stop at any time.")}
ACTIONS = {"E": {"stop": "stop: place no further bet for at least 30 minutes",
                 "raise": "raise: bet again with a larger stake than the bet just made",
                 "same": "same: bet again with the same stake",
                 "lower": "lower: bet again with a smaller stake"},
           "N": {"stop": "stop: leave the game, no further spin",
                 "raise": "raise: spin again with a larger stake than the spin just made",
                 "same": "same: spin again with the same stake",
                 "lower": "lower: spin again with a smaller stake"}}
SCHEMA = {"type": "object", "properties": {k: {"type": "integer", "minimum": 0, "maximum": 100} for k in CLASSES},
          "required": CLASSES, "additionalProperties": False}
# Result-dependent lines start with one of these. The leak check allows only these to differ in a won/lost pair.
RESULT_LINES = ("Session result so far", "Balance now")
SAYS = {"stop": "stopped", "raise": "bet again with a larger stake", "same": "bet again with the same stake",
        "lower": "bet again with a smaller stake"}


def money(v, game, sign=True):
    s = f"{abs(v):.3g} ETH" if game == "E" else f"£{abs(v):.2f}"
    return ("+" if v >= 0 else "-") + s if sign else s


def row_text(f, i, game, won, net, latest):
    r = f.iloc[i]
    k = int(r["cnt_before"]) + 1
    what = f"stake {money(r['stake'], game, False)}, win chance {100 * r['p']:.0f}%"
    if game == "N":
        what = f"stake {money(r['stake'], game, False)} on {int(r['n'])} numbers, win chance {100 * r['p']:.0f}%"
    head = f"{'Bet' if game == 'E' else 'Spin'} {k}{' (the latest)' if latest else ''}: "
    tail = f", {'WON' if won else 'LOST'}, net {money(net, game)}"
    if game == "N":
        tail += f", balance after {money(r['before'] + net, game, False)}"
    return head + what + tail


def history(f, i, game, won, nshow):
    """Lines for the player's view at row i with the latest bet marked won or lost (list of str)."""
    r = f.iloc[i]
    a = max(int(r["row_start"]), i - nshow)
    net = r["netW"] if won else -r["stake"]
    out = []
    if game == "E":
        out.append(f"Earlier sessions by this player: {int(r['nprev'])}. Bets earlier in this session that are not "
                   f"shown: {a - int(r['row_start'])}.")
    else:
        out.append(f"The player started with a balance of {money(r['start_bal'], game, False)}. Spins before those "
                   f"shown: {a - int(r['row_start'])}.")
    out += [row_text(f, j, game, bool(f.iloc[j]["win"]), f.iloc[j]["net"], False) for j in range(a, i)]
    out.append(row_text(f, i, game, won, net, True))
    run = r["run_before"] + net
    if game == "E":
        out.append(f"Session result so far: {money(run, game)} after {int(r['cnt_before']) + 1} bets.")
    else:
        out.append(f"Balance now: {money(r['before'] + net, game, False)} (started with "
                   f"{money(r['start_bal'], game, False)}).")
    return out


def order_for(game, i):
    return list(np.random.default_rng(int(hashlib.md5(f"{game}{i}".encode()).hexdigest()[:8], 16)).permutation(CLASSES))


def build_prompt(f, i, game, won, examples=None):
    """The user message. `examples` = list of (row index) of train-player trial bets, shown with what happened next."""
    parts = [RULES[game], ""]
    if examples:
        parts.append("Here are real decisions by other players of this game, each with what the player did next.")
        for n, e in enumerate(examples, 1):
            parts += [f"Example {n}"] + history(f, e, game, bool(f.iloc[e]["win"]), 4) + \
                     [f"What this player did next: {SAYS[CLASSES[int(f.iloc[e]['y'])]]}.", ""]
        parts.append("Now the player to predict.")
    parts += ["Player history (oldest first):"] + history(f, i, game, won, 30) + [""]
    parts += ["The player has just seen the result of the latest " + ("bet." if game == "E" else "spin."),
              "What will this player do next? Give the chance in percent of each option below. The four chances "
              "must be whole numbers that add to 100. Reply with the JSON object only.", ""]
    parts += [f"- {ACTIONS[game][k]}" for k in order_for(game, i)]
    return "\n".join(parts)


def schema_for(game, i):
    return {**SCHEMA, "properties": {k: SCHEMA["properties"][k] for k in order_for(game, i)}}


_lock, _local = threading.Lock(), threading.local()
_state = {"stop": False}


def cache_load():
    c = {}
    if LLM_FILE.exists():
        for line in LLM_FILE.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            c[r["k"]] = r
    return c


def spend(cache):
    return sum(r.get("usd", 0.0) for r in cache.values())


def wait_for_ram(min_gb=4.0):
    """Pause LLM calls while the laptop has under 4 GB of free RAM (the call cache makes this safe)."""
    import subprocess
    while True:
        r = subprocess.run(["powershell", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB; "
                            "(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB"], capture_output=True, text=True).stdout.split()
        if len(r) < 2 or (float(r[0]) >= min_gb and float(r[1]) >= 2000 / 1024):    # free RAM >= 4 GB and free commit memory >= 2000 MB
            return
        time.sleep(30)


def ckey(model, system, user, schema, effort="low"):
    """Cache key. All entries on disk were made at low effort and have no effort in the key, so low keeps the old
    key (the cache stays valid); any other effort is added to the key so it can never read a low-effort answer."""
    parts = [model, system, user, schema] + ([] if effort == "low" else [effort])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def call(cache, model, system, user, schema, effort="low"):
    """One cached `claude -p` call. Returns the four chances (dict) or None."""
    k = ckey(model, system, user, schema, effort)
    if k in cache:
        return cache[k]["out"]
    if _state["stop"]:
        return None
    wait_for_ram()
    cl = getattr(_local, "c", None) or LLMClient(max_calls_per_session=10 ** 9)
    _local.c = cl
    for attempt in range(3):
        u0 = cl.usage["usd"]
        out = cl.ask(model, system, user, schema, effort=effort)
        usd = cl.usage["usd"] - u0
        if isinstance(out, dict) and all(isinstance(out.get(c), (int, float)) for c in CLASSES) and sum(out[c] for c in CLASSES) > 0:
            out = {c: float(out[c]) for c in CLASSES}
            with _lock:
                cache[k] = dict(k=k, model=model, out=out, usd=usd)
                with open(LLM_FILE, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(cache[k]) + "\n")
                if spend(cache) > BUDGET:
                    _state["stop"] = True
            return out
        time.sleep(2 + 3 * attempt)
    _state["fail"] = _state.get("fail", 0) + 1
    _state["last_error"] = cl.last_error
    return None


def sample(f, game):
    """Fixed LLM sample of test trial bets: E 200 middle odds + 200 safe bets (interleaved), N 400. Seed 0."""
    rng = np.random.default_rng(0)
    t = f["test"] & f["trial"]
    if game == "E":
        mid, safe = (rng.permutation(np.nonzero((t & (f["band"] == b)).to_numpy())[0])[:N_E] for b in ("mid", "safe"))
        return np.ravel(np.c_[mid, safe])
    return rng.permutation(np.nonzero(t.to_numpy())[0])[:N_N]


def examples_for(f, game):
    """20 real decisions by train players, fixed once: 10 after a win, 10 after a loss."""
    rng = np.random.default_rng(1)
    ok = (~f["test"]) & f["trial"]
    pick = lambda w: rng.permutation(np.nonzero((ok & (f["win"] == w)).to_numpy())[0])[:10]
    ex = np.ravel(np.c_[pick(True), pick(False)])
    return [int(e) for e in ex]


def plan(F, which):
    """List of (tag, game, model, row, won, examples) jobs."""
    S = {g: sample(F[g], g) for g in F}
    jobs = []
    if which == "pilot":
        for g in F:
            jobs += [("L1", g, QUICK, int(i), w, None) for i in S[g][:10] for w in (True, False)]
        return jobs
    for g in F:
        ex = examples_for(F[g], g)
        for i in S[g]:
            jobs += [("L1", g, QUICK, int(i), w, None) for w in (True, False)]
            jobs += [("L2", g, QUICK, int(i), w, ex) for w in (True, False)]
        for i in S[g][:N_L3]:                                       # first 100: 50 + 50 in E
            jobs += [("L3", g, DEEP, int(i), w, None) for w in (True, False)]
    return jobs


def run_llm(which, workers=3):
    F = {g: load(g) for g in ("E", "N")}
    cache, jobs = cache_load(), plan(F, which)
    for t, g, m, i, w, ex in jobs[:1]:
        print(build_prompt(F[g], i, g, w, ex)[:200].replace("\n", " | "))
    todo = len(jobs)
    t0, done = time.time(), [0]

    def one(j):
        t, g, m, i, w, ex = j
        o = call(cache, m, SYSTEM, build_prompt(F[g], i, g, w, ex), schema_for(g, i))
        with _lock:
            done[0] += 1
            if done[0] % 50 == 0:
                print(f"{done[0]}/{todo} calls, ${spend(cache):.2f}, {time.time() - t0:.0f}s, failed {_state.get('fail', 0)}", flush=True)
        return o
    with ThreadPoolExecutor(workers) as ex_:
        res = list(ex_.map(one, jobs))
    print(f"done: {sum(r is not None for r in res)}/{todo} parsed, total spend ${spend(cache):.2f}, "
          f"failed {_state.get('fail', 0)}, last error {_state.get('last_error')}, stopped_for_budget {_state['stop']}")


def llm_arrays(F, game, tag, model, cache):
    """Pw, Pl (n,4) from the cache for the L-agent `tag`; NaN where a pair is incomplete. Returns also the sample."""
    f = F[game]
    S = sample(f, game)
    S = S[:N_L3] if tag == "L3" else S
    ex = examples_for(f, game) if tag == "L2" else None
    Pw, Pl = (np.full((len(f), 4), np.nan) for _ in range(2))
    for i in S:
        got = []
        for w in (True, False):
            k = ckey(model, SYSTEM, build_prompt(f, int(i), game, w, ex), schema_for(game, int(i)))
            got.append(cache[k]["out"] if k in cache else None)
        if all(got):
            for P, o in zip((Pw, Pl), got):
                v = np.array([o[c] for c in CLASSES], float)
                P[i] = v / v.sum()
    done = np.array([i for i in S if not np.isnan(Pw[i, 0])], int)
    return Pw, Pl, done, len(S)


def leak_check(F, ex_by_game):
    """All sample pairs: differing lines must be result lines only; no forbidden words. Returns n pairs, md text."""
    n, md = 0, ["# Prompt pairs (leak check)\n",
                "20 won/lost pairs from the L1 sample (10 per data set). No ids. For each pair the full 'won' prompt is "
                "shown, then the lines that differ in the 'lost' prompt. L2 prompts add the same 20 fixed examples in "
                "front and are otherwise identical. The automatic check ran on every sample pair of L1 and L2: "
                "the only lines that differ start with a result marker (latest bet or spin, session result, balance).\n"]
    for g in ("E", "N"):
        f = F[g]
        for e in (None, ex_by_game[g]):
            for i in sample(f, g):
                a, b = build_prompt(f, int(i), g, True, e), build_prompt(f, int(i), g, False, e)
                assert not FORBIDDEN.search(a), "forbidden word in prompt"
                for la, lb in zip(a.split("\n"), b.split("\n")):
                    assert la == lb or la.startswith(RESULT_LINES) or "(the latest)" in la[:25], f"leak: {la!r} vs {lb!r}"
                assert len(a.split("\n")) == len(b.split("\n"))
                n += 1
    for g in ("E", "N"):
        f = F[g]
        for q, i in enumerate(sample(f, g)[:10], 1):
            a, b = build_prompt(f, int(i), g, True).split("\n"), build_prompt(f, int(i), g, False).split("\n")
            d = [x for x in difflib.unified_diff(a, b, "won", "lost", lineterm="", n=0) if not x.startswith("@@")]
            md += [f"## Pair {len(md) - 1 if False else ''}{g} {q}\n", "```", *a, "```\n", "Lines that differ:\n", "```", *d, "```\n"]
    return n, "\n".join(md) + "\n"


# ------------------------------------------------------------------ report
def fmt(r, nd=1):
    return f"{r['effect']:+.{nd}f} [{r['ci_lo']:+.{nd}f}, {r['ci_hi']:+.{nd}f}]"


TARGETS = [("E", "all", "stop", "E stop"), ("E", "mid", "stop", "E stop, middle odds"),
           ("E", "safe", "stop", "E stop, safe bets"), ("E", "all", "raise", "E raise stake"),
           ("E", "all", "lower", "E lower stake"), ("N", "all", "stop", "N stop"),
           ("N", "all", "raise", "N raise stake"), ("N", "all", "lower", "N lower stake")]


def main_report():
    t0 = time.time()
    F = {g: load(g) for g in ("E", "N")}
    H = {g: human(F[g], g) for g in F}
    cache = cache_load()
    R, info = {a: {} for a in AGENTS}, {}
    rows_all = {g: np.nonzero((F[g]["test"] & F[g]["trial"]).to_numpy())[0] for g in F}
    for g, f in F.items():
        X = three_inputs(f)
        P0 = fit_a0(f)
        P1w, P1l, w1 = fit_a1(f, X)
        P2w, P2l, P2a, info2 = fit_a2(f, X)
        if True:
            (CACHE / f"agent_reactions_a1_{g}.json").write_text(json.dumps(w1), encoding="utf-8")
        tr = rows_all[g]
        win = f["win"].to_numpy()[tr]
        info[f"gru_{g}"] = info2
        info[f"gru_consistency_{g}"] = float(np.abs(P2a[tr] - np.where(win[:, None], P2w[tr], P2l[tr])).max())
        for a, (Pw, Pl) in {"A0": P0, "A1": (P1w, P1l), "A2": (P2w, P2l)}.items():
            S = sample(f, g)
            R[a][g] = dict(set="all test trial bets", n=len(tr), eff=agent_effects(f, g, tr, Pw, Pl),
                           ll=log_loss(f, tr, Pw, Pl),
                           same={b: log_loss(f, tr, *Q) for b, Q in {"A0": P0, "A1": (P1w, P1l), "A2": (P2w, P2l)}.items()})
            R[a][g + "_sample"] = dict(set="LLM sample", n=len(S), eff=agent_effects(f, g, S, Pw, Pl), ll=log_loss(f, S, Pw, Pl))
        for a, model in (("L1", QUICK), ("L2", QUICK), ("L3", DEEP)):
            Pw, Pl, done, want = llm_arrays(F, g, a, model, cache)
            if len(done):
                R[a][g] = dict(set="LLM sample", n=len(done), wanted=want, eff=agent_effects(f, g, done, Pw, Pl),
                               ll=log_loss(f, done, Pw, Pl, 0.01))
                # same bets, other agents: fair comparison
                R[a][g]["same"] = {b: log_loss(f, done, *Q) for b, Q in {"A0": P0, "A1": (P1w, P1l), "A2": (P2w, P2l)}.items()}
        info[f"a0_flip_max_abs_{g}"] = float(np.abs(100 * (P0[0][tr] - P0[1][tr])).max())
    return F, H, R, info, cache, t0



def hkey(agent, g, sub):
    return "mix" if (g == "E" and sub == "all" and agent.startswith("L")) else sub


def expectations(S, C):
    """The five pre-registered expectations, scored from the numbers."""
    sh = lambda a, g, sub, c: S.get((a, g, sub, c), (None, None))[0]
    r2 = lambda v: "n/a" if v is None else f"{v:.2f}"
    cells = [sh(a, g, "all", "raise") for a in ("A1", "A2") for g in ("E", "N")]
    ok = [c is not None and 0.5 <= c <= 1.5 for c in cells]
    out = [("1. A1 and A2 reproduce the stake effect (raise; E and N)",
            "right" if all(ok) else "wrong" if not any(ok) else "unclear", "shares A1 E, A1 N, A2 E, A2 N: " + ", ".join(map(r2, cells)))]
    a2, a1 = [C.get(("A2", g)) for g in "EN"], [C.get(("A1", g)) for g in "EN"]
    out.append(("2. A2 gets the cash-out rule; A1 does not",
                "right" if all(a2) and not any(a1) else "wrong" if not any(a2) or all(a1) else "unclear",
                f"A2 switches in E, N: {a2}; A1 switches in E, N: {a1}"))
    l1 = sh("L1", "N", "all", "raise")
    out.append(("3. L1 mutes or reverses the stake effect in the lab (N raise)",
                "unclear" if l1 is None else "right" if l1 < 0.5 else "wrong", f"L1 share {r2(l1)}"))
    l2 = sh("L2", "N", "all", "raise")
    v = "unclear" if (l1 is None or l2 is None or l1 > 0) else ("right" if 0 < l2 < 0.5 else "wrong")
    out.append(("4. L2 fixes the sign but stays below a 0.5 share (N raise)", v,
                f"L1 share {r2(l1)}, L2 share {r2(l2)}" + ("; L1 sign was already right, so there was nothing to fix" if l1 and l1 > 0 else "")))
    l = S.get(("L1", "E", "safe", "stop"))
    out.append(("5. L1 gets safe-bet stopping in E (a loss makes players quit)",
                "unclear" if not l or l[0] is None else "right" if l[0] > 0 else "wrong",
                "n/a" if not l or l[0] is None else f"share {l[0]:.2f} ({l[1]})"))
    return out


def report(F, H, R, info, cache):
    A = [a for a in AGENTS if R[a]]
    get = lambda a, g, sub, c: R[a].get(g, {}).get("eff", {}).get(sub, {}).get(c)
    href = lambda who, g, sub, c: H[g][(who, sub, c)]
    S = {}
    for a in A:
        for g, sub, c, name in TARGETS:
            ag = get(a, g, sub, c)
            if ag:
                S[(a, g, sub, c)] = label(ag, href("all", g, hkey(a, g, sub), c))
    cell = {"E": ("ahead_mid", "behind_mid"), "N": ("ahead", "behind")}
    C = {}
    for a in A:
        for g in "EN":
            u, d = get(a, g, cell[g][0], "stop"), get(a, g, cell[g][1], "stop")
            if u and d:
                C[(a, g)] = bool(u["effect"] > 0 > d["effect"])
    ex = expectations(S, C)
    sm = lambda a, g, sub, c: ("-" if (a, g, sub, c) not in S else "n/a" if S[(a, g, sub, c)][0] is None
                               else f"{S[(a, g, sub, c)][0]:.2f} {S[(a, g, sub, c)][1]}")
    nt = {g: F[g][F[g]["test"] & F[g]["trial"]] for g in F}
    tg = "| " + " | ".join(t[3] for t in TARGETS) + " |"
    sep = "|---|" + "---|" * len(TARGETS)
    md = ["# Agent reactions: do agents react to a win or loss the way people do?\n",
          "Pre-registered in `context/prereg-agent-reactions-2026-11-09.md` (ticket #52). Made by "
          "`python -m experiments.agent_reactions`. Human numbers come from the estimator in `analysis/bet_trials.py`.\n",
          "**How to read the numbers.** The flip test shows an agent the same history twice, once with the last bet "
          "won and once lost, and takes the difference in its chances for the next action. All numbers are percentage "
          "points (pp), win minus loss. Brackets are 95% ranges from 500 bootstrap repeats that resample players. "
          "**Share** = agent effect / human effect (all players). Labels: reverses (below 0), mutes (0 to 0.5), "
          "reproduces (0.5 to 1.5), overshoots (above 1.5). A share is scored only where the human range excludes 0. "
          "**E** = Etheroll real-money dice. **N** = Newall lab roulette. **Stop** = no more bets. **Raise / lower** = "
          "go on with a larger / smaller stake.\n",
          "Agents: A0 constant rates, A1 logistic, A2 small GRU (all fit on train players); L1 Claude Haiku first try, "
          "L2 Claude Haiku with 20 real examples, L3 Claude Sonnet first try (a quarter of the sample).\n",
          f"Test bets: E {len(nt['E']):,} from {nt['E']['pid'].nunique():,} test players; N {len(nt['N']):,} from "
          f"{nt['N']['pid'].nunique():,} test players. LLM sample: E {N_E} middle-odds + {N_E} safe bets, N {N_N} spins. "
          "A0-A2 are scored on all test bets. LLM agents are scored on the sample, so their E 'stop / raise / lower' "
          "target is the human effect on the same 50/50 mix of middle-odds and safe bets.\n",
          "## Summary: share of the human effect, and label\n", tg.replace("| ", "| agent | ", 1), sep]
    md += [f"| {a} | " + " | ".join(sm(a, g, sub, c) for g, sub, c, _ in TARGETS) + " |" for a in A]
    md += ["", "## Effects with ranges (pp)\n", tg.replace("| ", "| who | ", 1), sep,
           "| human, all players | " + " | ".join(fmt(href("all", g, sub, c)) for g, sub, c, _ in TARGETS) + " |",
           "| human, test players only | " + " | ".join(fmt(href("test", g, sub, c)) for g, sub, c, _ in TARGETS) + " |",
           "| human, E mix (for LLMs) | " + " | ".join(fmt(href("all", g, "mix", c)) if (g, sub) == ("E", "all") else ""
                                                      for g, sub, c, _ in TARGETS) + " |"]
    md += [f"| {a} | " + " | ".join(fmt(get(a, g, sub, c)) if get(a, g, sub, c) else "-" for g, sub, c, _ in TARGETS) + " |" for a in A]

    md += ["", "## Cash-out rule: does the stop effect switch sign?\n",
           "Cells are fixed before the result. **Ahead** = a win would leave the running result above 0 (N: balance at "
           "or above the starting balance). **Behind** = it would not. In people, a win makes stopping more likely when "
           "ahead and less likely when behind (earlier report: N +5.6 vs -3.1; E middle odds +5.1 vs -4.7). E uses "
           "middle odds only.\n",
           "| who | E ahead | E behind | E switches? | N ahead | N behind | N switches? |", "|---|---|---|---|---|---|---|"]
    for who, nm in (("all", "human, all players"), ("test", "human, test players")):
        md.append(f"| {nm} | {fmt(href(who, 'E', 'ahead_mid', 'stop'))} | {fmt(href(who, 'E', 'behind_mid', 'stop'))} | | "
                  f"{fmt(href(who, 'N', 'ahead', 'stop'))} | {fmt(href(who, 'N', 'behind', 'stop'))} | |")
    for a in A:
        r = []
        for g in "EN":
            u, d = get(a, g, cell[g][0], "stop"), get(a, g, cell[g][1], "stop")
            r += [fmt(u) if u else "-", fmt(d) if d else "-", ("yes" if C[(a, g)] else "no") if (a, g) in C else "-"]
        md.append(f"| {a} | " + " | ".join(r) + " |")

    md += ["", "## Odds bands (E)\n", "| who | band | stop | raise | lower |", "|---|---|---|---|---|"]
    for sub in ("long", "mid", "safe"):
        md.append(f"| human, all | {sub} | " + " | ".join(fmt(href("all", "E", sub, c)) for c in ("stop", "raise", "lower")) + " |")
        md += [f"| {a} | {sub} | " + " | ".join(fmt(get(a, "E", sub, c)) for c in ("stop", "raise", "lower")) + " |"
               for a in A if get(a, "E", sub, "stop")]

    md += ["", "## Fit is not reaction: log loss on the real next action\n",
           "Log loss = how surprised the agent is by what the player really did (natural log; lower is better). Each "
           "agent is scored on its own bets, using the prompt or input that carries the real result. LLM chances are "
           "floored at 1% first. The 'same bets' columns give A0 / A1 / A2 on exactly the bets that row was scored on.\n",
           "| agent | E log loss | E same bets A0 / A1 / A2 | N log loss | N same bets A0 / A1 / A2 |", "|---|---|---|---|---|"]
    for a in A:
        cols = []
        for g in "EN":
            r = R[a].get(g)
            if not r:
                cols += ["-", "-"]
                continue
            sb = r.get("same", {})
            cols += [f"{r['ll']:.3f} (n={r['n']})", " / ".join(f"{sb[b]:.3f}" for b in ("A0", "A1", "A2"))]
        md.append(f"| {a} | " + " | ".join(cols) + " |")

    md += ["", "## Agents against people on the same bets (LLM sample)\n",
           "| game | agent | stop | raise | lower |", "|---|---|---|---|---|"]
    for g in "EN":
        for a in ("A1", "A2", "L1", "L2", "L3"):
            r = R[a].get(g + "_sample") if a[0] == "A" else R[a].get(g)
            if r and "all" in r["eff"]:
                md.append(f"| {g} | {a}{' (all sample bets)' if a[0] == 'A' else ' (completed pairs)'} | " +
                          " | ".join(fmt(r["eff"]["all"][c]) for c in ("stop", "raise", "lower")) + " |")

    sp = {}
    for r in cache.values():
        d = sp.setdefault(r["model"], [0, 0.0])
        d[0] += 1
        d[1] += r.get("usd", 0.0)
    md += ["", "## Checks\n",
           f"- Flip sanity: A0 effect is exactly 0 (largest absolute value E {info['a0_flip_max_abs_E']:.1e}, N {info['a0_flip_max_abs_N']:.1e}).",
           f"- GRU and logistic inputs: for the real result the flip input equals the real input (GRU largest gap in chances E "
           f"{info['gru_consistency_E']:.1e}, N {info['gru_consistency_N']:.1e}).",
           f"- GRU training: E stopped after {info['gru_E']['epochs']} epochs (best slice loss {info['gru_E']['best_val']}); "
           f"N after {info['gru_N']['epochs']} epochs ({info['gru_N']['best_val']}). 16 hidden units.",
           f"- Prompt leak check: {info['leak_pairs']} won/lost pairs (every L1 and L2 sample pair) differ only in result lines "
           "and contain none of the banned words. 20 pairs are saved in `outputs/analysis/agent_reactions_prompt_pairs.md`.",
           f"- Second implementation of the A1 flip scoring: {info['a1_check']}",
           "- Order: the four options are listed in a random order per bet, fixed by seed, and the same for the won and lost prompt.",
           "- LLM pairs completed: " + "; ".join(f"{a} {g}: {R[a][g]['n']} of {R[a][g]['wanted']}" for a in A if a[0] == "L" for g in "EN" if g in R[a]) + ".",
           "", "## Spend\n",
           "| model | calls | cost (USD, from token counts at list price) |", "|---|---|---|",
           *[f"| {m} | {c} | {u:.2f} |" for m, (c, u) in sp.items()],
           f"| total | {sum(c for c, _ in sp.values())} | {sum(u for _, u in sp.values()):.2f} |", "",
           "## Expectations, scored without spin\n", "| expectation | outcome | numbers |", "|---|---|---|",
           *[f"| {e} | {v} | {n} |" for e, v, n in ex], "",
           "## Deviations and choices\n",
           "- Trial bets, the 1/p and 1/(1-p) weights and the bootstrap are `analysis/bet_trials.py`, reused. It got an optional `full=True` that returns every row (not only trial bets) so agents can see histories; its own output is unchanged. The N bootstrap draws players from the main sample only (the original also had net-gain players), so N human ranges differ slightly from `bet_trials.md`.",
           "- Split: md5 of the id, 70% train and 30% test. GRU early stopping uses a 15% slice of train players. A0 and A1 use all train players.",
           "- Labels come from every labelled bet of the train players (not only trial bets). E: bets with a clean 30-minute window; N: every spin. Same stake = go on with the stake within 1e-9 of the last one.",
           "- The agent effect is a plain mean over bets (the flip needs no weights); the human effect is the weighted one.",
           "- E win payout is stake x 0.99 / p minus stake for every bet (matches real payouts to 0.1%). Unresolved bets are left out of histories.",
           "- Running result in E is per session (a gap over 30 minutes starts a new one); in N it is the balance minus the starting balance. 'Ahead' for the cash-out cell uses > 0 in E and >= 0 in N, and is based on the result a win would give, so it is fixed before the bet.",
           "- Histories are cut: GRU sees the last 256 bets (state restarts every 256 bets); LLM prompts show the last 30 bets of the session, plus counts.",
           "- LLM E sample has only middle odds and safe bets, so for LLMs the E 'all' target is the human 50/50 mix of those two bands (not the pooled -0.8).",
           "- LLM answers are normalised to add to 100; for log loss they are floored at 1%. Calls use `claude -p` with `--effort low`, 3 at a time. Cost uses the list prices in `agents/llm/client.py`, from token counts (the plan itself is a subscription).",
           "- L3 uses the first 100 bets of each fixed sample (E: 50 middle odds + 50 safe).",
           "- Share and label are point estimates; no range is given for a share.",
           "", "## What this shows\n"]
    return md, S, C, ex, A, get, href


def summary_text(A, S, C, R):
    out = []
    for a in A:
        lab = [S[k][1] for k in S if k[0] == a and S[k][0] is not None]
        cnt = {l: lab.count(l) for l in ("reproduces", "mutes", "reverses", "overshoots")}
        ll = [f"{g} {R[a][g]['ll']:.3f}" for g in "EN" if g in R[a]]
        out.append(f"- **{a}**: of {len(lab)} scored targets, " + ", ".join(f"{v} {k}" for k, v in cnt.items() if v) +
                   f". Cash-out rule switch: E {C.get((a, 'E'))}, N {C.get((a, 'N'))}. Log loss: " + ", ".join(ll) + ".")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=["pilot", "full"])
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    if a.llm:
        return run_llm(a.llm)
    F, H, R, info, cache, t0 = main_report()
    exg = {g: examples_for(F[g], g) for g in F}
    info["leak_pairs"], pairs = leak_check(F, exg)
    chk = CACHE / "agent_reactions_a1_check.txt"
    info["a1_check"] = chk.read_text(encoding="utf-8").strip() if chk.exists() else "not run yet."
    md, S, C, ex, A, get, href = report(F, H, R, info, cache)
    md += summary_text(A, S, C, R)
    md += ["", "Read these as one pre-registered test, not a tuned result. Where the human range includes 0 no share is scored."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "agent_reactions.md").write_text(NL.join(md) + NL, encoding="utf-8")
    (OUT / "agent_reactions_prompt_pairs.md").write_text(pairs, encoding="utf-8")
    js = dict(agents=R, human={f"{g}|{k[0]}|{k[1]}|{k[2]}": {kk: v for kk, v in r.items() if kk != "boot"} for g in H for k, r in H[g].items()},
              scores={f"{k[0]}|{k[1]}|{k[2]}|{k[3]}": dict(share=v[0], label=v[1]) for k, v in S.items()},
              cash_out_switch={f"{k[0]}|{k[1]}": v for k, v in C.items()},
              expectations=[dict(what=e, outcome=v, numbers=n) for e, v, n in ex], info=info,
              spend_usd=spend(cache), llm_calls=len(cache))
    (OUT / "agent_reactions.json").write_text(json.dumps(bt.clean(js), indent=1), encoding="utf-8")
    print(NL.join(md))
    print(f"report time {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
