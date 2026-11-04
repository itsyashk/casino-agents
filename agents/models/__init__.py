"""Model zoo. Every model maps (features x (B,T,F), Markov state s (B,T)) -> logits (B,T,sum(heads)).

A task can have several prediction heads (sessions: gap, stake, rounds); their logits are
concatenated and split again with split_heads().
"""
import torch
from torch import nn

from agents.models.gru import GRU
from agents.models.logistic import Logistic
from agents.models.markov import Markov
from agents.models.mlp import MLP
from agents.models.prospect import Prospect
from agents.models.transformer import Transformer
from agents.paths import CHECKPOINTS

MODELS = {"markov": Markov, "logistic": Logistic, "mlp": MLP, "gru": GRU, "transformer": Transformer, "prospect": Prospect,
          "gail": MLP, "prospect_gail": Prospect}   # *gail: imitation fit, then GAIL fine-tuned on own rollouts (agents/gail.py)
ONLY = {n: ("roulette", "interventions") for n in ("prospect", "gail", "prospect_gail")}   # game-specific models


def fits(name, game):
    return game in ONLY.get(name, (game,))


def build(name, task):
    return MODELS[name](task["n_features"], task["n_states"], sum(task["heads"]))


def split_heads(logits, heads):
    return torch.split(logits, heads, dim=-1)


def head_losses(logits, Y, heads):
    """Mean negative log-likelihood per head (nats per decision), ignoring targets == -1."""
    out = []
    for i, lg in enumerate(split_heads(logits, heads)):
        y = Y[..., i].reshape(-1)
        nll = nn.functional.cross_entropy(lg.reshape(-1, lg.shape[-1]), y, ignore_index=-1, reduction="sum")
        out.append(nll / (y >= 0).sum().clamp(min=1))
    return out


def path(game, name):
    return CHECKPOINTS / game / f"{name}.pt"


def save(model, name, task, metrics):
    p = path(task["game"], name)
    p.parent.mkdir(parents=True, exist_ok=True)
    keys = ("game", "heads", "head_names", "n_features", "n_states")
    torch.save({"name": name, "state_dict": model.state_dict(), "task": {k: task[k] for k in keys},
                "meta": {k: v for k, v in task["meta"].items() if k != "returns"}, "metrics": metrics}, p)


def load(game, name):
    """(model in eval mode on CPU, checkpoint dict), or None if there is no checkpoint."""
    p = path(game, name)
    if not p.exists():
        return None
    ck = torch.load(p, map_location="cpu", weights_only=False)
    model = build(name, ck["task"])
    model.load_state_dict(ck["state_dict"])
    return model.eval(), ck
