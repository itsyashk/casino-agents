# The flip test at about 5 times the scale

Plan: `context/prereg-claude-scale-2026-11-16.md` (Job B). Code: `experiments/agent_reactions_scaled.py`; prompts, flip, splits and A0 to A2 are the old code. Own cache `outputs/cache/agent_reactions_scaled_llm.jsonl`; the old results are untouched.

**Reading the numbers.** Percentage points, **after a loss minus after a win** (the older reports store win minus loss, so their -23.0 is +23.0 here). Brackets are 95% ranges from 500 bootstrap repeats that resample players. **E** = real-money dice, **N** = lab roulette. In brackets after an effect: **share** = agent effect / human effect, shown where the human range excludes 0. Human = all players, weighted (`bet_trials`), on the same band mix as the sample: E equal thirds of long, middle and safe odds; N all spins. A0 = constant rates, A1 = logistic, A2 = small GRU (all fit on training players), L1 = Haiku with four chances, H1 = Haiku with one pick, L3 = Sonnet with four chances (low effort). **Every agent in a table is scored on exactly the same bets**: the '2000' set holds the bets where L1 and H1 both answered both versions; the '1000' set is the first 1,000 bets of the fixed order (balanced by band) where L3 also answered. Rows with Sonnet always come from the 1000 set.

## Sample

| data | set | bets | players | long / middle / safe |
|---|---|---|---|---|
| E | 2000 | 2001 | 280 | 667 / 667 / 667 |
| E | 1000 | 1000 | 210 | 334 / 333 / 333 |
| N | 2000 | 2000 | 639 | - |
| N | 1000 | 1000 | 449 | - |

19794 Claude answers in the new cache, 29.48 USD at list price.

## Per bet (every bet the same weight; players with many bets count more)

**2000-bet set**

| who | E raise | E stop | E lower | N raise | N stop | N lower |
|---|---|---|---|---|---|---|
| human, all players | +16.7 [+13.6, +19.7] | +0.5 [-0.7, +1.4] | -7.4 [-9.7, -5.5] | +16.1 [+12.8, +19.1] | -3.7 [-5.0, -2.2] | -6.7 [-8.7, -4.6] |
| A0 constant | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (-0.00) |
| A1 logistic | +29.2 [+28.8, +29.4] (1.74) | -0.4 [-0.5, -0.3] | -14.3 [-15.3, -13.1] (1.93) | +13.2 [+12.7, +13.8] (0.82) | +1.1 [+0.9, +1.2] (-0.30) | -5.9 [-6.1, -5.8] (0.88) |
| A2 GRU | +24.8 [+22.0, +27.5] (1.48) | -1.1 [-1.8, -0.5] | -13.6 [-15.8, -11.0] (1.83) | +15.7 [+12.1, +19.5] (0.98) | -0.0 [-0.4, +0.5] (0.00) | -6.6 [-8.4, -4.8] (0.98) |
| A3 logistic + habit | +23.6 [+20.7, +26.5] (1.41) | +0.2 [-0.1, +0.4] | -11.0 [-12.3, -9.5] (1.48) | +14.7 [+11.7, +18.0] (0.91) | +1.1 [+0.9, +1.4] (-0.31) | -6.8 [-8.2, -5.5] (1.01) |
| L1 Haiku, four chances | -0.4 [-1.1, +0.2] (-0.03) | -0.4 [-0.9, +0.3] | +2.1 [+1.6, +2.7] (-0.29) | -2.1 [-2.6, -1.4] (-0.13) | -0.4 [-0.9, +0.1] (0.11) | +4.8 [+4.3, +5.3] (-0.71) |
| H1 Haiku, one pick | +11.2 [+8.8, +14.1] (0.67) | -0.5 [-0.8, -0.1] | -0.4 [-2.6, +1.6] (0.06) | +6.7 [+4.5, +9.2] (0.41) | +0.1 [-0.4, +0.6] (-0.03) | +1.6 [-0.3, +3.2] (-0.23) |

**1000-bet set**

| who | E raise | E stop | E lower | N raise | N stop | N lower |
|---|---|---|---|---|---|---|
| human, all players | +16.7 [+13.6, +19.7] | +0.5 [-0.7, +1.4] | -7.4 [-9.7, -5.5] | +16.1 [+12.8, +19.1] | -3.7 [-5.0, -2.2] | -6.7 [-8.7, -4.6] |
| A0 constant | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (-0.00) |
| A1 logistic | +29.2 [+28.8, +29.5] (1.75) | -0.3 [-0.5, -0.2] | -14.3 [-15.4, -13.1] (1.93) | +13.4 [+12.7, +14.0] (0.84) | +1.0 [+0.9, +1.2] (-0.28) | -6.0 [-6.1, -5.8] (0.89) |
| A2 GRU | +24.5 [+21.3, +27.3] (1.47) | -1.1 [-1.8, -0.5] | -13.8 [-16.1, -10.7] (1.86) | +17.3 [+13.4, +21.3] (1.08) | -0.2 [-0.7, +0.3] (0.05) | -7.5 [-9.4, -5.5] (1.11) |
| A3 logistic + habit | +24.2 [+20.9, +27.5] (1.44) | +0.2 [-0.2, +0.5] | -11.2 [-12.7, -9.6] (1.51) | +15.1 [+12.0, +18.5] (0.94) | +1.0 [+0.7, +1.3] (-0.28) | -6.9 [-8.3, -5.5] (1.03) |
| L1 Haiku, four chances | -0.5 [-1.2, +0.2] (-0.03) | -0.1 [-0.6, +0.6] | +2.2 [+1.6, +2.8] (-0.29) | -2.1 [-2.7, -1.5] (-0.13) | -0.7 [-1.3, -0.1] (0.19) | +4.8 [+4.2, +5.5] (-0.71) |
| H1 Haiku, one pick | +12.5 [+9.8, +15.5] (0.75) | -0.6 [-0.9, -0.2] | +0.4 [-2.1, +3.0] (-0.05) | +7.0 [+4.3, +9.9] (0.44) | +0.1 [-0.4, +0.6] (-0.03) | +0.5 [-1.9, +2.9] (-0.07) |
| L3 Sonnet, four chances | +4.7 [+3.4, +6.5] (0.28) | -0.1 [-0.4, +0.1] | -1.8 [-2.9, -1.0] (0.25) | +2.2 [-0.4, +5.3] (0.14) | -0.3 [-0.6, -0.1] (0.09) | -0.5 [-2.2, +1.1] (0.07) |

## Per player (every player the same weight)

**2000-bet set**

| who | E raise | E stop | E lower | N raise | N stop | N lower |
|---|---|---|---|---|---|---|
| human, all players | +3.9 [+1.2, +6.4] | +4.8 [+1.5, +8.6] | -3.3 [-4.7, -1.9] | +6.9 [+4.6, +9.3] | -9.9 [-12.9, -6.9] | -0.7 [-2.2, +0.7] |
| A0 constant | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] |
| A1 logistic | +28.0 [+27.8, +28.3] (7.14) | -0.7 [-0.7, -0.6] (-0.14) | -12.6 [-12.9, -12.2] (3.81) | +11.0 [+10.5, +11.4] (1.59) | +1.8 [+1.7, +2.0] (-0.18) | -5.3 [-5.5, -5.2] |
| A2 GRU | +23.1 [+21.2, +24.8] (5.88) | -1.7 [-2.4, -1.1] (-0.36) | -10.1 [-11.3, -8.9] (3.07) | +8.2 [+7.0, +9.3] (1.18) | -0.7 [-1.3, -0.1] (0.07) | -2.8 [-3.5, -2.0] |
| A3 logistic + habit | +22.4 [+20.5, +24.3] (5.71) | -0.3 [-0.6, -0.1] (-0.07) | -9.4 [-10.4, -8.5] (2.87) | +9.5 [+8.4, +10.8] (1.38) | +1.4 [+1.3, +1.6] (-0.14) | -4.1 [-4.8, -3.5] |
| L1 Haiku, four chances | -0.7 [-1.4, +0.0] (-0.18) | -0.4 [-1.1, +0.3] (-0.07) | +2.4 [+1.8, +2.9] (-0.72) | -3.4 [-3.9, -2.9] (-0.49) | -1.4 [-2.0, -0.8] (0.14) | +6.1 [+5.6, +6.6] |
| H1 Haiku, one pick | +9.7 [+6.6, +12.6] (2.47) | -0.2 [-0.6, -0.0] (-0.05) | +1.8 [+0.1, +3.5] (-0.53) | +3.5 [+1.5, +5.3] (0.50) | -0.6 [-1.7, +0.3] (0.06) | +4.8 [+3.2, +6.5] |

**1000-bet set**

| who | E raise | E stop | E lower | N raise | N stop | N lower |
|---|---|---|---|---|---|---|
| human, all players | +3.9 [+1.2, +6.4] | +4.8 [+1.5, +8.6] | -3.3 [-4.7, -1.9] | +6.9 [+4.6, +9.3] | -9.9 [-12.9, -6.9] | -0.7 [-2.2, +0.7] |
| A0 constant | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] (0.00) | +0.0 [+0.0, +0.0] (-0.00) | +0.0 [+0.0, +0.0] |
| A1 logistic | +28.4 [+28.1, +28.6] (7.22) | -0.6 [-0.7, -0.5] (-0.13) | -12.7 [-13.2, -12.3] (3.87) | +11.3 [+10.8, +11.9] (1.64) | +1.7 [+1.5, +1.9] (-0.17) | -5.4 [-5.6, -5.2] |
| A2 GRU | +23.3 [+21.3, +25.3] (5.94) | -1.4 [-2.1, -0.7] (-0.30) | -11.5 [-13.0, -9.9] (3.50) | +9.8 [+8.3, +11.5] (1.42) | -0.9 [-1.5, -0.2] (0.09) | -4.0 [-5.0, -2.9] |
| A3 logistic + habit | +23.2 [+21.0, +25.5] (5.90) | -0.2 [-0.5, +0.0] (-0.05) | -10.0 [-11.1, -8.7] (3.02) | +10.0 [+8.6, +11.5] (1.45) | +1.3 [+1.1, +1.6] (-0.14) | -4.3 [-5.1, -3.6] |
| L1 Haiku, four chances | -0.5 [-1.3, +0.3] (-0.13) | -0.0 [-0.7, +0.8] (-0.00) | +2.4 [+1.7, +3.1] (-0.72) | -3.3 [-3.9, -2.8] (-0.48) | -1.3 [-2.1, -0.6] (0.14) | +5.7 [+5.1, +6.4] |
| H1 Haiku, one pick | +11.4 [+7.7, +15.0] (2.90) | -0.3 [-0.9, -0.0] (-0.07) | +2.5 [+0.1, +5.5] (-0.77) | +4.5 [+2.5, +6.4] (0.66) | -0.2 [-1.2, +0.6] (0.02) | +3.4 [+1.2, +6.0] |
| L3 Sonnet, four chances | +4.2 [+3.2, +5.3] (1.06) | +0.0 [-0.4, +0.4] (0.01) | -1.6 [-2.2, -1.0] (0.49) | -1.4 [-2.3, -0.7] (-0.21) | -0.7 [-1.1, -0.4] (0.07) | +1.7 [+1.0, +2.5] |

## By odds band (E, real money)

Raise and stop effects. People: weighted, all players. Long shots are new in this sample.

**2000-bet set**

| who | raise long | raise mid | raise safe | stop long | stop mid | stop safe |
|---|---|---|---|---|---|---|
| human, all players | +2.2 [-0.7, +5.6] | +35.8 [+29.0, +42.5] | +12.2 [+7.8, +17.2] | -1.0 [-3.1, +0.8] | -2.5 [-4.1, -1.0] | +5.1 [+3.8, +6.5] |
| A0 constant | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 logistic | +27.1 [+26.4, +27.5] | +29.3 [+28.8, +29.7] | +31.1 [+30.5, +31.5] | +0.3 [+0.2, +0.4] | -0.4 [-0.6, -0.3] | -0.9 [-1.2, -0.7] |
| A2 GRU | +20.4 [+14.5, +24.5] | +34.9 [+29.7, +40.0] | +19.2 [+16.0, +23.3] | -4.8 [-6.3, -4.0] | -1.5 [-2.3, -0.7] | +3.0 [+2.4, +3.7] |
| A3 logistic + habit | +19.8 [+15.0, +23.1] | +32.9 [+27.6, +38.3] | +18.0 [+14.3, +23.8] | +0.9 [+0.7, +1.2] | -0.5 [-1.0, -0.1] | +0.2 [-0.5, +0.7] |
| L1 Haiku, four chances | -1.6 [-2.5, -0.9] | +1.6 [+0.2, +3.1] | -1.3 [-2.0, -0.5] | -3.9 [-5.2, -2.1] | +0.6 [+0.1, +1.0] | +2.2 [+1.4, +2.8] |
| H1 Haiku, one pick | +4.5 [+2.2, +7.6] | +22.2 [+16.4, +27.9] | +7.0 [+4.0, +11.1] | -1.5 [-2.3, -0.2] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |

**1000-bet set**

| who | raise long | raise mid | raise safe | stop long | stop mid | stop safe |
|---|---|---|---|---|---|---|
| human, all players | +2.2 [-0.7, +5.6] | +35.8 [+29.0, +42.5] | +12.2 [+7.8, +17.2] | -1.0 [-3.1, +0.8] | -2.5 [-4.1, -1.0] | +5.1 [+3.8, +6.5] |
| A0 constant | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 logistic | +27.2 [+26.6, +27.6] | +29.3 [+28.9, +29.7] | +31.2 [+30.5, +31.6] | +0.3 [+0.2, +0.4] | -0.4 [-0.6, -0.3] | -0.9 [-1.3, -0.6] |
| A2 GRU | +20.3 [+14.5, +23.7] | +34.1 [+28.5, +40.1] | +19.2 [+15.6, +23.5] | -4.9 [-6.8, -4.0] | -1.2 [-2.2, -0.3] | +3.0 [+2.4, +3.9] |
| A3 logistic + habit | +19.5 [+14.5, +22.7] | +33.2 [+27.6, +38.7] | +19.9 [+15.6, +26.2] | +1.1 [+0.8, +1.4] | -0.6 [-1.1, -0.1] | +0.1 [-0.7, +0.6] |
| L1 Haiku, four chances | -1.5 [-2.1, -0.7] | +1.4 [-0.1, +3.1] | -1.6 [-2.4, -0.5] | -4.2 [-5.1, -2.6] | +1.3 [+0.4, +2.1] | +2.7 [+1.8, +3.4] |
| H1 Haiku, one pick | +3.6 [+1.3, +7.5] | +23.4 [+17.5, +29.9] | +10.5 [+6.8, +16.3] | -1.8 [-2.8, -0.5] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| L3 Sonnet, four chances | +3.8 [+2.3, +4.7] | +10.0 [+6.9, +14.9] | +0.4 [-1.0, +2.5] | -1.6 [-2.2, -1.1] | -0.1 [-0.5, +0.4] | +1.3 [+1.0, +1.7] |

## By habit strength (stronger half vs other half)

Strength of one bet = in the history the agent is shown (the last 30 bets before the latest, plus the latest stake): raise rate after a loss minus raise rate after a win, in points. Bets are split at the median strength of the set (per data set); people use the same cut. Stronger half = strength above the cut. Raise effect; E on the band mix. 'Stronger minus other' is the difference of the two halves (positive = reacts more when the history shows the habit).

**2000-bet set**

| who | E stronger | E other | E stronger minus other | N stronger | N other | N stronger minus other |
|---|---|---|---|---|---|---|
| human, all players | +31.8 [+27.5, +35.6] | +1.7 [-0.6, +3.9] | +30.1 [+25.5, +34.0] | +39.9 [+33.6, +45.0] | +0.3 [-1.8, +2.6] | +39.6 [+33.4, +45.0] |
| A0 constant | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 logistic | +30.1 [+29.8, +30.4] | +30.1 [+29.8, +30.3] | -0.0 [-0.3, +0.4] | +14.8 [+14.0, +15.6] | +13.7 [+12.8, +14.6] | +1.1 [-0.1, +2.3] |
| A2 GRU | +32.9 [+29.4, +35.2] | +19.4 [+16.7, +22.4] | +13.5 [+10.4, +15.6] | +33.1 [+26.1, +39.4] | +6.4 [+5.1, +7.8] | +26.7 [+19.6, +33.0] |
| A3 logistic + habit | +44.3 [+42.1, +46.8] | +4.1 [+2.6, +5.9] | +40.1 [+37.4, +43.4] | +35.7 [+30.7, +40.5] | +1.0 [-0.2, +2.1] | +34.7 [+29.3, +39.6] |
| L1 Haiku, four chances | +0.9 [-0.4, +2.0] | -1.4 [-2.2, -0.6] | +2.3 [+0.7, +3.6] | -0.4 [-1.5, +1.0] | -2.0 [-2.5, -1.5] | +1.6 [+0.3, +3.0] |
| H1 Haiku, one pick | +21.3 [+17.4, +26.2] | +4.8 [+2.6, +7.8] | +16.4 [+11.2, +21.8] | +16.1 [+11.4, +21.2] | +0.6 [-0.5, +1.5] | +15.5 [+10.7, +20.6] |

**1000-bet set**

| who | E stronger | E other | E stronger minus other | N stronger | N other | N stronger minus other |
|---|---|---|---|---|---|---|
| human, all players | +32.2 [+28.0, +36.0] | +2.0 [-0.4, +4.2] | +30.2 [+25.5, +34.2] | +41.0 [+34.6, +46.1] | +0.3 [-1.8, +2.5] | +40.7 [+34.6, +46.2] |
| A0 constant | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 logistic | +30.1 [+29.8, +30.5] | +30.2 [+29.7, +30.4] | -0.1 [-0.4, +0.5] | +15.0 [+14.0, +15.9] | +14.1 [+13.1, +14.9] | +1.0 [-0.3, +2.3] |
| A2 GRU | +33.5 [+29.6, +36.6] | +18.9 [+15.8, +22.6] | +14.6 [+10.3, +17.5] | +36.8 [+29.3, +43.9] | +7.6 [+6.0, +9.4] | +29.2 [+21.5, +36.1] |
| A3 logistic + habit | +46.0 [+43.9, +49.6] | +5.0 [+3.3, +7.2] | +41.0 [+37.9, +45.3] | +37.2 [+32.4, +42.5] | +1.2 [-0.2, +2.4] | +36.1 [+30.9, +41.3] |
| L1 Haiku, four chances | +0.9 [-1.1, +2.2] | -1.6 [-2.2, -0.6] | +2.4 [+0.2, +3.9] | -0.6 [-2.0, +0.8] | -2.1 [-2.7, -1.5] | +1.5 [-0.1, +3.2] |
| H1 Haiku, one pick | +25.9 [+20.5, +33.4] | +6.1 [+2.8, +10.2] | +19.7 [+12.8, +28.4] | +16.4 [+10.5, +22.7] | +1.4 [-0.2, +3.0] | +15.0 [+8.4, +21.6] |
| L3 Sonnet, four chances | +8.7 [+6.0, +11.6] | +0.2 [-0.6, +1.0] | +8.6 [+5.6, +11.6] | +10.2 [+3.1, +17.5] | -1.5 [-2.2, -0.9] | +11.6 [+4.6, +19.0] |

## Fit minus A0 (same bets)

Log loss of the agent minus log loss of A0 (constant rates) on the same bets, with a player-bootstrap range. Negative = fits better than constant rates. The chances of the language models are floored at 1% as in the main report. H1 gives one pick (a 0 or 100 chance), so only the floor shows: no fit is reported for it. 'Wrong result' = the agent's chances for the opposite result, scored on the real outcome; it is worse than the real one only if the agent uses the result.

**2000-bet set**

| data | agent | bets | log loss | fit minus A0 [95%] | wrong result minus real [95%] |
|---|---|---|---|---|---|
| E | A1 logistic | 2001 | 1.200 | -0.099 [-0.133, -0.065] | +0.196 [+0.127, +0.265] |
| E | A2 GRU | 2001 | 1.070 | -0.229 [-0.278, -0.189] | +0.328 [+0.234, +0.429] |
| E | A3 logistic + habit | 2001 | 1.172 | -0.127 [-0.166, -0.092] | +0.270 [+0.202, +0.360] |
| E | L1 Haiku, four chances | 2001 | 1.316 | +0.017 [-0.038, +0.063] | +0.021 [+0.003, +0.042] |
| N | A1 logistic | 2000 | 1.118 | -0.090 [-0.113, -0.066] | +0.081 [+0.047, +0.110] |
| N | A2 GRU | 2000 | 0.952 | -0.256 [-0.312, -0.197] | +0.300 [+0.189, +0.408] |
| N | A3 logistic + habit | 2000 | 1.058 | -0.150 [-0.192, -0.105] | +0.224 [+0.131, +0.318] |
| N | L1 Haiku, four chances | 2000 | 1.178 | -0.031 [-0.060, -0.004] | +0.025 [+0.006, +0.048] |

**1000-bet set**

| data | agent | bets | log loss | fit minus A0 [95%] | wrong result minus real [95%] |
|---|---|---|---|---|---|
| E | A1 logistic | 1000 | 1.202 | -0.117 [-0.155, -0.078] | +0.209 [+0.129, +0.288] |
| E | A2 GRU | 1000 | 1.058 | -0.262 [-0.325, -0.220] | +0.327 [+0.229, +0.427] |
| E | A3 logistic + habit | 1000 | 1.176 | -0.143 [-0.187, -0.108] | +0.282 [+0.203, +0.373] |
| E | L1 Haiku, four chances | 1000 | 1.329 | +0.010 [-0.049, +0.055] | +0.021 [-0.006, +0.051] |
| E | L3 Sonnet, four chances | 1000 | 1.107 | -0.212 [-0.256, -0.176] | +0.120 [+0.077, +0.190] |
| N | A1 logistic | 1000 | 1.099 | -0.108 [-0.136, -0.078] | +0.097 [+0.061, +0.135] |
| N | A2 GRU | 1000 | 0.941 | -0.266 [-0.329, -0.195] | +0.326 [+0.206, +0.450] |
| N | A3 logistic + habit | 1000 | 1.037 | -0.171 [-0.226, -0.119] | +0.248 [+0.155, +0.358] |
| N | L1 Haiku, four chances | 1000 | 1.183 | -0.025 [-0.057, +0.007] | +0.031 [+0.004, +0.058] |
| N | L3 Sonnet, four chances | 1000 | 1.046 | -0.161 [-0.210, -0.106] | +0.132 [+0.052, +0.232] |

## Old against new

Old numbers are from `agent_reactions.md` / `agent_reactions_redteam.md` (400 bets per data set, Sonnet 100, H1 200; real money had no long shots), signs flipped to loss minus win. **New, same bets** = the new answers on exactly the old bets (they sit inside the new sample; same prompts, a fresh draw from the model). **New, full sample** = the headline table above. For E the old target was the 50/50 mix of middle and safe odds, the new full-sample target is thirds including long shots, so those two columns are not the same thing. L2 (20 examples) was not rerun. Sonnet's old 100 bets are not all inside the new 1,000, so for L3 only old against the new full sample is shown.

| agent | data | option | old | new, same bets | new, full sample |
|---|---|---|---|---|---|
| L1 Haiku, four chances | E | raise | +1.1 [-0.1, +2.5] | -0.1 [-1.2, +1.1] | -0.4 [-1.1, +0.2] |
| L1 Haiku, four chances | E | stop | +1.2 [+0.6, +1.8] | +1.5 [+0.8, +2.1] | -0.4 [-0.9, +0.3] |
| L1 Haiku, four chances | E | lower | +2.3 [+0.9, +3.5] | +2.2 [+1.2, +3.0] | +2.1 [+1.6, +2.7] |
| L1 Haiku, four chances | E | stop, mid | +0.4 [-0.5, +1.5] | +0.8 [-0.2, +1.8] | +0.6 [+0.1, +1.0] |
| L1 Haiku, four chances | E | stop, safe | +2.1 [+1.0, +3.0] | +2.3 [+1.2, +3.1] | +2.2 [+1.4, +2.8] |
| L1 Haiku, four chances | N | raise | -2.5 [-3.3, -1.8] | -1.8 [-2.6, -1.1] | -2.1 [-2.6, -1.4] |
| L1 Haiku, four chances | N | stop | -0.6 [-1.5, +0.3] | -1.2 [-2.1, -0.2] | -0.4 [-0.9, +0.1] |
| L1 Haiku, four chances | N | lower | +4.2 [+3.2, +5.3] | +4.4 [+3.6, +5.3] | +4.8 [+4.3, +5.3] |
| H1 Haiku, one pick | E | raise | +18.5 [+13.5, +23.9] | +17.0 [+11.4, +22.6] | +11.2 [+8.8, +14.1] |
| H1 Haiku, one pick | E | stop | -0.0 [-0.0, -0.0] | +0.0 [+0.0, +0.0] | -0.5 [-0.8, -0.1] |
| H1 Haiku, one pick | E | lower | -1.5 [-7.1, +3.0] | -0.5 [-5.5, +4.1] | -0.4 [-2.6, +1.6] |
| H1 Haiku, one pick | N | raise | +5.5 [+1.8, +9.4] | +7.0 [+2.9, +11.3] | +6.7 [+4.5, +9.2] |
| H1 Haiku, one pick | N | stop | -0.5 [-2.1, +1.0] | +1.0 [-1.0, +3.0] | +0.1 [-0.4, +0.6] |
| H1 Haiku, one pick | N | lower | +1.0 [-2.5, +4.6] | -0.5 [-4.1, +3.0] | +1.6 [-0.3, +3.2] |
| L3 Sonnet, four chances | E | raise | +5.5 [+2.4, +8.7] | - | +4.7 [+3.4, +6.5] |
| L3 Sonnet, four chances | E | stop | +0.5 [-0.3, +1.1] | - | -0.1 [-0.4, +0.1] |
| L3 Sonnet, four chances | E | lower | -3.9 [-7.4, -0.9] | - | -1.8 [-2.9, -1.0] |
| L3 Sonnet, four chances | N | raise | +2.5 [-0.5, +6.4] | - | +2.2 [-0.4, +5.3] |
| L3 Sonnet, four chances | N | stop | -0.5 [-1.2, +0.3] | - | -0.3 [-0.6, -0.1] |
| L3 Sonnet, four chances | N | lower | +0.6 [-1.8, +2.6] | - | -0.5 [-2.2, +1.1] |

## Expectations (from the plan)

- B1. Haiku four-chance (L1) is muted in real money: share of the human per-bet raise effect under 0.3: **right** (share -0.03 [-0.06, 0.01], effect -0.4 [-1.1, +0.2] against people +16.7)
- B2. On long shots people show about +2 and every agent except A1 is within 5 points of that: **wrong** (people (all players, band long) +2.2; A0 +0.0, A2 +20.4, L1 -1.6, H1 +4.5, L3 +3.8; A1 +27.1)
- B3. Sonnet's per-bet raise share in real money stays between 0.1 and 0.5: **right** (share 0.28 [0.20, 0.41], effect +4.7 [+3.4, +6.5])
- B4. Sonnet's stronger-habit-half raise effect in real money stays under +15 (people +45.0): **right** (Sonnet +8.7; people +32.2 on this cut)
- B5. On the same bets, A2 fits better than Sonnet in real money (lower log loss): **right** (E, 1000 set: A2 1.058, Sonnet 1.107 (minus A0: A2 -0.262 [-0.325, -0.220], Sonnet -0.212 [-0.256, -0.176]))

## Notes and limits

- Fresh draws: the Haiku and Sonnet answers are new calls, so 'new, same bets' also shows how much one model's answer moves between runs.
- LLM flips are one pair (won / lost) per bet. Many players have only a few bets in the sample; per-player rows weight each player once.
- Human ranges and agent ranges come from separate bootstraps, so a share's range is wider than a paired one would be.
- The Sonnet set is smaller than the Haiku set; ranges are wider. Anything that compares Sonnet to another agent uses the 1000 set.
- Deviations: (1) The Job B stop was lowered from 37 to 33 USD (Job A needed more than planned, see the plan's addendum); it was not reached. (2) At most 2 calls at once instead of 3, and a wait while free commit memory was under 2000 MB, at the coordinator's request. (3) B2 is judged on all of A0, A2, L1, H1 and L3 as the plan says; it fails only because of A2 (about +20 at long odds), the other four are within 5 points of the human value.
(4) A3 (A1 plus the player's habit and habit times result, from memory_baseline.py, fit on training players) was added after the run and was not in the plan. It is a fitted model, so it needs no Claude calls.
- Nothing here uses the player ids or raw rows; aggregates only.
