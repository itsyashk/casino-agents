"""Vectorized 7-card hold'em evaluator and heads-up equity (numpy only).

Cards are ints 0..51: rank = c // 4 (0 = deuce .. 12 = ace), suit = c % 4 ("cdhs").
`score7(cards)` maps an (N, 7) array to comparable ints (higher wins).
`equity(h1, h2, board)` is P(h1 wins) + 0.5 P(tie):
  exact enumeration of the remaining board cards on the flop/turn (<= 990 boards),
  Monte Carlo with `mc` = 10,000 random boards preflop (SE <= 0.5 pp; C(48,5) = 1.7M boards per
  all-in is too slow for ~10^5 all-ins on 4 CPU workers).

Self-check against pokerkit:  python -m analysis.handeval
"""
from itertools import combinations

import numpy as np

RANKS, SUITS = "23456789TJQKA", "cdhs"
_M = range(8192)
_POP = np.array([bin(m).count("1") for m in _M])
_TOP = np.array([m.bit_length() - 1 for m in _M])         # highest rank in a mask (-1 if empty)


def _keep(k):
    """Mask with only its top-k ranks kept (integer order = lexicographic kicker order)."""
    out = np.zeros(8192, np.int64)
    for m in range(8192):
        x, kept = m, 0
        for _ in range(k):
            if not x:
                break
            b = 1 << (x.bit_length() - 1); kept |= b; x ^= b
        out[m] = kept
    return out


_K2, _K3, _K5 = _keep(2), _keep(3), _keep(5)
_STRAIGHT = np.full(8192, -1)                               # high card of the best straight, -1 if none
for m in range(8192):
    for hi in range(12, 2, -1):
        need = (0x100F if hi == 3 else 0x1F << (hi - 4))   # hi == 3 is the wheel A-2-3-4-5
        if m & need == need:
            _STRAIGHT[m] = hi
            break


def card(s):
    return RANKS.index(s[0]) * 4 + SUITS.index(s[1])


def score7(c):
    c = np.asarray(c)
    r, s = c // 4, c % 4
    bits = (1 << r).astype(np.int64)
    rc = (r[:, :, None] == np.arange(13)).sum(1)
    w = 1 << np.arange(13)
    m1 = (rc >= 1) @ w
    m2, m3, m4 = ((rc >= 2) @ w), ((rc >= 3) @ w), ((rc >= 4) @ w)
    smask = np.stack([np.where(s == k, bits, 0).sum(1) for k in range(4)], 1)  # distinct cards: sum == OR
    fl = smask[np.arange(len(c)), np.argmax(_POP[smask], 1)]
    fl = np.where(_POP[fl] >= 5, fl, 0)
    sf, st = _STRAIGHT[fl], _STRAIGHT[m1]
    t, q, p = _TOP[m3], _TOP[m4], _TOP[m2]
    one = lambda x: np.where(x >= 0, 1 << np.maximum(x, 0), 0)
    fh_pair = _TOP[m2 & ~one(t)]
    two = _K2[m2]
    conds = [sf >= 0, m4 > 0, (m3 > 0) & (fh_pair >= 0), fl > 0, st >= 0, m3 > 0, _POP[m2] >= 2, m2 > 0]
    vals = [sf, q * 16 + _TOP[m1 & ~one(q)], t * 16 + fh_pair, _K5[fl], st,
            (t << 13) | _K2[m1 & ~one(t)],
            (two << 4) | _TOP[m1 & ~two], (p << 13) | _K3[m1 & ~one(p)]]
    cat = np.select(conds, [8, 7, 6, 5, 4, 3, 2, 1], 0)
    val = np.select(conds, vals, _K5[m1])
    return (cat.astype(np.int64) << 26) | val


_MC = {}  # k -> fixed random k-subsets of deck positions, reused (each event's estimate stays unbiased)


def equity(h1, h2, board, mc=10000):
    """Equity of hole cards h1 vs h2 given the known board (lists of card ints)."""
    dead = set(h1) | set(h2) | set(board)
    deck = np.array([x for x in range(52) if x not in dead])
    k = 5 - len(board)
    if k == 0:
        runs = np.zeros((1, 0), np.int64)
    elif k <= 2:
        runs = np.array(list(combinations(deck, k)))
    else:
        if (k, mc) not in _MC:
            _MC[k, mc] = np.argsort(np.random.default_rng(0).random((mc, len(deck))), 1)[:, :k]
        runs = deck[_MC[k, mc]]
    full = np.hstack([np.tile(board, (len(runs), 1)).astype(np.int64), runs])
    a = score7(np.hstack([np.tile(h1, (len(runs), 1)), full]))
    b = score7(np.hstack([np.tile(h2, (len(runs), 1)), full]))
    return float((a > b).mean() + 0.5 * (a == b).mean())


if __name__ == "__main__":
    from pokerkit import StandardHighHand
    rng = np.random.default_rng(1)
    deals = np.argsort(rng.random((3000, 52)), 1)[:, :9]
    a, b = score7(deals[:, :7]), score7(deals[:, 2:9])
    names = lambda row: "".join(RANKS[x // 4] + SUITS[x % 4] for x in row)
    bad = 0
    for i, d in enumerate(deals):
        ha = StandardHighHand.from_game(names(d[:2]), names(d[2:7]))
        hb = StandardHighHand.from_game(names(d[7:9]), names(d[2:7]))
        bad += (ha > hb) != (a[i] > b[i]) or (ha == hb) != (a[i] == b[i])
    print(f"{bad} disagreements with pokerkit on {len(deals)} random showdowns")
    print("AsAh vs KsKh preflop:", equity([card("As"), card("Ah")], [card("Ks"), card("Kh")], []), "(~0.82)")
