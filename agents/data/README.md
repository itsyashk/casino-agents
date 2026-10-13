# agents/data

Turns the raw CSVs in `data/` into per-player decision sequences. Each step holds only what the player could see at that decision (past rounds, current bankroll), built with the same `agents/features.py` functions the brains use in the simulation. Players are split train/val/test (70/15/15, seed 0). Where a player has many observations (Palmer spins, Banerjee sessions), the last 20% of each training player's steps are also held out as "later observations". Intervention arms are never trained on.

## Run

```bash
python -c "from agents.data import load_task; t = load_task('slots'); print(len(t['players']))"
```

Nothing is cached: every loader runs in under 5 s.

## Files

| File | Dataset | One step = | Targets |
|---|---|---|---|
| `__init__.py` | `load_task(game)` for `slots`, `roulette`, `blackjack`, `roulette_sessions` | | |
| `common.py` | player split, player record, padding to tensors | | |
| `palmer_slots.py` | Palmer 2024 Study 3 (219 players x 60 spins) | one spin | bet 1-5 |
| `newall_2022.py` | Newall 2022 speed-of-play RCT (raw spins; arms control/delay) | | |
| `newall_2023.py` | Newall 2023 take-time-to-think RCT (raw spins; arms control/banner/popup) | | |
| `newall_roulette.py` | both Newall studies -> the roulette task | one spin | quit, or stake 1-20 chips |
| `banerjee_sessions.py` | Banerjee eCasino blackjack / roulette sessions | one session | return-gap, stake/round, rounds (decile bins) |

Cleaning rules from each `SOURCE.md` are listed in the docstring at the top of each loader.
