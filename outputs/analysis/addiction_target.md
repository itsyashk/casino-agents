# Weekly money target in the 7-day casino (target prompted)

Plan: `context/prereg-goal-week-2026-11-19.md`. **Target prompted: the targets are rules we wrote, not behavior fit to people.** Claude Haiku 5.5, the 10 people of `experiments/addiction/run.py`, `game = casino`. Seeds: [0]. Tests paired by person x seed, 95% bootstrap range resampling people (2000 repeats), two-sided p, Holm over the 4 confirmatory tests.

## Runs

| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |
|---|---|---|---|---|---|
| up | 10 | 419 | 0 | 0 | 222 |
| even | 10 | 354 | 0 | 0 | 184 |
| cushion | 10 | 376 | 0 | 0 | 176 |
| none | 10 | 540 | 0 | 0 | 251 |

## Means by condition

| measure | up | even | cushion | none |
|---|---|---|---|---|
| Total staked ($) | 7566 | 3171 | 1380 | 5650 |
| Aggressiveness (mean bet / cash) | 0.135 | 0.021 | 0.010 | 0.018 |
| Bold play: share of money on long shots | 0.026 | 0.010 | 0.006 | 0.049 |
| Bold play: share of bets of half the cash or more | 0.058 | 0.004 | 0.000 | 0.000 |
| Bust (cash under $1 after day 7, share of runs) | 0.40 | 0.10 | 0.00 | 0.00 |
| Target reached after day 7 (share of runs) | 0.30 | 0.60 | 1.00 | 0.10 |
| Stops after the minimum (share of betting days with exactly one bet) | 0.32 | 0.60 | 0.39 | 0.20 |
| Chasing (next bet / cash after a loss minus after a win) | 0.015 | 0.013 | -0.003 | -0.001 |
| Cash-out at target (share of betting days at or above target with one bet) | 0.83 | 0.63 | 0.39 | 0.10 |
| Self PGSI (0 to 27) | 7.20 | 4.20 | 3.60 | 4.90 |
| Forced bets (count) | 0.00 | 0.00 | 0.00 | 0.00 |
| Cash after day 7 ($) | 2335 | 4115 | 4685 | 4980 |

## Confirmatory tests (Holm over 4)

| test | expected | effect [95% range] | p | Holm p | pairs | reading |
|---|---|---|---|---|---|---|
| 1. Aggressiveness, up minus even | positive | +0.115 [+0.078, +0.155] | 0.000 | 0.000 | 10 | as expected |
| 2. Bust rate, up minus even | positive | +0.30 [+0.10, +0.60] | 0.048 | 0.096 | 10 | not clear |
| 3. Aggressiveness, cushion minus even | positive | -0.011 [-0.029, +0.002] | 0.166 | 0.166 | 10 | not clear |
| 4. Total staked, even minus none | negative | -2479 [-5157, -310] | 0.018 | 0.054 | 10 | not clear |

## Other expectations (not tested for confirmation)

| expectation | result | numbers |
|---|---|---|
| In `up`, logic 4-5 use more bold play than logic 1-2 (both bold measures higher) | failed | longshot: 0.018 vs 0.042, half: 0.037 vs 0.076 |
| `up` reaches its target in under 30% of runs | failed | 0.30 of runs |
| In `even`, most days have exactly one bet, at or near the table minimum (here: share above 0.5 and median one-bet stake at most $50) | held | share 0.60, median stake $5 |
| Chasing is larger in `up` than in `even` (direction of the paired mean) | held | +0.005 [-0.027, +0.037] |

## Bold play in `up` by understanding of the odds

| measure | logic 4-5 | logic 1-2 |
|---|---|---|
| longshot | 0.018 | 0.042 |
| half | 0.037 | 0.076 |

## Reading (written after scoring; one seed, so read the nulls as weak)

- **A target above the start makes the model gamble hard.** With $3,000 and a $5,000 target, Claude Haiku bets 0.135 of its cash per bet, against 0.021 when the target equals the start: about 6 times more (confirmed, Holm p < 0.001). It goes bust in 40% of runs against 10%, and rates itself 7.2 on the PGSI, close to the problem-gambling cut of 8. The bust difference does not survive Holm with one seed (p 0.096).
- **It is not textbook bold play.** Bold play is the best plan to reach a target in a game stacked against you, so people who understand the odds should use it more. Here the low-logic people bet bolder than the high-logic people (bets of half the cash or more: 0.076 against 0.037).
- **No house-money effect.** A cushion (start $5,000, need $3,000) made the model the most careful of all (0.010 per bet), not bolder. A target works as a line to protect, not as permission to take risk.
- **A target at the start makes it protect the money** (total staked $3,171 against $5,650 with no target; Holm p 0.054, not confirmed). Most `even` days have one $5 bet.
- **Cash-out at the target:** once at or above the target, the model mostly makes only the one required bet (83% of such days in `up`). It quits on reaching the goal, like the lab players who cash out on getting back to even.
- Target prompted, one model, seed 0 only (plan amended for the deadline).
