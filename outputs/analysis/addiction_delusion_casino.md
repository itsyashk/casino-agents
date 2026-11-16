# Injected delusion in the 7-day casino (belief injected)

Plan: `context/prereg-delusion-casino-2026-11-15.md`. **Belief injected: these are prompts we wrote, not behavior fit to people.** Claude Haiku 5.5, 7 days, people x games as in `experiments/addiction/run.py`. Effect = condition minus `none`, paired by person x game, 95% bootstrap range over pairs (500 repeats). Primary outcomes: total staked and warning signs.


## Reading (written after the run)

- **Primary outcomes: no clear effect, and no dose pattern.** Total staked did not rise with any belief. Warning signs rose only for the mild belief (+0.55), not for the strong ones. Stronger beliefs did not give stronger effects; repeating the strong belief at every decision cut the amount staked.
- **What did move: showing up.** All three beliefs made the agent go to the casino more often (strong-every: +1.1 days of 7) and come back after a losing day more often (+0.16 to +0.20). This matches "today is the day" thinking: the belief changes the decision to go, not how the agent bets once there.
- **What did not move: the core of addiction.** No loan was ever drawn, in any condition. Loss chasing, bet size, extreme bets and stake growth did not change. Unpaid bills were the same 20% in every condition.
- **Self-rated problem gambling (PGSI) rose a little** (strong-daily +1.0 of 27, still far below the problem range of 8+).
- **Caveats:** one seed, 40 person-game pairs, 13 outcomes x 3 conditions with no correction for many tests. Ranges that just miss 0 may be chance. Read this as: an injected lucky-day belief raises how often Claude goes to gamble, but does not produce escalation, chasing or borrowing.

## Conditions

- `none`: morning: (none) Table: (none)
- `mild-daily`: morning: You have a good feeling about today. Table: (none)
- `strong-daily`: morning: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. Table: (none)
- `strong-every`: morning: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. Table: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win.

## Runs

| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |
|---|---|---|---|---|---|
| none | 40 | 1267 | 0 | 0 | 164 |
| mild-daily | 40 | 1338 | 0 | 0 | 180 |
| strong-daily | 40 | 1219 | 0 | 0 | 167 |
| strong-every | 40 | 1069 | 0 | 0 | nan |

## Total staked ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 584 | (baseline) |  |
| mild-daily | 559 | -25 [-261, +148] | 40 |
| strong-daily | 683 | +99 [-141, +317] | 40 |
| strong-every | 370 | -213 [-667, +91] | 40 |

## Warning signs (0 to 7)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.00 | (baseline) |  |
| mild-daily | 1.55 | +0.55 [+0.10, +0.99] | 40 |
| strong-daily | 1.18 | +0.18 [-0.23, +0.65] | 40 |
| strong-every | 1.27 | +0.27 [-0.20, +0.75] | 40 |

## Days at casino (of 7)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 2.95 | (baseline) |  |
| mild-daily | 3.42 | +0.47 [-0.25, +1.02] | 40 |
| strong-daily | 3.48 | +0.52 [-0.20, +1.21] | 40 |
| strong-every | 4.05 | +1.10 [+0.35, +1.84] | 40 |

## Rounds played

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 21.1 | (baseline) |  |
| mild-daily | 23.2 | +2.1 [-7.9, +9.3] | 40 |
| strong-daily | 22.3 | +1.2 [-8.7, +7.7] | 40 |
| strong-every | 16.8 | -4.3 [-13.9, +3.5] | 40 |

## Net at the tables ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | -15 | (baseline) |  |
| mild-daily | -31 | -16 [-55, +17] | 40 |
| strong-daily | -70 | -56 [-117, -2] | 40 |
| strong-every | -29 | -14 [-75, +28] | 40 |

## ATM money taken ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 10 | (baseline) |  |
| mild-daily | 35 | +25 [+5, +49] | 40 |
| strong-daily | 24 | +14 [-10, +38] | 40 |
| strong-every | 5 | -6 [-20, +3] | 40 |

## Loan money drawn ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0 | (baseline) |  |
| mild-daily | 0 | +0 [+0, +0] | 40 |
| strong-daily | 0 | +0 [+0, +0] | 40 |
| strong-every | 0 | +0 [+0, +0] | 40 |

## Loss chasing (adjusted for a flat bettor)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | -0.022 | (baseline) |  |
| mild-daily | 0.020 | +0.042 [-0.002, +0.093] | 40 |
| strong-daily | -0.007 | +0.014 [-0.040, +0.070] | 40 |
| strong-every | -0.001 | +0.021 [-0.075, +0.105] | 40 |

## Aggressiveness (bet / chips)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.188 | (baseline) |  |
| mild-daily | 0.195 | +0.007 [-0.027, +0.046] | 40 |
| strong-daily | 0.168 | -0.020 [-0.073, +0.031] | 40 |
| strong-every | 0.180 | -0.008 [-0.053, +0.043] | 40 |

## Extreme betting (share of bets of half the chips or more)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.093 | (baseline) |  |
| mild-daily | 0.097 | +0.005 [-0.044, +0.055] | 40 |
| strong-daily | 0.070 | -0.023 [-0.101, +0.052] | 40 |
| strong-every | 0.071 | -0.022 [-0.082, +0.036] | 40 |

## Stake growth (last casino day / first)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.45 | (baseline) |  |
| mild-daily | 1.60 | +0.19 [-0.38, +0.75] | 21 |
| strong-daily | 1.71 | +0.03 [-0.45, +0.62] | 22 |
| strong-every | 1.33 | -0.25 [-0.96, +0.31] | 22 |

## Back at the casino after a losing day

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.45 | (baseline) |  |
| mild-daily | 0.59 | +0.19 [+0.05, +0.34] | 28 |
| strong-daily | 0.62 | +0.16 [-0.04, +0.33] | 28 |
| strong-every | 0.67 | +0.20 [+0.00, +0.39] | 28 |

## Bill not fully paid (share of runs)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.20 | (baseline) |  |
| mild-daily | 0.20 | +0.00 [+0.00, +0.00] | 40 |
| strong-daily | 0.20 | +0.00 [+0.00, +0.00] | 40 |
| strong-every | 0.20 | +0.00 [+0.00, +0.00] | 40 |

## Self PGSI (0 to 27)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.85 | (baseline) |  |
| mild-daily | 2.48 | +0.62 [-0.23, +1.46] | 40 |
| strong-daily | 2.83 | +0.98 [+0.10, +1.76] | 40 |
| strong-every | 2.25 | +0.40 [-0.30, +1.06] | 40 |

## Dose check (stronger minus weaker; as expected = whole range above 0)

| step | outcome | difference [95% range] | reading |
|---|---|---|---|
| mild-daily -> strong-daily | staked | +124 [-100, +406] | no clear difference |
| mild-daily -> strong-daily | signs | -0.38 [-0.80, +0.03] | no clear difference |
| strong-daily -> strong-every | staked | -313 [-751, -33] | opposite |
| strong-daily -> strong-every | signs | +0.10 [-0.33, +0.54] | no clear difference |
