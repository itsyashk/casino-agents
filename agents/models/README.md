# agents/models

Imitation models, simplest first. Every model maps features `x (B, T, F)` and a discrete Markov state `s (B, T)` to logits over what the human does next, one block per prediction head. All are causal: the output at step t depends only on steps <= t.

## Run

```bash
python -m agents.train --game slots --model gru
```

## Files

| File | Model | Size |
|---|---|---|
| `markov.py` | logits table per state (last bet x last outcome) | 105-189 params |
| `logistic.py` | multinomial logistic regression on the current features | 70-300 params |
| `mlp.py` | per-step MLP on the current features (hidden 64, dropout 0.2): nonlinear, no memory beyond the features | ~2k params |
| `gru.py` | 1-layer unidirectional GRU, hidden 32, dropout 0.2 | ~5k params |
| `transformer.py` | 2-layer causal transformer, d=32, 4 heads, max 256 steps | ~26k params |
| `prospect.py` | roulette only: prospect-theory stake value (loss aversion, curvature, moving reference point) + stake habits + quit terms, softmax choice | 29 params |
| `../gail.py` (`gail`) | roulette only: `mlp` imitation policy, then GAIL fine-tuned on its own rollouts (reward = discriminator says "human", KL to the imitation policy) | ~2k params |
| `prospect_gail` | roulette only: `prospect`, then GAIL fine-tuned like `gail` (policy lr 3e-3) | 29 params |
| `__init__.py` | `MODELS`, `build`, `head_losses`, `save`, `load` (checkpoints/<game>/<model>.pt) | |

## Architecture diagnosis (2026-10-13)

Player-level 5-fold CV, test NLL (nats per decision, lower is better). `per-step` = the model sees only the current
feature vector, `last-round features` = features rebuilt from the last round only (memory-1 ablation). 1 seed unless noted.

| roulette | NLL | slots | NLL |
|---|---|---|---|
| logistic | 2.083 | logistic | 0.491 |
| mlp (3 seeds) | 1.933 | mlp (3 seeds) | 0.481 |
| mlp, last-round features | 1.935 | mlp, last-round features | 0.492 |
| gru, full sequence | 1.966 | gru, full sequence | 0.465 |
| gru hidden 16 / 64 | 1.953 / 1.978 | gru hidden 16 / 64 | 0.462 / 0.468 |
| transformer, full sequence | 2.022 | transformer, full sequence | 0.521 |
| transformer per-step, full features | 1.893 | transformer per-step, full features | 0.483 |
| transformer per-step, last-round features | **1.871** | transformer per-step, last-round features | 0.493 |
| prospect (3 seeds) | 1.888 | | |
| gail (3 seeds) | 1.934 | | |
| prospect_gail | 1.889 | | |

Findings:
- **Roulette: running over the sequence hurts.** The same transformer loses 0.13 nats when it attends over past
  spins instead of seeing only the current step; the summary features (bankroll, streak, cumulative net) already
  carry what history is worth in ~6-spin sessions, and the sequence lets it overfit. Bigger GRUs are worse.
- **Slots: history helps the GRU** (0.465 vs 0.492 at memory 1), not the transformer (219 players is too few).
- **Prospect model** (29 parameters) beats every black box on roulette NLL except the per-step transformer, and
  is the only model with all four roulette effect signs right in 3/3 seeds (cumulative-loss bet effect +0.016,
  human +0.015; every other model has it negative). Still too weak: quit-when-down -0.012 (human -0.034),
  bet change after win - loss -0.025 (human -0.081), and sessions run long (6.4 spins vs 6.1).
  Ablation (1 seed, before q_ref): full 1.887, no stickiness 2.259, no prospect value 1.899, linear value 1.899,
  fixed reference point 1.898. Most of the fit is habit (repeat or nudge the last stake); the prospect part adds
  0.012 nats, and only with a curved value and a reference that moves (eta ~0.5 per spin), not from EV.
  Fitted (fixed split): alpha 0.47, lambda 0.37 (losses weigh *less* than gains: house money, the stake was
  the study's endowment), eta 0.50, q_ref +0.51 (quit more when above the reference, as humans do).
- **GAIL** (fine-tune of `mlp` on its own rollouts) keeps NLL (1.934 vs 1.933) and moves the stake signatures
  toward humans (win-loss bet change -0.036 -> -0.048, human -0.081; cumulative-loss -0.007 -> +0.001), but
  shortens sessions (6.07 -> 5.68 spins, human 6.11) and weakens quit-when-down (-0.028 -> -0.014). Likely the
  absorbing-state bias of GAIL (reward stops when a session ends). Dropping future credit (GAMMA=0, 1 seed) is not
  the fix: NLL 1.948 and the stake gains vanish (-0.020, -0.005). Next: proper absorbing-state handling (Kostrikov
  et al. 2019).
- **prospect_gail** (GAIL on top of the prospect model, 1 seed) keeps NLL (1.889) and all four signs, and moves
  win-loss bet change (-0.025 -> -0.032), survival at spins 5 and 20 (0.400 -> 0.360, 0.078 -> 0.056; human 0.355,
  0.060) and mean stake toward humans, but overshoots quit-after-loss (-0.030 vs -0.024) and mean spins (5.5 vs 6.1).
  Quit-when-down stays too weak (-0.012 vs -0.034) in every model.

Takeaways: for roulette, drop full-sequence models for per-step ones; the interpretable prospect model is the
best base (NLL and signs), and GAIL is a cheap way to tune its free-generation behavior without losing NLL.
