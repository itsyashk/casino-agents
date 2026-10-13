"""Train imitation models on human gambling decisions (negative log-likelihood of the human's choice).

  python -m agents.train --game slots --model gru
  python -m agents.train --game roulette            # all 4 models for one game
  python -m agents.train --all                      # every game x every model (~7 min on a laptop GPU)

Saves checkpoints/<game>/<model>.pt and outputs/train/<game>_<model>.json.
Early stopping on validation players; test players and later observations are only scored.
"""
import argparse
import json
import math
import time

import numpy as np
import torch

from agents.data import TASKS, load_task
from agents.data.common import SEED, by_split, pack
from agents.models import MODELS, build, head_losses, save, split_heads
from agents.paths import OUTPUTS

LR = {"markov": 1e-2, "logistic": 1e-2, "gru": 3e-3, "transformer": 1e-3}
BATCH, MAX_EPOCHS, PATIENCE = 128, 2000, 50


def batches(Y, size, shuffle=False):
    """Row batches, each trimmed to its last target (most sessions are short, chunks are 256 long).
    Training batches are random; scoring batches are sorted by length so they trim well."""
    ends = ((Y >= 0).any(-1) * torch.arange(1, Y.shape[1] + 1, device=Y.device)).max(1).values
    order = torch.randperm(len(ends), device=Y.device) if shuffle else torch.argsort(ends)
    out = [(idx, int(ends[idx].max())) for idx in order.split(size)]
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


def late_only(players):
    """Training players' held-out later steps (every other target set to -1)."""
    return [p | {"y": np.where(p["late"][:, None], p["y"], -1)} for p in players if p["late"].any()]


def fit(name, task, device):
    torch.manual_seed(SEED)
    heads = task["heads"]
    X, S, Y = pack(by_split(task, "train"), drop_late=True, device=device)
    val = pack(by_split(task, "val"), device=device)
    model = build(name, task).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=LR[name], weight_decay=1e-4)
    best, state, wait, epoch = math.inf, None, 0, 0
    for epoch in range(MAX_EPOCHS):
        model.train()
        for idx, L in batches(Y, BATCH, shuffle=True):
            opt.zero_grad()
            sum(head_losses(model(X[idx, :L], S[idx, :L]), Y[idx, :L], heads)).backward()
            opt.step()
        v = score(model, val, heads)["nll"]
        if v < best - 1e-4:
            best, wait = v, 0
            state = {k: t.detach().clone() for k, t in model.state_dict().items()}
        elif (wait := wait + 1) >= PATIENCE:
            break
    model.load_state_dict(state)
    return model.eval(), epoch + 1


def run(game, names, device):
    task = load_task(game)
    for name in names:
        t0 = time.time()
        model, epochs = fit(name, task, device)
        m = {"game": game, "model": name, "device": device, "epochs": epochs, "seconds": round(time.time() - t0, 1),
             "players": {s: len(by_split(task, s)) for s in ("train", "val", "test")},
             "uniform_nll": sum(math.log(k) for k in task["heads"]), "head_names": task["head_names"]}
        for split in ("val", "test"):
            m[split] = score(model, pack(by_split(task, split), device=device), task["heads"])
        late = late_only(by_split(task, "train"))
        if late:
            m["later_obs"] = score(model, pack(late, device=device), task["heads"])
        save(model.cpu(), name, task, m)
        out = OUTPUTS / "train" / f"{game}_{name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(m, indent=2))
        late_s = f" later-obs {m['later_obs']['nll']:.3f}" if late else ""
        print(f"{game:<18}{name:<12} val {m['val']['nll']:.3f}  test {m['test']['nll']:.3f}"
              f" acc {m['test']['acc']:.3f}{late_s}  ({epochs} ep, {m['seconds']}s)", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", choices=TASKS)
    ap.add_argument("--model", choices=list(MODELS))
    ap.add_argument("--all", action="store_true", help="every game and every model")
    a = ap.parse_args()
    if not (a.all or a.game):
        ap.error("pass --game GAME (optionally --model MODEL) or --all")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    for game in TASKS if a.all else [a.game]:
        run(game, list(MODELS) if a.all or not a.model else [a.model], device)


if __name__ == "__main__":
    main()
