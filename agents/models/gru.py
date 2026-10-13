"""Small causal GRU: one unidirectional layer, so the output at step t only depends on steps <= t."""
from torch import nn


class GRU(nn.Module):
    def __init__(self, n_features, n_states, n_out, hidden=32):
        super().__init__()
        self.gru = nn.GRU(n_features, hidden, batch_first=True)
        self.drop = nn.Dropout(0.2)
        self.out = nn.Linear(hidden, n_out)

    def forward(self, x, s):
        return self.out(self.drop(self.gru(x)[0]))
