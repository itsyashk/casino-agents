# Copies re-scored without the circular yardstick, with GRU controls and a habit split

Plan: `context/prereg-copies-rescore-2026-11-16.md` (committed before any number). Made by `python -m experiments.copies_rescore score`, from the saved copy sessions and flip results of `experiments/addiction_ft.py` and the GRU runs of `experiments/llm/copies_gru_remote.py` (babak-jetson, CPU). Ranges are 95% ranges from 500 bootstrap repeats (sessions for score gaps, players for the habit split). Sign: after a loss minus after a win. Score = the stage 0 lab score (a weighted sum of 8 markers; high = more like a PGSI 8+ player). PGSI = a 9-question gambling screen.

**Frozen** = the original score, fit on the 70% train players (the players the copies learned from). **Refit** = the same 8 markers, the same logistic model, fit on the 30% held-out players only. Because the held-out people are the refit's fit set, the refit's human gap on them is **in-sample** (it can only look good); the train people are the clean human reference for the refit.

Check: the frozen score rebuilt here matches the stage 1 function to 0.0e+00.

## 1. The two scores

| marker | frozen weight | refit weight |
|---|---|---|
| raise_after_loss | +0.134 | +0.012 |
| raise_after_win | +0.134 | -0.009 |
| stake_share | +0.329 | +0.161 |
| stake_cv | -0.070 | -0.034 |
| n_spins | -0.118 | +0.248 |
| mean_win_chance | -0.283 | -0.372 |
| bust | +0.077 | +0.261 |
| stake_trend | -0.010 | +0.446 |

Fit sets: frozen 553 train people, refit 266 held-out people (73 PGSI 8+). Refit penalty: none. SD of the score over held-out people: frozen 0.511, refit 0.712.

People, mean score by group and the gap (8+ minus 0). AUC = how often a PGSI 8+ person scores above a PGSI 0 person (0.5 = no signal).

| score | people | PGSI 8+ / 0 (n) | mean 8+ | mean 0 | gap [range] | AUC | status |
|---|---|---|---|---|---|---|---|
| frozen | held-out | 73 / 193 | +0.074 | -0.103 | +0.177 [+0.035, +0.314] | 0.609 | out of sample |
| frozen | train | 129 / 424 | +0.221 | -0.067 | +0.288 [+0.178, +0.399] | 0.638 | in-sample |
| refit | held-out | 73 / 193 | +0.337 | -0.127 | +0.464 [+0.283, +0.630] | 0.692 | in-sample |
| refit | train | 129 / 424 | +0.231 | +0.013 | +0.219 [+0.061, +0.374] | 0.589 | out of sample |

## 2. The seven copies and the six GRU controls

Same rules as the earlier reports: 5 or more spins, broken sessions left out. GRUs cannot break the format. A = GRU trained on the PGSI 8+ train players' sessions (same players and spin budget as H), B = on the PGSI 0 pick (same as L); each with three training seeds.

| model | trained on | sessions | broken | scored | mean spins | mean win chance | bust | stake share | mean score, frozen | mean score, refit |
|---|---|---|---|---|---|---|---|---|---|---|
| H | PGSI 8+ | 300 | 40 | 90 | 5.0 | 0.447 | 0.200 | 0.289 | +0.223 | +0.104 |
| H2 | PGSI 8+ | 300 | 30 | 61 | 3.6 | 0.464 | 0.131 | 0.241 | +0.098 | -0.036 |
| H3 | PGSI 8+ | 300 | 17 | 53 | 3.4 | 0.440 | 0.151 | 0.254 | +0.127 | -0.090 |
| L | PGSI 0 | 300 | 34 | 64 | 4.3 | 0.517 | 0.078 | 0.178 | -0.157 | -0.337 |
| P1 | PGSI 0 | 300 | 30 | 74 | 4.1 | 0.482 | 0.068 | 0.189 | -0.061 | -0.105 |
| P2 | PGSI 0 | 300 | 26 | 57 | 4.1 | 0.479 | 0.088 | 0.169 | -0.128 | -0.003 |
| M | PGSI 0 | 300 | 24 | 42 | 3.6 | 0.509 | 0.095 | 0.172 | -0.197 | -0.165 |
| GRU A0 | PGSI 8+ | 300 | 0 | 154 | 7.5 | 0.475 | 0.273 | 0.292 | +0.262 | +0.033 |
| GRU A1 | PGSI 8+ | 300 | 0 | 162 | 8.4 | 0.470 | 0.290 | 0.269 | +0.235 | +0.174 |
| GRU A2 | PGSI 8+ | 300 | 0 | 129 | 6.3 | 0.488 | 0.147 | 0.234 | +0.113 | -0.214 |
| GRU B0 | PGSI 0 | 300 | 0 | 145 | 8.6 | 0.535 | 0.117 | 0.207 | -0.025 | -0.184 |
| GRU B1 | PGSI 0 | 300 | 0 | 136 | 8.0 | 0.524 | 0.132 | 0.205 | -0.019 | -0.053 |
| GRU B2 | PGSI 0 | 300 | 0 | 140 | 7.9 | 0.514 | 0.100 | 0.203 | -0.026 | -0.156 |

### Copy ranking (1 = highest mean score)

| score | order | H copies above all PGSI 0 copies? |
|---|---|---|
| frozen | H (+0.223) > H3 (+0.127) > H2 (+0.098) > P1 (-0.061) > P2 (-0.128) > L (-0.157) > M (-0.197) | yes: lowest H H2 +0.098, highest PGSI 0 P1 -0.061 |
| refit | H (+0.104) > P2 (-0.003) > H2 (-0.036) > H3 (-0.090) > P1 (-0.105) > M (-0.165) > L (-0.337) | no: lowest H H3 -0.090, highest PGSI 0 P2 -0.003 |

### The 12 gaps: each PGSI 8+ copy minus each PGSI 0 copy, mean score [range]

**frozen score**

| | L | P1 | P2 | M |
|---|---|---|---|---|
| H | +0.379 [+0.210, +0.562] | +0.283 [+0.141, +0.440] | +0.350 [+0.166, +0.529] | +0.420 [+0.257, +0.586] |
| H2 | +0.254 [+0.078, +0.448] | +0.158 [+0.008, +0.316] | +0.225 [+0.038, +0.423] | +0.295 [+0.106, +0.482] |
| H3 | +0.284 [+0.109, +0.462] | +0.188 [+0.043, +0.333] | +0.255 [+0.067, +0.439] | +0.325 [+0.156, +0.506] |

Average of the 12 gaps: +0.285 (+0.56 people-SDs). Gaps above 0: 12 of 12; ranges that exclude 0: 12 of 12.

**refit score**

| | L | P1 | P2 | M |
|---|---|---|---|---|
| H | +0.441 [+0.190, +0.648] | +0.209 [-0.029, +0.424] | +0.107 [-0.101, +0.334] | +0.269 [+0.049, +0.488] |
| H2 | +0.301 [+0.059, +0.595] | +0.069 [-0.217, +0.343] | -0.033 [-0.295, +0.226] | +0.130 [-0.116, +0.386] |
| H3 | +0.247 [-0.019, +0.532] | +0.015 [-0.263, +0.254] | -0.087 [-0.357, +0.178] | +0.076 [-0.189, +0.302] |

Average of the 12 gaps: +0.145 (+0.20 people-SDs). Gaps above 0: 10 of 12; ranges that exclude 0: 3 of 12.

## 3. Does the LLM copy add anything beyond copying the behavior?

Each GRU set is pooled over its 3 seeds (900 sessions before the 5-spin rule). Gap = GRU-8+ minus GRU-0.

| score | GRU gap, pooled [range] | in people-SDs | average copy gap | GRU gap / copy gap | GRU 9 pair gaps (min to max) | seed 0 pair |
|---|---|---|---|---|---|---|
| frozen | +0.233 [+0.167, +0.295] | +0.46 | +0.285 | 0.82 | +0.132 to +0.288 | +0.288 |
| refit | +0.146 [+0.071, +0.222] | +0.20 | +0.145 | 1.00 | -0.160 to +0.358 | +0.218 |

## 4. Habit split of the copies (flip test, lab trial spins)

Pattern strength = raise rate after a loss minus after a win in the last 30 bets before the latest (the red team's definition). Cut at the sample median +8.3. Of 400 flip pairs, strength is defined for 287: 140 stronger-half pairs, 147 other-half pairs. Effect = chance of raising after the loss minus after the win, in points. People in the lab: +40.8 (stronger) and +0.4 (other), quoted from the red team report (not rerun; their sign was win minus loss).

| copy | all pairs | stronger half [range] | other half [range] | stronger minus other [range] |
|---|---|---|---|---|
| H | +6.6 | +18.4 [+11.8, +25.2] | +1.4 [-0.3, +3.1] | +17.0 [+10.4, +24.1] |
| H2 | +7.3 | +18.1 [+11.8, +24.9] | +1.6 [+0.0, +3.3] | +16.5 [+10.2, +23.2] |
| H3 | +5.4 | +14.9 [+8.4, +21.6] | +0.0 [-1.5, +1.4] | +14.9 [+8.5, +21.8] |
| L | +2.2 | +12.1 [+5.5, +19.4] | -2.3 [-3.8, -1.1] | +14.5 [+7.8, +21.6] |
| P1 | +9.7 | +26.7 [+17.9, +35.7] | +1.1 [-0.4, +2.5] | +25.6 [+16.9, +34.8] |
| P2 | +8.4 | +24.5 [+15.2, +34.0] | -0.2 [-1.7, +1.1] | +24.7 [+15.6, +34.4] |
| M | +12.3 | +32.2 [+22.6, +41.7] | +2.3 [+0.5, +4.1] | +29.9 [+20.2, +39.6] |
| people (lab, quoted) | | +40.8 | +0.4 | +40.4 |

## 5. The three expectations, scored plainly

| expectation | outcome | numbers |
|---|---|---|
| 1. With the refit, all three H copies rank above all four PGSI 0 copies | wrong | lowest H H3 -0.090, highest PGSI 0 P2 -0.003; order H > P2 > H2 > H3 > P1 > M > L |
| 2. GRU gap has the same sign and is within +/-50% of +0.285 (+0.143 to +0.428), frozen score | right | pooled +0.233 [+0.167, +0.295]; ratio to the average copy gap 0.82; 9 pairs +0.132 to +0.288 |
| 3. Every copy's stronger-minus-other difference is under +15 points | wrong | H +17.0, H2 +16.5, H3 +14.9, L +14.5, P1 +25.6, P2 +24.7, M +29.9 |


## In plain words

- **Held-out refit.** The 12 PGSI 8+ copy minus PGSI 0 copy gaps keep their sign in 10 of 12 pairs, but only 3 of 12 ranges exclude 0 (frozen score: 12 and 12). The average gap is +0.145 (+0.20 people-SDs) against +0.285 (+0.56) on the frozen score. The ranking claim fails: P2 (-0.003) scores above H2 and H3. Only H is clearly on top. Mean scores are all close to 0 on the refit, so the gap is small next to the spread of one copy's sessions.
- **The refit is weak and noisy.** It is fit on 266 people (73 PGSI 8+), against 553 for the frozen score, and its weights change a lot (n_spins and stake_trend flip sign). On the people it never saw (train people) its gap is +0.219 [+0.061, +0.374] and its AUC 0.589. Its in-sample human gap on held-out people (+0.464 [+0.283, +0.630]) is inflated by construction.
- **GRU controls.** A GRU trained only on the sessions, with no language and no pretraining, gets a gap of +0.233 [+0.167, +0.295] on the frozen score. That is 0.82 of the average copy gap (+0.285). On the refit it is +0.146 [+0.071, +0.222], 1.00 of the copy gap (+0.145). So the LLM copies do **not** show a larger gap than behavior copying alone gives. On this score the LLM adds nothing visible beyond copying the behavior.
- **Habit split.** Every copy reacts mostly where its shown history has a strong habit (H +18, H2 +18, H3 +15, L +12, P1 +27, P2 +24, M +32 points in the stronger half) and about 0 elsewhere, like people (+40.8 and +0.4). The copies are smaller than people in the stronger half (0.3 to 0.8 of +40.8). Stronger minus other is above +15 points in 5 of 7 copies and H3 (+14.9) is at the line. This includes the PGSI 0 copy L (+14.5), and P1, P2 and M are the largest (+25 to +30), so the habit split does not separate the groups. Expectation 3 was wrong.

## Deviations and limits

- The plan said the refit fit set has about 530 held-out people. It has 266 (73 PGSI 8+): I counted the train people by mistake. Nothing else in the plan changed.
- Added, not in the plan: the refit and frozen scores on the **train** people (a clean human reference for the refit), and the people-SD units for gaps.
- GRU epochs were chosen on 20% of the train sessions held back: 40 for both sets (validation loss 1.870 for the 8+ set, 1.936 for the 0 set). Final models trained on all sessions, seeds 0 to 2. A bet on all 37 numbers (4 training spins in set B, none in set A) is clipped to 36 numbers in the GRU's output classes.
- GRU sessions are longer (6 to 9 spins against 3 to 5 for the copies) and never break the format; the copies lose 8 to 13% of sessions to format breaks. So scored-session counts are not alike, and scores are not matched on length. The copy numbers are as in the earlier reports.
- The 4B copies and the GRU play the same 300 session numbers (same start balances and spin outcomes), so their gaps are compared on shared luck, but the 5-spin rule keeps different subsets.
- The habit split uses the same 400 pairs for every copy, so differences between copies are not sampling noise in the pairs. Human numbers are quoted from the red team report, not rerun. Strength is undefined for 113 of 400 pairs, which are left out for everybody.
- Seven copies, one base model, one run each (three GRU seeds per group). The frozen-score gaps reproduce the earlier reports exactly (average +0.285, same ranges).

