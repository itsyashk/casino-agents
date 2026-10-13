"""Logistic baseline: multinomial logistic regression on the current feature vector (no memory beyond the features)."""
from torch import nn


class Logistic(nn.Module):
    def __init__(self, n_features, n_states, n_out):
        super().__init__()
        self.lin = nn.Linear(n_features, n_out)

    def forward(self, x, s):
        return self.lin(x)
