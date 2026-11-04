"""Per-step MLP: a nonlinear model of the current feature vector only (no memory beyond the features)."""
from torch import nn


class MLP(nn.Module):
    def __init__(self, n_features, n_states, n_out, hidden=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(n_features, hidden), nn.ReLU(), nn.Dropout(0.2), nn.Linear(hidden, n_out))

    def forward(self, x, s):
        return self.net(x)
