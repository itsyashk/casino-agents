"""First imitation models on Palmer et al. 2024 Study 3 (slots, bet size 1-5 credits).

Task: predict the bet on spin t from what the player had seen before placing it
(previous bets and outcomes). Outcomes are a fixed sequence, independent of bets,
so free generation can replay each player's recorded outcomes.

Models: Markov (bet_t | bet_{t-1}), logistic (softmax on last bet/outcome/trial),
causal GRU over the whole history. Split by player (unseen players), all 219 PIDs.

Run: python models/slots_palmer.py
"""
import numpy as np
import pandas as pd
import torch
from torch import nn

CSV = "data/slots/palmer-2024-near-miss/Study 3 Data.csv"
OUTCOMES = ["L", "W", "NMA", "NMB"]
SEED = 0
torch.manual_seed(SEED)

# --- data -> per-player arrays: bets (0..4) and outcomes (0..3), 60 spins each
d = pd.read_csv(CSV, encoding="utf-8-sig").sort_values(["PID", "Trial Number"])
d["Round Bet"] = d.groupby("PID")["Round Bet"].ffill()  # 1 blank bet (PID 244, trial 60)
bets = np.stack([g["Round Bet"].to_numpy(int) - 1 for _, g in d.groupby("PID")])
outs = np.stack([g["Trial.Outcome"].map(OUTCOMES.index).to_numpy() for _, g in d.groupby("PID")])
n, T = bets.shape

rng = np.random.default_rng(SEED)
perm = rng.permutation(n)
split = {"train": perm[: int(0.7 * n)], "val": perm[int(0.7 * n): int(0.85 * n)], "test": perm[int(0.85 * n):]}


def features(b, o):
    """Input at step t (predicting bet t+1) = bet t, outcome t, trial index. Only the past."""
    trial = np.broadcast_to(np.arange(b.shape[1])[None, :, None] / T, (*b.shape, 1))
    x = np.concatenate([np.eye(5)[b], np.eye(4)[o], trial], -1)
    return torch.tensor(x[:, :-1], dtype=torch.float32), torch.tensor(b[:, 1:])


# --- models: all map (players, steps, features) -> (players, steps, 5) logits
class Markov(nn.Module):
    def __init__(self):
        super().__init__()
        self.logits = nn.Parameter(torch.zeros(5, 5))

    def forward(self, x):
        return self.logits[x[..., :5].argmax(-1)]


class Logistic(nn.Module):
    def __init__(self):
        super().__init__()
        self.lin = nn.Linear(10, 5)

    def forward(self, x):
        return self.lin(x)


class GRU(nn.Module):
    def __init__(self, h=16):
        super().__init__()
        self.gru = nn.GRU(10, h, batch_first=True)  # unidirectional: step t sees only <= t
        self.drop = nn.Dropout(0.2)
        self.out = nn.Linear(h, 5)

    def forward(self, x):
        return self.out(self.drop(self.gru(x)[0]))


def nll(model, ids):
    x, y = features(bets[ids], outs[ids])
    return nn.functional.cross_entropy(model(x).reshape(-1, 5), y.reshape(-1))


def fit(model, epochs=3000, patience=200):
    opt = torch.optim.Adam(model.parameters(), lr=1e-2, weight_decay=1e-4)
    best, best_state, wait = float("inf"), None, 0
    for _ in range(epochs):
        model.train()
        opt.zero_grad()
        nll(model, split["train"]).backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            v = nll(model, split["val"]).item()
        if v < best - 1e-5:
            best, best_state, wait = v, {k: t.clone() for k, t in model.state_dict().items()}, 0
        elif (wait := wait + 1) > patience:
            break
    model.load_state_dict(best_state)
    return model


@torch.no_grad()
def generate(model, ids, sims=20):
    """Free generation: real first bet + recorded outcomes, model samples every later bet."""
    model.eval()
    sim = np.repeat(bets[ids], sims, 0)
    o = np.repeat(outs[ids], sims, 0)
    for t in range(1, T):  # re-run on the prefix; sequences are only 60 long
        x, _ = features(sim[:, : t + 1], o[:, : t + 1])
        sim[:, t] = torch.distributions.Categorical(logits=model(x)[:, -1]).sample().numpy()
    return sim, o


def near_miss_effect(b, o):
    """Mean bet change after a near-miss minus after a full loss (credits). Signature #3."""
    ch, prev = np.diff(b, axis=1), o[:, :-1]
    nm = np.isin(prev, [2, 3])
    return ch[nm].mean() - ch[prev == 0].mean()


test = split["test"]
print(f"players: train {len(split['train'])} / val {len(split['val'])} / test {len(test)}")
print(f"human test near-miss effect: {near_miss_effect(bets[test], outs[test]):+.3f} credits\n")
print(f"{'model':<10}{'test NLL':>10}{'test acc':>10}{'gen NM effect':>15}")
for name, m in [("markov", Markov()), ("logistic", Logistic()), ("gru", GRU())]:
    fit(m).eval()
    with torch.no_grad():
        x, y = features(bets[test], outs[test])
        logits = m(x)
        loss = nn.functional.cross_entropy(logits.reshape(-1, 5), y.reshape(-1)).item()
        acc = (logits.argmax(-1) == y).float().mean().item()
    print(f"{name:<10}{loss:>10.3f}{acc:>10.3f}{near_miss_effect(*generate(m, test)):>+15.3f}")
