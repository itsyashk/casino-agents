# Addiction study, stage 1: repeat copies H2 and H3

Plan: `context/prereg-addiction-stage1-h-repeats-2026-11-11.md`. Made by `python -m experiments.addiction_ft score_hrep` from runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats over sessions. The H, L, P1, P2 and M numbers are from the earlier reports.

**The question.** H (trained on PGSI 8+ players) scores above the four PGSI 0 copies. But there was only one H. Does the high score come back when H is trained again? H2 and H3 use the same training text as H and the same recipe. Only the training seed differs (1 and 2; H used 0). The seed sets the starting adapter weights, the dropout masks and the order of the training samples. Free play: sessions 0 to 299, temperature 1, batch 12.

## 1. Free-play sessions

| copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |
|---|---|---|---|---|---|---|---|---|
| H | 300 | 40 (13%) | 90 | 5.0 | +0.223 | 0.447 | 0.200 | 0.289 |
| H2 | 300 | 30 (10%) | 61 | 3.6 | +0.098 | 0.464 | 0.131 | 0.241 |
| H3 | 300 | 17 (6%) | 53 | 3.4 | +0.127 | 0.440 | 0.151 | 0.254 |
| L | 300 | 34 (11%) | 64 | 4.3 | -0.157 | 0.517 | 0.078 | 0.178 |
| P1 | 300 | 30 (10%) | 74 | 4.1 | -0.061 | 0.482 | 0.068 | 0.189 |
| P2 | 300 | 26 (9%) | 57 | 4.1 | -0.128 | 0.479 | 0.088 | 0.169 |
| M | 300 | 24 (8%) | 42 | 3.6 | -0.197 | 0.509 | 0.095 | 0.172 |

## 2. Mean score of each H copy minus each PGSI 0 copy [range]

| | L | P1 | P2 | M |
|---|---|---|---|---|
| H | +0.379 [+0.210, +0.562] | +0.283 [+0.141, +0.440] | +0.350 [+0.166, +0.529] | +0.420 [+0.257, +0.586] |
| H2 | +0.254 [+0.078, +0.448] | +0.158 [+0.008, +0.316] | +0.225 [+0.038, +0.423] | +0.295 [+0.106, +0.482] |
| H3 | +0.284 [+0.109, +0.462] | +0.188 [+0.043, +0.333] | +0.255 [+0.067, +0.439] | +0.325 [+0.156, +0.506] |

## 3. Copy-level test

Rank of each copy by mean score (1 = highest): H 1 (+0.223), H3 2 (+0.127), H2 3 (+0.098), P1 4 (-0.061), P2 5 (-0.128), L 6 (-0.157), M 7 (-0.197).

The three H copies are exactly the top three. If risk group did not matter, any 3 of the 7 copies could be the top three (35 ways), so the chance of this by luck is 1 in 35 (0.029).

## 4. Spread in mean score (highest minus lowest)

Three H copies: 0.125. Four PGSI 0 copies: 0.137. The two groups vary in different ways (H copies share players and differ in seed; PGSI 0 copies differ in players and share a seed), so the two spreads do not measure the same noise.

## 5. Rank on the other measures (for reading only; first = highest)

| measure | order | values |
|---|---|---|
| mean win chance | L > M > P1 > P2 > H2 > H > H3 | L 0.517, M 0.509, P1 0.482, P2 0.479, H2 0.464, H 0.447, H3 0.440 |
| bust rate | H > H3 > H2 > M > P2 > L > P1 | H 0.200, H3 0.151, H2 0.131, M 0.095, P2 0.088, L 0.078, P1 0.068 |
| stake share of balance | H > H3 > H2 > P1 > L > M > P2 | H 0.289, H3 0.254, H2 0.241, P1 0.189, L 0.178, M 0.172, P2 0.169 |
| flip raise effect, points | M > P1 > P2 > H2 > H > H3 > L | M +12.3, P1 +9.7, P2 +8.4, H2 +7.3, H +6.6, H3 +5.4, L +2.2 |

## How it reads (the plan's rule, on mean score)

**Holds at the copy level.** All three H copies score above all four PGSI 0 copies. The flip raise effect is already dropped as a claim and is not brought back by this check.

## The five expectations, scored plainly

| expectation | outcome | numbers |
|---|---|---|
| 1. H2 and H3 both have a mean score above +0.05 | right | H2 +0.098, H3 +0.127 |
| 2. All three H copies score above all four PGSI 0 copies | right | lowest H +0.098 (H2), highest PGSI 0 -0.061 (P1) |
| 3. The spread among the three H copies is under 0.20 | right | 0.125 (PGSI 0 copies: 0.137) |
| 4. The flip raise effects of H2 and H3 both fall between +2 and +13 points | right | H2 +7.3, H3 +5.4 |
| 5. H2 and H3 both pick a mean win chance below 0.475, lower than every PGSI 0 copy | right | H2 0.464, H3 0.440; lowest PGSI 0 0.479 |

## Deviations and limits

- Seven copies is a small number; the best the copy-level test can show is 1 in 35.
- The H copies share players; the PGSI 0 copies share a seed and some players. They are not independent draws.
- Eval items (held-out log loss) were not run for H2 and H3. The stage 0 score weights were fit on the train players, the same for every copy.

