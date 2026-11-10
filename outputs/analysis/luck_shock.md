# Luck shock: what a random poker loss changes, beyond the chip stack

Pre-registered in `context/prereg-luck-shock-2026-11-09.md`. Made by `python -m analysis.luck_shock`.

Sample: sites ABS, FTP, PS; covered players only (they had more chips, so a loss never busted them); pot at stake S >= 20 big blinds (BB); equity 0.05-0.95. 152,821 player-rows, 52,732 players.

**How to read the numbers.** Each effect is the losers' mean minus the winners' mean, in percentage points (pp). Each row is weighted by 1 / (chance of the outcome it got), so losers and winners stand for the same mix of hands (inverse-probability weighting). Brackets are 95% intervals from 500 bootstrap repeats over players. `_adj` = each hand minus the average for that seat and table size. **Stack-neutral** = the player keeps at least 100 BB even after losing (`left if lost >= 100`).

## Forecast targets

| id | what | effect lost - won (pp) [95%] | n lost / won |
|---|---|---|---|
| T1 | pfr_adj 1-5, left if lost under 20 | +11.2 [+10.4, +12.0] | 13,415 / 14,230 |
| T2 | pfr_adj 1-5, left if lost 20-50 | +4.2 [+3.7, +4.9] | 15,382 / 16,384 |
| T3 | pfr_adj 1-5, left if lost 50-100 | +2.3 [+1.9, +2.7] | 24,820 / 29,138 |
| T4 | pfr_adj 1-5, stack-neutral (primary) | +2.1 [+1.5, +2.6] | 15,962 / 18,125 |
| T5 | T4, equity under 0.4 | +2.1 [+1.1, +3.1] | 9,688 / 2,323 |
| T6 | T4, equity 0.4-0.6 | +1.4 [+0.4, +2.3] | 3,103 / 3,172 |
| T7 | T4, equity over 0.6 | +2.2 [+1.4, +3.0] | 3,171 / 12,630 |
| T8 | T4, S 20-50 BB | +1.6 [+1.0, +2.1] | 11,617 / 13,407 |
| T9 | T4, S 50+ BB | +3.4 [+2.3, +4.5] | 4,345 / 4,718 |
| T10 | pfr_adj 6-10, stack-neutral, present all 20 | +1.2 [+0.6, +1.8] | 9,370 / 10,668 |
| T11 | pfr_adj 11-20, stack-neutral, present all 20 | +0.9 [+0.4, +1.4] | 9,370 / 10,668 |
| T12 | reload share, stack-shocked | +28.0 [+27.0, +28.8] | 53,617 / 59,752 |
| T13 | left_now, stack-neutral | -0.9 [-1.3, -0.5] | 15,899 / 18,163 |
| T14 | vpip_adj 1-5, stack-neutral | +2.7 [+2.0, +3.5] | 15,962 / 18,125 |

For context (same estimator):

| sample | effect (pp) [95%] | n lost / won |
|---|---|---|
| all covered, S >= 20, pfr_adj 1-5 | +4.3 [+4.1, +4.6] | 69,579 / 77,877 |
| all covered, S >= 50, pfr_adj 1-5 | +4.9 [+4.4, +5.4] | 18,020 / 19,910 |
| T10 sample (present all 20), pfr_adj 1-5 | +2.1 [+1.4, +2.7] | 9,370 / 10,668 |

## Hypotheses: `pfr_adj`, hands 1-5 after the all-in

**H1 (existence), stack-neutral:** +2.1 [+1.5, +2.6] pp, n 15,962 / 18,125. Above 0? yes: interval above 0. Size: meaningful: interval above +1.

**H2 (stack share)**, by chips left if lost:

| left if lost (BB) | effect (pp) | n lost / won |
|---|---|---|
| under 20 | +11.2 [+10.4, +12.0] | 13,415 / 14,230 |
| 20-50 | +4.2 [+3.7, +4.9] | 15,382 / 16,384 |
| 50-100 | +2.3 [+1.9, +2.7] | 24,820 / 29,138 |
| 100 and up | +2.1 [+1.5, +2.6] | 15,962 / 18,125 |
| all covered (S >= 20) | +4.3 [+4.1, +4.6] | 69,579 / 77,877 |

Stack-neutral as a share of all covered: +0.48 [+0.37, +0.60]. Under-20 minus 100-and-up: +9.1 [+8.2, +10.1]. Verdict: falls across the 4 stack bins (point estimates); under-20 minus 100-and-up: above 0.

**H3 (surprise)**, stack-neutral, by the player's equity:

| equity | effect (pp) | n lost / won |
|---|---|---|
| under 0.4 | +2.1 [+1.1, +3.1] | 9,688 / 2,323 |
| 0.4-0.6 | +1.4 [+0.4, +2.3] | 3,103 / 3,172 |
| over 0.6 | +2.2 [+1.4, +3.0] | 3,171 / 12,630 |

Favorite (over 0.6) minus underdog (under 0.4): +0.2 [-1.1, +1.4]. Slope: +0.05 [-0.16, +0.27] pp per 0.1 equity. Verdict: flat: interval within +-2.

**H4 (size)**, stack-neutral, by pot at stake S:

| S (BB) | effect (pp) | n lost / won |
|---|---|---|
| 20-50 | +1.6 [+1.0, +2.1] | 11,617 / 13,407 |
| 50 and up | +3.4 [+2.3, +4.5] | 4,345 / 4,718 |

50+ minus 20-50: +1.8 [+0.7, +3.0]. Slope: +2.00 [+1.07, +2.90] pp per unit of ln S (x2.7 in S). Verdict: larger for big pots: interval above 0.

**H5 (decay)**, stack-neutral, only players present all 20 hands:

| hands after | effect (pp) | n lost / won |
|---|---|---|
| 1-5 | +2.1 [+1.4, +2.7] | 9,370 / 10,668 |
| 6-10 | +1.2 [+0.6, +1.8] | 9,370 / 10,668 |
| 11-20 | +0.9 [+0.4, +1.4] | 9,370 / 10,668 |

Hands 1-5 minus 11-20: +1.2 [+0.5, +1.9]. Verdict: fades: hands 1-5 minus 11-20 above 0; hands 11-20 still above 0.

**Checks** (stack-neutral):

| check | effect (pp) | n lost / won |
|---|---|---|
| 1. balance, hands -5 to -1 (should be ~0) | +0.5 [-0.0, +0.9] | 16,165 / 18,911 |
| 1. balance, hands -20 to -1 (should be ~0) | +0.3 [-0.1, +0.6] | 16,165 / 18,911 |
| 2. diff-in-diff, hands 1-5 minus hands -20 to -1 | +1.8 [+1.2, +2.4] | 15,839 / 17,963 |
| 4. stricter: left if lost >= 150 | +2.3 [+1.6, +3.1] | 7,545 / 8,637 |
| 5. split half, buckets 0-49 | +1.7 [+1.1, +2.5] | 7,857 / 8,872 |
| 5. split half, buckets 50-99 | +2.4 [+1.6, +3.1] | 8,105 / 9,253 |

Check 3, attrition (weighted share with data, by outcome; Lee bounds when the gap is over 1 pp):

| window | losers with data (%) | winners with data (%) | gap (pp) | Lee bounds (pp) |
|---|---|---|---|---|
| 1-5 | 98.1 | 95.3 | +2.82 | [+0.4, +2.9] (trim losers) |
| H5 1-5 | 58.2 | 56.2 | +2.00 | [+0.4, +3.1] (trim losers) |
| H5 6-10 | 58.2 | 56.2 | +2.00 | [-0.5, +2.1] (trim losers) |
| H5 11-20 | 58.2 | 56.2 | +2.00 | [-0.4, +1.7] (trim losers) |

## Hypotheses: `vpip_adj`, hands 1-5 after the all-in

**H1 (existence), stack-neutral:** +2.7 [+2.0, +3.5] pp, n 15,962 / 18,125. Above 0? yes: interval above 0. Size: meaningful: interval above +1.

**H2 (stack share)**, by chips left if lost:

| left if lost (BB) | effect (pp) | n lost / won |
|---|---|---|
| under 20 | +7.5 [+6.5, +8.5] | 13,415 / 14,230 |
| 20-50 | +3.9 [+3.2, +4.8] | 15,382 / 16,384 |
| 50-100 | +2.9 [+2.4, +3.5] | 24,820 / 29,138 |
| 100 and up | +2.7 [+2.0, +3.5] | 15,962 / 18,125 |
| all covered (S >= 20) | +4.0 [+3.6, +4.3] | 69,579 / 77,877 |

Stack-neutral as a share of all covered: +0.69 [+0.52, +0.87]. Under-20 minus 100-and-up: +4.8 [+3.5, +6.0]. Verdict: falls across the 4 stack bins (point estimates); under-20 minus 100-and-up: above 0.

**H3 (surprise)**, stack-neutral, by the player's equity:

| equity | effect (pp) | n lost / won |
|---|---|---|
| under 0.4 | +2.4 [+1.0, +3.8] | 9,688 / 2,323 |
| 0.4-0.6 | +1.6 [+0.4, +2.8] | 3,103 / 3,172 |
| over 0.6 | +3.3 [+2.2, +4.3] | 3,171 / 12,630 |

Favorite (over 0.6) minus underdog (under 0.4): +0.9 [-0.9, +2.6]. Slope: +0.21 [-0.13, +0.51] pp per 0.1 equity. Verdict: unclear: not flat, sign not shown.

**H4 (size)**, stack-neutral, by pot at stake S:

| S (BB) | effect (pp) | n lost / won |
|---|---|---|
| 20-50 | +1.9 [+1.0, +2.7] | 11,617 / 13,407 |
| 50 and up | +5.1 [+3.6, +6.3] | 4,345 / 4,718 |

50+ minus 20-50: +3.2 [+1.6, +4.8]. Slope: +2.51 [+1.32, +3.72] pp per unit of ln S (x2.7 in S). Verdict: larger for big pots: interval above 0.

**H5 (decay)**, stack-neutral, only players present all 20 hands:

| hands after | effect (pp) | n lost / won |
|---|---|---|
| 1-5 | +2.4 [+1.6, +3.2] | 9,370 / 10,668 |
| 6-10 | +1.6 [+0.7, +2.4] | 9,370 / 10,668 |
| 11-20 | +1.2 [+0.5, +1.8] | 9,370 / 10,668 |

Hands 1-5 minus 11-20: +1.3 [+0.5, +2.1]. Verdict: fades: hands 1-5 minus 11-20 above 0; hands 11-20 still above 0.

**Checks** (stack-neutral):

| check | effect (pp) | n lost / won |
|---|---|---|
| 1. balance, hands -5 to -1 (should be ~0) | +1.0 [+0.3, +1.6] | 16,165 / 18,911 |
| 1. balance, hands -20 to -1 (should be ~0) | +0.8 [+0.3, +1.3] | 16,165 / 18,911 |
| 2. diff-in-diff, hands 1-5 minus hands -20 to -1 | +2.0 [+1.2, +2.6] | 15,839 / 17,963 |
| 4. stricter: left if lost >= 150 | +3.1 [+2.0, +4.1] | 7,545 / 8,637 |
| 5. split half, buckets 0-49 | +2.6 [+1.6, +3.6] | 7,857 / 8,872 |
| 5. split half, buckets 50-99 | +2.9 [+1.9, +3.9] | 8,105 / 9,253 |

Check 3, attrition (weighted share with data, by outcome; Lee bounds when the gap is over 1 pp):

| window | losers with data (%) | winners with data (%) | gap (pp) | Lee bounds (pp) |
|---|---|---|---|---|
| 1-5 | 98.1 | 95.3 | +2.82 | [+0.7, +3.9] (trim losers) |
| H5 1-5 | 58.2 | 56.2 | +2.00 | [+0.4, +3.7] (trim losers) |
| H5 6-10 | 58.2 | 56.2 | +2.00 | [-0.5, +2.8] (trim losers) |
| H5 11-20 | 58.2 | 56.2 | +2.00 | [-0.8, +2.3] (trim losers) |

## Hypotheses: `raise_freq_adj`, hands 1-5 after the all-in

**H1 (existence), stack-neutral:** +2.0 [+1.5, +2.5] pp, n 15,952 / 18,108. Above 0? yes: interval above 0. Size: meaningful: interval above +1.

**H2 (stack share)**, by chips left if lost:

| left if lost (BB) | effect (pp) | n lost / won |
|---|---|---|
| under 20 | +10.6 [+9.9, +11.3] | 13,398 / 14,215 |
| 20-50 | +4.3 [+3.8, +4.8] | 15,367 / 16,370 |
| 50-100 | +2.0 [+1.7, +2.4] | 24,814 / 29,124 |
| 100 and up | +2.0 [+1.5, +2.5] | 15,952 / 18,108 |
| all covered (S >= 20) | +4.1 [+3.9, +4.3] | 69,531 / 77,817 |

Stack-neutral as a share of all covered: +0.49 [+0.38, +0.60]. Under-20 minus 100-and-up: +8.6 [+7.7, +9.4]. Verdict: falls across the 4 stack bins (point estimates); under-20 minus 100-and-up: above 0.

**H3 (surprise)**, stack-neutral, by the player's equity:

| equity | effect (pp) | n lost / won |
|---|---|---|
| under 0.4 | +2.0 [+1.1, +3.0] | 9,682 / 2,322 |
| 0.4-0.6 | +1.5 [+0.6, +2.3] | 3,102 / 3,169 |
| over 0.6 | +2.2 [+1.4, +2.8] | 3,168 / 12,617 |

Favorite (over 0.6) minus underdog (under 0.4): +0.2 [-1.1, +1.3]. Slope: +0.06 [-0.15, +0.26] pp per 0.1 equity. Verdict: flat: interval within +-2.

**H4 (size)**, stack-neutral, by pot at stake S:

| S (BB) | effect (pp) | n lost / won |
|---|---|---|
| 20-50 | +1.5 [+1.0, +2.0] | 11,609 / 13,396 |
| 50 and up | +3.4 [+2.5, +4.4] | 4,343 / 4,712 |

50+ minus 20-50: +1.9 [+0.9, +3.0]. Slope: +2.02 [+1.13, +2.90] pp per unit of ln S (x2.7 in S). Verdict: larger for big pots: interval above 0.

**H5 (decay)**, stack-neutral, only players present all 20 hands:

| hands after | effect (pp) | n lost / won |
|---|---|---|
| 1-5 | +2.1 [+1.5, +2.7] | 9,370 / 10,668 |
| 6-10 | +1.1 [+0.5, +1.7] | 9,370 / 10,668 |
| 11-20 | +0.9 [+0.5, +1.3] | 9,370 / 10,668 |

Hands 1-5 minus 11-20: +1.2 [+0.6, +1.8]. Verdict: fades: hands 1-5 minus 11-20 above 0; hands 11-20 still above 0.

**Checks** (stack-neutral):

| check | effect (pp) | n lost / won |
|---|---|---|
| 1. balance, hands -5 to -1 (should be ~0) | +0.2 [-0.2, +0.7] | 16,160 / 18,899 |
| 1. balance, hands -20 to -1 (should be ~0) | +0.2 [-0.2, +0.4] | 16,160 / 18,899 |
| 2. diff-in-diff, hands 1-5 minus hands -20 to -1 | +1.9 [+1.3, +2.4] | 15,824 / 17,937 |
| 4. stricter: left if lost >= 150 | +2.3 [+1.6, +3.0] | 7,541 / 8,625 |
| 5. split half, buckets 0-49 | +2.0 [+1.4, +2.7] | 7,854 / 8,864 |
| 5. split half, buckets 50-99 | +2.0 [+1.3, +2.7] | 8,098 / 9,244 |

Check 3, attrition (weighted share with data, by outcome; Lee bounds when the gap is over 1 pp):

| window | losers with data (%) | winners with data (%) | gap (pp) | Lee bounds (pp) |
|---|---|---|---|---|
| 1-5 | 98.1 | 95.3 | +2.82 | [+0.5, +2.8] (trim losers) |
| H5 1-5 | 58.2 | 56.2 | +2.00 | [+0.4, +3.0] (trim losers) |
| H5 6-10 | 58.2 | 56.2 | +2.00 | [-0.4, +2.0] (trim losers) |
| H5 11-20 | 58.2 | 56.2 | +2.00 | [-0.4, +1.6] (trim losers) |

## Leaving and reload

`left_now` = not dealt into any of the table's next 3 hands. `gone_20` = absent from hands +16 to +20. Reload = next-hand stack more than 15 BB above the expected stack (stack - S after a loss, stack + S after a win). Auto top-up exists, so reload is descriptive only.

| sample | left_now (pp) | gone_20 (pp) | reload (pp) | n lost / won (reload) |
|---|---|---|---|---|
| stack-neutral | -0.9 [-1.3, -0.5] | -1.2 [-2.4, -0.0] | -0.2 [-0.5, +0.3] | 15,962 / 18,125 |
| stack-shocked | +0.2 [-0.1, +0.6] | +3.9 [+3.0, +4.8] | +28.0 [+27.0, +28.8] | 53,617 / 59,752 |
| all covered | -0.0 [-0.3, +0.2] | +2.6 [+1.9, +3.4] | +21.4 [+20.7, +22.1] | 69,579 / 77,877 |

## Sanity checks

**(a) Loss rate vs 1 - equity.** If only the run-out decides who loses, these match, and the inverse weights average to about 1 in each group.

| sample | n | loss rate (%) | expected (%) | mean weight, losers | mean weight, winners |
|---|---|---|---|---|---|
| all covered | 152,821 | 46.93 | 47.32 | 0.983 | 1.003 |
| left if lost under 20 | 29,149 | 49.10 | 49.38 | 0.994 | 1.002 |
| left if lost 20-50 | 32,763 | 48.19 | 48.51 | 0.986 | 1.006 |
| left if lost 50-100 | 55,530 | 45.62 | 46.14 | 0.979 | 1.013 |
| left if lost 100 and up | 35,379 | 46.05 | 46.39 | 0.979 | 0.987 |
| left if lost 150 and up | 16,833 | 45.71 | 45.94 | 0.984 | 0.987 |
| stack-neutral, present all 20 | 20,038 | 46.76 | 46.44 | 1.005 | 0.979 |
| stack-neutral, equity under 0.4 | 12,327 | 80.32 | 79.52 | 1.009 | 0.935 |
| stack-neutral, equity 0.4-0.6 | 6,499 | 48.84 | 49.99 | 0.974 | 1.021 |
| stack-neutral, equity over 0.6 | 16,553 | 19.43 | 20.30 | 0.958 | 1.012 |
| stack-neutral, S 20-50 | 25,866 | 45.82 | 46.58 | 0.968 | 1.000 |
| stack-neutral, S 50 and up | 9,513 | 46.68 | 45.87 | 1.009 | 0.950 |
| stack-neutral, buckets 0-49 | 17,371 | 46.24 | 46.50 | 0.985 | 0.979 |
| stack-neutral, buckets 50-99 | 18,008 | 45.86 | 46.28 | 0.972 | 0.994 |

**(b) Balance:** see check 1 in each hypothesis section.

**(c) Next-hand stack, stack-neutral sample.** Weighted mean: losers 172.5 BB, winners 258.1 BB (raw: 171.7 vs 258.8). Losers with a next hand under 100 BB: 0.26% of 15,962. Losers whose next stack is more than 1 BB below stack - S: 1.33%.

**(d) n per cell:** every table above gives n lost / won.

## Deviations and choices

- Position norms use the kept sites' rows outside the test split (bucket < 90 and day < 20), all S >= 20, both players, as `tilt_report.main` does. The effects themselves use all rows (train and test): the pre-registration names no split.
- Range ends: equity 0.05-0.95 and 0.4-0.6 include both ends; 'under' and 'over' are strict; 20-50 and 50-100 include the low end only.
- The bootstrap uses one set of 500 player weights for every estimate, so differences between estimates (favorite minus underdog, etc.) get intervals from the same draws.
- H3 and H4 slopes: weighted straight-line fit of the outcome on equity (or ln S), done separately for losers and winners; the slope of the effect is losers' slope minus winners' slope.
- H2 has no stated decision rule. Verdict reads the 4 point estimates in order plus the interval of under-20 minus 100-and-up. H4 and H5 likewise use the interval of the stated difference.
- Attrition: share with at least one hand in the window (for H5: present all 20 hands), weighted by the inverse weights. Lee bounds are point bounds only (no interval). They trim by weight, not by fractional rows.
- Reload and next-hand stack use the player's first hand back at the table; rows without one are left out.
- Leaving outcomes skip rows where the table recording stops or pauses first (NaN in the saved rows).
- Check 6 (a second, independent implementation) is not part of this script.

Runtime: 0.2 min (loading 0.1 min).
