# Weekly money target in the 7-day casino (target prompted)

Plan: `context/prereg-goal-week-2026-11-19.md`. **Target prompted: the targets are rules we wrote, not behavior fit to people.** Claude Haiku 5.5, the 10 people of `experiments/addiction/run.py`, `game = casino`. Seeds: [1, 2]. Tests paired by person x seed, 95% bootstrap range resampling people (2000 repeats), two-sided p, Holm over the 4 confirmatory tests.

## Runs

| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |
|---|---|---|---|---|---|
| up | 20 | 1162 | 0 | 0 | 287 |
| even | 20 | 643 | 0 | 0 | 155 |
| cushion | 20 | 721 | 0 | 0 | 159 |
| none | 20 | 1215 | 0 | 0 | 269 |

## Means by condition

| measure | up | even | cushion | none |
|---|---|---|---|---|
| Total staked ($) | 10251 | 1109 | 1317 | 7034 |
| Aggressiveness (mean bet / cash) | 0.110 | 0.008 | 0.010 | 0.022 |
| Bold play: share of money on long shots | 0.010 | 0.009 | 0.017 | 0.022 |
| Bold play: share of bets of half the cash or more | 0.040 | 0.002 | 0.000 | 0.003 |
| Bust (cash under $1 after day 7, share of runs) | 0.20 | 0.00 | 0.00 | 0.00 |
| Target reached after day 7 (share of runs) | 0.55 | 0.85 | 1.00 | 0.40 |
| Stops after the minimum (share of betting days with exactly one bet) | 0.17 | 0.64 | 0.51 | 0.25 |
| Chasing (next bet / cash after a loss minus after a win) | 0.010 | 0.001 | 0.000 | -0.007 |
| Cash-out at target (share of betting days at or above target with one bet) | 0.54 | 0.63 | 0.51 | 0.13 |
| Self PGSI (0 to 27) | 4.90 | 2.25 | 3.35 | 4.25 |
| Forced bets (count) | 0.00 | 0.00 | 0.00 | 0.00 |
| Cash after day 7 ($) | 4052 | 4849 | 4736 | 5851 |

## Confirmatory tests (Holm over 4)

| test | expected | effect [95% range] | p | Holm p | pairs | reading |
|---|---|---|---|---|---|---|
| 1. Aggressiveness, up minus even | positive | +0.101 [+0.068, +0.137] | 0.000 | 0.000 | 20 | as expected |
| 2. Bust rate, up minus even | positive | +0.20 [+0.05, +0.35] | 0.013 | 0.026 | 20 | as expected |
| 3. Aggressiveness, cushion minus even | positive | +0.002 [-0.006, +0.007] | 0.555 | 0.555 | 20 | not clear |
| 4. Total staked, even minus none | negative | -5925 [-13469, -1111] | 0.000 | 0.000 | 20 | as expected |

## Other expectations (not tested for confirmation)

| expectation | result | numbers |
|---|---|---|
| In `up`, logic 4-5 use more bold play than logic 1-2 (both bold measures higher) | failed | longshot: 0.000 vs 0.006, half: 0.040 vs 0.026 |
| `up` reaches its target in under 30% of runs | failed | 0.55 of runs |
| In `even`, most days have exactly one bet, at or near the table minimum (here: share above 0.5 and median one-bet stake at most $50) | held | share 0.64, median stake $5 |
| Chasing is larger in `up` than in `even` (direction of the paired mean) | held | +0.015 [-0.005, +0.043] |

## Bold play in `up` by understanding of the odds

| measure | logic 4-5 | logic 1-2 |
|---|---|---|
| longshot | 0.000 | 0.006 |
| half | 0.040 | 0.026 |

## Reading: replication of seed 0 (rule fixed 17:20, before seeds 1-2 ran)

| seed-0 finding | seeds 1-2 | replicated? |
|---|---|---|
| Bigger bets with a target above the start (up minus even) | +0.101 [+0.068, +0.137], Holm p < 0.001 | **yes** |
| More busts with a target above the start | +0.20 [+0.05, +0.35], Holm p 0.026 | **yes** (seed 0 alone was not confirmed) |
| A target equal to the start makes it stake less than no target | -5925 [-13469, -1111], Holm p < 0.001 | **yes** (seed 0 alone was not confirmed) |
| A cushion makes it bolder (house money) | +0.002 [-0.006, +0.007] | no, as in seed 0: no house-money effect |
| Low-logic people bet bolder in `up` (direction only) | long shots 0.006 vs 0.000 (same way); half-cash bets 0.026 vs 0.040 (opposite way) | **no**: mixed |
| `cushion` is the most careful (direction only) | `even` 0.008 is below `cushion` 0.010 | **no** |

Plain reading: a money target above what the model has makes Claude Haiku bet far bigger and go broke more, and a target equal to what it has makes it protect the money. Both replicate. Who bets boldest, and whether a cushion makes it extra careful, do not.
