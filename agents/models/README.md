# agents/models

Four imitation models, simplest first. Every model maps features `x (B, T, F)` and a discrete Markov state `s (B, T)` to logits over what the human does next, one block per prediction head. All are causal: the output at step t depends only on steps <= t.

## Run

```bash
python -m agents.train --game slots --model gru
```

## Files

| File | Model | Size |
|---|---|---|
| `markov.py` | logits table per state (last bet x last outcome) | 105-189 params |
| `logistic.py` | multinomial logistic regression on the current features | 70-300 params |
| `gru.py` | 1-layer unidirectional GRU, hidden 32, dropout 0.2 | ~5k params |
| `transformer.py` | 2-layer causal transformer, d=32, 4 heads, max 256 steps | ~26k params |
| `__init__.py` | `MODELS`, `build`, `head_losses`, `save`, `load` (checkpoints/<game>/<model>.pt) | |
