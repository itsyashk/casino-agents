# Paper checks: four numbers recomputed

**Sign rule: every effect is LOSS minus WIN** (share after a loss minus share after a win), in percentage points. `bet_trials.py` stores win minus loss, so its sign is flipped here. A win is weighted 1/p and a loss 1/(1-p). Ranges: 95%, 500 bootstrap repeats resampling players, seed 0. E = real-money dice, N = lab roulette. Made by `python -m analysis.paper_checks`.

Setup check (`bet_trials.md` says E raise +23.0 [+18.3, +27.9] and E placebo raise -0.71 win minus loss):

- pooled E raise: +22.97 [+18.25, +27.90]
- pooled E placebo raise: +0.71 [+0.19, +1.32]

| number | paper | recomputed [95%] | definition |
|---|---|---|---|
| (a) E placebo raise, inside player and p | -0.08 (old sign; now +0.08) | +0.08 [-0.46, +0.68] | 7,217 strata |
| (a) E placebo lower, inside player and p |  | -0.21 [-0.67, +0.27] | 7,217 strata |
| (a) E placebo longer, inside player and p |  | -0.62 [-1.09, -0.11] | 7,217 strata |
| (a) E placebo safer, inside player and p |  | -0.34 [-0.83, +0.12] | 7,217 strata |
| (a) N placebo raise, inside player and p |  | -0.66 [-1.98, +0.56] | 1,603 strata |
| (a) N placebo lower, inside player and p |  | -0.04 [-1.26, +1.30] | 1,603 strata |
| (a) N placebo longer, inside player and p |  | -0.69 [-1.74, +0.33] | 1,603 strata |
| (a) N placebo safer, inside player and p |  | -0.08 [-0.68, +0.51] | 1,603 strata |
| (b) E raise, matched on exact p | 22.9 | +22.91 [+18.19, +27.88] | 97 strata |
| (b) N raise, matched on exact p |  | +15.97 [+12.87, +18.93] | 19 strata |
| (c) E stop, p 0.45 to 0.55 | -3 | -3.45 [-5.09, -1.82] | 53,051 bets |
| (c) E stop, p 0.45 to 0.55, exact-p strata | | -3.44 [-5.06, -1.81] | 11 strata |
| (c) N stop, p 0.45 to 0.55 | -3 | -2.96 [-3.94, -2.01] | 15,713 bets |
| (c) N stop, p 0.45 to 0.55, exact-p strata | | -2.96 [-3.94, -2.01] | 2 strata |
| (d) E share of trial bets with p > 0.7 | 42% | 42.2% | 164,454 trial bets |
| (d) N share of trial bets with p > 0.7 | 2.7% | 2.7% | 21,591 trial bets |

No earlier definition was found in the context files or git history, so: (a) strata = (player, exact p), averaged over strata with both a win and a loss, weighted by trial bets; (b) strata = exact p, same averaging; (c) p from 0.45 to 0.55 inclusive, weights 1/p and 1/(1-p); (d) safe = p > 0.7.
