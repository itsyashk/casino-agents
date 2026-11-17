"""Team T4 (context/prereg-copies-rescore-2026-11-16.md): small GRU session generators, the simple-model control for the copies.

Runs on a Jetson, CPU only. Input (de-identified, no id, no group label): outputs/cache/copies_rescore/in/gru_train_{A,B}.jsonl
(one session per line: start, mx, spins [stake, n, win, balance after], stopped) and starts.json.

    python -m experiments.llm.copies_gru_remote --inp DIR --out DIR

Each set trains 3 GRUs (seeds 0 to 2) and each GRU plays 300 sessions with the same engine and session numbers as the copies.
Output: sessions_<set><seed>.jsonl (same row format as the copies' free_sessions) and summary.json.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from agents.models.gru import GRU
from experiments.llm import addiction_ft_remote as rm

torch.set_num_threads(4)
NS, NN, NF = 20, 36, 10            # stake classes (0.10 to 2.00), covered-number classes (1 to 36), input features
EPOCHS = [10, 20, 40, 80, 160]     # the epoch count is chosen on a held-back 20% of the sessions
SEEDS, N_SESS = (0, 1, 2), 300


def feat(start, mx, spins, t):
    """Input of the state after t spins."""
    if t == 0:
        return [1, 0, 0, 0, 1, start / 5, mx / 2, start / 5, 0, 0]
    stake, n, win, bal = spins[t - 1]
    before = spins[t - 2][3] if t > 1 else start
    return [0, stake / 2, n / 36, float(win), min(bal / start, 5), min(bal / 5, 5), mx / 2, start / 5, np.log1p(t) / 5, min(stake / max(before, 0.1), 1)]


def encode(rows):
    """Tensors for a list of sessions: x (B,T,NF), targets and masks."""
    T = max(len(r["spins"]) for r in rows) + 1
    B = len(rows)
    x = np.zeros((B, T, NF), np.float32)
    stop = np.zeros((B, T), np.float32)
    mstop = np.zeros((B, T), np.float32)
    ys = np.zeros((B, T), np.int64)
    yn = np.zeros((B, T), np.int64)
    mbet = np.zeros((B, T), np.float32)
    for i, r in enumerate(rows):
        m = len(r["spins"])
        for t in range(m + 1):
            x[i, t] = feat(r["start"], r["mx"], r["spins"], t)
        for t in range(m):
            ys[i, t] = min(NS - 1, max(0, round(r["spins"][t][0] / rm.MIN_STAKE) - 1))
            yn[i, t] = min(NN, max(1, r["spins"][t][1])) - 1
            mbet[i, t] = 1
        if r["stopped"] and m > 0:                 # the stop decision after the last spin (never at 0 spins, never after a bust)
            stop[i, m] = 1
            mstop[i, m] = 1
        for t in range(1, m):
            mstop[i, t] = 1                        # continuing after spin t
    return [torch.tensor(a) for a in (x, stop, mstop, ys, yn, mbet)]


def loss_fn(out, tg):
    x, stop, mstop, ys, yn, mbet = tg
    ce = nn.functional.cross_entropy
    ls = nn.functional.binary_cross_entropy_with_logits(out[..., 0], stop, reduction="none") * mstop
    lb = (ce(out[..., 1:1 + NS].reshape(-1, NS), ys.reshape(-1), reduction="none") + ce(out[..., 1 + NS:].reshape(-1, NN), yn.reshape(-1), reduction="none")).reshape(ys.shape) * mbet
    return (ls.sum() + lb.sum()) / (mstop.sum() + mbet.sum())


def train(rows, epochs, seed, val=None, hidden=32):
    """Full-data Adam in minibatches of 32 sessions. With val: returns the val loss after each epoch count in EPOCHS."""
    torch.manual_seed(seed)
    m = GRU(NF, 0, 1 + NS + NN, hidden=hidden)
    opt = torch.optim.Adam(m.parameters(), lr=0.01)
    tg = encode(rows)
    tv = encode(val) if val else None
    rng = np.random.default_rng(seed)
    curve = {}
    for ep in range(1, epochs + 1):
        m.train()
        for idx in np.array_split(rng.permutation(len(rows)), max(1, len(rows) // 32)):
            b = [a[idx] for a in tg]
            opt.zero_grad()
            loss_fn(m(b[0], None), b).backward()
            opt.step()
        if val and ep in EPOCHS:
            m.eval()
            with torch.no_grad():
                curve[ep] = float(loss_fn(m(tv[0], None), tv))
    m.eval()
    return m, curve


def play(m, starts, name, path, seed):
    """300 sessions (numbers 0 to 299) with the copies' engine. Temperature 1; the GRU's own draws use a separate generator."""
    g = torch.Generator().manual_seed(1000 + seed)
    act, done = [], 0
    for sid in range(N_SESS):
        start, mx = rm.draw_start(starts, sid)
        act.append(rm.new_session(sid, start, mx))
    h = torch.zeros(1, len(act), m.gru.hidden_size)
    t = 0
    rows = []
    with torch.no_grad():
        while act:
            x = torch.tensor([[feat(s["start"], s["mx"], s["spins"], t)] for s in act], dtype=torch.float32)
            o, h = m.gru(x, h)
            o = m.out(o[:, 0])
            keep = []
            for i, s in enumerate(act):
                if t > 0 and torch.rand(1, generator=g).item() < torch.sigmoid(o[i, 0]).item():
                    r = ("stop",)
                else:
                    ok = rm.allowed_stakes(s["bal"], s["mx"])
                    idx = [min(NS - 1, round(v / rm.MIN_STAKE) - 1) for v in ok]
                    ps = torch.softmax(o[i, 1:1 + NS][idx], 0)
                    stake = ok[int(torch.multinomial(ps, 1, generator=g))]
                    n = int(torch.multinomial(torch.softmax(o[i, 1 + NS:], 0), 1, generator=g)) + 1
                    r = ("bet", stake, n)
                rm.step(s, r)
                if s["end"]:
                    rows.append(rm.row_of(name, s))
                else:
                    keep.append(i)
            act = [act[i] for i in keep]
            h = h[:, keep]
            t += 1
    rm.append(path, rows)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    inp, out = Path(a.inp), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    starts = json.load(open(inp / "starts.json"))
    summary = {}
    for st in ("A", "B"):
        rows = rm.read(inp / f"gru_train_{st}.jsonl")
        order = np.random.default_rng(7).permutation(len(rows))
        nv = len(rows) // 5
        val, tr = [rows[i] for i in order[:nv]], [rows[i] for i in order[nv:]]
        _, curve = train(tr, max(EPOCHS), 0, val)
        best = min(curve, key=curve.get)
        summary[st] = dict(sessions=len(rows), spins=sum(len(r["spins"]) for r in rows), val_loss_by_epochs=curve, epochs=best, models={})
        print(st, "val loss by epochs", {k: round(v, 4) for k, v in curve.items()}, "-> epochs", best, flush=True)
        for seed in SEEDS:
            t0 = time.time()
            m, _ = train(rows, best, seed)
            name = f"{st}{seed}"
            path = out / f"sessions_{name}.jsonl"
            if path.exists():
                path.unlink()
            res = play(m, starts, name, path, seed)
            summary[st]["models"][name] = dict(sessions=len(res), ends={e: sum(r["end"] == e for r in res) for e in {r["end"] for r in res}},
                                                 mean_spins=float(np.mean([len(r["spins"]) for r in res])))
            print(name, summary[st]["models"][name], f"{time.time() - t0:.0f}s", flush=True)
    json.dump(summary, open(out / "summary.json", "w"), indent=1)
    print("done", flush=True)


if __name__ == "__main__":
    main()
