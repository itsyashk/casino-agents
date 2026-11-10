# experiments

Every test that compares our agents with real players and writes a report. The agents themselves (and how they are trained) are in [`../agents/`](../agents/README.md). Analyses of the human data alone are in [`../analysis/`](../analysis/README.md).

All tests use held-out players: no model was fit on them. Reports go to `outputs/` (gitignored), so rerun a command to get its report.

## The studies

| Study | Command | Time | Report | Short answer |
|---|---|---|---|---|
| Scorecard: do the brains fit held-out players, and do they reproduce the published effects? | `python -m experiments.evaluate` | ~30 s | `outputs/scorecard.md` | On the single test split the GRU has the lowest test NLL (how surprised a model is by what humans did; lower is better) in most games, but not all: memory-1 models fit roulette better, and in cross-validation this split is unusually easy. See the cross-validated row |
| Scorecard with confidence ranges (5-fold cross-validation x 3 seeds, plus memory ablation) | `python -m experiments.evaluate --cv` (`--cached`: ~10 s) | hours | `outputs/scorecard_cv.md` | Session games need full memory to get the return-gap sign right |
| Interventions: fit on control players only, predict the never-seen Newall arms | `python -m experiments.interventions` | ~5 min | `outputs/interventions.md` | For the message arms the models predict no effect. That is zero by construction (the models have no arm input), so it is not a test and not evidence that they are right (humans did show none). They miss the speed limit's real effect, since they have no sense of time |
| Poker tilt: does the poker model (fit on 10M+ hands) react to a random big loss like people do? | `python -m experiments.poker_tilt_models --report` (extract first: see the file) | ~1 h extract, ~5 min report | `outputs/poker_tilt_models.md` | Half. It matches the extra calling, which is mostly the shorter stack (human +4.0, model +3.5 points). It misses most of the extra raising, the part that survives every confound check: human +4.4, model +1.7, gap +2.7 [+1.5, +3.9] |
| Pace: can control players' natural speed predict the 60 s speed limit? (spec frozen in #39) | `python -m experiments.pace` | ~10 s | `outputs/pace.md` | Only about a quarter of it: predicted +2.2 points [+0.3, +4.0] more stopping per decision vs real +8.9 [+4.2, +13.0]. Message arms about 0 (the model has no arm input, so this is by construction). A forced pause is not like choosing to play slowly |
| LLM replay: Lou and Delia on held-out players' real decisions | `python -m experiments.llm.replay` | depends on `--n` | `outputs/llm/` | See [`llm/README.md`](llm/README.md) |
| LLM panel (Hansen et al. 2026 recipe: traits + recent spins + crowd) | `python -m experiments.llm.panel --report` | ~1 min (runs: hours) | `outputs/llm/panel.md` | Playing the gambler it always stops; as a stop-chance forecaster it ties the GRU |
| LLM panel ablation study: which input does the work? | `powershell -File experiments/llm/ablation.ps1` | hours, resumable | `outputs/llm/ablation.md` | The crowd number does the work; traits add nothing; an LLM + GRU mix beats the GRU by a small margin |

Note on the speed-limit effect. It appears as +7.2, +8.9 and +13.0 across `outputs/llm/ablation.md`, `outputs/pace.md` and `context/direction-2026-11.md`. These are three different samples, not three estimates of one number:
- **+8.9 [+4.2, +13.0]** (`pace.md`) uses every decision, the stop before the first spin included: 2,169 decisions from 502 speed-limit players against 522 decisions from 76 held-out control players. It is the largest clean sample, so it is the one number to quote.
- **+7.2** (`ablation.md`) uses 400 decisions, sampled equally from each win/loss x up/down group.
- **+13.0** (direction memo, LLM pilot) drops the first spin. It is only a pilot comparison number. (Note: +13.0 is also the top of the +8.9 range.)
The ranges overlap, so none of them is wrong. Quote +8.9 with its sample. Do not mix them in one sentence.

## Files

| File | What it is |
|---|---|
| `evaluate.py` | Scorecard: test NLL, free-generation signatures, interventions; `--cv` for cross-validated ranges |
| `signatures.py` | The behavioral effects (near-miss, chasing, quitting) measured the same way on human and simulated sessions; also used by the casino's live scorecard |
| `interventions.py` | Fit on the control arms of three Newall trials, predict the message and speed-limit arms |
| `poker_tilt_models.py` | Replays the poker transformer on held-out post-all-in hands; human vs model vs model without its own-results inputs |
| `pace.py` | Stop-or-spin logistic model with time between bets, fit on control players, scored on the speed-limit and message arms |
| `llm/` | LLM replay, the SPF-style panel and its ablation study ([README](llm/README.md)) |
