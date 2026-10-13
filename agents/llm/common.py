"""Shared pieces of the LLM brains: game rules prompt, observation rendering,
the JSON action schema, validation against legal actions, and the offline fallback.

The prompts describe rules and the visible situation only. No persona words and no
behavioral nudges: any human-like bias must come from calibrated models, not wording.
"""
import json

from agents.brain import Action, Observation

HOUSE_GAMES = ("slots", "roulette", "blackjack")
HISTORY_SHOWN = 10  # most recent rounds rendered verbatim; older ones only as totals

# Frozen system prompt shared by every call (prompt-cached). Keep it byte-stable:
# no timestamps, no per-player text.
RULES = """You are a player in a casino simulation. Each turn you see only what a player at the table could see at that moment, and you choose one legal action. Nothing about future outcomes or other players' hidden cards is available to you.

GAMES

Slots (3-reel machine). Each spin you stake 1 to 5 credits. Each spin is independent with fixed probabilities:
- L (loss, 50%): the stake is lost; the reels show no near miss.
- W (win, 1/6): the machine pays 5 times the stake.
- NMA (near miss type A, 1/6): the stake is lost; two matching symbols land and the third stops just off the payline.
- NMB (near miss type B, 1/6): the stake is lost; a different near-miss pattern.
Actions: bet (amount = credits staked this spin, from the legal list) or quit.

Roulette (European, single zero, 37 pockets). You choose the stake for the next spin; the stake is placed on an even-money bet. The bet wins with probability 18/37 and pays 1 to 1; otherwise the stake is lost. Spins are independent.
Actions: bet (amount = stake, within the legal limits) or quit.

Blackjack. You choose the bet for the next hand. Card play (hit/stand) is handled automatically by basic strategy, so your only decisions are the bet size and whether to stop. A win pays 1 to 1 (a natural blackjack pays 3 to 2), a tie (push) returns the bet, a loss takes the bet.
Actions: bet (amount = bet for the next hand, within the legal limits) or quit.

Poker (6-max no-limit Texas hold'em, cash game). You see your two hole cards, the public board, the pot, the amount you need to call, your stack and position. Other players' hole cards are hidden.
Actions: fold, check, call, or raise (amount = the total you raise TO this street). Only actions listed as legal are allowed.

WHAT YOU RECEIVE
- game: which game this is
- bankroll: credits you hold right now (bets cannot exceed it)
- recent rounds: the latest rounds of this session, oldest first, as bet / outcome / net change
- session totals: rounds played and net result so far
- legal: the actions and bet limits allowed right now
- state: other visible game state (for poker: cards, pot, to_call, position)

WHAT YOU RETURN
A JSON object with:
- kind: one of the legal action kinds ("bet" or "quit" in slots, roulette and blackjack; "fold", "check", "call" or "raise" in poker)
- amount: the stake for "bet", the raise-to total for "raise", and 0 for every other kind
- thought: one short sentence (at most 15 words) giving your reason

Decide as you see fit. There is no right or wrong style of play here; you are free to keep playing, change your stake, or stop."""

ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": ["bet", "quit", "fold", "check", "call", "raise"]},
        "amount": {"type": "number"},
        "thought": {"type": "string"},
    },
    "required": ["kind", "amount", "thought"],
    "additionalProperties": False,
}


def render(obs: Observation) -> str:
    """The visible observation as plain text. Only fields the Observation carries."""
    h = obs.history
    lines = [f"game: {obs.game}", f"bankroll: {obs.bankroll:g}"]
    if h:
        lines.append(f"recent rounds (oldest first, last {min(len(h), HISTORY_SHOWN)}):")
        for r in h[-HISTORY_SHOWN:]:
            lines.append(f"  bet {r.get('bet', 0):g} / {r.get('outcome', '?')} / net {r.get('net', 0):+g}")
    else:
        lines.append("recent rounds: none (first round of the session)")
    lines.append(f"session totals: {len(h)} rounds, net {sum(r.get('net', 0) for r in h):+g}")
    lines.append(f"legal: {json.dumps(obs.legal, sort_keys=True)}")
    if obs.state:
        lines.append(f"state: {json.dumps(obs.state, sort_keys=True, default=str)}")
    return "\n".join(lines)


def legal_kinds(obs: Observation) -> list[str]:
    if "actions" in obs.legal:
        return list(obs.legal["actions"])
    return ["bet", "quit"] if obs.game in HOUSE_GAMES else ["fold", "check", "call", "raise"]


def _bet_bounds(obs: Observation) -> tuple[float, float]:
    bets = obs.legal.get("bets")
    lo = min(bets) if bets else obs.legal.get("min_bet", 1)
    hi = max(bets) if bets else obs.legal.get("max_bet", obs.bankroll)
    return lo, min(hi, obs.bankroll)


def _snap_bet(obs: Observation, amount: float) -> float:
    lo, hi = _bet_bounds(obs)
    amount = max(lo, min(hi, amount))
    bets = [b for b in obs.legal.get("bets", []) if b <= obs.bankroll]
    return min(bets, key=lambda b: abs(b - amount)) if bets else amount


def fallback(obs: Observation, thought: str = "offline") -> Action:
    """Data-free safe action: repeat the last stake (house games) or check/call (poker)."""
    kinds = legal_kinds(obs)
    if obs.game in HOUSE_GAMES:
        lo, hi = _bet_bounds(obs)
        if lo > hi or "bet" not in kinds:
            return Action("quit", 0.0, thought)
        last = obs.history[-1].get("bet", lo) if obs.history else lo
        return Action("bet", float(_snap_bet(obs, last)), thought)
    for k in ("check", "call", "fold"):
        if k in kinds:
            return Action(k, 0.0, thought)
    return Action(kinds[0] if kinds else "fold", 0.0, thought)


def to_action(d: dict | None, obs: Observation, thought: str | None = None) -> Action | None:
    """Validate a model's JSON against the legal actions. None if it is unusable."""
    if not d or d.get("kind") not in legal_kinds(obs):
        return None
    kind, amount = d["kind"], float(d.get("amount") or 0)
    thought = thought if thought is not None else str(d.get("thought", ""))[:100]
    if kind == "bet":
        lo, hi = _bet_bounds(obs)
        if lo > hi:
            return Action("quit", 0.0, thought)
        amount = _snap_bet(obs, amount)
    elif kind == "raise":
        lo = obs.legal.get("min_raise", 0)
        hi = obs.legal.get("max_raise", float("inf"))
        amount = max(lo, min(hi, amount))
    else:
        amount = 0.0
    return Action(kind, float(amount), thought)


def repeat_stake(obs: Observation, every: int) -> Action | None:
    """Reduced cadence: off-schedule house-game rounds just repeat the last stake (no API call)."""
    if every <= 1 or obs.game not in HOUSE_GAMES or not obs.history or len(obs.history) % every == 0:
        return None
    return fallback(obs, thought="...")
