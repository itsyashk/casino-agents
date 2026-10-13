"""Fit brain.STRENGTH_BETA on Pluribus hands (PHH), where every seat's hole cards are logged.

HandHQ only shows hole cards at showdown (players who folded never show), so it can't be used here.
For each HUMAN decision (the "Pluribus" bot seat is excluded) we run the card-blind PokerNet on the
causal preprocess features, re-weight with hand_strength exactly like brain.py, and grid-search BETA
for the best mean log-likelihood of the recorded action under the legal mask.
Split by hand order: first 80% fit, last 20% held out.

Run: python -m agents.poker.fit_strength   (CPU only; writes outputs/poker/strength_fit.json)
"""
import glob
import json
import os
import re

import numpy as np
import torch

from agents.poker.brain import CKPT, RAISES, hand_strength
from agents.poker.model import PokerNet, legal_mask
from agents.poker.preprocess import NO_CARD, RANKS, ROOT, SUITS, replay, strs, to_arrays

DATA = os.path.join(ROOT, "data", "poker", "phh-dataset", "repo", "data", "pluribus")
OUT = os.path.join(ROOT, "outputs", "poker", "strength_fit.json")
BETAS = np.arange(0, 8.001, 0.25)


def load():
    """Replay all hands in order (folder = session, so tilt state resets per folder); keep human rows."""
    rows, hand_ids = [], []
    key = lambda p: (int(re.match(r"\d+", os.path.basename(p)).group()), p)
    for folder in sorted(glob.glob(os.path.join(DATA, "*")), key=key):
        state = {}
        for i, path in enumerate(sorted(glob.glob(os.path.join(folder, "*.phh")), key=key)):
            with open(path, encoding="utf-8") as f:
                h = dict(line.split(" = ", 1) for line in f.read().splitlines() if " = " in line)
            out = []
            replay(h, "PS", state, out)  # site only sets a bucket id we don't use
            names = strs(h["players"])
            seats = [int(a.split()[0][1:]) - 1 for a in strs(h["actions"])
                     if a.split()[0] != "d" and a.split()[1] in ("f", "cc", "cbr")]
            assert len(seats) == len(out), path
            for k, r in zip(seats, out):
                if names[k] != "Pluribus":
                    rows.append(r); hand_ids.append((os.path.basename(folder), i))
    return rows, hand_ids


def main():
    rows, hand_ids = load()
    d = to_arrays(rows)
    ints = d["ints"].astype(np.int64)
    to_str = lambda c: RANKS[c // 4] + SUITS[c % 4]
    strength = np.array([hand_strength([to_str(c) for c in r[3:5]], [to_str(c) for c in r[6:11] if c != NO_CARD])
                         for r in ints])
    ints[:, 3:5], ints[:, 5] = NO_CARD, 0  # card-blind, as in brain.py
    floats = d["floats"].astype(np.float32)
    floats[:, 8] = 0.0  # log10(BB $): brain's default bb_usd = 1.0 (Pluribus chips have no $ value)

    ck = torch.load(CKPT, map_location="cpu", weights_only=True)
    model = PokerNet(**ck["config"]).eval()
    model.load_state_dict(ck["model"])
    legal = legal_mask(torch.from_numpy(d["legal"].astype(np.int32)))
    probs = []
    with torch.no_grad():
        for i in range(0, len(floats), 4096):
            s = slice(i, i + 4096)
            probs.append(model(torch.from_numpy(floats[s]), torch.from_numpy(ints[s]),
                               torch.from_numpy(d["hist"][s].astype(np.int64)), legal[s]).softmax(1).numpy())
    p, legal, y = np.concatenate(probs), legal.numpy(), d["label"].astype(np.int64)

    def nll(beta, m):
        w = np.exp(beta * (strength[m] - 0.5) * 2)[:, None]
        q = p[m].copy()
        q[:, 0] /= w[:, 0]
        q[:, list(RAISES)] *= w
        q *= legal[m]
        q /= q.sum(1, keepdims=True)
        return float(-np.log(np.maximum(q[np.arange(len(q)), y[m]], 1e-12)).mean())

    hands = list(dict.fromkeys(hand_ids))  # unique, in play order
    fit_hands = set(hands[:int(0.8 * len(hands))])
    fit = np.array([h in fit_hands for h in hand_ids])
    grid = {float(b): round(nll(b, fit), 5) for b in BETAS}
    beta = min(grid, key=grid.get)
    res = dict(beta=beta, data="PHH pluribus (Brown & Sandholm 2019), human seats only; all hole cards logged",
               checkpoint=os.path.relpath(CKPT, ROOT), checkpoint_step=ck.get("step"),
               hands=len(hands), decisions=len(y), fit_decisions=int(fit.sum()), heldout_decisions=int((~fit).sum()),
               split="by hand order (folders sorted, then hand file): first 80% fit, last 20% held out",
               fit_nll_grid=grid,
               heldout_nll={"beta_0": round(nll(0.0, ~fit), 5), "beta_3.0": round(nll(3.0, ~fit), 5),
                            f"beta_{beta}": round(nll(beta, ~fit), 5)})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "fit_nll_grid"}, indent=1))


if __name__ == "__main__":
    main()
