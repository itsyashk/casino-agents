# Memory baseline: does a model that remembers the player find who reacts?

Pre-registered in `context/prereg-memory-baseline-2026-11-16.md`. Made by `python -m experiments.memory_baseline`. **Sign: chance after a LOSS minus chance after a WIN**, percentage points (pp). Older reports store win minus loss, so their numbers have the opposite sign. Brackets are 95% ranges, 500 bootstrap repeats resampling players. **E** = Etheroll real-money dice, **N** = Newall lab roulette. Agents are scored on all test-player trial bets. A1 = logistic, A2 = small GRU (both as in the red team), A3 = A1 + the player's own habit and habit x result, A4 = A1 + habit in 5 bins x result. All fit on train players only. Habit = raise rate after a loss minus raise rate after a win over the player's previous 30 bets (same session, past bets only). **A3 and A4 are given the habit as an input, so reproducing the habit split is the easy case.**

## Setup check: A1 and A2 match the red team (its sign flipped)

| data | agent | half | now | red team x -1 | match (A1 0.05, A2 0.2) |
|---|---|---|---|---|---|
| E | A1 | top half | +31.25 | +31.24 | yes |
| E | A1 | bottom half | +31.18 | +31.18 | yes |
| E | A2 | top half | +37.16 | +37.16 | yes |
| E | A2 | bottom half | +20.02 | +20.02 | yes |
| N | A1 | top half | +14.70 | +14.70 | yes |
| N | A1 | bottom half | +13.53 | +13.54 | yes |
| N | A2 | top half | +33.44 | +33.56 | yes |
| N | A2 | bottom half | +6.35 | +6.38 | yes |

## 1. Raise effect per bet (every bet the same weight; people use the causal weights)

| data | people, all players | people, test players | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|
| E | +23.0 [+18.3, +27.9] | +18.7 [+12.0, +26.9] | +29.8 [+29.3, +30.2] | +26.8 [+23.4, +30.9] | +25.4 [+21.9, +29.9] | +25.8 [+22.6, +29.8] |
| N | +16.1 [+12.8, +19.1] | +16.7 [+11.8, +22.0] | +13.2 [+12.6, +13.7] | +15.9 [+12.5, +19.4] | +14.9 [+12.0, +17.7] | +14.3 [+11.4, +17.2] |

## 2. Raise effect per player (every player the same weight)

| data | people, all players | people, test players | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|
| E | +6.0 [+4.1, +7.6] | +5.1 [+1.8, +8.2] | +27.5 [+27.3, +27.6] | +18.8 [+18.1, +19.5] | +21.9 [+21.1, +22.7] | +22.5 [+21.8, +23.3] |
| N | +6.9 [+4.6, +9.3] | +7.6 [+3.4, +11.7] | +10.4 [+10.0, +10.7] | +6.5 [+5.8, +7.2] | +8.0 [+7.4, +8.7] | +8.4 [+7.7, +9.1] |

## 3. By habit (E uses the 50/50 mix of middle odds and safe bets, as in the red team; people = all players)

| data | group | people | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|
| E | stronger-habit half (cut +22.5) | +45.0 [+39.5, +49.4] | +31.2 [+30.9, +31.5] | +37.2 [+33.9, +41.8] | +51.3 [+48.9, +53.4] | +49.4 [+46.5, +52.0] |
| E | other half (cut +22.5) | +3.2 [+0.2, +6.1] | +31.2 [+30.7, +31.4] | +20.0 [+17.8, +23.2] | +4.0 [+2.8, +5.7] | +6.1 [+5.6, +6.6] |
| N | stronger-habit half (cut +8.3) | +40.8 [+34.4, +45.9] | +14.7 [+13.9, +15.5] | +33.6 [+26.6, +39.4] | +35.8 [+31.2, +40.2] | +34.2 [+29.2, +39.1] |
| N | other half (cut +8.3) | +0.4 [-1.7, +2.5] | +13.5 [+12.6, +14.4] | +6.4 [+5.2, +7.5] | +1.2 [+0.4, +2.1] | +1.0 [+0.9, +1.2] |

**Stronger-habit half minus other half** (positive = reacts more when the habit is strong)

| data | people | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|
| E | +41.8 [+36.1, +46.9] | +0.1 [-0.2, +0.4] | +17.1 [+14.3, +20.2] | +47.3 [+44.4, +49.6] | +43.3 [+40.4, +45.9] |
| N | +40.4 [+34.3, +45.8] | +1.2 [-0.0, +2.4] | +27.2 [+20.4, +33.4] | +34.6 [+29.5, +39.3] | +33.2 [+28.1, +38.0] |

**Extra, not pre-registered: bets where the habit is undefined** (the last 30 bets hold no loss or no win), per bet, people = all players

| data | test bets | people | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|
| E | 16,223 | +17.0 [+13.7, +20.6] | +27.5 [+27.2, +27.9] | +20.2 [+18.1, +22.9] | +21.4 [+21.2, +21.6] | +22.0 [+21.8, +22.2] |
| N | 1,991 | +9.3 [+6.9, +12.0] | +10.9 [+10.5, +11.2] | +5.9 [+5.2, +6.7] | +5.9 [+5.7, +6.1] | +6.1 [+5.9, +6.3] |

## 4. Raise effect by odds band (people = all players)

| data | band | test bets | people | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|---|
| E | long | 4,773 | +2.2 [-0.7, +5.6] | +27.2 [+26.5, +27.5] | +21.2 [+15.2, +25.1] | +19.8 [+15.2, +22.9] | +19.2 [+15.1, +21.9] |
| E | mid | 26,381 | +35.8 [+29.0, +42.5] | +29.3 [+28.9, +29.6] | +34.4 [+29.5, +39.2] | +31.4 [+26.1, +36.3] | +31.3 [+26.2, +36.4] |
| E | safe | 22,684 | +12.2 [+7.8, +17.2] | +31.0 [+30.4, +31.4] | +19.1 [+15.8, +23.0] | +19.7 [+17.0, +24.0] | +20.8 [+18.7, +24.1] |
| N | long | 461 | -2.0 [-11.0, +6.5] | +7.0 [+6.2, +7.7] | -5.3 [-6.5, -4.1] | +5.2 [+3.6, +7.0] | +5.5 [+3.8, +7.2] |
| N | mid | 6,255 | +18.1 [+14.7, +21.2] | +13.6 [+13.0, +14.1] | +17.8 [+14.2, +21.5] | +15.8 [+12.8, +18.8] | +15.1 [+12.0, +18.2] |
| N | safe | 183 | -1.5 [-19.7, +22.1] | +13.9 [+12.0, +16.1] | +5.9 [+3.6, +8.3] | +8.3 [+4.9, +12.5] | +10.1 [+6.6, +15.3] |

## 5. Fit: log loss minus A0's on the same bets (negative = fits better than a constant guess)

| data | bets | n | A0 log loss | A1 - A0 | A2 - A0 | A3 - A0 | A4 - A0 | A3 - A1 |
|---|---|---|---|---|---|---|---|---|
| E | trial bets (as the flip test) | 53,838 | 1.309 | -0.085 [-0.121, -0.055] | -0.226 [-0.273, -0.187] | -0.119 [-0.164, -0.084] | -0.123 [-0.170, -0.087] | -0.034 [-0.047, -0.022] |
| E | all labelled test bets (extra) | 53,898 | 1.309 | -0.086 [-0.121, -0.055] | -0.226 [-0.273, -0.187] | -0.119 [-0.164, -0.084] | -0.123 [-0.170, -0.087] | -0.034 [-0.046, -0.022] |
| N | trial bets (as the flip test) | 6,899 | 1.202 | -0.098 [-0.114, -0.080] | -0.253 [-0.299, -0.205] | -0.156 [-0.189, -0.123] | -0.176 [-0.209, -0.143] | -0.058 [-0.080, -0.039] |
| N | all labelled test bets (extra) | 9,725 | 1.243 | -0.075 [-0.091, -0.061] | -0.217 [-0.255, -0.179] | -0.118 [-0.145, -0.091] | -0.134 [-0.161, -0.107] | -0.042 [-0.059, -0.025] |

## Expectations (pre-registered)

| expectation | number | held? |
|---|---|---|
| 1. E: A3 stronger-habit half >= +35 and other half <= +10 | +51.3 and +4.0 | yes |
| 2. E: A3 per-player raise effect < +15 (people +5.1 test players, A1 +27.5) | +21.9 (A1 +27.5, people +5.1) | NO |
| 3. E: A3 log loss lower than A1 by >= 0.01 | -0.034 [-0.047, -0.022] | yes |
| 4. N: A3 habit gap >= 10 and smaller than A3's E gap (people: N +40.4, E +41.8) | N +34.6, E +47.3 | yes |
