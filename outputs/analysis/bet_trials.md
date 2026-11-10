# Bet trials: what a random win does to the next decision

Pre-registered in `context/prereg-bet-trials-2026-11-09.md`. Made by `python -m analysis.bet_trials`.

**How to read the numbers.** In dice and roulette the player picks the odds, and then luck alone decides the result. So each bet is a small randomized trial. We weight each bet by 1 / (chance of the result it got): 1/p for a win, 1/(1-p) for a loss. This is inverse-probability weighting (IPW). It makes winners and losers stand for the same mix of bets. Each effect is the weighted share after a **win minus** the weighted share after a **loss**, in percentage points (pp) unless noted. Brackets are 95% intervals from 500 bootstrap repeats that resample players. 'After loss / after win' gives the two weighted levels. **E** = Etheroll real-money dice. **N** = Newall lab roulette (gifted bonus).

Samples: E has 164,454 trial bets from 2,642 players (of 185,841 bets by 2,652 players). N has 21,591 trial spins from 3,278 players (of 29,875 spins by 3,802 players).

## Forecast targets

| id | what | WIN minus LOSS [95%] | n win / loss |
|---|---|---|---|
| F1 | E stop | -0.82 [-1.93, +0.53] | 101,854 / 62,600 |
| F2 | N stop | +3.68 [+2.24, +5.24] | 9,824 / 11,767 |
| F3 | E go on and raise stake | -22.97 [-27.90, -18.25] | 101,854 / 62,600 |
| F4 | N go on and raise stake | -16.08 [-18.90, -12.89] | 9,824 / 11,767 |
| F5 | E go on and lower stake | +9.44 [+6.38, +13.10] | 101,854 / 62,600 |
| F6 | N go on and lower stake | +6.72 [+4.67, +8.56] | 9,824 / 11,767 |
| F7 | E go on with a longer shot | -1.36 [-3.41, +0.45] | 101,854 / 62,600 |
| F8 | N go on with a longer shot (fewer numbers) | +1.53 [+0.60, +2.42] | 9,824 / 11,767 |
| F9 | E stop, p < 0.3 | +1.01 [-0.82, +3.13] | 2,045 / 11,867 |
| F10 | E stop, p > 0.7 | -5.06 [-6.51, -3.82] | 58,022 / 11,338 |
| F11 | E bias for stop (naive minus F1) | +1.50 [+0.63, +2.43] | 101,854 / 62,600 |
| F12 | E first bet: any new session in 30 days (pp) | +18.98 [+13.13, +24.20] | 1,434 / 738 |
| F13 | E first bet: 100 x log(1 + further bets in 30 days) | +57.52 [+37.57, +77.00] | 1,434 / 738 |
| F14 | N first spin: further spins (spins) | +0.11 [-1.35, +1.35] | 1,190 / 1,541 |

## H1-H3: main effects

**E, weighted:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -0.82 [-1.93, +0.53] | 13.75 / 12.93 | 101,854 / 62,600 | 2,642 |
| go on and raise the stake | -22.97 [-27.90, -18.25] | 41.40 / 18.43 | 101,854 / 62,600 | 2,642 |
| go on and lower the stake | +9.44 [+6.38, +13.10] | 14.62 / 24.06 | 101,854 / 62,600 | 2,642 |
| go on with a longer shot | -1.36 [-3.41, +0.45] | 22.16 / 20.80 | 101,854 / 62,600 | 2,642 |
| go on with a safer bet | +0.98 [-2.68, +4.01] | 19.58 / 20.56 | 101,854 / 62,600 | 2,642 |
| log(next stake / this stake) x 100, among those who go on | -41.73 [-50.53, -33.32] | 27.07 / -14.65 | 88,913 / 55,073 | 1,996 |
| change in p (points), among those who go on | +1.92 [+1.08, +2.85] | -1.53 / 0.39 | 88,913 / 55,073 | 1,996 |

**N, weighted:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +3.68 [+2.24, +5.24] | 10.31 / 13.98 | 9,824 / 11,767 | 3,278 |
| go on and raise the stake | -16.08 [-18.90, -12.89] | 29.76 / 13.68 | 9,824 / 11,767 | 3,278 |
| go on and lower the stake | +6.72 [+4.67, +8.56] | 11.52 / 18.24 | 9,824 / 11,767 | 3,278 |
| go on with a longer shot | +1.53 [+0.60, +2.42] | 5.61 / 7.14 | 9,824 / 11,767 | 3,278 |
| go on with a safer bet | +0.03 [-1.28, +1.05] | 10.30 / 10.33 | 9,824 / 11,767 | 3,278 |
| log(next stake / this stake) x 100, among those who go on | -20.91 [-25.51, -15.84] | 14.23 / -6.68 | 8,620 / 10,520 | 2,674 |
| change in p (points), among those who go on | -0.64 [-1.29, +0.02] | 1.53 / 0.89 | 8,620 / 10,520 | 2,674 |

Secondary rows: log ratio is x 100 (about a percent change); change in p is in points.

**H1 (stop):** E: not shown (interval includes 0); N: yes, a win raises the chance of stopping.

**H2 (stake):** E raise: yes, a win lowers the chance to go on and raise the stake; E lower: yes, a win raises the chance to go on and lower the stake; N raise: yes, a win lowers the chance to go on and raise the stake; N lower: yes, a win raises the chance to go on and lower the stake.

**H3 (odds):** E: not shown (interval includes 0); N: yes, a win raises the chance to go on with a longer shot.

## H4: the naive comparison and its bias

Naive = the same difference with no weights. Bias = naive minus weighted. 'Material' = the bias interval excludes 0 and the bias is at least a quarter of the weighted effect.

| data | outcome | naive [95%] | weighted | bias [95%] | material? |
|---|---|---|---|---|---|
| E | stop | +0.68 [-0.79, +2.03] | -0.82 | +1.50 [+0.63, +2.43] | yes |
| E | go on and raise the stake | -25.69 [-31.36, -20.33] | -22.97 | -2.72 [-4.25, -0.92] | no |
| E | go on and lower the stake | +11.36 [+8.55, +14.50] | +9.44 | +1.92 [+0.93, +3.03] | no |
| E | go on with a longer shot | +6.15 [+3.92, +8.37] | -1.36 | +7.51 [+6.12, +8.77] | yes |
| E | go on with a safer bet | -4.30 [-7.37, -1.36] | +0.98 | -5.28 [-8.61, -2.62] | yes |
| N | stop | +1.66 [+0.72, +2.62] | +3.68 | -2.02 [-3.08, -0.97] | yes |
| N | go on and raise the stake | -16.38 [-18.93, -13.51] | -16.08 | -0.30 [-1.28, +0.49] | no |
| N | go on and lower the stake | +8.96 [+7.18, +10.70] | +6.72 | +2.24 [+1.37, +3.04] | yes |
| N | go on with a longer shot | +3.75 [+2.88, +4.58] | +1.53 | +2.22 [+1.50, +2.97] | yes |
| N | go on with a safer bet | -4.18 [-5.15, -3.35] | +0.03 | -4.22 [-5.00, -3.51] | yes |

## H5: lab vs real money

| outcome | E | N | verdict |
|---|---|---|---|
| stop | -0.82 [-1.93, +0.53] | +3.68 [+2.24, +5.24] | lab only |
| go on and raise the stake | -22.97 [-27.90, -18.25] | -16.08 [-18.90, -12.89] | carried over |
| go on and lower the stake | +9.44 [+6.38, +13.10] | +6.72 [+4.67, +8.56] | carried over |
| go on with a longer shot | -1.36 [-3.41, +0.45] | +1.53 [+0.60, +2.42] | lab only |
| go on with a safer bet | +0.98 [-2.68, +4.01] | +0.03 [-1.28, +1.05] | neither shown |

## H6: size of the win (E, by the odds of the trial bet)

**long shot p < 0.3:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +1.01 [-0.82, +3.13] | 11.25 / 12.26 | 2,045 / 11,867 | 628 |
| go on and raise the stake | -2.25 [-5.59, +0.71] | 29.64 / 27.40 | 2,045 / 11,867 | 628 |
| go on and lower the stake | +3.77 [+1.72, +6.51] | 8.70 / 12.46 | 2,045 / 11,867 | 628 |
| go on with a longer shot | +0.44 [-1.84, +3.31] | 17.42 / 17.86 | 2,045 / 11,867 | 628 |
| go on with a safer bet | +8.33 [+4.21, +12.91] | 45.21 / 53.54 | 2,045 / 11,867 | 628 |

**middle 0.3-0.7:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +2.50 [+1.02, +4.11] | 11.49 / 13.99 | 41,787 / 39,395 | 2,038 |
| go on and raise the stake | -35.76 [-42.46, -29.01] | 50.98 / 15.21 | 41,787 / 39,395 | 2,038 |
| go on and lower the stake | +18.35 [+13.80, +23.31] | 11.58 / 29.93 | 41,787 / 39,395 | 2,038 |
| go on with a longer shot | -0.34 [-1.87, +1.02] | 14.73 / 14.39 | 41,787 / 39,395 | 2,038 |
| go on with a safer bet | +3.36 [+1.00, +5.40] | 14.97 / 18.33 | 41,787 / 39,395 | 2,038 |

**safe p > 0.7:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -5.06 [-6.51, -3.82] | 16.88 / 11.82 | 58,022 / 11,338 | 1,753 |
| go on and raise the stake | -12.19 [-17.16, -7.83] | 32.59 / 20.40 | 58,022 / 11,338 | 1,753 |
| go on and lower the stake | +0.17 [-3.07, +3.85] | 19.35 / 19.51 | 58,022 / 11,338 | 1,753 |
| go on with a longer shot | -2.83 [-6.96, +1.15] | 31.76 / 28.93 | 58,022 / 11,338 | 1,753 |
| go on with a safer bet | -3.35 [-9.50, +2.58] | 19.84 / 16.49 | 58,022 / 11,338 | 1,753 |

**Long shot minus safe bet:**

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +6.07 [+3.84, +8.53] |  | 2,045 / 11,867 |  |
| go on and raise the stake | +9.94 [+4.22, +16.41] |  | 2,045 / 11,867 |  |
| go on and lower the stake | +3.60 [-0.54, +8.06] |  | 2,045 / 11,867 |  |
| go on with a longer shot | +3.27 [-1.02, +8.17] |  | 2,045 / 11,867 |  |
| go on with a safer bet | +11.68 [+4.20, +19.87] |  | 2,045 / 11,867 |  |

## H7: winning the first bet

**E** (first-ever bet, a trial bet, on or before 2017-11-12, not on the first day of data or the day after a zero-bet day; outcomes over the next 30 days):

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| any new session in 30 days (pp) | +18.98 [+13.13, +24.20] | 45.10 / 64.08 | 1,434 / 738 | 2,172 |
| log(1 + further bets in 30 days) x 100 | +57.52 [+37.57, +77.00] | 176.42 / 233.94 | 1,434 / 738 | 2,172 |
| log(1 + further stake in ETH, 30 days) x 100 | +48.77 [+32.52, +65.51] | 123.44 / 172.21 | 1,434 / 738 | 2,172 |

**N** (first spin, a trial spin):

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| further spins (spins) | +0.11 [-1.35, +1.35] | 6.97 / 7.07 | 1,190 / 1,541 | 2,731 |
| further stake (GBP) | -0.13 [-1.11, +0.63] | 4.08 / 3.96 | 1,190 / 1,541 | 2,731 |
| stopped right away (pp) | +9.41 [+5.71, +13.33] | 13.34 / 22.75 | 1,190 / 1,541 | 2,731 |

Verdict signs (+ / - = interval excludes 0; 0 = includes 0): any new session in 30 days (pp): +; log(1 + further bets in 30 days) x 100: +; log(1 + further stake in ETH, 30 days) x 100: +; further spins (spins): 0; further stake (GBP): 0; stopped right away (pp): +.

## Lab: stop effect by balance if the spin loses

Terciles of (balance before - stake) over the N trial spins. Balances move in £0.10 steps, so the three groups are not equal in size.

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| low (<= 2.80) | +6.44 [+4.14, +8.83] | 7.96 / 14.40 | 3,288 / 3,978 | 1,792 |
| middle (2.80-4.30] | +3.86 [+1.24, +6.61] | 12.82 / 16.68 | 3,310 / 3,828 | 2,179 |
| high (> 4.30) | +0.70 [-1.44, +2.54] | 10.19 / 10.90 | 3,226 / 3,961 | 1,295 |

## Checks fixed in advance

**Check 1 scripts (E):**

*no doubling players:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -1.30 [-2.49, +0.08] | 14.54 / 13.24 | 94,765 / 55,709 | 2,618 |
| go on and raise the stake | -18.81 [-23.28, -14.73] | 38.00 / 19.20 | 94,765 / 55,709 | 2,618 |
| go on and lower the stake | +7.16 [+4.16, +10.64] | 15.41 / 22.57 | 94,765 / 55,709 | 2,618 |
| go on with a longer shot | -1.81 [-3.99, +0.27] | 23.71 / 21.91 | 94,765 / 55,709 | 2,618 |
| go on with a safer bet | +0.92 [-3.00, +4.24] | 20.83 / 21.75 | 94,765 / 55,709 | 2,618 |

*no top 1% players:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -1.69 [-2.82, -0.50] | 16.59 / 14.90 | 72,899 / 42,198 | 2,615 |
| go on and raise the stake | -20.76 [-23.86, -17.49] | 39.62 / 18.86 | 72,899 / 42,198 | 2,615 |
| go on and lower the stake | +8.20 [+6.17, +10.25] | 14.20 / 22.40 | 72,899 / 42,198 | 2,615 |
| go on with a longer shot | -3.75 [-5.40, -2.21] | 24.34 / 20.59 | 72,899 / 42,198 | 2,615 |
| go on with a safer bet | +4.78 [+3.26, +6.37] | 17.12 / 21.89 | 72,899 / 42,198 | 2,615 |

*equal player weight:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -7.49 [-10.68, -4.74] | 52.81 / 45.32 | 101,854 / 62,600 | 2,642 |
| go on and raise the stake | -5.95 [-7.62, -4.07] | 19.28 / 13.33 | 101,854 / 62,600 | 2,642 |
| go on and lower the stake | +2.19 [+1.10, +3.27] | 8.58 / 10.77 | 101,854 / 62,600 | 2,642 |
| go on with a longer shot | -1.03 [-2.60, +0.54] | 16.55 / 15.52 | 101,854 / 62,600 | 2,642 |
| go on with a safer bet | +5.31 [+4.12, +6.51] | 10.22 / 15.52 | 101,854 / 62,600 | 2,642 |

**Check 2 result seen (E):**

*next bet >= 30 s later or stop:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -0.82 [-1.94, +0.56] | 14.00 / 13.18 | 100,550 / 60,966 | 2,642 |
| go on and raise the stake | -23.42 [-28.39, -18.64] | 41.85 / 18.43 | 100,550 / 60,966 | 2,642 |
| go on and lower the stake | +9.60 [+6.48, +13.36] | 14.51 / 24.11 | 100,550 / 60,966 | 2,642 |
| go on with a longer shot | -1.43 [-3.52, +0.40] | 22.04 / 20.60 | 100,550 / 60,966 | 2,642 |
| go on with a safer bet | +0.97 [-2.69, +4.08] | 19.48 / 20.45 | 100,550 / 60,966 | 2,642 |

*next bet >= 60 s later or stop:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | -0.86 [-2.00, +0.55] | 14.28 / 13.42 | 99,141 / 59,362 | 2,642 |
| go on and raise the stake | -23.72 [-28.63, -18.86] | 42.11 / 18.39 | 99,141 / 59,362 | 2,642 |
| go on and lower the stake | +9.70 [+6.51, +13.50] | 14.45 / 24.14 | 99,141 / 59,362 | 2,642 |
| go on with a longer shot | -1.46 [-3.52, +0.42] | 21.95 / 20.50 | 99,141 / 59,362 | 2,642 |
| go on with a safer bet | +1.00 [-2.72, +4.17] | 19.36 / 20.36 | 99,141 / 59,362 | 2,642 |

**Check 3 placebo:**

*E:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| go on and raise the stake | -0.71 [-1.32, -0.19] | 32.29 / 31.59 | 100,169 / 61,703 | 2,133 |
| go on and lower the stake | +0.35 [-0.09, +0.84] | 22.56 / 22.91 | 100,169 / 61,703 | 2,133 |
| go on with a longer shot | +0.64 [+0.14, +1.15] | 24.07 / 24.71 | 100,169 / 61,703 | 2,133 |
| go on with a safer bet | +0.48 [-0.11, +1.07] | 22.98 / 23.46 | 100,169 / 61,703 | 2,133 |

*N:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| go on and raise the stake | +0.58 [-0.80, +2.02] | 21.43 / 22.02 | 8,634 / 10,226 | 2,689 |
| go on and lower the stake | +0.81 [-0.62, +2.35] | 19.66 / 20.47 | 8,634 / 10,226 | 2,689 |
| go on with a longer shot | +1.17 [-0.26, +2.63] | 12.67 / 13.84 | 8,634 / 10,226 | 2,689 |
| go on with a safer bet | +0.30 [-0.52, +1.15] | 6.32 / 6.62 | 8,634 / 10,226 | 2,689 |

**Check 4 lab arms (N):**

*control arms only:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +5.39 [+3.24, +7.67] | 9.24 / 14.63 | 3,777 / 4,489 | 1,211 |
| go on and raise the stake | -17.34 [-21.42, -12.80] | 31.60 / 14.26 | 3,777 / 4,489 | 1,211 |
| go on and lower the stake | +7.58 [+4.53, +10.39] | 11.70 / 19.27 | 3,777 / 4,489 | 1,211 |
| go on with a longer shot | +1.06 [-0.33, +2.43] | 5.84 / 6.90 | 3,777 / 4,489 | 1,211 |
| go on with a safer bet | -0.14 [-2.00, +1.57] | 10.68 / 10.54 | 3,777 / 4,489 | 1,211 |

*speed 2022:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +3.84 [-0.14, +7.83] | 15.08 / 18.92 | 1,538 / 1,752 | 652 |
| go on and raise the stake | -24.12 [-31.18, -15.63] | 36.96 / 12.84 | 1,538 / 1,752 | 652 |
| go on and lower the stake | +11.12 [+5.69, +15.74] | 9.12 / 20.23 | 1,538 / 1,752 | 652 |
| go on with a longer shot | +1.33 [-0.37, +3.01] | 3.75 / 5.08 | 1,538 / 1,752 | 652 |
| go on with a safer bet | -0.16 [-2.69, +2.31] | 9.59 / 9.43 | 1,538 / 1,752 | 652 |

*fun stops 2022:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +3.94 [+1.95, +5.74] | 7.75 / 11.69 | 3,923 / 4,639 | 1,153 |
| go on and raise the stake | -18.39 [-23.28, -13.08] | 31.28 / 12.89 | 3,923 / 4,639 | 1,153 |
| go on and lower the stake | +7.90 [+4.20, +11.24] | 11.82 / 19.72 | 3,923 / 4,639 | 1,153 |
| go on with a longer shot | +1.59 [-0.11, +3.29] | 5.94 / 7.53 | 3,923 / 4,639 | 1,153 |
| go on with a safer bet | -0.46 [-2.45, +1.20] | 10.42 / 9.96 | 3,923 / 4,639 | 1,153 |

*think 2023:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +3.40 [+1.10, +5.87] | 10.94 / 14.33 | 4,363 / 5,376 | 1,473 |
| go on and raise the stake | -11.38 [-14.84, -7.93] | 26.05 / 14.67 | 4,363 / 5,376 | 1,473 |
| go on and lower the stake | +4.19 [+1.80, +6.41] | 12.06 / 16.25 | 4,363 / 5,376 | 1,473 |
| go on with a longer shot | +1.54 [+0.13, +2.84] | 5.94 / 7.49 | 4,363 / 5,376 | 1,473 |
| go on with a safer bet | +0.54 [-1.04, +2.29] | 10.42 / 10.96 | 4,363 / 5,376 | 1,473 |

*think 2023, net-gain chance, win = net gain:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| stop | +3.55 [+1.88, +5.51] | 10.23 / 13.77 | 5,271 / 7,678 | 1,690 |
| go on and raise the stake | -8.32 [-11.13, -5.64] | 23.80 / 15.48 | 5,271 / 7,678 | 1,690 |
| go on and lower the stake | +2.01 [-0.13, +3.88] | 16.86 / 18.87 | 5,271 / 7,678 | 1,690 |
| go on with a longer shot | -0.09 [-1.32, +1.09] | 13.74 / 13.65 | 5,271 / 7,678 | 1,690 |
| go on with a safer bet | +0.84 [-0.89, +2.62] | 12.36 / 13.20 | 5,271 / 7,678 | 1,690 |

**Check 5 split halves:**

*E:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| half 0 | -0.12 [-1.87, +2.09] | 14.04 / 13.92 | 53,359 / 31,913 | 1,339 |
| half 1 | -1.58 [-2.78, -0.41] | 13.44 / 11.86 | 48,495 / 30,687 | 1,303 |

*N:*

| outcome | WIN minus LOSS [95%] | after loss / after win | n win / loss | players |
|---|---|---|---|---|
| half 0 | +5.03 [+2.93, +7.15] | 10.02 / 15.05 | 4,892 / 5,679 | 1,611 |
| half 1 | +2.34 [+0.61, +4.29] | 10.58 / 12.92 | 4,932 / 6,088 | 1,667 |

Check 5 same sign for H1 (stop) in both halves: E True, N True.

Check 6 (a second, independent implementation) is not part of this script.

## Calibration

If only chance decides the result, the win rate matches the mean p, and the mean weights (won/p and lost/(1-p)) are near 1. z = (wins - sum of p) / its standard deviation.

| sample | n | win rate (%) | mean p (%) | difference [95%] | z | mean weight win | mean weight loss |
|---|---|---|---|---|---|---|---|
| E all | 164,454 | 61.93 | 61.81 | +0.13 [-0.06, +0.30] | +1.19 | 1.003 | 0.997 |
| E long shot p < 0.3 | 13,912 | 14.70 | 14.32 | +0.38 [-0.22, +0.93] | +1.31 | 1.011 | 0.995 |
| E middle 0.3-0.7 | 81,182 | 51.47 | 51.26 | +0.21 [-0.08, +0.52] | +1.21 | 1.004 | 0.996 |
| E safe p > 0.7 | 69,360 | 83.65 | 83.68 | -0.02 [-0.31, +0.24] | -0.16 | 1.000 | 1.000 |
| N all | 21,591 | 45.50 | 46.04 | -0.54 [-1.15, +0.17] | -1.65 | 0.996 | 1.006 |
| N speed 2022 | 3,290 | 46.75 | 46.88 | -0.13 [-1.62, +1.62] | -0.16 | 1.002 | 0.998 |
| N fun stops 2022 | 8,562 | 45.82 | 46.03 | -0.21 [-1.22, +0.79] | -0.41 | 1.000 | 0.999 |
| N think 2023 | 9,739 | 44.80 | 45.76 | -0.96 [-1.92, -0.10] | -1.99 | 0.990 | 1.014 |
| N think 2023 net gain | 12,949 | 40.71 | 41.18 | -0.47 [-1.31, +0.38] | -1.14 | 0.998 | 1.011 |

## Data notes

- E: zero-bet days 2017-04-25, 2017-04-26, 2017-04-27, 2017-04-28, 2017-05-19, 2017-05-20, 2017-05-21, 2017-05-22, 2017-05-31; data end 2017-12-12 04:16:00. 19 otherwise-eligible bets dropped because their 30-minute window ran into the end or a zero-bet day. Check 1 drops 24 doubling players and 27 top-1% players.
- E: 2.1% of trial bets that go on have more than one bet at the next time stamp.
- N: 75.0% of spins are simple. Of simple spins, 96.4% keep at least £0.10 after a loss.
- N 2023 simple-spin rules: both say simple 10,027; payoff array only 8; odds rule only 4; neither 3,551. Simple spins where the payoff array's count of covered numbers differs from total_numbers_bet: 7. Payoff at the winning number equals the return on 100.00% of 2023 spins.

## Deviations and choices

- E next decision: if several bets share the next time stamp, the 'next bet' is the first of them in the files' order (each file read oldest first, ties kept in that order).
- E stop: no later bet within 30 minutes, so a gap of exactly 30:00 counts as going on. H7 'new session' uses a gap of 30 minutes or more, as written.
- E 30-minute window: dropped if (bet time + 30 min) is after the last time stamp in the data, or falls on a zero-bet day.
- E H7 further stake is reported as log(1 + ETH) x 100, like F13. N H7 further stake is in £ (no log).
- E H7 windows count bets in (first bet, first bet + 30 days], resolved or not.
- Raise / lower: next stake differs from this stake (to 1e-9). Longer / safer: next p lower / higher. In N the next spin's p is total_numbers_bet / 37 even when that spin is not simple.
- Placebo (check 3): compares this bet with the player's previous bet (any time before; in E, the previous row in time order), only for bets that have one. Raise, lower, longer and safer all reported.
- Check 1: a doubling = a lost bet followed by a next bet of exactly twice the stake; players with a run of 5 or more are dropped. Top 1% = players with more bets than the 99th percentile of bets per player. Equal weight: each player's IPW weights are divided by that player's number of trial bets (not by their weight total, which depends on the outcomes and biased the first version of this check).
- Check 2 keeps bets with no next bet (stops).
- Check 4 net-gain version: all 2023 spins (simple or not) with net-gain chance 0.02-0.98 and at least £0.10 left after a loss; p = numbers whose payout beats the stake / 37; longer / safer use that p too.
- N simple rule for 2022 studies: |average_odds - 0.03 - (36/n - 1)| < 0.006. 2023 uses the payoff array (all covered numbers pay the same).
- N sample filters: speed 2022 progress 'outro' with arm normal/delay; fun stops arms none/yellow/white minus the authors' two exclusions; 2023 analysed == 1. Control arms: normal, none, 0.
- Bootstrap: players drawn with replacement (multinomial counts), seed 0, one draw set per data set. In N the player set is the union of the main and net-gain samples.
- H6 bands: middle is 0.3 <= p <= 0.7. Long shot minus safe is added to read H6.
- Lab terciles are cut at the 1/3 and 2/3 quantiles of the trial spins (unweighted).
- Calibration difference: raw win rate minus mean p, with a player bootstrap interval.
