# agents/data

Turns the raw CSVs in `data/` into per-player decision sequences. Each step holds only what the player could see at that decision (past rounds, current bankroll), built with the same `agents/features.py` functions the brains use in the simulation. Players are split train/val/test (70/15/15, seed 0). Where a player has many observations (Palmer spins, Banerjee sessions), the last 20% of each training player's steps are also held out as "later observations". Intervention arms are never trained on.

## Run

```bash
python -c "from agents.data import load_task; t = load_task('slots'); print(len(t['players']))"
```

Nothing is cached: every loader runs in under 5 s, except Etheroll (~12 s).

## Files

| File | Dataset | One step = | Targets |
|---|---|---|---|
| `__init__.py` | `load_task(game)` for `slots`, `roulette`, `blackjack`, `roulette_sessions` (`TASKS`) and `dice` (`EXTRA`: trainable with `train --game dice`, no brain or scorecard yet) | | |
| `common.py` | player split, player record, padding to tensors | | |
| `palmer_slots.py` | Palmer 2024 Study 3 (219 players x 60 spins) | one spin | bet 1-5 |
| `newall_2022.py` | Newall 2022 speed-of-play RCT (raw spins; arms control/delay) | | |
| `newall_2023.py` | Newall 2023 take-time-to-think RCT (raw spins; arms control/banner/popup) | | |
| `newall_roulette.py` | both Newall studies -> the roulette task; `load(raw)` builds it from any Newall raw list | one spin | quit, or stake 1-20 chips |
| `banerjee_sessions.py` | Banerjee eCasino blackjack / roulette sessions | one session | return-gap, stake/round, rounds (decile bins) |

Cleaning rules from each `SOURCE.md` are listed in the docstring at the top of each loader.

## New data (ticket #20): fun-stops roulette and Etheroll dice

Etheroll is `load_task('dice')`. Fun stops has no task of its own (same roulette format; `experiments/interventions.py` pools it with the other Newall studies). Or call the modules directly:

```bash
python -c "from agents.data import newall_funstops as m; t = m.load(); print(len(t['players']))"   # ~1 s
python -c "from agents.data import etheroll as m; t = m.load(); print(len(t['players']))"          # ~12 s
```

| File | Dataset | One step = | Targets |
|---|---|---|---|
| `newall_funstops.py` | Newall 2022 "when the fun stops, stop" RCT (1,500 players; arms control = none / yellow / white) | one spin | quit, or stake 1-10 chips (same format as `newall_roulette.py`) |
| `etheroll.py` | Etheroll crypto dice, Apr-Dec 2017 (2,646 players, 183,980 resolved bets, 21,149 sessions) | one bet, plus one quit step per session | act (quit / bet), stake (10 ETH bins), chance (10 bins of 10 %) |

- **Fun-stops:** follows the authors' Rmd: drops P0181 (one bet missing) and P1476; 207 players who reached the game but never spun count as 0 spins. `newall_roulette.load(raw)` builds a roulette task from any mix of Newall raw lists (used by `experiments/interventions.py`).
- **Etheroll:** a new session starts after a 30 min gap. Results of bets placed in the same second (one Ethereum block) are not visible to each other. No bankroll feature (wallet balances are not in the data). Features live in `etheroll.features()` because there is no dice brain yet.
- **Etheroll duplicates:** the 7,155 exact duplicate rows are kept as real repeat bets. They never span two files, and same-second identical bets have mixed results 27% of the time (37% expected if all were independent bets), so most are distinct bets; at most ~28% of those groups could be duplicated rows. The docstring has the one-line drop if you want the conservative version.
