# agents

The brains of the casino. Every agent in the simulation is a `Brain` (see `brain.py`): it gets an `Observation` holding only what a player could see at that moment and returns an `Action`. The house-game brains here are **imitation models fit to real human gambling data**: they predict what a human would bet (or whether they would stop) next, and sample from that prediction. They are not trained to win. The goal is to reproduce human behavior, scored on held-out players in `outputs/scorecard.md`.

## Run

```bash
python -m agents.train --all                        # train every game x model (~7 min on the RTX 3050 Ti, GPU if available)
python -m agents.train --game slots --model gru     # one model
python -m agents.evaluate                           # ~30 s, writes outputs/scorecard.md
python -c "from agents.registry import load_brain; b = load_brain('gru'); print(b.name, b.trained)"
```

Needs the data from `./download_data.sh small` (no poker needed here) and `torch`, `numpy`, `pandas`.

## Brains (`registry.py`)

| key | name | house games | poker |
|---|---|---|---|
| `baseline` | Ledger | Markov or logistic, whichever has the lower validation NLL per game | `agents/poker` |
| `gru` | Gus | small causal GRU | `agents/poker` |
| `transformer` | Ace | tiny causal transformer | `agents/poker` |
| `llm` | Lou | single LLM call per decision (`agents/llm/single.py`) | same |
| `llm_deliberate` | Delia | TradingAgents-style analysts + decider (`agents/llm/deliberate.py`) | same |
| `human_replay` | Echo | replays one held-out human's recorded bets (slots, roulette) | default policy |

`load_brain(key)` never raises for a missing checkpoint, dataset or API key: it falls back to the data-free default policy (`fallback.py`) and sets `brain.trained = False`.

What each game's model predicts, and from which data:

| game | data | one step | predicts | stopping |
|---|---|---|---|---|
| slots | Palmer 2024 Study 3 | spin | bet 1-5 credits | not in data: fixed 60 spins |
| roulette | Newall 2022 + 2023, control arms | spin | stake 1-20 chips, or quit | yes (voluntary) |
| blackjack | Banerjee eCasino sessions | session | stake per hand, hands per session, return gap | session length |
| roulette_sessions | Banerjee eCasino sessions | session | same as blackjack | scorecard only |

Blackjack has no public hand-level data, so the brain picks a per-hand stake and a session length at the start of each visit (from its own previous visits) and the simulation plays hit/stand by basic strategy.

## Rules this code follows

- **No leakage.** Features come only from past rounds and the current bankroll (`features.py`), and the same functions run in training and in the simulation. All models are causal.
- **Calibrated, not prompted.** Behavior comes from fitting human choices (NLL). No "chase losses" anywhere.
- **Held-out players and later observations.** 70/15/15 player split with seed 0; early stopping on validation players only. The last 20% of each training player's spins or sessions is held out too (not for Newall, where the last step is always the stop decision).
- **Interventions are held out.** Newall message arms (banner, popup) and the speed-limit arm (delay) are never trained on; the scorecard tests whether control-only models fit them.

## Files

| Path | What |
|---|---|
| `brain.py` | the shared contract: `Observation`, `Action`, `Brain` (shared with simulation, poker, llm) |
| `registry.py` | `BRAINS` and `load_brain(key)` |
| `house_brain.py` | `ModelBrain`: Ledger, Gus and Ace for slots / roulette / blackjack, poker delegated |
| `replay_brain.py` | `ReplayBrain`: Echo |
| `fallback.py` | default policy, legal-bet snapping |
| `features.py` | what a player sees -> model inputs (used by loaders and brains) |
| `signatures.py` | behavioral effects (near-miss, chasing, quitting) computed on human and simulated sessions |
| `train.py` | CLI: fit models, save `checkpoints/<game>/<model>.pt` + `outputs/train/<game>_<model>.json` |
| `evaluate.py` | CLI: test NLL, free-generation signatures, interventions -> `outputs/scorecard.md` |
| `paths.py` | repo-relative paths |
| `data/` | one loader per dataset ([README](data/README.md)) |
| `models/` | markov, logistic, gru, transformer ([README](models/README.md)) |
| `poker/` | poker policy, owned by the poker team: `agents/poker/brain.py` -> `PokerPolicy` (see its README) |
| `llm/` | LLM brains Lou and Delia, owned by the LLM team (see [llm/README.md](llm/README.md)) |

## Known limits

- Palmer slots has no voluntary stopping and Banerjee has no round-level bets, so those behaviors are not modeled at round level.
- Roulette free generation draws spin returns from training players' real bets (mixed bet types); the simulation offers even-money bets only, so session variance in the town is lower than in the data.
- The models have no notion of time, so they cannot predict the Newall speed-of-play limit (which did reduce spend).
- Slots test set is 33 players: signature effects there are noisy.
