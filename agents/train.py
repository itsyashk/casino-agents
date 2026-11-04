"""Train imitation models on human gambling decisions (negative log-likelihood of the human's choice).

  python -m agents.train --game slots --model gru
  python -m agents.train --game roulette            # all 4 models for one game
  python -m agents.train --all                      # every game x every model (~7 min on a laptop GPU)
  python -m agents.train --game slots --memory 1    # memory ablation: the model only sees the last round
  python -m agents.train --game dice                # Etheroll dice (not in --all: no brain or scorecard yet)

Saves checkpoints/<game>/<model>.pt and outputs/train/<game>_<model>.json.
Early stopping on validation players; test players and later observations are only scored.

--memory k (ablation, ticket #18): features are rebuilt from the last k rounds only (the current
bankroll stays visible) and every model sees only the current step, so nothing older than k rounds
can leak in through a sequence model. Writes outputs/train/<game>_<model>_mem<k>.json, no checkpoint.
"""
import argparse
import json
import math
import time

import numpy as np
import torch
from torch import nn

from agents import features as F
from agents.data import EXTRA, TASKS, load_task
from agents.data.common import SEED, by_split, pack
from agents.models import MODELS, build, fits, head_losses, save, split_heads
from agents.paths import OUTPUTS

LR = {"markov": 1e-2, "logistic": 1e-2, "mlp": 3e-3, "gru": 3e-3, "transformer": 1e-3, "prospect": 1e-2, "gail": 3e-3, "prospect_gail": 1e-2}
BATCH, MAX_EPOCHS, PATIENCE = 128, 2000, 50


class Window1(nn.Module):
    """Runs a model on every step separately (memory ablation): the output at t sees step t's features only."""
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, x, s):
        B, T = s.shape
        return self.m(x.reshape(B * T, 1, -1), s.reshape(B * T, 1)).reshape(B, T, -1)


def with_memory(task, memory):
    """Copy of task whose features are rebuilt from the last `memory` rounds (None: unchanged)."""
    if memory is None:
        return task
    game, chip = task["game"], task["meta"].get("chip")

    def enc(p, t):
        h = p["rounds"][:t]
        if game == "slots":
            return F.slots(F.recent(h, memory))
        if game == "roulette":
            return F.roulette(F.recent(h, memory), p["start"] + sum(r["net"] for r in h), p["start"], chip)
        return F.session(F.recent(h, memory))

    players = []
    for p in task["players"]:
        xs, ss = zip(*(enc(p, t) for t in range(len(p["x"]))))
        players.append(p | {"x": np.asarray(xs, np.float32), "s": np.asarray(ss, np.int64)})
    return task | {"players": players, "meta": dict(task["meta"]), "memory": memory}


def batches(Y, size, shuffle=False):
    """Row batches, each trimmed to its last target (most sessions are short, chunks are 256 long).
    Rows are sorted by length so batches trim well (padding was most of the compute); for training,
    equal lengths are shuffled and so is the batch order."""
    ends = ((Y >= 0).any(-1) * torch.arange(1, Y.shape[1] + 1, device=Y.device)).max(1).values
    perm = torch.randperm(len(ends), device=Y.device) if shuffle else torch.arange(len(ends), device=Y.device)
    order = perm[torch.argsort(ends[perm], stable=True)]
    out = [(idx, int(ends[idx].max())) for idx in order.split(size)]
    if shuffle:
        out = [out[i] for i in torch.randperm(len(out)).tolist()]
    return [(idx, L) for idx, L in out if L > 0]


@torch.no_grad()
def score(model, data, heads, batch=256):
    """{"nll": summed over heads (nats per decision), "acc": mean top-1 accuracy over heads, "heads": per-head nll}."""
    model.eval()
    X, S, Y = data
    nll, acc, n = (torch.zeros(len(heads), device=X.device) for _ in range(3))
    for idx, L in batches(Y, batch):
        logits = model(X[idx, :L], S[idx, :L])
        for h, lg in enumerate(split_heads(logits, heads)):
            y = Y[idx, :L, h]
            ok = y >= 0
            nll[h] += torch.nn.functional.cross_entropy(lg[ok], y[ok], reduction="sum")
            acc[h] += (lg[ok].argmax(-1) == y[ok]).sum()
            n[h] += ok.sum()
    per, acc = (nll / n.clamp(min=1)).tolist(), (acc / n.clamp(min=1)).tolist()
    return {"nll": sum(per), "acc": sum(acc) / len(heads), "heads": per, "n": n.int().tolist()}


def memory_arg(v):
    """CLI value '1' | '3' | 'full' -> int or None."""
    return None if v == "full" else int(v)


def late_only(players):
    """Training players' held-out later steps (every other target set to -1)."""
    return [p | {"y": np.where(p["late"][:, None], p["y"], -1)} for p in players if p["late"].any()]


def fit(name, task, device, seed=SEED):
    """Train on task's "train" players (late steps dropped), early-stop on "val". Memory tasks get Window1."""
    torch.manual_seed(seed)
    heads = task["heads"]
    X, S, Y = pack(by_split(task, "train"), drop_late=True, device=device)
    val = pack(by_split(task, "val"), device=device)
    model = build(name, task)
    if hasattr(model, "set_returns"):
        model.set_returns(task["meta"]["returns"])   # training players' spin returns only
    model = (Window1(model) if task.get("memory") else model).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=LR[name], weight_decay=1e-4)
    n_targets = (Y >= 0).sum((0, 1))     # per head
    best, state, wait, epoch = math.inf, None, 0, 0
    for epoch in range(MAX_EPOCHS):
        model.train()
        bs = batches(Y, BATCH, shuffle=True)
        for idx, L in bs:
            opt.zero_grad()
            # length-sorted batches hold very different numbers of decisions: weight each batch by its share,
            # so every decision counts the same (otherwise short sessions, i.e. early quits, are over-weighted)
            w = (Y[idx, :L] >= 0).sum((0, 1)) * len(bs) / n_targets
            sum(l * w[h] for h, l in enumerate(head_losses(model(X[idx, :L], S[idx, :L]), Y[idx, :L], heads))).backward()
            opt.step()
        v = score(model, val, heads)["nll"]
        if v < best - 1e-4:
            best, wait = v, 0
            state = {k: t.detach().clone() for k, t in model.state_dict().items()}
        elif (wait := wait + 1) >= PATIENCE:
            break
    model.load_state_dict(state)
    if name.endswith("gail"):
        from agents.gail import finetune
        finetune(model, task, device, seed, name)
    return model.eval(), epoch + 1


def run(game, names, device, memory=None):
    task = with_memory(load_task(game), memory)
    for name in [n for n in names if fits(n, game)]:
        t0 = time.time()
        model, epochs = fit(name, task, device)
        m = {"game": game, "model": name, "memory": memory or "full", "device": device, "epochs": epochs,
             "seconds": round(time.time() - t0, 1),
             "players": {s: len(by_split(task, s)) for s in ("train", "val", "test")},
             "uniform_nll": sum(math.log(k) for k in task["heads"]), "head_names": task["head_names"]}
        for split in ("val", "test"):
            m[split] = score(model, pack(by_split(task, split), device=device), task["heads"])
        late = late_only(by_split(task, "train"))
        if late:
            m["later_obs"] = score(model, pack(late, device=device), task["heads"])
        if memory is None:
            save(model.cpu(), name, task, m)
        out = OUTPUTS / "train" / f"{game}_{name}{f'_mem{memory}' if memory else ''}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(m, indent=2))
        late_s = f" later-obs {m['later_obs']['nll']:.3f}" if late else ""
        print(f"{game:<18}{name:<12} val {m['val']['nll']:.3f}  test {m['test']['nll']:.3f}"
              f" acc {m['test']['acc']:.3f}{late_s}  ({epochs} ep, {m['seconds']}s)", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", choices=TASKS + EXTRA)
    ap.add_argument("--model", choices=list(MODELS))
    ap.add_argument("--all", action="store_true", help="every game and every model")
    ap.add_argument("--memory", choices=["1", "3", "full"], default="full", help="rounds of history the model may see")
    a = ap.parse_args()
    if not (a.all or a.game):
        ap.error("pass --game GAME (optionally --model MODEL) or --all")
    if a.game in EXTRA and a.memory != "full":
        ap.error("--memory ablation is only defined for " + ", ".join(TASKS))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    for game in TASKS if a.all else [a.game]:
        run(game, list(MODELS) if a.all or not a.model else [a.model], device, memory_arg(a.memory))


if __name__ == "__main__":
    main()
