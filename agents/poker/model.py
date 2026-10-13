"""Small causal transformer that predicts a human's next poker action.

Input per decision: the earlier actions of this hand (one token each) followed by one "now" token
(position, street, cards, stacks/pot/to-call, the player's own recent results). Output: logits over
preprocess.ACTIONS, with illegal actions masked out. ~0.8M parameters; fits easily in 4 GB VRAM.
"""
import torch
import torch.nn as nn

from agents.poker.preprocess import ACTIONS, HIST_LEN, N_FLOAT, NO_CARD


class PokerNet(nn.Module):
    def __init__(self, d=128, layers=4, heads=4, use_cards=False, dropout=0.1):
        super().__init__()
        self.use_cards = use_cards
        self.pos = nn.Embedding(11, d)          # 0 = padding, 1..10 = position code + 1
        self.act = nn.Embedding(len(ACTIONS) + 1, d)
        self.street = nn.Embedding(4, d)
        self.is_self = nn.Embedding(2, d)
        self.slot = nn.Embedding(HIST_LEN + 1, d)  # where in the sequence (last slot = "now" token)
        self.hole = nn.Embedding(NO_CARD + 1, d)
        self.board = nn.Embedding(NO_CARD + 1, d)
        self.floats = nn.Linear(N_FLOAT + 1, d)   # +1 = "my hole cards are visible to the model" flag
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d)
        self.head = nn.Linear(d, len(ACTIONS))
        self.register_buffer("causal", nn.Transformer.generate_square_subsequent_mask(HIST_LEN + 1), persistent=False)

    def forward(self, floats, ints, hist, legal):
        """floats [B,17] f, ints [B,11] long, hist [B,32,4] long, legal [B,10] bool -> logits [B,10]."""
        L = int((hist[..., 1] > 0).sum(1).max())     # drop all-padding columns (histories are right-aligned)
        hist = hist[:, HIST_LEN - L:]
        hist_tok = self.pos(hist[..., 0]) + self.act(hist[..., 1]) + self.street(hist[..., 2]) + self.is_self(hist[..., 3])
        hole, src, board = ints[:, 3:5], ints[:, 5], ints[:, 6:11]
        # Showdown-revealed cards (src 2) are future info: they exist only for hands the player did not fold.
        see = (src == 1) | ((src == 2) & self.use_cards)
        hole = torch.where(see[:, None], hole, torch.full_like(hole, NO_CARD))
        now = (self.floats(torch.cat([floats, see[:, None].to(floats.dtype)], 1)) + self.pos(ints[:, 0] + 1)
               + self.street(ints[:, 2]) + self.hole(hole).sum(1) + self.board(board).sum(1))
        x = torch.cat([hist_tok, now[:, None]], 1) + self.slot.weight[HIST_LEN - L:][None]
        x = self.encoder(x, mask=self.causal[:L + 1, :L + 1], is_causal=True)
        logits = self.head(self.norm(x[:, -1])).float()
        return logits.masked_fill(~legal, -1e9)


def legal_mask(legal_bits):
    """uint16 bitmask tensor [B] -> bool [B, 10]."""
    return (legal_bits[:, None].long() >> torch.arange(len(ACTIONS), device=legal_bits.device)) & 1 == 1
