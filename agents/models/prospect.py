"""Prospect-theory choice model for roulette (stake 1-20 chips or quit): a few interpretable parameters.

Inverse-RL-lite: instead of a black box, the model assumes the player weighs each stake by its prospect-theory
value and picks with a softmax, and fits the value function to the human choices:

  d_t            = bankroll - reference point (start units); reference moves toward the bankroll at rate eta
  v(z)           = z^alpha for gains, -lambda * (-z)^alpha for losses
  logit(stake k) = beta * (E_r[v(d + k*u*(r-1))] - v(d)) + base_k + kappa*[k == last] - rho*|log k - log last|
  logit(quit)    = q_spins * log(1+spins) + q_first * [first decision] + q_ref * d

r = the spin return multiplier, drawn from the training players' recorded returns (set_returns), u = one chip
in start units. One-step lookahead (myopic), not a full dynamic-programming IRL.
Only uses the features (bankroll, last stake, spins so far), so it sees nothing the player could not.
"""
import torch
from torch import nn

from agents import features as F

SUPPORT = (0, 0.5, 0.67, 0.75, 1, 1.25, 1.33, 1.5, 1.67, 2, 2.5, 3, 6, 12, 18, 36)   # spin return multipliers
CHIP_U = 0.1 / 4.7   # one chip (GBP 0.10) in start units; Newall starts are GBP 4 or 5 (features keep bank/start only)


class Prospect(nn.Module):
    def __init__(self, n_features, n_states, n_out):
        super().__init__()
        assert n_out == 1 + F.ROULETTE_CHIPS, "prospect model is roulette-only"
        self.register_buffer("support", torch.tensor(SUPPORT))
        self.register_buffer("probs", torch.full((len(SUPPORT),), 1 / len(SUPPORT)))
        self.raw = nn.ParameterDict({k: nn.Parameter(torch.tensor(v)) for k, v in
                                     dict(alpha=0.0, lam=0.5, eta=-2.0, beta=1.0, kappa=1.0, rho=0.5,
                                          q_spins=0.0, q_first=0.0, q_ref=0.0).items()})
        self.base = nn.Parameter(torch.zeros(F.ROULETTE_CHIPS))

    def set_returns(self, returns):
        """Empirical return distribution (training players only), snapped to SUPPORT."""
        r = torch.as_tensor(returns, dtype=torch.float32, device=self.support.device)
        idx = (r[:, None] - self.support).abs().argmin(1)
        self.probs.copy_(torch.bincount(idx, minlength=len(SUPPORT)).float() / len(r))

    def params(self):
        """Interpretable values: alpha in (0, 1.5), lambda > 0, eta in (0, 1), the rest unconstrained."""
        p = self.raw
        return dict(alpha=1.5 * torch.sigmoid(p["alpha"]), lam=nn.functional.softplus(p["lam"]) + 1e-3,
                    eta=torch.sigmoid(p["eta"]), beta=p["beta"], kappa=p["kappa"], rho=p["rho"],
                    q_spins=p["q_spins"], q_first=p["q_first"], q_ref=p["q_ref"])

    def v(self, z, alpha, lam, eps=1e-4):
        mag = (z.abs() + eps) ** alpha - eps ** alpha
        return torch.where(z >= 0, mag, -lam * mag)

    def forward(self, x, s):
        p = self.params()
        bank, first, last = x[..., 7], x[..., 0], (x[..., 1] * F.ROULETTE_CHIPS).round()
        spins = x[..., 4] * 50
        refs, ref = [], torch.ones_like(bank[:, 0])          # reference starts at the starting balance
        for t in range(bank.shape[1]):                         # causal: ref_t uses bankrolls <= t only
            refs.append(ref)
            ref = ref + p["eta"] * (bank[:, t] - ref)
        d = bank - torch.stack(refs, 1)
        k = torch.arange(1, F.ROULETTE_CHIPS + 1, device=x.device, dtype=x.dtype)
        z = d[..., None, None] + (k[:, None] * CHIP_U) * (self.support - 1)         # (B, T, 20, R)
        gain = (self.v(z, p["alpha"], p["lam"]) * self.probs).sum(-1) - self.v(d, p["alpha"], p["lam"])[..., None]
        seen = (last > 0)[..., None]
        stick = torch.where(seen, p["kappa"] * (k == last[..., None]) - p["rho"] * (k.log() - last.clamp(min=1).log()[..., None]).abs(), 0.0)
        stake = p["beta"] * gain + self.base + stick
        quit = p["q_spins"] * torch.log1p(spins) + p["q_first"] * first + p["q_ref"] * d
        return torch.cat([quit[..., None], stake], -1)
