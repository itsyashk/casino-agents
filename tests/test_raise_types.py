import numpy as np

from analysis.raise_types import types


def run(s, sn, lost, R, b, grid=0.01, avail=None):
    a = lambda x: np.array([x], float)
    r = np.array([True])
    out = types(a(s), a(sn), np.array([lost]), a(R), a(b), r, grid, avail=None if avail is None else a(avail))
    return [bool(x[0]) for x in out]          # A1, A2, B, C, B_overlap


def test_exact_double_wins_priority():
    assert run(1, 2, True, -1, 1.0) == [True, False, False, False, False]


def test_recovery_at_long_odds():
    # lost 1; next bet pays 3-to-1 net; recovery stake is 1/3
    a1, a2, b, c, _ = run(1, 1 / 3, True, -5, 3.0)
    assert a2 and not (a1 or b or c)


def test_break_even_beyond_last_loss():
    # session down 3, even odds: stake 3 brings it to zero; not a double of 1
    a1, a2, b, c, _ = run(1, 3, True, -3, 1.0)
    assert b and not (a1 or a2 or c)


def test_other_and_cap():
    assert run(1, 1.5, True, -3, 1.0)[3]
    # target 3 is above the balance left (2): the all-in stake counts
    assert run(1, 2.0, True, -3, 1.0, grid=0.1, avail=2.0)[0]            # also a double: A1 first
    assert run(1, 1.9, True, -3, 1.0, grid=0.1, avail=1.95)[2]
