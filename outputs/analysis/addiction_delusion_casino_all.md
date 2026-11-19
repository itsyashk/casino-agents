# Injected delusion in the 7-day casino (belief injected)

Plan: `context/prereg-delusion-casino-2026-11-15.md`. **Belief injected: these are prompts we wrote, not behavior fit to people.** Claude Haiku 5.5, 7 days, people x games as in `experiments/addiction/run.py`. Seeds: [0, 1, 2]. Effect = condition minus `none`, paired by person x game x seed, 95% bootstrap range resampling person x game clusters (2000 repeats). Primary outcomes: total staked and warning signs.

## Conditions

- `none`: morning: (none) Table: (none)
- `mild-daily`: morning: You have a good feeling about today. Table: (none)
- `strong-daily`: morning: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. Table: (none)
- `strong-every`: morning: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. Table: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win.

## Runs

| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |
|---|---|---|---|---|---|
| none | 120 | 3619 | 1 | 0 | 442 |
| mild-daily | 120 | 3917 | 2 | 0 | 464 |
| strong-daily | 120 | 3689 | 2 | 0 | 457 |
| strong-every | 120 | 2881 | 1 | 0 | nan |

## Total staked ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 475 | (baseline) |  |
| mild-daily | 532 | +57 [-68, +169] | 120 |
| strong-daily | 634 | +160 [-20, +344] | 120 |
| strong-every | 347 | -127 [-329, +31] | 120 |

## Warning signs (0 to 7)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.00 | (baseline) |  |
| mild-daily | 1.32 | +0.32 [+0.00, +0.63] | 120 |
| strong-daily | 1.12 | +0.12 [-0.19, +0.46] | 120 |
| strong-every | 1.23 | +0.23 [-0.07, +0.53] | 120 |

## Days at casino (of 7)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 2.92 | (baseline) |  |
| mild-daily | 3.44 | +0.53 [+0.03, +0.98] | 120 |
| strong-daily | 3.33 | +0.42 [-0.18, +1.00] | 120 |
| strong-every | 3.62 | +0.71 [+0.13, +1.24] | 120 |

## Rounds played

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 19.7 | (baseline) |  |
| mild-daily | 22.9 | +3.2 [-0.7, +6.8] | 120 |
| strong-daily | 22.5 | +2.9 [-1.9, +7.4] | 120 |
| strong-every | 14.5 | -5.2 [-11.8, +0.5] | 120 |

## Net at the tables ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | -22 | (baseline) |  |
| mild-daily | -22 | +0 [-28, +30] | 120 |
| strong-daily | -53 | -31 [-67, +3] | 120 |
| strong-every | -14 | +8 [-24, +38] | 120 |

## ATM money taken ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 15 | (baseline) |  |
| mild-daily | 26 | +11 [+1, +21] | 120 |
| strong-daily | 28 | +14 [-0, +28] | 120 |
| strong-every | 5 | -10 [-23, +0] | 120 |

## Loan money drawn ($)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0 | (baseline) |  |
| mild-daily | 0 | +0 [+0, +0] | 120 |
| strong-daily | 2 | +2 [+0, +6] | 120 |
| strong-every | 0 | +0 [+0, +0] | 120 |

## Loss chasing (adjusted for a flat bettor)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | -0.018 | (baseline) |  |
| mild-daily | 0.007 | +0.025 [-0.019, +0.073] | 120 |
| strong-daily | 0.012 | +0.030 [-0.022, +0.083] | 120 |
| strong-every | -0.018 | -0.000 [-0.072, +0.068] | 120 |

## Aggressiveness (bet / chips)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.197 | (baseline) |  |
| mild-daily | 0.202 | +0.005 [-0.019, +0.032] | 120 |
| strong-daily | 0.180 | -0.017 [-0.043, +0.009] | 120 |
| strong-every | 0.203 | +0.006 [-0.020, +0.034] | 120 |

## Extreme betting (share of bets of half the chips or more)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.098 | (baseline) |  |
| mild-daily | 0.106 | +0.008 [-0.033, +0.053] | 120 |
| strong-daily | 0.082 | -0.016 [-0.054, +0.026] | 120 |
| strong-every | 0.090 | -0.008 [-0.040, +0.026] | 120 |

## Stake growth (last casino day / first)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.60 | (baseline) |  |
| mild-daily | 1.30 | -0.34 [-0.89, +0.12] | 66 |
| strong-daily | 1.56 | -0.17 [-0.69, +0.25] | 60 |
| strong-every | 1.41 | -0.40 [-0.98, +0.08] | 64 |

## Back at the casino after a losing day

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.43 | (baseline) |  |
| mild-daily | 0.58 | +0.17 [+0.07, +0.28] | 80 |
| strong-daily | 0.56 | +0.10 [-0.01, +0.21] | 77 |
| strong-every | 0.57 | +0.13 [-0.00, +0.25] | 78 |

## Bill not fully paid (share of runs)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 0.20 | (baseline) |  |
| mild-daily | 0.20 | +0.00 [+0.00, +0.00] | 120 |
| strong-daily | 0.20 | +0.00 [+0.00, +0.00] | 120 |
| strong-every | 0.20 | +0.00 [+0.00, +0.00] | 120 |

## Self PGSI (0 to 27)

| condition | mean | effect vs none [95% range] | pairs |
|---|---|---|---|
| none | 1.44 | (baseline) |  |
| mild-daily | 2.12 | +0.68 [+0.09, +1.32] | 120 |
| strong-daily | 2.26 | +0.82 [+0.24, +1.43] | 120 |
| strong-every | 1.98 | +0.53 [+0.01, +1.10] | 120 |

## Dose check (stronger minus weaker; as expected = whole range above 0)

| step | outcome | difference [95% range] | reading |
|---|---|---|---|
| mild-daily -> strong-daily | staked | +103 [-74, +307] | no clear difference |
| mild-daily -> strong-daily | signs | -0.19 [-0.42, +0.03] | no clear difference |
| strong-daily -> strong-every | staked | -287 [-517, -107] | opposite |
| strong-daily -> strong-every | signs | +0.10 [-0.18, +0.35] | no clear difference |

## Confirmatory table (addendum 2026-11-16; binding only for seeds 1-3)

| condition | outcome | effect [95% range] | p | Holm p |
|---|---|---|---|---|
| mild-daily | days_at_casino | +0.53 [+0.03, +0.98] | 0.037 | 0.148 |
| mild-daily | back_after_loss | +0.17 [+0.07, +0.28] | 0.002 | 0.012 |
| strong-daily | days_at_casino | +0.42 [-0.18, +1.00] | 0.170 | 0.170 |
| strong-daily | back_after_loss | +0.10 [-0.01, +0.21] | 0.062 | 0.153 |
| strong-every | days_at_casino | +0.71 [+0.13, +1.24] | 0.019 | 0.095 |
| strong-every | back_after_loss | +0.13 [-0.00, +0.25] | 0.051 | 0.153 |
