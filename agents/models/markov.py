"""Markov baseline: one learned table of next-decision logits per discrete state (last bet x last outcome)."""
import torch
from torch import nn


class Markov(nn.Module):
    def __init__(self, n_features, n_states, n_out):
        super().__init__()
        self.table = nn.Parameter(torch.zeros(n_states, n_out))

    def forward(self, x, s):
        return self.table[s]
