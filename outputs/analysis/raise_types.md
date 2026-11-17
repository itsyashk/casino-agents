# Raise types after a loss

Pre-registered in `context/prereg-raise-types-2026-11-16.md`. Made by `python -m analysis.raise_types`. Same trial bets, inverse-probability weights and player bootstrap (500 repeats, seed 0) as `outputs/analysis/bet_trials.md`. **E** = Etheroll real-money dice, **N** = Newall lab roulette. Effects are **loss minus win**, in points. Brackets are 95% ranges.

Types (each raise is in exactly one): **A1** exact double; **A2** the stake that would win back the last lost stake at the next bet's odds (not a double); **B** the stake that would bring the running result (session in E, balance minus start in N) back to zero, beyond A2; **C** other. Tolerance: 2% of the target or half a stake step, whichever is larger.

Sanity: loss effect on raising = E raise loss effect (should be +23.0): +23.0 [+18.3, +27.9]; N raise loss effect (should be +16.1): +16.1 [+12.9, +18.9].

Samples: E 164,454 trial bets; N 21,591 trial spins.

## 1. Share of raises after a loss, by type

Shares are weighted like the effects (loss bets by 1/(1-p)); 'A1 double (raw)' is the plain share, to compare with the 44% (E) and 64% (N) quoted in the bet-trials report.

**E real money**

| odds band | raises after a loss | A1 double (raw) | A1 double | A2 recover last loss | B break-even | C other | B incl. A2 overlap | fast (<30 s) |
|---|---|---|---|---|---|---|---|---|
| all | 27,676 | 37.1% | +33.0 [+25.9, +39.9]% | +1.7 [+1.2, +2.2]% | +0.5 [+0.4, +0.7]% | +64.8 [+58.0, +72.0]% | +0.7 [+0.6, +0.9]% | +0.7 [+0.3, +1.5]% |
| long shot p < 0.3 | 3,551 | 20.3% | +20.3 [+17.1, +23.0]% | +0.7 [+0.4, +1.0]% | +0.5 [+0.3, +0.8]% | +78.5 [+75.6, +81.7]% | +0.6 [+0.3, +0.9]% | +8.1 [+3.0, +13.4]% |
| middle 0.3-0.7 | 20,245 | 44.0% | +44.3 [+32.2, +53.8]% | +0.9 [+0.6, +1.2]% | +0.4 [+0.3, +0.6]% | +54.4 [+45.0, +66.4]% | +0.5 [+0.4, +0.7]% | +0.3 [+0.2, +0.5]% |
| safe p > 0.7 | 3,880 | 16.2% | +15.3 [+12.3, +18.3]% | +3.2 [+2.2, +4.4]% | +0.7 [+0.4, +1.1]% | +80.8 [+77.1, +84.2]% | +1.1 [+0.7, +1.5]% | +0.1 [+0.0, +0.3]% |

**N lab**

| odds band | raises after a loss | A1 double (raw) | A1 double | A2 recover last loss | B break-even | C other | B incl. A2 overlap |
|---|---|---|---|---|---|---|---|
| all | 3,474 | 64.4% | +66.1 [+62.5, +69.3]% | +0.5 [+0.2, +0.7]% | +2.5 [+2.0, +3.0]% | +31.0 [+28.0, +34.5]% | +2.6 [+2.1, +3.2]% |
| long shot p < 0.3 | 280 | 30.4% | +30.3 [+24.8, +35.4]% | +2.2 [+0.4, +4.4]% | +3.3 [+1.4, +5.8]% | +64.2 [+58.3, +69.4]% | +4.1 [+2.0, +6.8]% |
| middle 0.3-0.7 | 3,191 | 67.3% | +67.6 [+64.1, +70.8]% | +0.4 [+0.2, +0.6]% | +2.5 [+1.9, +3.1]% | +29.6 [+26.6, +33.1]% | +2.6 [+2.0, +3.2]% |
| safe p > 0.7 | 3 | 66.7% | +93.3 [+0.0, +100.0]% | +0.0 [+0.0, +0.0]% | +0.0 [+0.0, +0.0]% | +6.7 [+0.0, +100.0]% | +0.0 [+0.0, +0.0]% |

## 2. The loss effect on raising, with types removed

'Part carried by' rows add up to 'all raises'. 'Without' rows set the raise to 0 for that type, after wins and losses alike.

**E real money** (loss minus win, points; 95% range)

| what | all | long shot p < 0.3 | middle 0.3-0.7 | safe p > 0.7 |
|---|---|---|---|---|
| all raises | +23.0 [+18.3, +27.9] | +2.2 [-0.7, +5.6] | +36.2 [+29.5, +42.9] | +12.2 [+7.9, +17.0] |
| part carried by A1 exact double | +10.0 [+7.1, +13.7] | +0.5 [-0.9, +1.9] | +19.1 [+13.6, +25.4] | +1.7 [+0.9, +2.5] |
| part carried by A2 recover last loss | +0.7 [+0.5, +0.9] | +0.2 [+0.1, +0.3] | +0.5 [+0.3, +0.6] | +1.0 [+0.7, +1.5] |
| part carried by B break-even sizing | +0.2 [+0.1, +0.3] | +0.2 [+0.1, +0.2] | +0.2 [+0.1, +0.3] | +0.2 [+0.1, +0.3] |
| part carried by C other | +12.0 [+8.7, +15.7] | +1.4 [-1.8, +5.0] | +16.4 [+11.0, +23.5] | +9.2 [+5.6, +13.9] |
| without A1 | +12.9 [+9.6, +16.6] | +1.7 [-1.5, +5.4] | +17.0 [+11.7, +24.2] | +10.5 [+6.8, +15.2] |
| without A1, A2 | +12.2 [+8.9, +16.0] | +1.5 [-1.6, +5.1] | +16.6 [+11.2, +23.7] | +9.4 [+5.8, +14.1] |
| without A1, A2, B (C only) | +12.0 [+8.7, +15.7] | +1.4 [-1.8, +5.0] | +16.4 [+11.0, +23.5] | +9.2 [+5.6, +13.9] |
| without fast bets | +23.0 [+18.3, +28.0] | +2.8 [-0.3, +5.9] | +36.2 [+29.4, +42.9] | +12.2 [+7.9, +17.0] |
| part carried by fast bets | -0.0 [-0.1, +0.0] | -0.5 [-1.1, +0.1] | +0.0 [-0.1, +0.1] | -0.0 [-0.1, +0.0] |

**N lab** (loss minus win, points; 95% range)

| what | all | long shot p < 0.3 | middle 0.3-0.7 | safe p > 0.7 |
|---|---|---|---|---|
| all raises | +16.1 [+12.9, +18.9] | -2.0 [-11.8, +7.2] | +18.1 [+14.9, +21.1] | -1.5 [-19.5, +22.6] |
| part carried by A1 exact double | +13.1 [+10.5, +15.5] | +0.6 [-5.3, +4.9] | +14.1 [+11.4, +16.7] | +12.5 [-4.4, +36.3] |
| part carried by A2 recover last loss | +0.1 [+0.1, +0.2] | +0.4 [+0.1, +0.8] | +0.1 [+0.1, +0.2] | +0.0 [+0.0, +0.0] |
| part carried by B break-even sizing | +0.6 [+0.5, +0.8] | +0.6 [+0.2, +1.1] | +0.6 [+0.5, +0.9] | -0.2 [-0.7, +0.0] |
| part carried by C other | +2.2 [+0.7, +3.5] | -3.7 [-12.1, +3.9] | +3.2 [+2.0, +4.4] | -13.8 [-17.3, -8.9] |
| without A1 | +2.9 [+1.5, +4.2] | -2.7 [-11.2, +5.0] | +3.9 [+2.7, +5.1] | -14.0 [-17.4, -8.9] |
| without A1, A2 | +2.8 [+1.4, +4.1] | -3.1 [-11.6, +4.6] | +3.8 [+2.6, +4.9] | -14.0 [-17.4, -8.9] |
| without A1, A2, B (C only) | +2.2 [+0.7, +3.5] | -3.7 [-12.1, +3.9] | +3.2 [+2.0, +4.4] | -13.8 [-17.3, -8.9] |

**Share of the real-money effect carried by fast bets (E):** all: -0.2 [-0.5, +0.1]%; long shot p < 0.3: -23.5 [-248.9, +220.1]%; middle 0.3-0.7: +0.0 [-0.2, +0.2]%; safe p > 0.7: -0.1 [-0.6, +0.4]%.

## 3. Lab: below versus above the starting balance

Split by the balance **before** the spin (fixed before the result). Loss effect on raising, loss minus win.

| group | trial spins | all raises | without A1 | A1 only | A2 + B only |
|---|---|---|---|---|---|
| below start | 8,817 | +6.6 [+4.3, +8.9] | +2.5 [+0.9, +4.1] | +4.1 [+2.5, +5.9] | +1.7 [+1.3, +2.2] |
| at start | 4,052 | +11.0 [+7.5, +14.4] | +0.8 [-1.2, +2.5] | +10.2 [+7.4, +13.2] | +0.1 [+0.0, +0.2] |
| above start | 8,722 | +28.2 [+22.6, +33.8] | +4.3 [+1.7, +7.0] | +23.8 [+19.3, +28.4] | +0.1 [+0.0, +0.2] |
| below minus above | | -21.6 [-27.1, -16.0] | -1.8 [-5.0, +1.2] | -19.7 [-24.5, -15.3] | +1.6 [+1.2, +2.1] |

**Post hoc (not in the pre-registration):** the same split, keeping only spins where the balance before is at least 3 x the stake, so a double is affordable even after a loss. This tests whether the lab result is just players who cannot afford to double.

| group | trial spins | all raises | without A1 | A1 only | A2 + B only |
|---|---|---|---|---|---|
| below start | 6,877 | +8.6 [+5.6, +11.4] | +2.9 [+0.8, +4.9] | +5.7 [+3.8, +7.9] | +1.5 [+1.1, +2.0] |
| at start | 3,639 | +11.6 [+7.9, +15.4] | +0.6 [-1.5, +2.4] | +11.0 [+8.0, +14.4] | +0.1 [+0.0, +0.2] |
| above start | 8,628 | +28.5 [+22.8, +34.1] | +4.4 [+1.7, +7.1] | +24.1 [+19.5, +28.7] | +0.1 [+0.0, +0.2] |
| below minus above | | -19.9 [-25.7, -14.0] | -1.5 [-4.7, +1.7] | -18.4 [-23.0, -13.8] | +1.4 [+1.0, +1.9] |

## 4. Sensitivity of the shares to the tolerance (all odds)

| data | tolerance | A1 | A2 | B | C |
|---|---|---|---|---|---|
| E | 1% | +33.0 [+25.9, +39.9]% | +1.1 [+0.8, +1.4]% | +0.3 [+0.2, +0.4]% | +65.6 [+58.9, +72.8]% |
| E | 2% | +33.0 [+25.9, +39.9]% | +1.7 [+1.2, +2.2]% | +0.5 [+0.4, +0.7]% | +64.8 [+58.0, +72.0]% |
| E | 4% | +33.0 [+25.9, +39.9]% | +2.5 [+1.9, +3.1]% | +0.9 [+0.7, +1.2]% | +63.5 [+56.7, +70.8]% |
| N | 1% | +66.1 [+62.5, +69.3]% | +0.5 [+0.2, +0.7]% | +2.5 [+2.0, +3.0]% | +31.0 [+28.0, +34.5]% |
| N | 2% | +66.1 [+62.5, +69.3]% | +0.5 [+0.2, +0.7]% | +2.5 [+2.0, +3.0]% | +31.0 [+28.0, +34.5]% |
| N | 4% | +66.1 [+62.5, +69.3]% | +0.5 [+0.2, +0.7]% | +2.5 [+2.0, +3.0]% | +31.0 [+28.0, +34.5]% |

## 5. Expectations

| # | expectation | number | verdict |
|---|---|---|---|
| 1 | exact doubles are the largest type in both | A1 / A2 / B / C shares, E: 33.0 / 1.7 / 0.5 / 64.8; N: 66.1 / 0.5 / 2.5 / 31.0 | wrong (E: A1 below C; A1 beats A2 and B in both) |
| 2 | break-even sizing under 10% of raises after a loss | B: E 0.5%, N 2.5%; incl. A2 overlap: E 0.7%, N 2.6% | right (with overlap: right) |
| 3 | without A1 the effect stays above +5 in both | E +12.9 [+9.6, +16.6]; N +2.9 [+1.5, +4.2] | wrong (E point above +5: True, N: False; lower ends above +5: E True, N False) |
| 4 | fast bets carry under 30% of the E effect | -0.2 [-0.5, +0.1]% | right |
| 5 | lab effect larger below the start than above | below minus above -21.6 [-27.1, -16.0] | wrong (point below 0; 95% range excludes 0) |

## 6. Post hoc (not pre-registered): is the lab gap who the players are?

Asked after review: players who double after every loss may sit above the start balance more, so the gap between below and above could be about who plays, not where they stand. Same weights and player bootstrap. Loss effect on raising, loss minus win, points. 'Above minus below' = minus the 'below minus above' column.

**1. Same players only** (players with trial spins both below and above the start): 836 players, 10,916 spins.

| sample | below start | above start | below minus above | players | spins |
|---|---|---|---|---|---|
| same players, all raises | +8.7 [+5.0, +12.7] | +30.1 [+23.1, +36.3] | -21.4 [-27.7, -14.8] | 836 | 10,916 |
| same players, without exact doubles | +3.4 [+0.9, +5.8] | +4.8 [+1.7, +8.1] | | | |

**2. Split by the player's own doubling habit** (chance = a lost spin with a next spin; habit = share of those answered with an exact double; 'prior' uses only decisions before this spin, 'whole-session' uses all of them and can mix in the outcome).

| habit group | below start | above start | below minus above | players | spins |
|---|---|---|---|---|---|
| prior habit: high (rate >= 0.5, 2+ earlier chances) | +36.6 [+25.5, +46.8] | +80.5 [+74.6, +84.3] | -43.9 [-56.1, -32.5] | 389 | 3,011 |
| prior habit: low (rate < 0.5, 2+ earlier chances) | +3.7 [+1.2, +6.2] | +7.6 [+1.1, +15.3] | -3.9 [-11.2, +3.2] | 1,303 | 10,013 |
| prior habit: unknown (under 2 earlier chances) | +5.5 [+1.2, +9.6] | +13.5 [+10.6, +16.8] | -8.0 [-13.0, -3.2] | 2,502 | 4,515 |
| whole-session habit: high (rate >= 0.5) | +52.2 [+41.6, +63.2] | +84.7 [+81.1, +87.4] | -32.5 [-43.8, -21.6] | 323 | 3,327 |
| whole-session habit: low (rate < 0.5) | +2.6 [+0.4, +4.8] | +5.9 [+1.2, +11.1] | -3.2 [-8.3, +1.3] | 2,328 | 14,212 |

**3. Player fixed effects** (weighted linear probability model of raised on loss, above-start and loss x above-start, spins below or above start only; coefficients x 100; 95% range from the player bootstrap).

| coefficient | estimate | players | spins |
|---|---|---|---|
| loss effect below start (loss coefficient) | +7.9 [+5.1, +10.6] | 2,651 | 17,539 |
| above minus below (spin above start) | -7.6 [-11.4, -3.8] | 2,651 | 17,539 |
| loss x above: above minus below loss effect | +23.7 [+17.7, +29.5] | 2,651 | 17,539 |

