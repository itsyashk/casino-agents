# Loss size, streaks, fixed effects and PGSI (planned 2026-11-19, issue #124)

Loss minus win, in points. 95% ranges from 500 player-bootstrap repeats (seed 0). Further analysis, planned after the main results: not confirmatory.

## Reading

1. Loss size. Raise effect for stakes below, at and above the player's own median: E +23.9, +21.1, +23.9; N +12.6, +12.5, +26.5. Spread E 2.8, N 14.0 points. Expectation "the three groups within 10 points of each other on raise in both data sets" (terciles are impossible, see the report): failed.
2. Streaks. Raise effect at 0, 1, 2, 3+ losses before: E +19.4, +31.4, +35.1, +22.2; N +15.3, +18.9, +20.2, +9.4. Expectation "at least as large at 1 and 2 as at 0, and falling at 3 or more in at least one data set": held (rise part held, fall part held).
3. Regression, raise. Loss coefficient column 1 to column 3 (fixed effects): E +23.0 to +23.5; N +16.1 to +18.7. Loss x habit (per SD) E +27.4 [+24.8, +29.8], N +29.2 [+26.5, +31.1]. Loss x above start (N) +23.7 [+17.7, +29.9]. Expectation "columns 2 and 3 within 5 points of column 1; loss x habit positive with its range above 0 in both; loss x above start positive in N": held (within 5: held; habit: held; above start: held).
4. PGSI. Raise effect for PGSI 0, 1-2, 3-7, 8+: +15.6, +18.6, +15.0, +13.1. Slope per PGSI point -0.25 [-0.76, +0.29]. Expectation "the slope's 95% interval includes 0": held.

## 1. Loss size, E

**E** (loss minus win, points; 95% range)

| stake relative to own median | raise | stop | bets (win / loss) |
|---|---|---|---|
| below own median | +23.9 [+17.3, +30.8] | -0.2 [-2.1, +1.4] | 30,070 / 20,900 |
| at own median | +21.1 [+16.9, +25.6] | +1.4 [+0.2, +2.7] | 30,715 / 19,479 |
| above own median | +23.9 [+18.3, +30.2] | +1.2 [-0.5, +2.7] | 41,069 / 22,221 |

## 1. Loss size, N

**N** (loss minus win, points; 95% range)

| stake relative to own median | raise | stop | bets (win / loss) |
|---|---|---|---|
| below own median | +12.6 [+6.7, +18.4] | +1.8 [-2.1, +5.7] | 1,857 / 2,711 |
| at own median | +12.5 [+9.7, +14.9] | -4.5 [-6.1, -2.6] | 5,839 / 6,782 |
| above own median | +26.5 [+21.7, +30.7] | -6.9 [-10.5, -4.0] | 2,128 / 2,274 |

## 2. Losing streaks, E

**E** (loss minus win, points; 95% range)

| losses in a row just before the bet | raise | stop | bets (win / loss) |
|---|---|---|---|
| 0 losses before | +19.4 [+15.2, +24.1] | +0.6 [-0.8, +1.8] | 74,357 / 34,879 |
| 1 losses before | +31.4 [+25.0, +37.6] | +1.7 [-0.0, +3.2] | 16,855 / 13,370 |
| 2 losses before | +35.1 [+27.9, +42.7] | +0.0 [-1.9, +2.2] | 5,732 / 6,172 |
| 3+ losses before | +22.2 [+16.3, +28.4] | +1.8 [-0.0, +3.8] | 4,910 / 8,179 |

## 2. Losing streaks, N

**N** (loss minus win, points; 95% range)

| losses in a row just before the bet | raise | stop | bets (win / loss) |
|---|---|---|---|
| 0 losses before | +15.3 [+11.7, +18.4] | -4.3 [-6.1, -2.5] | 5,670 / 6,227 |
| 1 losses before | +18.9 [+15.1, +22.5] | -1.7 [-3.9, +0.4] | 2,419 / 2,930 |
| 2 losses before | +20.2 [+15.2, +25.3] | -1.8 [-5.6, +1.5] | 1,017 / 1,268 |
| 3+ losses before | +9.4 [+4.7, +13.9] | -7.1 [-13.8, -0.2] | 718 / 1,342 |

## 3. Regression, E, raise

**E, raise** (outcome = 100 if raise; coefficient with player-clustered standard error)

| | 1 loss only | 2 plus controls | 3 plus player fixed effects | 4 plus loss x habit |
|---|---|---|---|---|
| loss | +23.0 (2.6) | +23.0 (2.5) | +23.5 (2.6) | +26.2 (1.4) |
| log stake / median |  | -6.7 (0.6) | -7.2 (0.6) | -7.9 (0.7) |
| log bet number |  | +1.9 (0.3) | +1.4 (0.2) | +0.9 (0.4) |
| habit (per SD) |  |  |  | -11.4 (0.8) |
| loss x habit |  |  |  | +27.4 (1.3) |
| bets | 164,454 | 164,454 | 164,454 | 110,289 |
| players | 2,642 | 2,642 | 2,642 | 1,425 |

95% ranges (bootstrap) for the terms that matter:

- loss: col 1 +23.0 [+18.3, +27.9]; col 2 +23.0 [+18.3, +27.9]; col 3 +23.5 [+18.7, +28.5]; col 4 +26.2 [+23.4, +28.8]
- loss x habit: col 4 +27.4 [+24.8, +29.8]
(controls: win-chance decile dummies, log stake over the player's median stake, log bet number in the session)

## 3. Regression, E, stop

**E, stop** (outcome = 100 if stop; coefficient with player-clustered standard error)

| | 1 loss only | 2 plus controls | 3 plus player fixed effects | 4 plus loss x habit |
|---|---|---|---|---|
| loss | +0.8 (0.6) | +0.9 (0.6) | +0.4 (0.6) | +0.8 (0.4) |
| log stake / median |  | +1.0 (0.2) | +0.9 (0.2) | +1.0 (0.2) |
| log bet number |  | -6.5 (0.2) | -2.9 (0.2) | -0.8 (0.2) |
| habit (per SD) |  |  |  | +1.3 (0.3) |
| loss x habit |  |  |  | -3.2 (0.4) |
| bets | 164,454 | 164,454 | 164,454 | 110,289 |
| players | 2,642 | 2,642 | 2,642 | 1,425 |

95% ranges (bootstrap) for the terms that matter:

- loss: col 1 +0.8 [-0.5, +1.9]; col 2 +0.9 [-0.5, +2.1]; col 3 +0.4 [-0.9, +1.6]; col 4 +0.8 [-0.0, +1.6]
- loss x habit: col 4 -3.2 [-4.1, -2.4]
(controls: win-chance decile dummies, log stake over the player's median stake, log bet number in the session)

## 3. Regression, N, raise

**N, raise** (outcome = 100 if raise; coefficient with player-clustered standard error)

| | 1 loss only | 2 plus controls | 3 plus player fixed effects | 4 plus loss x habit | 5 plus loss x above start |
|---|---|---|---|---|---|
| loss | +16.1 (1.6) | +15.8 (1.5) | +18.7 (1.8) | +21.1 (1.0) | +8.1 (1.4) |
| log stake / median |  | -17.3 (1.1) | -20.6 (1.0) | -18.4 (1.1) | -19.3 (1.1) |
| log bet number |  | +2.7 (0.6) | -1.2 (0.5) | -2.4 (0.8) | -1.3 (0.7) |
| habit (per SD) |  |  |  | -13.4 (1.3) |  |
| loss x habit |  |  |  | +29.2 (1.2) |  |
| above start |  |  |  |  | -10.9 (2.2) |
| loss x above start |  |  |  |  | +23.7 (3.1) |
| bets | 21,591 | 21,591 | 21,591 | 14,876 | 17,539 |
| players | 3,278 | 3,278 | 3,278 | 1,755 | 2,651 |

95% ranges (bootstrap) for the terms that matter:

- loss: col 1 +16.1 [+12.9, +18.9]; col 2 +15.8 [+12.6, +18.5]; col 3 +18.7 [+15.0, +22.0]; col 4 +21.1 [+19.2, +22.8]; col 5 +8.1 [+5.2, +10.6]
- loss x habit: col 4 +29.2 [+26.5, +31.1]
- loss x above start: col 5 +23.7 [+17.7, +29.9]
(controls: win-chance decile dummies, log stake over the player's median stake, log bet number in the session)

## 3. Regression, N, stop

**N, stop** (outcome = 100 if stop; coefficient with player-clustered standard error)

| | 1 loss only | 2 plus controls | 3 plus player fixed effects | 4 plus loss x habit | 5 plus loss x above start |
|---|---|---|---|---|---|
| loss | -3.7 (0.7) | -3.6 (0.7) | -2.0 (0.5) | -1.3 (0.5) | -2.8 (0.8) |
| log stake / median |  | +1.4 (0.7) | +1.0 (0.4) | +1.7 (0.4) | +1.4 (0.4) |
| log bet number |  | -4.0 (0.2) | +9.8 (0.5) | +8.7 (0.7) | +9.6 (0.6) |
| habit (per SD) |  |  |  | +1.4 (0.9) |  |
| loss x habit |  |  |  | -1.4 (0.4) |  |
| above start |  |  |  |  | +2.7 (1.0) |
| loss x above start |  |  |  |  | +2.7 (1.0) |
| bets | 21,591 | 21,591 | 21,591 | 14,876 | 17,539 |
| players | 3,278 | 3,278 | 3,278 | 1,755 | 2,651 |

95% ranges (bootstrap) for the terms that matter:

- loss: col 1 -3.7 [-5.2, -2.2]; col 2 -3.6 [-5.1, -2.2]; col 3 -2.0 [-3.0, -1.2]; col 4 -1.3 [-2.2, -0.4]; col 5 -2.8 [-4.4, -1.3]
- loss x habit: col 4 -1.4 [-2.2, -0.5]
- loss x above start: col 5 +2.7 [+0.9, +4.8]
(controls: win-chance decile dummies, log stake over the player's median stake, log bet number in the session)

## 4. PGSI gradient (N)

**N by PGSI band** (loss minus win, points; 95% range)

| PGSI band | raise | stop | bets (win / loss) |
|---|---|---|---|
| 0 | +15.6 [+10.5, +20.7] | -3.4 [-5.5, -1.2] | 3,771 / 4,284 |
| 1-2 | +18.6 [+12.9, +23.8] | -2.9 [-5.6, -0.3] | 2,826 / 3,402 |
| 3-7 | +15.0 [+9.2, +21.6] | -5.5 [-9.3, -2.4] | 2,237 / 2,788 |
| 8+ | +13.1 [+6.7, +20.3] | -2.7 [-7.1, +0.8] | 990 / 1,293 |

8+ minus 0: raise -2.5 [-10.1, +6.1], stop +0.7 [-4.3, +4.6].

Slope of the loss effect per PGSI point: raise -0.25 [-0.76, +0.29], stop -0.16 [-0.53, +0.15].

## Check on the habit column (E, median split of all trial bets; the paper's +45.0 and +3.2 use the held-out 30% of players, so they differ a little)

- stronger half: +48.5 [+41.4, +54.9]
- other half: +3.3 [+0.6, +6.0]
