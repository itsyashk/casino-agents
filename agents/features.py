"""Turn what a player could see before a decision into model inputs.

The data loaders (training) and the brains (simulation) both call these functions, so a
model gets exactly the same features in both places. Each function reads only the past:
rounds already played and the bankroll right now.

Returns (x, state): x is a list of floats for logistic/GRU/transformer, state is a small
integer (last bet x last outcome) for the Markov model.
"""
import math

# --- slots (Palmer et al. 2024 Study 3): bets 1-5 credits, a win returns 5x the bet
SLOT_OUTCOMES = ["L", "W", "NMA", "NMB"]
SLOT_BETS = 5
SLOT_WIN_RETURN = 5
SLOTS_F, SLOTS_STATES = 13, 1 + SLOT_BETS * len(SLOT_OUTCOMES)

# --- roulette (Newall et al. 2022/2023): stake 1-20 chips (GBP 0.10-2.00), class 0 = quit
ROULETTE_CHIPS = 20
QUIT = 0
ROULETTE_F, ROULETTE_STATES = 10, 9

# --- sessions (Banerjee et al. eCasino): one step = one session, history = past sessions
SESSION_F, SESSION_STATES = 9, 4


def recent(history, memory=None):
    """The last `memory` rounds (all when None): what a memory-limited player still remembers (ablation)."""
    return history[-memory:] if memory else history


def _clip(v, lim=3.0):
    return max(-lim, min(lim, v))


def _slog(v):
    """Signed log, for money amounts that span orders of magnitude."""
    return math.copysign(math.log1p(abs(v)), v)


def slot_net(bet, outcome):
    return bet * (SLOT_WIN_RETURN - 1) if outcome == "W" else -bet


def slots(history):
    """history: past spins [{"bet": 1-5, "outcome": "L"|"W"|"NMA"|"NMB", "net": credits}]."""
    x = [0.0] * SLOTS_F
    if not history:
        x[9] = 1.0                      # first spin of the session
        return x, 0
    last = history[-1]
    b = min(max(int(round(last["bet"])), 1), SLOT_BETS) - 1
    o = SLOT_OUTCOMES.index(last["outcome"])
    x[b] = 1.0                          # 0-4: last bet one-hot
    x[5 + o] = 1.0                      # 5-8: last outcome one-hot
    x[10] = len(history) / 60           # spins so far
    x[11] = _clip(sum(r["net"] for r in history) / 100)   # cumulative net, credits / 100
    streak = 0
    for r in reversed(history):         # spins since the last win
        if r["outcome"] == "W":
            break
        streak += 1
    x[12] = streak / 10
    return x, 1 + b * len(SLOT_OUTCOMES) + o


def roulette_chips(bet, chip):
    return min(max(int(round(bet / chip)), 1), ROULETTE_CHIPS)


def roulette(history, bankroll, start, chip):
    """history: past spins [{"bet": money, "net": money}]; bankroll/start/chip in the same money unit."""
    x = [0.0] * ROULETTE_F
    x[7] = _clip(bankroll / start, 10)
    if not history:
        x[0] = 1.0
        return x, 0
    last = history[-1]
    won = last["net"] > 0
    c = roulette_chips(last["bet"], chip)
    x[1] = c / ROULETTE_CHIPS
    x[2], x[3] = float(won), float(not won)
    x[4] = min(len(history) / 50, 4)
    x[5] = _clip(last["net"] / start)
    x[6] = _clip(sum(r["net"] for r in history) / start)
    streak = 0
    for r in reversed(history):
        if (r["net"] > 0) != won:
            break
        streak += 1
    x[8 if not won else 9] = min(streak, 10) / 5   # current loss / win streak
    stake_bin = 0 if c == 1 else 1 if c <= 5 else 2 if c <= 10 else 3
    return x, 1 + 2 * stake_bin + int(won)


def session(history):
    """history: past sessions [{"stake": total staked, "rounds": int, "net": money, "gap_hr": float|None}]."""
    x = [0.0] * SESSION_F
    if not history:
        x[0] = 1.0
        return x, 0
    p = history[-1]
    x[1] = math.log1p(p["stake"] / max(p["rounds"], 1)) / 5
    x[2] = math.log1p(p["rounds"]) / 5
    x[3], x[4] = float(p["net"] > 0), float(p["net"] < 0)
    x[5] = _slog(p["net"]) / 5
    x[6] = math.log1p(len(history)) / 5
    x[7] = math.log1p(p["gap_hr"] or 0) / 5
    x[8] = _slog(sum(s["net"] for s in history)) / 5
    return x, 1 + (0 if p["net"] > 0 else 1 if p["net"] < 0 else 2)
