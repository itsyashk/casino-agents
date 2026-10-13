"""Shared loader helpers: the player split, the player record, and padding into tensors.

A task is a dict:
  game, heads (classes per prediction head), head_names, n_features, n_states,
  players (list of player records, below), meta (anything the brains need, e.g. bin values).
A player record is a dict:
  pid, split ("train"|"val"|"test" or an intervention arm that is never trained on),
  x (T, F) features, s (T,) Markov states, y (T, H) targets (-1 = no target),
  late (T,) True for "later observations" held out from training, rounds (raw history for signatures).
"""
import math

import numpy as np
import torch

SEED = 0
SPLIT = (0.70, 0.15, 0.15)   # train / val / test, by player
LATE = 0.8                   # multi-observation data: the last 20% of each train player's steps are held out
MAX_LEN = 256                # sequences are cut into chunks of this many steps for training


def split_players(pids, seed=SEED):
    """{pid: "train"|"val"|"test"} with a fixed seed. Independent of input order."""
    pids = sorted(set(pids), key=str)
    perm = np.random.default_rng(seed).permutation(len(pids))
    a, b = int(SPLIT[0] * len(pids)), int((SPLIT[0] + SPLIT[1]) * len(pids))
    return {pids[i]: "train" if r < a else "val" if r < b else "test" for r, i in enumerate(perm)}


def player(pid, split, xs, ss, ys, rounds, hold_late, **extra):
    T = len(xs)
    late = np.zeros(T, bool)
    if hold_late and split == "train":
        late[math.ceil(LATE * T):] = True
    return dict(pid=pid, split=split, x=np.asarray(xs, np.float32).reshape(T, -1), s=np.asarray(ss, np.int64),
                y=np.asarray(ys, np.int64).reshape(T, -1), late=late, rounds=rounds, **extra)


def pack(players, drop_late=False, device="cpu"):
    """Pad/chunk players into tensors X (N, L, F), S (N, L), Y (N, L, H); Y = -1 where there is no target."""
    xs, ss, ys = [], [], []
    for p in players:
        y = p["y"].copy()
        if drop_late:
            y[p["late"]] = -1
        for i in range(0, len(y), MAX_LEN):
            xs.append(p["x"][i:i + MAX_LEN]); ss.append(p["s"][i:i + MAX_LEN]); ys.append(y[i:i + MAX_LEN])
    L = max(len(y) for y in ys)
    X = np.zeros((len(xs), L, xs[0].shape[1]), np.float32)
    S = np.zeros((len(xs), L), np.int64)
    Y = np.full((len(xs), L, ys[0].shape[1]), -1, np.int64)
    for i, (x, s, y) in enumerate(zip(xs, ss, ys)):
        X[i, :len(x)], S[i, :len(s)], Y[i, :len(y)] = x, s, y
    return tuple(torch.tensor(a, device=device) for a in (X, S, Y))


def by_split(task, *splits):
    return [p for p in task["players"] if p["split"] in splits]
