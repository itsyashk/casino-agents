# Addiction study, stage 1: study-matched control copy M

Plan: `context/prereg-addiction-stage1-matched-2026-11-11.md`. Made by `python -m experiments.addiction_ft score_matched` from runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats (over sessions; flip test over players as in stage 1, over pairs in brackets). H, L, P1 and P2 numbers are from the stage 1 and placebo reports.

**Why.** The training text tells the copy its start balance and table limit, and both are fixed by the study a player came from. H had more speed 2022 players than L. So part of the H minus L gap could be study, not risk. Copy M is trained like L (PGSI 0 train players only, same recipe and seed) but picked so its study mix copies H's: per study, players picked at random (seed 2) and kept while that study's spin count stays at or under H's count. No top-up across studies.

## Study mix (players / spins)

| set | fun stops 2022 | speed 2022 | think 2023 |
|---|---|---|---|
| H | 91 / 678 | 74 / 474 | 116 / 715 |
| L | 98 / 710 | 39 / 162 | 108 / 995 |
| M | 92 / 678 | 94 / 474 | 72 / 715 |
| all PGSI 0 train players | 381 / 3,057 | 163 / 806 | 434 / 3,590 |

M has 1,867 spins in 283 text samples (H: 1,867). Shortfall against H, in spins, by study: fun stops 2022 0, speed 2022 0, think 2023 0.

## Free-play sessions

| copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |
|---|---|---|---|---|---|---|---|---|
| H | 300 | 40 (13%) | 90 | 5.0 | +0.223 | 0.447 | 0.200 | 0.289 |
| L | 300 | 34 (11%) | 64 | 4.3 | -0.157 | 0.517 | 0.078 | 0.178 |
| P1 | 300 | 30 (10%) | 74 | 4.1 | -0.061 | 0.482 | 0.068 | 0.189 |
| P2 | 300 | 26 (9%) | 57 | 4.1 | -0.128 | 0.479 | 0.088 | 0.169 |
| M | 300 | 24 (8%) | 42 | 3.6 | -0.197 | 0.509 | 0.095 | 0.172 |

## 1 and 2. H minus M and L minus M, next to H minus L and P1 minus P2

Win chance: below 0 means longer shots (the human direction). P1 minus P2 has an arbitrary sign; read its size.

| measure | H minus M [range] | L minus M [range] | H minus L | P1 minus P2 |
|---|---|---|---|---|
| mean score | +0.420 [+0.248, +0.578] | +0.041 [-0.122, +0.205] | +0.379 [+0.195, +0.545] | +0.067 [-0.083, +0.219] |
| mean win chance | -0.062 [-0.096, -0.025] | +0.008 [-0.033, +0.042] | -0.070 [-0.109, -0.032] | +0.003 [-0.044, +0.049] |
| bust rate | +0.105 [-0.020, +0.229] | -0.017 [-0.135, +0.086] | +0.122 [+0.013, +0.229] | -0.020 [-0.113, +0.068] |
| stake share of balance | +0.118 [+0.060, +0.170] | +0.006 [-0.055, +0.061] | +0.112 [+0.059, +0.162] | +0.020 [-0.034, +0.068] |
| raise effect in the flip test, points | -5.7 [-7.5, -3.9] | -10.1 [-12.3, -8.2] | +4.4 [+3.7, +5.2] | +1.3 [+0.8, +1.8] |

Raise effect of each copy on its own (points, after a loss minus after a win): H +6.6, L +2.2, P1 +9.7, P2 +8.4, M +12.3. The sign of H minus M follows from M's own effect.

## 3. H against every PGSI 0 copy, mean score

| pair | H minus copy [range] |
|---|---|
| H minus L | +0.379 [+0.195, +0.545] |
| H minus P1 | +0.283 [+0.139, +0.441] |
| H minus P2 | +0.350 [+0.188, +0.525] |
| H minus M | +0.420 [+0.246, +0.583] |

## 4. H minus M in mean score, by table limit

| limit | H minus M [range] | scored sessions H / M |
|---|---|---|
| 1.0 | +0.225 [-0.041, +0.484] | 39 / 16 |
| 2.0 | +0.552 [+0.326, +0.790] | 51 / 26 |

## How it reads (the plan's rules, on mean score)

H minus M = +0.420 [+0.248, +0.578]; the placebo gap is 0.067; half of H minus L is 0.19. The range excludes 0, and H minus M is larger than the placebo gap. **Reading: holds.** The main number in the paper stays H minus L from stage 1; if the reading is 'explains part' or 'explains it', the paper says so next to it and H minus M is the number to trust.

## The five expectations, scored plainly

| expectation | outcome | numbers |
|---|---|---|
| 1. H minus M in mean score is between +0.20 and +0.40 and its range excludes 0 | wrong | +0.420 [+0.248, +0.578] |
| 2. L minus M in mean score is under 0.15 in size | right | +0.041 [-0.122, +0.205] |
| 3. H minus M in mean win chance is below 0 | right | -0.062 [-0.096, -0.025] |
| 4. H minus M in stake share is smaller than H minus L (+0.112) | wrong | H-M +0.118 [+0.060, +0.170]; H-L +0.112 |
| 5. H minus M in the flip raise effect is between +2 and +6 points | wrong | -5.7 [-7.5, -3.9] (over pairs [-7.0, -4.7]) |

## Deviations and limits

- One control copy, one seed. Matched on study only; age, sex and anything else may still differ.
- M shares training players with L, P1 and P2 (same PGSI 0 pool), so the PGSI 0 copies are not independent draws.
- Eval items (held-out log loss) were not run for M. The stage 0 score weights were fit on the train players, the same for every copy.

