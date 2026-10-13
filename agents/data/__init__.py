"""Dataset loaders. load_task(game) returns one task dict (see common.py) per trainable game.

  slots              Palmer 2024 Study 3, bet per spin
  roulette           Newall 2022 + 2023 control arms, stake or quit per spin
  blackjack          Banerjee blackjack sessions, return gap / stake / rounds per session
  roulette_sessions  Banerjee roulette sessions, same targets (scorecard only; the roulette brain uses Newall)
"""
TASKS = ("slots", "roulette", "blackjack", "roulette_sessions")


def load_task(game):
    if game == "slots":
        from agents.data import palmer_slots
        return palmer_slots.load()
    if game == "roulette":
        from agents.data import newall_roulette
        return newall_roulette.load()
    if game in ("blackjack", "roulette_sessions"):
        from agents.data import banerjee_sessions
        return banerjee_sessions.load("blackjack" if game == "blackjack" else "roulette")
    raise ValueError(f"unknown game {game!r}; choose from {TASKS}")
