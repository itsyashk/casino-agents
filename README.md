# CasinoAgents

**Simulating human behavior across casino games.**

A modular artificial casino with **poker, blackjack, roulette and slots** where LLM agents learn from real human gambling records. The goal is to reproduce how *humans* actually bet, chase and quit after wins and losses, not to play optimally.

> **The core question:** Can we actually make AI agents behave like humans?

Inspired by [TradingAgents](https://arxiv.org/abs/2412.20138). Motivated by evidence that [LLM traders don't act like humans](https://arxiv.org/abs/2502.15800).

## What we're building

1. **Game environments.** A shared interface (funds, game state, actions, outcome history) plus a rule module per game.
2. **Agents, compared head to head:**
   - statistical baselines (Markov models, logistic regression)
   - history-conditioned imitation models
   - single LLM agents
   - structured-deliberation LLM agents (game analysis, memory, risk)
3. **A behavioral fidelity scorecard.** For six published human gambling effects, does each agent get the **direction** right and how close is the **size**, on held-out players?

## Data

| Game | Dataset |
|------|---------|
| Poker | [PHH dataset](https://github.com/uoftcprg/phh-dataset): 21.6M human NLHE hands (2009) |
| Blackjack, roulette, slots, dice | Banerjee et al. eCasino session data (98k blackjack + roulette sessions) |
| Roulette | Newall et al. randomized experiments ([take time to think](https://github.com/singmann/take_time_to_think_test), [speed-of-play limit](https://github.com/singmann/roulette_timing), [when the fun stops, stop](https://github.com/singmann/gambling_messages_fun_stops)) |
| Dice | [Etheroll](https://github.com/Orangead/Understanding-Risk-Attitudes) real-money crypto dice bets (Meng & Fu 2020) |
| Slots | [Palmer et al. near-miss experiments](https://osf.io/phqrk/) |

Full details, links and caveats are in [`context/papers.md`](context/papers.md). Extra sources we found later are in [`context/new-sources.md`](context/new-sources.md).

### Download the data

The data isn't committed. One script fetches all of it into `data/`, organized by game. On Windows, run it from Git Bash. It needs `git`, `curl` and Python 3.

```bash
./download_data.sh            # everything: ~19 GB on disk (poker alone is ~18 GB)
./download_data.sh small      # everything except poker: ~1.1 GB, ~20 min
./download_data.sh slots      # or pick: poker | sessions | roulette | slots | dice
```

It's safe to re-run, because it skips anything already downloaded. Each dataset folder has a `SOURCE.md` with its citation, license, columns and cleaning caveats.

```
data/
├── poker/phh-dataset/                    # 21.6M NLHE hands (PHH format)
├── sessions/                             # Banerjee et al. eCasino sessions
│   ├── banerjee-2026-return/             #   blackjack, roulette, slots, dice
│   ├── banerjee-2026-wager/
│   └── banerjee-2025-streaks/
├── roulette/
│   ├── newall-2023-take-time-to-think/   # safer-gambling message RCT
│   ├── newall-2022-speed-of-play/        # speed-limit RCT
│   └── newall-2022-fun-stops/            # 'when the fun stops, stop' message RCT
├── dice/etheroll/                        # Etheroll crypto dice bets
└── slots/palmer-2024-near-miss/          # near-miss experiments
```

## Repo map

| Folder | What's in it |
|---|---|
| `agents/` | The brains and how they are trained: house-game imitation models, registry of the 6 agents |
| `agents/poker/` | Poker transformer trained on PHH hands (preprocess, train, overnight run) |
| `agents/llm/` | LLM brains: Lou (single call) and Delia (TradingAgents-style deliberation) |
| `experiments/` | Every test against real players, with an index of studies, commands and results ([README](experiments/README.md)) |
| `experiments/llm/` | LLM replay, the SPF-style panel and its ablation study |
| `analysis/` | Human-data analyses that produce brain targets (poker tilt natural experiment) |
| `simulation/` | The pixel-art casino town: window and headless runs |
| `context/` | Project overview, papers, framework comparison (`agent-frameworks.md`) |
| `data/` | Datasets (gitignored except each `SOURCE.md`); `data/processed/` for preprocessed files |
| `assets/` | Pixel art for the sim |
| `checkpoints/`, `outputs/` | Trained models and logs/reports (gitignored) |

## Quickstart

```bash
python -m pip install -r requirements.txt        # for CUDA torch see the note in requirements.txt
./download_data.sh small                          # house-game data (~1.1 GB); add `poker` for the poker brain

python -m agents.train --all                      # house-game brains, ~6 min on an RTX 3050 Ti
python -m experiments.evaluate                         # ~30 s -> outputs/scorecard.md
python -m experiments.evaluate --cv --cached           # ~10 s: cross-validated scorecard with CIs from outputs/cv/ -> outputs/scorecard_cv.md (full --cv: hours)
python -m experiments.interventions                    # ~5 min: control-only models vs held-out Newall arms -> outputs/interventions.md
python -m simulation                              # open the casino (WASD, E inspect, C scorecard overlay, Tab follow, Space pause)
python -m simulation --headless --rounds 500      # no window -> outputs/sim/

python -m agents.poker.overnight --hours 6        # overnight poker run: preprocess + train + test report
python -m analysis.poker_tilt && python -m analysis.tilt_report   # poker tilt targets (~45 min) -> outputs/analysis/
python -m agents.llm.estimate_cost                # offline LLM budget estimate (context/llm-budget.md)
powershell -File experiments/llm/ablation.ps1     # LLM panel ablation study (hours, resumable) -> outputs/llm/ablation.md
```

### Where do I find...

| I want to... | Go to |
|---|---|
| change how a brain decides | `agents/` (house games), `agents/poker/`, `agents/llm/` |
| train a brain | `python -m agents.train` ([agents/README.md](agents/README.md)) |
| see how well the brains match real players | [experiments/README.md](experiments/README.md) (index of every study and its report) |
| add a dataset | `download_data.sh`, then a loader in `agents/data/` |
| change the casino town | `simulation/` |
| read the papers behind a choice | `context/papers.md` |

LLM brains (Lou, Delia) need `ANTHROPIC_API_KEY` in a root `.env`; without it they play a simple offline default. Each folder has its own README with details.

## Team

Yash Kakade · Stephen Lo · Camilla Fezzi

## Working with Claude Code

This repo's `CLAUDE.md` uses two plugins. Install them once by running these inside Claude Code:

```
/plugin marketplace add DietrichGebert/ponytail
/plugin install ponytail@ponytail
/plugin marketplace add ayghri/i-have-adhd
/plugin install i-have-adhd@i-have-adhd
```
