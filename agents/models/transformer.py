"""Tiny causal transformer: 2 layers, 4 heads, d=32, learned positions, causal mask (step t attends to <= t).

Sequences are right-padded, so the causal mask alone keeps real steps from seeing padding.
"""
import torch
from torch import nn

MAX_LEN = 256


class Transformer(nn.Module):
    def __init__(self, n_features, n_states, n_out, d=32, layers=2, heads=4):
        super().__init__()
        self.inp = nn.Linear(n_features, d)
        self.pos = nn.Embedding(MAX_LEN, d)
        layer = nn.TransformerEncoderLayer(d, heads, dim_feedforward=2 * d, dropout=0.1, batch_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.out = nn.Linear(d, n_out)

    def forward(self, x, s):
        x = x[:, -MAX_LEN:]
        L = x.shape[1]
        h = self.inp(x) + self.pos(torch.arange(L, device=x.device))
        mask = nn.Transformer.generate_square_subsequent_mask(L, device=x.device)
        return self.out(self.enc(h, mask=mask, is_causal=True))
