# Can AI agents replicate human behavior in casino games?

**Responses to losses, differences between players, fine-tuning and prompts**

Yash Kakade, Stephen Lo and Camilla Fezzi · California Institute of Technology

[Paper (PDF)](paper/main.pdf) · [Reproduce the paper](#reproduce-the-paper) · [Citation](#citation) · [License](#license)

![The simulated casino floor](paper/figures/casino_floor.png)

## Summary

Simulated gamblers could let researchers test safer-gambling tools without putting real people at risk, but only if the agents behave like people. We compare real players in two games where luck alone decides each result (real-money dice on a blockchain website, and roulette in a lab study) with three kinds of agent: fitted statistical models, prompted language models, and a small language model fine-tuned on player sessions.

- **People.** Counting every bet once, a loss raises the chance of a larger next stake by about 23 percentage points in real money and 16 in the lab. Counting each player once, the rise is smaller, and it sits almost entirely in players whose recent bets show a habit of raising after losses.
- **Agents.** Statistical models match the average reaction but give it to every player. Prompted language models react far too little.
- **Fine-tuning.** Training on players who screen as problem gamblers makes a model play more like them, but no more so than a small neural network trained on the same sessions.
- **Prompts (exploratory, no human comparison).** A money target above Claude Haiku's cash made it bet far more and go broke more often. Risk-tolerant personas bet larger shares of their cash.

**Main lesson:** matching the average reaction is not enough. A useful gambling simulator must also reproduce which players react and which do not.

## What is in this repository

| Folder | What's in it |
|---|---|
| `paper/` | The paper (`main.tex`, `main.pdf`), its figures, and the scripts that draw them |
| `analysis/` | Analyses of the human data alone (the human benchmark) |
| `experiments/` | Every comparison of agents with real players, plus the prompt and benchmark runs ([index](experiments/README.md)) |
| `agents/` | The agents: fitted models, neural networks and language-model players ([README](agents/README.md)) |
| `outputs/analysis/` | The saved results (`.json` and `.md`) behind every number in the paper |
| `simulation/` | A pixel-art casino town where the agents play (window or headless) |
| `tools/` | Helpers, including the runner for jobs on remote machines |
| `talk/` | Slides and the data behind them |
| `data/` | Only each dataset's `SOURCE.md` (citation, licence, columns). The data itself is downloaded, never committed |

## Setup

Python 3.12.

```bash
python -m pip install -r requirements.txt   # for CUDA torch, see the note in requirements.txt
```

### Data

The datasets are **not** in this repository. Each belongs to its authors, and some have no stated licence, so we do not republish them. One script downloads all of them from their sources into `data/`. On Windows, run it from Git Bash. It needs `git`, `curl` and Python 3.

```bash
./download_data.sh small      # everything except poker: ~1.1 GB, ~20 min
./download_data.sh            # everything: ~19 GB (poker alone is ~18 GB)
./download_data.sh dice       # or one group: poker | sessions | roulette | slots | dice
```

The script is safe to re-run. It also removes participant identifier files (`ProlificID_*.csv`) and keeps only non-identifying columns.

| Used in the paper | Dataset |
|---|---|
| Real-money dice | [Etheroll](https://github.com/Orangead/Understanding-Risk-Attitudes) bets on the Ethereum blockchain (Meng and Fu 2020) |
| Lab roulette | Three experiments by Newall and colleagues: [take time to think](https://github.com/singmann/take_time_to_think_test), [speed-of-play limit](https://github.com/singmann/roulette_timing), [when the fun stops, stop](https://github.com/singmann/gambling_messages_fun_stops) |

The other games in the simulation use the [PHH poker hands](https://github.com/uoftcprg/phh-dataset), the Banerjee et al. online-casino sessions and the [Palmer et al. near-miss slot experiments](https://osf.io/phqrk/). Each `data/**/SOURCE.md` gives the citation, licence and cleaning notes.

### Language models

- **Claude** runs use the Anthropic Messages API. Put `ANTHROPIC_API_KEY=...` in a `.env` file at the repository root (it is gitignored). To use the Claude Code CLI instead, also set `LLM_BACKEND=claude-cli`. Every call is cached on disk, so reruns are free and resumable.
- **Open models** (Llama, Qwen, Gemma, Phi) ran with llama.cpp at 4 bits on an NVIDIA Jetson, inference only. The fine-tuned copies were trained there with LoRA (`peft`, `transformers`). Jobs go out through `tools/remote_run.sh HOST JOB 'command'`. Change `HOST` to any machine you can reach by SSH.

## Reproduce the paper

### Figures and the PDF, from the saved results (~2 min, no data needed)

Every number in the paper comes from a file in `outputs/analysis/`. [`paper/figure_numbers.md`](paper/figure_numbers.md) lists each plotted value and the exact file and key it comes from.

```bash
python paper/make_figures.py      # figures 1-5 -> paper/figures/
python paper/make_prompts.py      # prompt appendix -> paper/prompts.tex
cd paper && latexmk -pdf main.tex # -> paper/main.pdf
```

### Rerun the analyses (needs the data)

Each command writes a `.md` report and a `.json` file to `outputs/analysis/`. Most analyses were planned in writing before their numbers existed, and each report names its plan.

| Paper part | Command | Writes |
|---|---|---|
| Human benchmark: a loss and the next stake, stopping (Figure 1) | `python -m analysis.bet_trials` and `python -m analysis.paper_checks` | `bet_trials`, `paper_checks` |
| Human benchmark: exact doubling, loss depth | `python -m analysis.raise_types` and `python -m analysis.loss_depth` | `raise_types`, `loss_depth` |
| Agents: the loss experiment and who reacts (Figures 2, 3) | `python -m experiments.agent_reactions`, then `python -m experiments.agent_reactions_scaled` and `python -m experiments.agent_reactions_redteam` | `agent_reactions*` |
| Agents: memory-only baseline | `python -m experiments.memory_baseline` | `memory_baseline` |
| Fine-tuning (Figure 4) | `python -m analysis.addiction_score` (the risk score), `python -m experiments.addiction_ft export` (then train on a GPU machine), `python -m experiments.addiction_ft score`, `python -m experiments.copies_rescore score` | `addiction_ft*`, `copies_rescore` |
| Prompts: stand-in prompts, luck line, money target | `python -m experiments.claude_framings`, `python -m experiments.addiction_luck`, `python -m experiments.addiction.run --games casino --target up,even,cushion,none`, then `python -m experiments.addiction.target_score` | `claude_framings`, `addiction_luck`, `addiction_target*` |
| Prompts: persona trials (Figure 5) | `python -m experiments.addiction.run --games casino --target goal3k,free2k --seeds 30`, then `python -m experiments.addiction.persona_trials_score` | `persona_trials` |
| Which models are pushed toward risky play (appendix) | `python -m experiments.bench.run`, then `python -m experiments.bench.score` | `casino_bench_*` |

Language-model steps take `--llm` or `run` subcommands and cost API calls. The top of each script lists its exact commands, run times and costs.

## The casino simulation

The agents can also play together in a pixel-art casino town, with poker, blackjack, roulette and slots.

```bash
python -m agents.train --all                      # train the house-game models (~6 min on a laptop GPU)
python -m simulation                              # open the casino (WASD to move, E to inspect, C for the scorecard)
python -m simulation --headless --rounds 500      # no window -> outputs/sim/
```

See [`simulation/README.md`](simulation/README.md) and [`experiments/README.md`](experiments/README.md) for the scorecard and the earlier studies.

## Citation

```bibtex
@misc{kakade2026casino,
  title  = {Can {AI} Agents Replicate Human Behavior in Casino Games? {R}esponses to Losses, Differences Between Players, Fine-Tuning and Prompts},
  author = {Kakade, Yash and Lo, Stephen and Fezzi, Camilla},
  year   = {2026},
  note   = {California Institute of Technology},
  url    = {https://github.com/itsyashk/casino-agents}
}
```

Please also cite the datasets you use. Each `data/**/SOURCE.md` gives its citation.

## License

The code is under the [MIT License](LICENSE). The datasets are not included and keep their own terms. The paper text and figures belong to the authors.

## Working with Claude Code

This repository's `CLAUDE.md` uses two plugins. Install them once inside Claude Code:

```
/plugin marketplace add DietrichGebert/ponytail
/plugin install ponytail@ponytail
/plugin marketplace add ayghri/i-have-adhd
/plugin install i-have-adhd@i-have-adhd
```
