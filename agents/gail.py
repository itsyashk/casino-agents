"""GAIL fine-tune for roulette: make free-generated sessions look human, starting from the imitation policy.

Imitation training only ever sees human histories, but the scorecard runs in free generation, where the model
plays from its own past choices and small errors compound. GAIL (Ho & Ermon 2016) trains on the model's own
rollouts instead:
  1. roll out sessions with the current policy (evaluate.rollout_roulette, training players' starts and returns)
  2. a discriminator D(features, action) learns to tell training players' decisions from the policy's
  3. reward per decision = logit D ("how human did that choice look"), centred, discounted by GAMMA
  4. REINFORCE on that reward + a KL penalty to the frozen imitation policy + the imitation loss itself,
     so the policy cannot drift into odd play that only fools D.
The reward is never money and never a scorecard signature. Only training players are used.
"""
import copy

import numpy as np
import torch
from torch import nn

from agents import features as F
from agents.data.common import by_split, pack
from agents.models import head_losses

ITERS, PLAYERS_PER_ITER, D_STEPS = 150, 25, 10    # 25 players x 20 sims = 500 sessions per iteration
GAMMA, KL, BC, D_LR = 0.5, 0.1, 1.0, 1e-3
LR = {"gail": 3e-4, "prospect_gail": 3e-3}   # policy step size per model (prospect has 29 params)
N_ACT = 1 + F.ROULETTE_CHIPS


def _batch(sims, chip, device):
    """Simulated sessions -> X (N,T,F), S (N,T), A (N,T) (-1 = padding), affordable-action mask (N,T,21)."""
    T = max(len(s["x"]) for s in sims)
    X, S = torch.zeros(len(sims), T, F.ROULETTE_F), torch.zeros(len(sims), T, dtype=torch.long)
    A, OK = torch.full((len(sims), T), -1), torch.ones(len(sims), T, N_ACT, dtype=torch.bool)
    for i, s in enumerate(sims):
        n = len(s["x"])
        if not n:
            continue
        a = [F.roulette_chips(r["bet"], chip) for r in s["rounds"]][:n] + ([F.QUIT] if s["quit"] else [])
        bank = s["start"] + np.r_[0.0, np.cumsum([r["net"] for r in s["rounds"]])][:n]
        X[i, :n], S[i, :n], A[i, :n] = torch.tensor(s["x"]), torch.tensor(s["s"]), torch.tensor(a)
        OK[i, :n] = torch.arange(N_ACT) * chip <= torch.tensor(bank)[:, None] + 1e-9
    return X.to(device), S.to(device), A.to(device), OK.to(device)


def _pairs(X, A):
    """Valid (features, one-hot action) rows for the discriminator."""
    ok = A >= 0
    return torch.cat([X[ok], nn.functional.one_hot(A[ok], N_ACT).float()], -1)


def finetune(policy, task, device, seed, name="gail", log=None):
    from experiments.evaluate import rollout_roulette   # evaluate imports train, which imports this module
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    train = by_split(task, "train")
    returns, chip = np.array(task["meta"]["returns"]), task["meta"]["chip"]
    Xh, Sh, Yh = pack(train, device=device)
    human = _pairs(Xh, Yh[..., 0])
    ref = copy.deepcopy(policy).eval()
    for p in ref.parameters():
        p.requires_grad_(False)
    D = nn.Sequential(nn.Linear(F.ROULETTE_F + N_ACT, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(device)
    opt_d = torch.optim.Adam(D.parameters(), lr=D_LR, weight_decay=1e-3)
    opt_p = torch.optim.Adam(policy.parameters(), lr=LR[name])
    bce = nn.functional.binary_cross_entropy_with_logits
    policy.eval()                                     # no dropout: rollouts, KL and gradients use one policy
    for it in range(ITERS):
        players = [train[i] for i in rng.choice(len(train), PLAYERS_PER_ITER, replace=False)]
        X, S, A, OK = _batch(rollout_roulette(policy, players, returns, chip, rng), chip, device)
        fake = _pairs(X, A)
        for _ in range(D_STEPS):
            real = human[torch.randint(len(human), (len(fake),), device=device)]
            loss_d = bce(D(real), torch.ones(len(real), 1, device=device)) + bce(D(fake), torch.zeros(len(fake), 1, device=device))
            opt_d.zero_grad(); loss_d.backward(); opt_d.step()
        with torch.no_grad():                         # reward = logit D, centred, then discounted return-to-go
            valid = A >= 0
            r = torch.zeros(A.shape, device=device)
            r[valid] = D(fake).squeeze(-1).clamp(-5, 5)
            r[valid] -= r[valid].mean()
            G, run = torch.zeros_like(r), torch.zeros(len(r), device=device)
            for t in reversed(range(r.shape[1])):
                run = r[:, t] + GAMMA * run * valid[:, t]
                G[:, t] = run
            adv = (G[valid] - G[valid].mean()) / (G[valid].std() + 1e-8)
        logp = torch.log_softmax(policy(X, S).masked_fill(~OK, -1e9), -1)
        with torch.no_grad():
            logq = torch.log_softmax(ref(X, S).masked_fill(~OK, -1e9), -1)
        pg = -(adv * logp[valid].gather(-1, A[valid][:, None]).squeeze(-1)).mean()
        kl = (logp.exp() * (logp - logq)).sum(-1)[valid].mean()
        idx = torch.randint(len(Xh), (128,), device=device)
        bc = head_losses(policy(Xh[idx], Sh[idx]), Yh[idx], task["heads"])[0]
        opt_p.zero_grad(); (pg + KL * kl + BC * bc).backward(); opt_p.step()
        if log is not None:
            log.append({"iter": it, "d_loss": float(loss_d), "kl": float(kl), "bc": float(bc),
                        "d_human_rate": float((D(fake) > 0).float().mean())})
    return policy.eval()
