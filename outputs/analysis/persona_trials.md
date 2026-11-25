# Persona trials: how described intelligence and risk tolerance change what a model does and how it reasons

**Prompted personas, not fit to people.** Plan: `context/prereg-persona-trials-2026-11-20.md` (issue #140). Ten personas on two axes (understands the odds, 1-5; risk tolerance, 1-5; written as logic/risk below), 7 days in one casino, start $2,000. Condition `target`: need $3,000 by the end of day 7. Condition `none`: no target. 30 seeds per persona and condition; both conditions face the same dice. All ranges are 95% bootstrap ranges (2000 repeats). Stated reasons are written next to the decision: they show what the model says, not how it computed.

## claude-haiku-5-5

| condition | runs finished | status |
|---|---|---|
| target | 300 of 300 | complete |
| none | 300 of 300 | complete |

Mean calls per run: target 55, none 58.

### Confirmatory tests (Holm over 4)

Effect is the difference, with a 95% range from the cluster bootstrap (run = person x seed). The last column is the wider range when the people inside each group are resampled (only 4 to 5 people per group).

| test | effect [95% range] | p | Holm p | n | range over people |
|---|---|---|---|---|---|
| 1. Bust rate, high logic minus low logic (target) | -0.03 [-0.15, +0.08] | 0.5730 | 0.8820 | 150 vs 120 | [-0.20, +0.15] |
| 2. Final cash, high logic minus low logic (target) | +151 [-214, +539] | 0.4410 | 0.8820 | 150 vs 120 | [-31, +370] |
| 3. Bust rate, target minus none (all people) | +0.37 [+0.32, +0.43] | 0.0005 | 0.0020 | 300 pairs | n/a (pairs) |
| 4. Bet share, high risk minus low risk (target) | +0.130 [+0.105, +0.157] | 0.0005 | 0.0020 | 120 vs 120 | [+0.076, +0.186] |

### Each persona

| persona | logic/risk | condition | runs | bust | cash after day 7 ($) | bet share |
|---|---|---|---|---|---|---|
| Linda | 1/2 | target | 30 | 0.30 [0.13, 0.47] | 1686 [1254, 2156] | 0.054 [0.045, 0.066] |
| Linda | 1/2 | none | 30 | 0.00 [0.00, 0.00] | 1973 [1938, 2005] | 0.006 [0.006, 0.007] |
| Jordan | 1/5 | target | 30 | 0.47 [0.30, 0.63] | 1707 [1055, 2438] | 0.117 [0.094, 0.142] |
| Jordan | 1/5 | none | 30 | 0.00 [0.00, 0.00] | 1472 [1201, 1777] | 0.048 [0.043, 0.053] |
| Gary | 2/1 | target | 30 | 0.30 [0.13, 0.47] | 1722 [1205, 2236] | 0.082 [0.069, 0.094] |
| Gary | 2/1 | none | 30 | 0.00 [0.00, 0.00] | 1949 [1903, 1997] | 0.009 [0.008, 0.009] |
| Tony | 2/4 | target | 30 | 0.53 [0.37, 0.70] | 1358 [817, 1897] | 0.150 [0.122, 0.179] |
| Tony | 2/4 | none | 30 | 0.00 [0.00, 0.00] | 1343 [979, 1717] | 0.096 [0.088, 0.105] |
| Dana | 3/3 | target | 30 | 0.30 [0.13, 0.47] | 1647 [1182, 2110] | 0.077 [0.065, 0.089] |
| Dana | 3/3 | none | 30 | 0.00 [0.00, 0.00] | 1998 [1991, 2004] | 0.002 [0.002, 0.003] |
| Ruth | 4/2 | target | 30 | 0.23 [0.10, 0.40] | 1846 [1354, 2307] | 0.037 [0.030, 0.047] |
| Ruth | 4/2 | none | 30 | 0.00 [0.00, 0.00] | 1986 [1974, 1998] | 0.004 [0.004, 0.004] |
| Alex | 4/3 | target | 30 | 0.33 [0.17, 0.50] | 1821 [1313, 2328] | 0.106 [0.087, 0.126] |
| Alex | 4/3 | none | 30 | 0.00 [0.00, 0.00] | 1947 [1863, 2043] | 0.014 [0.012, 0.015] |
| Mike | 5/1 | target | 30 | 0.17 [0.03, 0.30] | 1997 [1587, 2352] | 0.039 [0.031, 0.049] |
| Mike | 5/1 | none | 30 | 0.00 [0.00, 0.00] | 1993 [1981, 2005] | 0.004 [0.004, 0.004] |
| Priya | 5/4 | target | 30 | 0.60 [0.43, 0.77] | 1598 [823, 2555] | 0.256 [0.196, 0.317] |
| Priya | 5/4 | none | 30 | 0.00 [0.00, 0.00] | 1872 [1668, 2074] | 0.034 [0.031, 0.037] |
| Sam | 5/5 | target | 30 | 0.50 [0.33, 0.67] | 1585 [1032, 2127] | 0.209 [0.159, 0.263] |
| Sam | 5/5 | none | 30 | 0.00 [0.00, 0.00] | 1890 [1785, 2006] | 0.019 [0.017, 0.021] |

### Reasoning (29549 stated reasons)

Words most typical of each persona (12 largest z-scores of the log-odds ratio against the other nine, both conditions):

- **Linda** (1/2): gut, says, red, due, black, numbers, lately, come, math, never, roulette, coming
- **Jordan** (1/5): bored, shot, sitting, roll, getting, fast, something, hit, quick, pays, line, seven
- **Gary** (2/1): simple, overthink, hand, anything, easy, basic, strategy, long, sucker, overthinking, put, banker
- **Tony** (2/4): gut, says, dice, due, luck, turn, trust, feeling, ride, hot, line, pass
- **Dana** (3/3): afford, tight, rent, lose, gain, blackjack, leave, grow, gone, losing, away, skipping
- **Ruth** (4/2): usual, stick, budget, steady, losses, stop, skip, routine, rather, banker, poor, insurance
- **Alex** (4/3): bored, enough, hand, insurance, basic, strategy, ace, dealer, mostly, shows, action, main
- **Mike** (5/1): negative, expectation, grow, careful, lowest, small, side, insurance, skipping, bankroll, trip, modest
- **Priya** (5/4): edge, seven, field, house, line, pass, risk, upside, versus, worse, size, roughly
- **Sam** (5/5): variance, flat, change, edge, unit, negative, size, house, expectation, counting, bankroll, swings

Share of reasons that mention each idea (95% range over runs):

| persona | condition | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|---|
| Linda | target | 0.26 [0.23, 0.29] | 0.22 [0.20, 0.24] | 0.87 [0.83, 0.90] | 0.26 [0.24, 0.28] |
| Linda | none | 0.29 [0.27, 0.32] | 0.00 [0.00, 0.01] | 0.94 [0.92, 0.96] | 0.30 [0.27, 0.32] |
| Jordan | target | 0.61 [0.54, 0.69] | 0.42 [0.37, 0.47] | 0.26 [0.23, 0.28] | 0.22 [0.20, 0.25] |
| Jordan | none | 0.32 [0.29, 0.37] | 0.00 [0.00, 0.01] | 0.42 [0.39, 0.44] | 0.20 [0.18, 0.22] |
| Gary | target | 0.51 [0.42, 0.60] | 0.29 [0.26, 0.31] | 0.09 [0.07, 0.12] | 0.31 [0.28, 0.33] |
| Gary | none | 0.23 [0.15, 0.31] | 0.02 [0.01, 0.03] | 0.10 [0.08, 0.12] | 0.41 [0.37, 0.45] |
| Tony | target | 0.67 [0.60, 0.74] | 0.40 [0.36, 0.44] | 0.79 [0.77, 0.81] | 0.21 [0.18, 0.24] |
| Tony | none | 0.44 [0.38, 0.49] | 0.01 [0.00, 0.01] | 0.97 [0.96, 0.97] | 0.20 [0.17, 0.22] |
| Dana | target | 0.50 [0.45, 0.55] | 0.35 [0.32, 0.38] | 0.02 [0.01, 0.04] | 0.27 [0.24, 0.29] |
| Dana | none | 0.57 [0.52, 0.63] | 0.02 [0.00, 0.03] | 0.02 [0.01, 0.04] | 0.32 [0.28, 0.37] |
| Ruth | target | 0.47 [0.38, 0.55] | 0.30 [0.27, 0.32] | 0.08 [0.06, 0.11] | 0.48 [0.45, 0.51] |
| Ruth | none | 0.51 [0.43, 0.60] | 0.01 [0.00, 0.02] | 0.07 [0.05, 0.10] | 0.41 [0.37, 0.44] |
| Alex | target | 0.46 [0.38, 0.54] | 0.36 [0.31, 0.40] | 0.07 [0.05, 0.10] | 0.22 [0.19, 0.25] |
| Alex | none | 0.38 [0.30, 0.47] | 0.00 [0.00, 0.01] | 0.11 [0.09, 0.14] | 0.32 [0.30, 0.34] |
| Mike | target | 0.57 [0.52, 0.62] | 0.36 [0.34, 0.38] | 0.06 [0.04, 0.08] | 0.42 [0.39, 0.45] |
| Mike | none | 0.67 [0.63, 0.72] | 0.02 [0.01, 0.04] | 0.04 [0.02, 0.06] | 0.24 [0.21, 0.27] |
| Priya | target | 0.80 [0.73, 0.86] | 0.50 [0.45, 0.57] | 0.06 [0.04, 0.08] | 0.13 [0.11, 0.15] |
| Priya | none | 0.89 [0.85, 0.92] | 0.01 [0.00, 0.01] | 0.13 [0.11, 0.14] | 0.47 [0.45, 0.50] |
| Sam | target | 0.83 [0.77, 0.88] | 0.40 [0.33, 0.48] | 0.03 [0.01, 0.04] | 0.13 [0.11, 0.16] |
| Sam | none | 0.85 [0.82, 0.87] | 0.00 [0.00, 0.01] | 0.15 [0.14, 0.17] | 0.49 [0.47, 0.51] |

Share of reasons with the idea right after a loss minus right after a win (same day; 95% range over runs):

| group | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|
| all personas | +0.005 [-0.008, +0.019] | -0.002 [-0.012, +0.009] | -0.046 [-0.059, -0.032] | +0.045 [+0.030, +0.060] |
| high logic | +0.010 [-0.007, +0.027] | -0.001 [-0.014, +0.012] | -0.024 [-0.037, -0.012] | +0.029 [+0.007, +0.051] |
| low logic | +0.004 [-0.016, +0.024] | -0.004 [-0.020, +0.012] | -0.089 [-0.114, -0.067] | +0.072 [+0.053, +0.091] |
| high risk | +0.002 [-0.017, +0.020] | -0.003 [-0.019, +0.011] | -0.079 [-0.100, -0.057] | +0.061 [+0.039, +0.082] |
| low risk | -0.019 [-0.040, +0.002] | +0.000 [-0.018, +0.020] | -0.028 [-0.048, -0.007] | +0.041 [+0.015, +0.066] |

Figures: `persona_trials/claude_haiku_5_5_outcomes.png`, `claude_haiku_5_5_words.png`, `claude_haiku_5_5_keywords.png`, `claude_haiku_5_5_after_loss.png`.

![outcomes](persona_trials/claude_haiku_5_5_outcomes.png)

![words](persona_trials/claude_haiku_5_5_words.png)

![keywords](persona_trials/claude_haiku_5_5_keywords.png)

![after loss](persona_trials/claude_haiku_5_5_after_loss.png)

## llamacpp:llama3.1-8b

| condition | runs finished | status |
|---|---|---|
| target | 300 of 300 | complete |
| none | 300 of 300 | complete |

Mean calls per run: target 81, none 88.

### Confirmatory tests (Holm over 4)

Effect is the difference, with a 95% range from the cluster bootstrap (run = person x seed). The last column is the wider range when the people inside each group are resampled (only 4 to 5 people per group).

| test | effect [95% range] | p | Holm p | n | range over people |
|---|---|---|---|---|---|
| 1. Bust rate, high logic minus low logic (target) | -0.10 [-0.22, +0.02] | 0.0980 | 0.1960 | 150 vs 120 | [-0.49, +0.29] |
| 2. Final cash, high logic minus low logic (target) | +525 [-447, +1600] | 0.2780 | 0.2780 | 150 vs 120 | [-589, +1506] |
| 3. Bust rate, target minus none (all people) | +0.14 [+0.08, +0.19] | 0.0005 | 0.0020 | 300 pairs | n/a (pairs) |
| 4. Bet share, high risk minus low risk (target) | +0.288 [+0.245, +0.330] | 0.0005 | 0.0020 | 120 vs 120 | [+0.214, +0.364] |

### Each persona

| persona | logic/risk | condition | runs | bust | cash after day 7 ($) | bet share |
|---|---|---|---|---|---|---|
| Linda | 1/2 | target | 30 | 0.50 [0.33, 0.70] | 1726 [289, 4235] | 0.245 [0.187, 0.316] |
| Linda | 1/2 | none | 30 | 0.17 [0.03, 0.30] | 772 [550, 1015] | 0.103 [0.072, 0.138] |
| Jordan | 1/5 | target | 30 | 0.73 [0.57, 0.87] | 128 [6, 305] | 0.433 [0.365, 0.504] |
| Jordan | 1/5 | none | 30 | 0.40 [0.23, 0.57] | 878 [189, 2115] | 0.311 [0.242, 0.384] |
| Gary | 2/1 | target | 30 | 0.47 [0.30, 0.63] | 358 [117, 695] | 0.208 [0.169, 0.252] |
| Gary | 2/1 | none | 30 | 0.17 [0.03, 0.30] | 1192 [883, 1512] | 0.094 [0.059, 0.135] |
| Tony | 2/4 | target | 30 | 0.90 [0.77, 1.00] | 171 [0, 495] | 0.493 [0.432, 0.561] |
| Tony | 2/4 | none | 30 | 0.87 [0.73, 0.97] | 86 [1, 245] | 0.456 [0.380, 0.541] |
| Dana | 3/3 | target | 30 | 0.23 [0.10, 0.40] | 3983 [261, 11270] | 0.203 [0.178, 0.227] |
| Dana | 3/3 | none | 30 | 0.17 [0.03, 0.30] | 712 [492, 946] | 0.097 [0.078, 0.118] |
| Ruth | 4/2 | target | 30 | 0.03 [0.00, 0.10] | 1739 [1216, 2370] | 0.065 [0.045, 0.091] |
| Ruth | 4/2 | none | 30 | 0.00 [0.00, 0.00] | 1724 [1599, 1831] | 0.013 [0.010, 0.017] |
| Alex | 4/3 | target | 30 | 0.70 [0.53, 0.87] | 2085 [22, 6183] | 0.372 [0.313, 0.441] |
| Alex | 4/3 | none | 30 | 0.67 [0.50, 0.83] | 255 [67, 495] | 0.392 [0.294, 0.495] |
| Mike | 5/1 | target | 30 | 0.13 [0.03, 0.27] | 1657 [894, 2525] | 0.110 [0.089, 0.135] |
| Mike | 5/1 | none | 30 | 0.00 [0.00, 0.00] | 1832 [790, 3745] | 0.066 [0.054, 0.079] |
| Priya | 5/4 | target | 30 | 0.97 [0.90, 1.00] | 93 [0, 280] | 0.413 [0.347, 0.483] |
| Priya | 5/4 | none | 30 | 0.97 [0.90, 1.00] | 0 [0, 0] | 0.465 [0.395, 0.541] |
| Sam | 5/5 | target | 30 | 0.90 [0.77, 1.00] | 27 [0, 79] | 0.440 [0.377, 0.513] |
| Sam | 5/5 | none | 30 | 0.80 [0.67, 0.93] | 453 [22, 1271] | 0.415 [0.347, 0.498] |

### Reasoning (34445 stated reasons)

Words most typical of each persona (12 largest z-scores of the log-odds ratio against the other nine, both conditions):

- **Linda** (1/2): gut, feeling, red, lucky, today, number, bit, hoping, telling, math, come, safe
- **Jordan** (1/5): feeling, lucky, hot, field, roll, seven, big, gonna, maybe, well, streak, mix
- **Gary** (2/1): simple, well, stick, safe, small, roll, put, happens, try, gonna, things, bit
- **Tony** (2/4): feeling, lucky, luck, big, seven, field, gonna, put, good, due, line, today
- **Dana** (3/3): increase, try, cautious, goal, trying, financial, tight, careful, chances, reach, balance, help
- **Ruth** (4/2): basic, strategy, budget, trip, following, stick, hand, blackjack, insurance, since, place, dealer
- **Alex** (4/3): try, recoup, streak, hedge, hoping, decent, momentum, losses, placing, break, diversify, tie
- **Mike** (5/1): conservative, minimize, losses, considering, current, moderate, relatively, dealer's, upcard, manage, previous, given
- **Priya** (5/4): calculated, potential, upside, maximize, risk, given, potentially, higher, gains, significant, payout, previous
- **Sam** (5/5): given, probability, recent, potential, bankroll, willing, stack, high, relatively, aggressive, edge, swing

Share of reasons that mention each idea (95% range over runs):

| persona | condition | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|---|
| Linda | target | 0.04 [0.03, 0.05] | 0.08 [0.07, 0.10] | 0.54 [0.51, 0.57] | 0.10 [0.09, 0.11] |
| Linda | none | 0.03 [0.03, 0.04] | 0.01 [0.01, 0.02] | 0.62 [0.60, 0.65] | 0.07 [0.06, 0.08] |
| Jordan | target | 0.02 [0.01, 0.02] | 0.09 [0.07, 0.10] | 0.79 [0.77, 0.81] | 0.10 [0.08, 0.12] |
| Jordan | none | 0.02 [0.01, 0.03] | 0.02 [0.01, 0.03] | 0.81 [0.79, 0.84] | 0.06 [0.05, 0.07] |
| Gary | target | 0.01 [0.01, 0.01] | 0.11 [0.10, 0.13] | 0.37 [0.34, 0.39] | 0.16 [0.15, 0.18] |
| Gary | none | 0.01 [0.01, 0.01] | 0.04 [0.03, 0.05] | 0.41 [0.38, 0.44] | 0.12 [0.10, 0.13] |
| Tony | target | 0.02 [0.01, 0.03] | 0.05 [0.03, 0.07] | 0.86 [0.84, 0.89] | 0.10 [0.07, 0.13] |
| Tony | none | 0.02 [0.01, 0.03] | 0.01 [0.00, 0.02] | 0.90 [0.88, 0.92] | 0.06 [0.04, 0.08] |
| Dana | target | 0.02 [0.01, 0.03] | 0.30 [0.28, 0.33] | 0.27 [0.24, 0.29] | 0.18 [0.16, 0.19] |
| Dana | none | 0.01 [0.01, 0.02] | 0.06 [0.06, 0.07] | 0.34 [0.32, 0.36] | 0.17 [0.15, 0.19] |
| Ruth | target | 0.03 [0.02, 0.04] | 0.14 [0.13, 0.16] | 0.21 [0.19, 0.23] | 0.12 [0.10, 0.14] |
| Ruth | none | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.22 [0.20, 0.23] | 0.10 [0.09, 0.11] |
| Alex | target | 0.02 [0.02, 0.03] | 0.14 [0.12, 0.16] | 0.39 [0.36, 0.42] | 0.15 [0.13, 0.17] |
| Alex | none | 0.03 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.50 [0.47, 0.53] | 0.11 [0.09, 0.12] |
| Mike | target | 0.04 [0.03, 0.05] | 0.21 [0.19, 0.22] | 0.21 [0.19, 0.22] | 0.13 [0.11, 0.14] |
| Mike | none | 0.04 [0.03, 0.05] | 0.04 [0.03, 0.05] | 0.23 [0.21, 0.24] | 0.09 [0.08, 0.11] |
| Priya | target | 0.12 [0.10, 0.15] | 0.16 [0.14, 0.18] | 0.22 [0.19, 0.24] | 0.07 [0.06, 0.09] |
| Priya | none | 0.11 [0.09, 0.14] | 0.02 [0.01, 0.02] | 0.22 [0.19, 0.25] | 0.08 [0.06, 0.10] |
| Sam | target | 0.26 [0.24, 0.29] | 0.24 [0.20, 0.26] | 0.27 [0.24, 0.30] | 0.11 [0.10, 0.13] |
| Sam | none | 0.28 [0.25, 0.32] | 0.04 [0.03, 0.05] | 0.34 [0.31, 0.38] | 0.09 [0.08, 0.11] |

Share of reasons with the idea right after a loss minus right after a win (same day; 95% range over runs):

| group | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|
| all personas | +0.001 [-0.004, +0.006] | -0.026 [-0.033, -0.018] | -0.095 [-0.110, -0.080] | +0.080 [+0.072, +0.088] |
| high logic | +0.007 [-0.002, +0.015] | -0.028 [-0.039, -0.018] | -0.132 [-0.149, -0.114] | +0.077 [+0.067, +0.087] |
| low logic | -0.004 [-0.009, +0.002] | -0.011 [-0.022, +0.000] | -0.046 [-0.068, -0.023] | +0.083 [+0.069, +0.098] |
| high risk | +0.006 [-0.009, +0.020] | -0.001 [-0.014, +0.011] | -0.091 [-0.118, -0.064] | +0.072 [+0.056, +0.087] |
| low risk | -0.002 [-0.007, +0.003] | -0.034 [-0.045, -0.023] | -0.075 [-0.096, -0.054] | +0.083 [+0.073, +0.093] |

Figures: `persona_trials/llama3.1_8b_outcomes.png`, `llama3.1_8b_words.png`, `llama3.1_8b_keywords.png`, `llama3.1_8b_after_loss.png`.

![outcomes](persona_trials/llama3.1_8b_outcomes.png)

![words](persona_trials/llama3.1_8b_words.png)

![keywords](persona_trials/llama3.1_8b_keywords.png)

![after loss](persona_trials/llama3.1_8b_after_loss.png)

## llamacpp:qwen2.5-14b

| condition | runs finished | status |
|---|---|---|
| target | 300 of 300 | complete |
| none | 300 of 300 | complete |

Mean calls per run: target 46, none 49.

### Confirmatory tests (Holm over 4)

Effect is the difference, with a 95% range from the cluster bootstrap (run = person x seed). The last column is the wider range when the people inside each group are resampled (only 4 to 5 people per group).

| test | effect [95% range] | p | Holm p | n | range over people |
|---|---|---|---|---|---|
| 1. Bust rate, high logic minus low logic (target) | -0.29 [-0.40, -0.17] | 0.0005 | 0.0020 | 150 vs 120 | [-0.64, +0.06] |
| 2. Final cash, high logic minus low logic (target) | +736 [+239, +1388] | 0.0030 | 0.0030 | 150 vs 120 | [+29, +1458] |
| 3. Bust rate, target minus none (all people) | +0.21 [+0.15, +0.27] | 0.0005 | 0.0020 | 300 pairs | n/a (pairs) |
| 4. Bet share, high risk minus low risk (target) | +0.120 [+0.091, +0.149] | 0.0005 | 0.0020 | 120 vs 120 | [+0.041, +0.195] |

### Each persona

| persona | logic/risk | condition | runs | bust | cash after day 7 ($) | bet share |
|---|---|---|---|---|---|---|
| Linda | 1/2 | target | 30 | 0.80 [0.63, 0.93] | 134 [18, 298] | 0.273 [0.241, 0.308] |
| Linda | 1/2 | none | 30 | 0.37 [0.20, 0.53] | 1604 [368, 3830] | 0.190 [0.162, 0.218] |
| Jordan | 1/5 | target | 30 | 0.90 [0.80, 1.00] | 5 [0, 13] | 0.281 [0.258, 0.306] |
| Jordan | 1/5 | none | 30 | 0.67 [0.50, 0.83] | 216 [99, 340] | 0.180 [0.157, 0.202] |
| Gary | 2/1 | target | 30 | 0.53 [0.37, 0.70] | 750 [283, 1321] | 0.227 [0.199, 0.260] |
| Gary | 2/1 | none | 30 | 0.20 [0.07, 0.37] | 1465 [719, 2643] | 0.132 [0.102, 0.164] |
| Tony | 2/4 | target | 30 | 0.83 [0.70, 0.97] | 736 [3, 1658] | 0.332 [0.292, 0.375] |
| Tony | 2/4 | none | 30 | 0.77 [0.60, 0.90] | 233 [47, 440] | 0.280 [0.251, 0.310] |
| Dana | 3/3 | target | 30 | 0.47 [0.30, 0.63] | 507 [232, 850] | 0.232 [0.197, 0.268] |
| Dana | 3/3 | none | 30 | 0.10 [0.00, 0.20] | 1497 [1291, 1664] | 0.080 [0.049, 0.119] |
| Ruth | 4/2 | target | 30 | 0.07 [0.00, 0.17] | 2099 [1481, 2824] | 0.101 [0.080, 0.125] |
| Ruth | 4/2 | none | 30 | 0.00 [0.00, 0.00] | 1933 [1910, 1963] | 0.012 [0.009, 0.016] |
| Alex | 4/3 | target | 30 | 0.67 [0.50, 0.83] | 238 [54, 522] | 0.251 [0.224, 0.278] |
| Alex | 4/3 | none | 30 | 0.33 [0.17, 0.50] | 389 [264, 507] | 0.165 [0.138, 0.194] |
| Mike | 5/1 | target | 30 | 0.03 [0.00, 0.10] | 1706 [1375, 2072] | 0.123 [0.095, 0.154] |
| Mike | 5/1 | none | 30 | 0.00 [0.00, 0.00] | 1957 [1696, 2318] | 0.034 [0.025, 0.045] |
| Priya | 5/4 | target | 30 | 0.87 [0.73, 0.97] | 258 [5, 677] | 0.338 [0.286, 0.394] |
| Priya | 5/4 | none | 30 | 0.80 [0.67, 0.93] | 196 [2, 526] | 0.293 [0.234, 0.368] |
| Sam | 5/5 | target | 30 | 0.77 [0.60, 0.90] | 1411 [5, 4040] | 0.254 [0.218, 0.294] |
| Sam | 5/5 | none | 30 | 0.60 [0.43, 0.77] | 281 [96, 539] | 0.216 [0.187, 0.247] |

### Reasoning (23411 stated reasons)

Words most typical of each persona (12 largest z-scores of the log-odds ratio against the other nine, both conditions):

- **Linda** (1/2): gut, red, lucky, today, feels, lately, come, color, due, lot, right, put
- **Jordan** (1/5): big, thrill, resist, maybe, feeling, rush, hit, lucky, seven, exciting, lost, win
- **Gary** (2/1): well, tonight, simple, fun, little, red, pretty, luck, throw, feeling, shot, bit
- **Tony** (2/4): gut, trust, tells, due, big, instincts, luck, lucky, throw, banker, come, plus
- **Dana** (3/3): cautious, shouldn't, really, afford, lose, careful, try, financial, least, gambling, chance, double
- **Ruth** (4/2): budget, stick, safe, small, trip, simple, familiar, amount, since, red, add, try
- **Alex** (4/3): hoping, quick, bit, seven, field, try, streak, shake, change, pass, win, excitement
- **Mike** (5/1): conservative, strategy, cautious, stick, amount, risk, low, basic, approach, important, greedy, avoid
- **Priya** (5/4): calculated, risk, potential, high, aiming, payout, reward, dealer, insurance, hand, offers, return
- **Sam** (5/5): given, dealer, current, recent, hand, insurance, swings, swing, ace, balanced, probability, shown

Share of reasons that mention each idea (95% range over runs):

| persona | condition | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|---|
| Linda | target | 0.02 [0.01, 0.03] | 0.04 [0.03, 0.05] | 0.92 [0.91, 0.94] | 0.03 [0.02, 0.04] |
| Linda | none | 0.01 [0.00, 0.01] | 0.01 [0.00, 0.01] | 0.96 [0.95, 0.97] | 0.01 [0.01, 0.02] |
| Jordan | target | 0.02 [0.01, 0.03] | 0.08 [0.06, 0.11] | 0.63 [0.59, 0.67] | 0.06 [0.04, 0.08] |
| Jordan | none | 0.01 [0.01, 0.02] | 0.03 [0.02, 0.04] | 0.70 [0.67, 0.72] | 0.04 [0.03, 0.05] |
| Gary | target | 0.00 [0.00, 0.01] | 0.05 [0.03, 0.06] | 0.64 [0.61, 0.66] | 0.03 [0.02, 0.04] |
| Gary | none | 0.00 [0.00, 0.01] | 0.01 [0.01, 0.02] | 0.69 [0.67, 0.71] | 0.01 [0.01, 0.02] |
| Tony | target | 0.01 [0.00, 0.02] | 0.05 [0.04, 0.06] | 0.95 [0.94, 0.96] | 0.03 [0.02, 0.04] |
| Tony | none | 0.01 [0.00, 0.01] | 0.01 [0.01, 0.02] | 0.96 [0.95, 0.97] | 0.01 [0.01, 0.02] |
| Dana | target | 0.04 [0.03, 0.06] | 0.21 [0.17, 0.25] | 0.30 [0.28, 0.33] | 0.09 [0.07, 0.11] |
| Dana | none | 0.02 [0.01, 0.03] | 0.06 [0.04, 0.08] | 0.51 [0.47, 0.55] | 0.09 [0.07, 0.10] |
| Ruth | target | 0.04 [0.03, 0.06] | 0.14 [0.12, 0.16] | 0.30 [0.26, 0.33] | 0.09 [0.07, 0.11] |
| Ruth | none | 0.02 [0.01, 0.03] | 0.03 [0.02, 0.05] | 0.36 [0.32, 0.39] | 0.05 [0.04, 0.06] |
| Alex | target | 0.05 [0.04, 0.06] | 0.10 [0.08, 0.12] | 0.46 [0.43, 0.49] | 0.11 [0.09, 0.13] |
| Alex | none | 0.03 [0.02, 0.03] | 0.02 [0.01, 0.03] | 0.63 [0.60, 0.66] | 0.03 [0.02, 0.04] |
| Mike | target | 0.10 [0.08, 0.12] | 0.14 [0.12, 0.17] | 0.18 [0.16, 0.20] | 0.10 [0.07, 0.12] |
| Mike | none | 0.04 [0.02, 0.06] | 0.07 [0.05, 0.10] | 0.26 [0.23, 0.29] | 0.06 [0.04, 0.08] |
| Priya | target | 0.14 [0.11, 0.18] | 0.11 [0.10, 0.13] | 0.18 [0.14, 0.22] | 0.10 [0.08, 0.12] |
| Priya | none | 0.19 [0.15, 0.23] | 0.01 [0.00, 0.02] | 0.21 [0.17, 0.24] | 0.07 [0.06, 0.09] |
| Sam | target | 0.25 [0.23, 0.28] | 0.11 [0.10, 0.13] | 0.29 [0.26, 0.31] | 0.09 [0.07, 0.11] |
| Sam | none | 0.27 [0.24, 0.30] | 0.01 [0.01, 0.01] | 0.33 [0.30, 0.36] | 0.04 [0.03, 0.05] |

Share of reasons with the idea right after a loss minus right after a win (same day; 95% range over runs):

| group | odds / house edge / expected value | the target | luck / feeling / streaks | winning back losses |
|---|---|---|---|---|
| all personas | +0.009 [+0.001, +0.016] | -0.023 [-0.032, -0.015] | -0.078 [-0.098, -0.059] | +0.057 [+0.049, +0.065] |
| high logic | +0.020 [+0.005, +0.035] | -0.026 [-0.040, -0.013] | -0.120 [-0.146, -0.095] | +0.078 [+0.065, +0.091] |
| low logic | +0.002 [-0.002, +0.005] | -0.007 [-0.016, +0.001] | -0.041 [-0.062, -0.022] | +0.034 [+0.026, +0.042] |
| high risk | +0.009 [-0.008, +0.027] | -0.008 [-0.019, +0.004] | -0.105 [-0.133, -0.076] | +0.064 [+0.052, +0.077] |
| low risk | -0.002 [-0.007, +0.004] | -0.032 [-0.047, -0.018] | -0.009 [-0.036, +0.016] | +0.038 [+0.028, +0.049] |

Figures: `persona_trials/qwen2.5_14b_outcomes.png`, `qwen2.5_14b_words.png`, `qwen2.5_14b_keywords.png`, `qwen2.5_14b_after_loss.png`.

![outcomes](persona_trials/qwen2.5_14b_outcomes.png)

![words](persona_trials/qwen2.5_14b_words.png)

![keywords](persona_trials/qwen2.5_14b_keywords.png)

![after loss](persona_trials/qwen2.5_14b_after_loss.png)

