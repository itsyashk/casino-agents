# Red team of the stage 0 addiction score (not pre-registered)

Made by `python -m analysis.addiction_score_redteam`. It imports `analysis/addiction_score.py` and `analysis/bet_trials.py` and changes neither. Aim: break claim A (the score separates at-risk players on held-out players) and claim B (loss chasing does not mark problem gambling in the lab). AUC = the chance the score ranks a random at-risk player above a random other player (0.5 is a coin flip). All ranges are 95% percentile ranges from 500 bootstrap repeats over players (seed 0). Aggregates only. The bwin data stay local.

## Verdict table

| check | verdict | why |
|---|---|---|
| 1 split luck | survives, thin | lab AUC over 100 splits: mean 0.611, 95% of splits 0.546 to 0.660; the reported 0.609 is typical, but only 64% of splits pass the 0.60 mark. Palmer slots is luck (mean 0.42). Casino blackjack and roulette pass in 87% and 86% of splits, so their reported fail was bad luck. |
| 2 permutation | survives | shuffled-label AUC averages 0.502 (95th pct 0.570); real 0.609 beats 99.4% of shuffles (p 0.008). Palmer p 0.13, blackjack p 0.06. |
| 3 study confound | survives | study id alone 0.516 [0.440, 0.578]; score compared only inside the same study 0.612 [0.529, 0.681]; study fixed effects, markers part 0.608 [0.527, 0.677]; every study above 0.55. |
| 4 arms | weakened | arm fixed effects keep 0.610 [0.529, 0.678], but control arms only give 0.589 [0.459, 0.705] (range includes 0.50, only 115 held-out players). The primary score on control-arm held-out players: 0.570 [0.450, 0.685]; on the other arms 0.636 [0.528, 0.746]. The delay arm keeps only 20% of players. |
| 5a volume, lab | weakened | spins plus stake size alone reach 0.574 [0.498, 0.649]; gain of the score +0.036 [-0.029, +0.106] (includes 0). The report's spins-only baseline (0.457) was too weak a baseline. Behaviour markers alone: 0.621 [0.549, 0.688]. |
| 5b volume, casino | broken in 3 of 4 games | volume-only AUC (sessions, minutes, stakes, rounds) vs original score: blackjack 0.614 vs 0.580, roulette 0.647 vs 0.591, slots 0.670 vs 0.673, dice (Mystery Arena) 0.649 vs 0.694. Only dice has a clear gain (+0.044 [-0.007, +0.087]); pooled gain +0.028 [+0.006, +0.049]. |
| 5c volume, bwin | broken | volume-only 0.620 [0.540, 0.703] vs score 0.635 [0.558, 0.730]; gain +0.015 [-0.040, +0.077]. |
| 6 Banerjee label | weakened | dropping score-0 players: pooled 0.637 [0.612, 0.661], slots 0.651, dice 0.650 hold; blackjack 0.542 and roulette 0.558 drop to coin flips. The zeros follow the calendar (slots: 48% zero for players last seen 2020Q1, 13% for 2021Q2), so a 0 often means never scored. Whether the score is built from the same sessions cannot be tested (no snapshot dates). |
| 7a bwin: has any casino play | broken | has-any-casino-day-before-the-alert alone gives AUC 0.627 [0.614, 0.642] on all pairs (46% of cases, 21% of controls). The score is 0.635 [0.558, 0.730] on the kept players and 0.589 [0.569, 0.610] on all held-out pairs. |
| 7b bwin: all products | volume, not behaviour | all products: score 0.822 [0.793, 0.846], volume-only 0.821 [0.790, 0.846], gain +0.001 [-0.012, +0.011]. No row on or after the alert date is used (0 rows); dropping the last 14 or 30 days keeps the casino AUC at 0.619 and 0.612. |
| 8a claim B power | weakened | MDE 11.7 pp at 80% power (SE 4.2); the average chasing effect is 16 pp. The range -2.5 [-10.5, +5.4] rules out 8+ chasing more than 5.4 pp above PGSI 0, but cannot rule out 8+ chasing up to 10 pp less. |
| 8b claim B groupings | survives | 3+ minus 0 -1.2 [-8.2, +5.8]; per 10 PGSI points -2.5 [-7.7, +2.6]; study-adjusted 8+ minus 0 -4.3 [-12.1, +3.9]. By study the 8+ minus 0 difference runs from -16 to +6 pp, all ranges include 0. |
| 8c claim B definitions | weakened | size of stake change -5.1 [-22.2, +9.5], longer shots -0.7 [-4.9, +2.8], after two losses -5.7 [-20.5, +8.9]: all include 0. But when the player is behind the start balance, 8+ minus 0 is +8.0 [-0.7, +15.7], the range only just includes 0. |
| 8d selection of 8+ | survives | PGSI 8+ do not spin less: 42% have 5+ spins against 33% for PGSI 0, and 72% reach a trial spin against 64%. They do bust more (26% vs 12%). Weighting players equally gives +0.2 [-9.3, +8.7]. |
| 9 other (not pre-registered) | weakened | the score fades with more play: min 10 spins 0.593 [0.478, 0.712], min 20 spins 0.469 [0.283, 0.643]. One marker (mean win chance, longer shots) alone reaches 0.615 [0.541, 0.695], as good as all eight. The PGSI self-report chasing item does not predict behavioural chasing (+0.4 [-5.4, +6.3]). |

**Bugs.** No bug found in `analysis/addiction_score.py`. The reported AUCs for every data set were reproduced exactly with an independent fitting path, and the rebuilt bwin markers equal the original ones. Two weaknesses of design, not bugs: the volume baseline in the report (spins only) is weaker than real volume (spins and stakes), and the bwin pairing by rank leaves kept cases with shorter windows than kept controls.

## What the claims should say now

**A.** In the lab, a score built from play logs separates PGSI 8+ from PGSI 0 only weakly: held-out AUC about 0.61 (0.609 reported; mean 0.611 over 100 re-splits, 95% of splits between 0.55 and 0.66), above chance by a permutation test, and not caused by study or arm mix. It is not clearly better than one marker (choosing longer shots), not clearly better than stake size and spins, it fails the pass mark on about a third of splits, and it fades among players with 10 or more spins. In the casino sessions and bwin the score mostly tracks how much and how long people play (and, for bwin, whether they played casino at all), and the operator labels have calendar and zero-filling problems. So: a weak lab signal, and no evidence of a behaviour pattern specific to risk beyond volume and long shots.

**B.** In this lab roulette game everyone raises the stake after a loss (about 16 points), and PGSI 8+ players do not raise more than PGSI 0 players (-2.5 [-10.5, +5.4]). The data rule out a much stronger chase in PGSI 8+ players (upper end +5.4) but cannot see differences smaller than about 12 points, or 8+ chasing less. The result holds for 3+ vs 0, for PGSI as a number, and inside each study. One definition chosen after the fact (chasing when behind the start balance) hints at more chasing in PGSI 8+. Say "no evidence that lab loss chasing is larger in problem gamblers, with limited power", not "loss chasing does not mark problem gambling".


## 1. Split luck: the 70/30 split repeated with 100 different hash salts

Each row re-splits players 100 times (md5 of salt + id), refits, and scores the held-out 30%. Pass = AUC >= 0.60 and the 95% range above 0.50 (range here from the Hanley-McNeil formula, not 500 bootstraps, to keep 100 splits fast).

| data set | reported split | mean over 100 splits | sd | 2.5% / median / 97.5% | min / max | share AUC >= 0.60 | share that pass | reported split sits above this share of splits |
|---|---|---|---|---|---|---|---|---|
| lab PGSI 8+ vs 0 (primary) | 0.609 | 0.611 | 0.032 | 0.546 / 0.612 / 0.660 | 0.521 / 0.704 | 64% | 64% | 45% |
| lab PGSI 3+ vs 0 | 0.571 | 0.574 | 0.027 | 0.519 / 0.575 / 0.631 | 0.498 / 0.640 | 13% | 13% | 46% |
| palmer slots PGSI 3+ vs 0 | 0.671 | 0.416 | 0.115 | 0.210 / 0.406 / 0.614 | 0.126 / 0.768 | 5% | 1% | 98% |
| casino blackjack | 0.580 | 0.653 | 0.041 | 0.563 / 0.652 / 0.730 | 0.533 / 0.747 | 92% | 87% | 4% |
| casino roulette | 0.591 | 0.645 | 0.036 | 0.582 / 0.645 / 0.716 | 0.564 / 0.727 | 86% | 86% | 8% |
| casino slots | 0.673 | 0.670 | 0.015 | 0.640 / 0.669 / 0.699 | 0.628 / 0.707 | 100% | 100% | 59% |
| casino dice (Mystery Arena) | 0.694 | 0.656 | 0.015 | 0.628 / 0.655 / 0.683 | 0.613 / 0.702 | 100% | 100% | 99% |
| casino pooled | 0.672 | 0.655 | 0.011 | 0.635 / 0.655 / 0.678 | 0.630 / 0.682 | 100% | 100% | 91% |
| bwin | 0.635 | 0.673 | 0.038 | 0.606 / 0.669 / 0.748 | 0.590 / 0.787 | 99% | 99% | 15% |

## 2. Permutation test (500 label shuffles, real split kept)

Labels are shuffled among all players (lab: inside each study; pooled casino: inside each game). The score is refit each time. p = share of shuffles with AUC at least the real one (plus one).

| data set | real AUC | shuffled mean / sd | shuffled 95th / 99th pct | p | real AUC beats this share of shuffles | shuffled within |
|---|---|---|---|---|---|---|
| lab PGSI 8+ vs 0 (primary) | 0.609 | 0.502 / 0.040 | 0.570 / 0.596 | 0.008 | 99.4% | study |
| lab PGSI 3+ vs 0 | 0.571 | 0.500 / 0.030 | 0.553 / 0.571 | 0.014 | 98.8% | study |
| palmer slots PGSI 3+ vs 0 | 0.671 | 0.504 / 0.147 | 0.744 / 0.882 | 0.132 | 87.0% | all players |
| casino blackjack | 0.580 | 0.498 / 0.051 | 0.582 / 0.618 | 0.058 | 94.4% | all players |
| casino roulette | 0.591 | 0.496 / 0.041 | 0.565 / 0.593 | 0.014 | 98.8% | all players |
| casino slots | 0.673 | 0.499 / 0.019 | 0.531 / 0.541 | 0.002 | 100.0% | all players |
| casino dice (Mystery Arena) | 0.694 | 0.501 / 0.021 | 0.537 / 0.545 | 0.002 | 100.0% | all players |
| casino pooled | 0.672 | 0.500 / 0.013 | 0.521 / 0.530 | 0.002 | 100.0% | game |
| bwin | 0.635 | 0.502 / 0.050 | 0.585 / 0.620 | 0.006 | 99.6% | all players |

## 3. Study confound (lab)

The three Newall studies differ in start balance (3, 4 and 5 pounds), arms and PGSI mix. PGSI mix of all participants:

| study | all participants | PGSI 0 | 1-2 | 3-7 | 8+ |
|---|---|---|---|---|---|
| fun stops 2022 | 1500 | 620 | 381 | 342 | 157 |
| speed 2022 | 1002 | 327 | 259 | 300 | 116 |
| think 2023 | 2278 | 935 | 631 | 502 | 210 |

Players in the 8+ vs 0 analysis (5+ spins):

| study | players in analysis | at risk (8+) | share at risk | held-out players / at risk |
|---|---|---|---|---|
| fun stops 2022 | 337 | 79 | 23% | 99 / 28 |
| speed 2022 | 128 | 46 | 36% | 52 / 15 |
| think 2023 | 354 | 77 | 22% | 115 / 30 |

| model (held-out AUC) | AUC [95%] |
|---|---|
| primary score, as reported | 0.609 [0.531, 0.675] |
| study id alone (no markers) | 0.516 [0.440, 0.578] |
| primary score, only comparing players inside the same study | 0.612 [0.529, 0.681] |
| refit with study fixed effects: whole score incl. study dummies | 0.596 [0.514, 0.669] |
| refit with fixed effects: markers part only | 0.608 [0.527, 0.677] |
| refit with fixed effects: markers part only, compared inside same study | 0.611 [0.531, 0.680] |
| markers standardized inside each study | 0.612 [0.532, 0.676] |
| markers standardized inside each study, compared inside same study | 0.612 [0.531, 0.682] |

Primary score inside each study (held-out players only):

| study | held-out players / at risk | AUC [95%] |
|---|---|---|
| fun stops 2022 | 99 / 28 | 0.648 [0.520, 0.767] |
| speed 2022 | 52 / 15 | 0.573 [0.409, 0.721] |
| think 2023 | 115 / 30 | 0.593 [0.461, 0.719] |

Single-marker AUC inside each study (all analysed players, no fitting; raw direction, below 0.5 = at-risk players score lower):

| marker | pooled | only comparing inside the same study | by study |
|---|---|---|---|
| mean_win_chance | 0.418 | 0.399 | fun stops 2022 0.37; speed 2022 0.49; think 2023 0.41 |
| stake_share | 0.605 | 0.618 | fun stops 2022 0.63; speed 2022 0.54; think 2023 0.62 |
| bust | 0.573 | 0.585 | fun stops 2022 0.58; speed 2022 0.51; think 2023 0.60 |
| stake_trend | 0.534 | 0.520 | fun stops 2022 0.50; speed 2022 0.60; think 2023 0.52 |
| n_spins | 0.503 | 0.498 | fun stops 2022 0.45; speed 2022 0.57; think 2023 0.53 |

Score fitted inside one study only (small samples):

| study | train players | held-out players / at risk | AUC [95%] |
|---|---|---|---|
| fun stops 2022 | 238 | 99 / 28 | 0.615 [0.483, 0.737] |
| speed 2022 | 76 | 52 / 15 | 0.564 [0.372, 0.733] |
| think 2023 | 239 | 115 / 30 | 0.613 [0.476, 0.721] |

## 4. Experimental arms (lab)

| arm | players in analysis | at risk (8+) | share at risk | held-out players / at risk |
|---|---|---|---|---|
| speed:delay | 46 | 18 | 39% | 18 / 6 |
| speed:normal | 82 | 28 | 34% | 34 / 9 |
| stops:none | 119 | 29 | 24% | 36 / 12 |
| stops:white | 110 | 22 | 20% | 38 / 10 |
| stops:yellow | 108 | 28 | 26% | 25 / 6 |
| think:0 | 130 | 27 | 21% | 45 / 10 |
| think:1 | 127 | 25 | 20% | 38 / 8 |
| think:2 | 97 | 25 | 26% | 32 / 12 |

| model (held-out AUC) | AUC [95%] |
|---|---|
| primary score, as reported | 0.609 [0.531, 0.675] |
| arm id alone (no markers) | 0.532 [0.448, 0.610] |
| primary score, only comparing players inside the same arm | 0.616 [0.530, 0.691] |
| refit with arm fixed effects: whole score incl. arm dummies | 0.593 [0.513, 0.667] |
| refit with fixed effects: markers part only | 0.610 [0.529, 0.678] |
| refit with fixed effects: markers part only, compared inside same arm | 0.616 [0.531, 0.692] |
| markers standardized inside each arm | 0.614 [0.538, 0.681] |
| markers standardized inside each arm, compared inside same arm | 0.615 [0.527, 0.693] |

Primary score inside each arm (held-out players only):

| arm | held-out players / at risk | AUC [95%] |
|---|---|---|
| speed:delay | 18 / 6 | 0.653 [0.390, 0.926] |
| speed:normal | 34 / 9 | 0.533 [0.304, 0.739] |
| stops:none | 36 / 12 | 0.517 [0.301, 0.714] |
| stops:white | 38 / 10 | 0.839 [0.699, 0.950] |
| stops:yellow | 25 / 6 | 0.553 [0.280, 0.818] |
| think:0 | 45 / 10 | 0.629 [0.400, 0.840] |
| think:1 | 38 / 8 | 0.592 [0.345, 0.835] |
| think:2 | 32 / 12 | 0.575 [0.352, 0.797] |

Single-marker AUC inside each arm (all analysed players, no fitting; raw direction, below 0.5 = at-risk players score lower):

| marker | pooled | only comparing inside the same arm | by arm |
|---|---|---|---|
| mean_win_chance | 0.418 | 0.399 | speed:delay 0.59; speed:normal 0.41; stops:none 0.40; stops:white 0.30; stops:yellow 0.40; think:0 0.31; think:1 0.54; think:2 0.37 |
| stake_share | 0.605 | 0.611 | speed:delay 0.52; speed:normal 0.54; stops:none 0.60; stops:white 0.64; stops:yellow 0.67; think:0 0.52; think:1 0.64; think:2 0.70 |
| bust | 0.573 | 0.581 | speed:delay 0.45; speed:normal 0.54; stops:none 0.58; stops:white 0.62; stops:yellow 0.55; think:0 0.54; think:1 0.61; think:2 0.66 |
| stake_trend | 0.534 | 0.526 | speed:delay 0.67; speed:normal 0.55; stops:none 0.60; stops:white 0.60; stops:yellow 0.31; think:0 0.52; think:1 0.52; think:2 0.55 |
| n_spins | 0.503 | 0.502 | speed:delay 0.51; speed:normal 0.61; stops:none 0.46; stops:white 0.46; stops:yellow 0.43; think:0 0.48; think:1 0.56; think:2 0.56 |

Control arms (speed normal, stops none, think 0) against the rest:

| model | held-out players / at risk | AUC [95%] |
|---|---|---|
| fit and tested on control arms only | 115 / 31 | 0.589 [0.459, 0.705] |
| primary score (fit on all) read on control-arm held-out players |  | 0.570 [0.450, 0.685] |
| primary score read on other-arm held-out players |  | 0.636 [0.528, 0.746] |
| fit and tested on other arms only | 151 / 42 | 0.612 [0.513, 0.722] |

How many players each arm keeps after the 5-spin minimum (PGSI 0 or 8+ participants):

| arm | participants | with 5+ spins | share | median spins of kept |
|---|---|---|---|---|
| speed:delay | 230 | 46 | 20% | 8.0 |
| speed:normal | 213 | 82 | 38% | 8.5 |
| stops:none | 262 | 119 | 45% | 9.0 |
| stops:white | 257 | 110 | 43% | 8.0 |
| stops:yellow | 258 | 108 | 42% | 9.0 |
| think:0 | 380 | 130 | 34% | 8.0 |
| think:1 | 403 | 127 | 32% | 9.0 |
| think:2 | 362 | 97 | 27% | 9.0 |

## 5. Volume baseline: is the score more than how much someone plays or stakes?

Volume markers: lab = spins, mean stake, total stake; casino = sessions, session minutes, total stake, mean stake per session, total rounds; bwin = active days, bets per day, stake per day. 'Original' = the markers in the report. 'Volume + original' adds the volume markers the original lacks. Gain = AUC difference on the same held-out players and the same resamples. 'Behaviour only' = the original markers without the volume ones.

| data set | held-out / at risk | volume only | original score | volume + original | behaviour only | gain: original minus volume | gain: volume + original minus volume |
|---|---|---|---|---|---|---|---|
| lab PGSI 8+ vs 0 | 266 / 73 | 0.574 [0.498, 0.649] | 0.609 [0.531, 0.675] | 0.623 [0.546, 0.691] | 0.621 [0.549, 0.688] | +0.036 [-0.029, +0.106] | +0.049 [-0.003, +0.104] |
| casino blackjack | 354 / 50 | 0.614 [0.526, 0.698] | 0.580 [0.492, 0.665] | 0.608 [0.511, 0.693] | 0.578 [0.485, 0.657] | -0.033 [-0.107, +0.047] | -0.006 [-0.032, +0.021] |
| casino roulette | 560 / 47 | 0.647 [0.565, 0.736] | 0.591 [0.504, 0.684] | 0.657 [0.576, 0.747] | 0.583 [0.491, 0.665] | -0.056 [-0.155, +0.044] | +0.010 [-0.024, +0.040] |
| casino slots | 1181 / 329 | 0.670 [0.636, 0.704] | 0.673 [0.644, 0.708] | 0.682 [0.650, 0.718] | 0.620 [0.589, 0.656] | +0.003 [-0.021, +0.031] | +0.013 [+0.001, +0.024] |
| casino dice (Mystery Arena) | 924 / 257 | 0.649 [0.610, 0.687] | 0.694 [0.647, 0.730] | 0.720 [0.679, 0.756] | 0.672 [0.627, 0.710] | +0.044 [-0.007, +0.087] | +0.070 [+0.039, +0.099] |
| casino pooled | 3019 / 683 | 0.643 [0.623, 0.669] | 0.672 [0.649, 0.696] | 0.679 [0.658, 0.704] | 0.637 [0.614, 0.661] | +0.028 [+0.006, +0.049] | +0.035 [+0.024, +0.047] |
| bwin casino | 213 / 161 | 0.620 [0.540, 0.703] | 0.635 [0.558, 0.730] | 0.635 [0.558, 0.730] | 0.597 [0.510, 0.692] | +0.015 [-0.040, +0.077] | +0.015 [-0.040, +0.077] |

## 6. Banerjee label: players with no operator score were set to 0

(a) drops every player with score exactly 0, so High (3+) is compared with 0 < score < 3 (low but positive). (b) is a sharper contrast: High against 0 < score <= 1. (c) High against score exactly 0 (the largest gap; mixes real zeros with never-scored). (d) asks whether the markers predict having any score at all. Players need 3+ sessions as before. Volume-only here = sessions, session minutes, total stake, mean stake, total rounds.

| game | label | held-out / positives | score AUC | volume-only AUC | gain: score minus (sessions + minutes only) |
|---|---|---|---|---|---|
| blackjack | base: High vs rest (as in the report) | 354 / 50 | 0.580 [0.492, 0.665] | 0.614 [0.526, 0.698] | -0.002 [-0.079, +0.081] |
| blackjack | (a) drop score 0: High vs 0<score<3 | 185 / 50 | 0.542 [0.445, 0.645] | 0.563 [0.468, 0.662] | -0.028 [-0.126, +0.072] |
| blackjack | (b) High vs clearly low and positive (0<score<=1) | 111 / 50 | 0.530 [0.421, 0.640] | 0.556 [0.455, 0.670] | -0.002 [-0.114, +0.107] |
| blackjack | (c) High vs score exactly 0 | 219 / 50 | 0.614 [0.518, 0.704] | 0.654 [0.560, 0.756] | +0.022 [-0.074, +0.111] |
| blackjack | (d) any operator score (score>0) vs 0, all players with 3+ sessions | 354 / 185 | 0.597 [0.544, 0.657] | 0.607 [0.552, 0.661] | +0.058 [+0.006, +0.111] |
| roulette | base: High vs rest (as in the report) | 560 / 47 | 0.591 [0.504, 0.684] | 0.647 [0.565, 0.736] | +0.023 [-0.042, +0.086] |
| roulette | (a) drop score 0: High vs 0<score<3 | 285 / 47 | 0.558 [0.457, 0.651] | 0.596 [0.499, 0.680] | +0.019 [-0.054, +0.080] |
| roulette | (b) High vs clearly low and positive (0<score<=1) | 170 / 47 | 0.584 [0.481, 0.691] | 0.598 [0.497, 0.711] | +0.026 [-0.033, +0.092] |
| roulette | (c) High vs score exactly 0 | 322 / 47 | 0.644 [0.543, 0.735] | 0.697 [0.610, 0.786] | +0.024 [-0.035, +0.082] |
| roulette | (d) any operator score (score>0) vs 0, all players with 3+ sessions | 560 / 285 | 0.633 [0.589, 0.674] | 0.680 [0.638, 0.723] | +0.013 [-0.021, +0.043] |
| slots | base: High vs rest (as in the report) | 1181 / 329 | 0.673 [0.644, 0.708] | 0.670 [0.636, 0.704] | +0.020 [-0.004, +0.045] |
| slots | (a) drop score 0: High vs 0<score<3 | 1007 / 329 | 0.651 [0.615, 0.684] | 0.648 [0.613, 0.686] | +0.018 [-0.006, +0.044] |
| slots | (b) High vs clearly low and positive (0<score<=1) | 605 / 329 | 0.734 [0.693, 0.770] | 0.740 [0.700, 0.776] | +0.034 [-0.000, +0.066] |
| slots | (c) High vs score exactly 0 | 503 / 329 | 0.775 [0.737, 0.816] | 0.763 [0.721, 0.804] | +0.023 [-0.001, +0.051] |
| slots | (d) any operator score (score>0) vs 0, all players with 3+ sessions | 1181 / 1007 | 0.704 [0.664, 0.746] | 0.697 [0.656, 0.736] | +0.004 [-0.018, +0.026] |
| dice (Mystery Arena) | base: High vs rest (as in the report) | 924 / 257 | 0.694 [0.647, 0.730] | 0.649 [0.610, 0.687] | +0.124 [+0.083, +0.166] |
| dice (Mystery Arena) | (a) drop score 0: High vs 0<score<3 | 713 / 257 | 0.650 [0.605, 0.695] | 0.612 [0.569, 0.656] | +0.093 [+0.053, +0.130] |
| dice (Mystery Arena) | (b) High vs clearly low and positive (0<score<=1) | 447 / 257 | 0.686 [0.639, 0.736] | 0.635 [0.586, 0.684] | +0.129 [+0.078, +0.176] |
| dice (Mystery Arena) | (c) High vs score exactly 0 | 468 / 257 | 0.788 [0.742, 0.829] | 0.731 [0.685, 0.773] | +0.166 [+0.115, +0.217] |
| dice (Mystery Arena) | (d) any operator score (score>0) vs 0, all players with 3+ sessions | 924 / 713 | 0.713 [0.677, 0.749] | 0.651 [0.606, 0.687] | +0.124 [+0.084, +0.169] |
| pooled | base: High vs rest (as in the report) | 3019 / 683 | 0.672 [0.649, 0.696] | 0.643 [0.623, 0.669] | +0.081 [+0.061, +0.101] |
| pooled | (a) drop score 0: High vs 0<score<3 | 2190 / 683 | 0.637 [0.612, 0.661] | 0.619 [0.592, 0.644] | +0.055 [+0.033, +0.074] |
| pooled | (b) High vs clearly low and positive (0<score<=1) | 1333 / 683 | 0.687 [0.658, 0.713] | 0.660 [0.628, 0.687] | +0.072 [+0.045, +0.100] |
| pooled | (c) High vs score exactly 0 | 1512 / 683 | 0.718 [0.692, 0.745] | 0.684 [0.658, 0.712] | +0.116 [+0.088, +0.141] |
| pooled | (d) any operator score (score>0) vs 0, all players with 3+ sessions | 3019 / 2190 | 0.652 [0.632, 0.674] | 0.634 [0.613, 0.654] | +0.078 [+0.058, +0.099] |

Spearman of the operator score with volume (first row per game: all players with 1+ session; second: only players with score > 0):

| game | players | sessions | rounds | total stake | mean session stake | session minutes |
|---|---|---|---|---|---|---|
| blackjack | all players | +0.10 | +0.10 | +0.14 | +0.13 | +0.03 |
| blackjack | score > 0 only | +0.06 | +0.08 | +0.10 | +0.10 | +0.05 |
| roulette | all players | +0.19 | +0.07 | +0.22 | +0.16 | -0.13 |
| roulette | score > 0 only | +0.08 | +0.06 | +0.14 | +0.14 | -0.01 |
| slots | all players | +0.32 | +0.32 | +0.36 | +0.21 | +0.07 |
| slots | score > 0 only | +0.21 | +0.25 | +0.29 | +0.22 | +0.12 |
| dice (Mystery Arena) | all players | +0.09 | +0.11 | +0.16 | +0.18 | +0.03 |
| dice (Mystery Arena) | score > 0 only | +0.05 | +0.07 | +0.10 | +0.12 | +0.03 |

A volume-only linear model fitted on scored players, predicting the score of held-out scored players:

| game | held-out players | Spearman | R squared |
|---|---|---|---|
| blackjack | 367 | +0.03 | -0.012 |
| roulette | 296 | +0.19 | 0.049 |
| slots | 1010 | +0.36 | 0.128 |
| dice (Mystery Arena) | 744 | +0.26 | 0.076 |

Share of players with score exactly 0, by the quarter of their LAST session (a score that only exists after a start date would show many zeros for people who stopped early):

| game | 2020Q1 | 2020Q2 | 2020Q3 | 2020Q4 | 2021Q1 | 2021Q2 | 2021Q3 | 2021Q4 | 2022Q1 | 2022Q2 | 2022Q3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| blackjack | 63% | 58% | 58% | 51% | 55% | 54% | 47% | 59% | 58% | 56% | 42% |
| roulette | 73% | 64% | 58% | 55% | 51% | 42% | 46% | 43% | 54% | 50% | 41% |
| slots | 48% | 55% | 42% | 33% | 19% | 13% | 12% | 14% | 15% | 15% | 12% |
| dice (Mystery Arena) |  | 55% | 43% | 24% | 18% | 20% | 19% | 17% | 18% | 22% | 19% |

The released files hold one mean score per player, no snapshot dates, so a before/after-heavy-session check of the score cannot be run. The authors' code takes each player's mean over all snapshots (no date filter), so snapshots after the sessions are in the label.


## 7. bwin

Rows used on or after the alert date (casino build): 0. Dates are whole days and the filter is strictly before the alert date, so the alert day is out. The day before the alert is in (see the 14 and 30 day gaps below).

| build | players with 5+ days: cases / controls | score AUC (5+ days) | volume-only AUC | gain over volume | score AUC on ALL held-out pairs (others ranked lowest) | AUC of has-any-active-day alone, all pairs | share with any active day: cases / controls |
|---|---|---|---|---|---|---|---|
| casino products 4, 8, 17 (as reported) | 598 / 153 | 0.635 [0.558, 0.730] | 0.620 [0.540, 0.703] | +0.015 [-0.040, +0.077] | 0.589 [0.569, 0.610] | 0.627 [0.614, 0.642] | 46% / 21% |
| all products | 1895 / 1444 | 0.822 [0.793, 0.846] | 0.821 [0.790, 0.846] | +0.001 [-0.012, +0.011] | 0.810 [0.785, 0.836] | 0.506 [0.502, 0.511] | 98% / 97% |
| Gray et al. products 1,2,4,8,17 | 1823 / 1337 | 0.803 [0.772, 0.832] | 0.806 [0.775, 0.833] | -0.003 [-0.017, +0.014] | 0.780 [0.755, 0.808] | 0.529 [0.523, 0.536] | 98% / 92% |
| casino, last 14 days before the alert dropped | 566 / 152 | 0.619 [0.535, 0.707] | 0.613 [0.528, 0.695] | +0.006 [-0.054, +0.066] | 0.579 [0.561, 0.599] | 0.612 [0.600, 0.626] | 42% / 20% |
| casino, last 30 days before the alert dropped | 540 / 149 | 0.612 [0.536, 0.701] | 0.615 [0.535, 0.697] | -0.003 [-0.050, +0.044] | 0.574 [0.557, 0.594] | 0.606 [0.593, 0.620] | 41% / 20% |
| all products, last 14 days before the alert dropped | 1830 / 1405 | 0.809 [0.780, 0.837] | 0.810 [0.781, 0.836] | -0.001 [-0.012, +0.011] | 0.782 [0.755, 0.808] | 0.507 [0.500, 0.516] | 95% / 93% |
| all products, last 30 days before the alert dropped | 1775 / 1375 | 0.817 [0.793, 0.845] | 0.813 [0.787, 0.838] | +0.004 [-0.008, +0.015] | 0.765 [0.738, 0.792] | 0.509 [0.499, 0.518] | 91% / 90% |

Casino build, held-out cases of each first alert type against all held-out controls (first event: 2 closure/reopen, 4 deposit-limit change, 9 partial block, 10 problem reported, 11 higher-limit request):

| first alert type | held-out cases | AUC [95%] |
|---|---|---|
| 2 | 54 | 0.599 [0.496, 0.702] |
| 4 | 22 | 0.580 [0.431, 0.736] |
| 9 | 42 | 0.675 [0.564, 0.790] |
| 10 | 32 | 0.771 [0.657, 0.880] |
| 11 | 6 | 0.317 [0.023, 0.699] |

Window length (days from first deposit to the alert date used) as a single marker among players with 5+ casino days: AUC 0.418; median 948 days for cases, 1125 for controls. Below 0.5 means kept cases have shorter windows than kept controls: the pairing by rank is imperfect and the kept groups are not balanced on time.


## 8. Claim B: loss chasing

Effect = raise rate after a loss minus after a win, in percentage points (positive = chasing), weighted by 1/chance as in `bet_trials.py`, trial spins only. SE = bootstrap standard error. MDE = smallest true difference found with 80% power (two-sided 5%) = 2.80 x SE.

### Reproduction and power (a)

| group | effect [95%] | SE | players |
|---|---|---|---|
| PGSI 8+ | +13.1 [+6.7, +19.3] | 3.3 | 348 |
| PGSI 0 | +15.6 [+10.6, +20.7] | 2.6 | 1199 |
| 8+ minus 0 | -2.5 [-10.5, +5.4] | 4.2 |  |

SE of the difference 4.2 pp, so the **MDE is 11.7 pp**. The average chasing effect over all players is 16.1 pp. So the data can only prove that 8+ players differ from PGSI 0 if the gap is about 73% of the whole chasing effect. The upper end of the range (+5.4) does rule out 8+ players chasing much more than PGSI 0 players.

### Other groupings (b)

| group | chasing effect [95%] | SE |
|---|---|---|
| 0 | +15.6 [+10.6, +20.7] | 2.6 |
| 1-2 | +18.6 [+13.0, +24.3] | 2.9 |
| 3-7 | +15.0 [+8.1, +21.6] | 3.4 |
| 8+ | +13.1 [+6.7, +19.3] | 3.3 |
| PGSI 3+ | +14.4 [+8.9, +19.5] | 2.6 |

| difference | effect [95%] | SE | MDE (80% power) |
|---|---|---|---|
| PGSI 8+ minus 0 (claim) | -2.5 [-10.5, +5.4] | 4.2 | 11.7 |
| PGSI 3+ minus 0 | -1.2 [-8.2, +5.8] | 3.7 | 10.3 |
| PGSI 3-7 minus 0 | -0.6 [-9.2, +8.1] | 4.3 | 12.1 |
| PGSI 8+ minus 3-7 | -1.9 [-10.4, +7.6] | 4.7 | 13.2 |
| per 10 PGSI points (weighted regression of raise on loss, PGSI and loss x PGSI; the loss x PGSI term) | -2.5 [-7.7, +2.6] | 2.7 | 7.5 |
| 8+ minus 0, adjusted within study | -4.3 [-12.1, +3.9] | 4.1 | 11.6 |
| 3+ minus 0, adjusted within study | -2.4 [-8.8, +4.7] | 3.6 | 10.0 |
| 8+ minus 0, adjusted within study and balance third | -2.8 [-10.2, +4.2] | 3.7 | 10.3 |
| 8+ minus 0, every player weighted equally | +0.2 [-9.3, +8.7] | 4.4 | 12.3 |

The regression gives a chasing effect of +16.8 pp at PGSI 0.

Per study:

| study | 8+ | 0 | 8+ minus 0 | 3+ minus 0 |
|---|---|---|---|---|
| fun stops 2022 | +19.9 [+9.0, +30.2] | +14.3 [+8.2, +22.2] | +5.7 [-7.6, +17.8] | +6.6 [-6.1, +17.5] |
| speed 2022 | +18.7 [+3.5, +32.7] | +35.1 [+13.7, +51.2] | -16.4 [-38.4, +10.3] | -19.0 [-37.8, +4.8] |
| think 2023 | +4.3 [-5.7, +14.3] | +11.6 [+5.9, +18.2] | -7.3 [-19.6, +4.0] | -4.4 [-12.7, +4.3] |

### Other definitions of chasing (c)

Each row is after-loss minus after-win. For stop, a positive number means more stopping after a loss. A raise counts only if the player goes on, except in the first row, where a stop counts as no raise. Not shown: raise as a share of balance, which rises after any loss by arithmetic (the balance fell).

| definition | PGSI 8+ | PGSI 0 | 8+ minus 0 | 3+ minus 0 |
|---|---|---|---|---|
| raise the stake yes/no (the claim; a stop counts as no raise) | +13.1 [+6.7, +19.3] | +15.6 [+10.6, +20.7] | -2.5 [-10.5, +5.4] | -1.2 [-8.2, +5.8] |
| raise yes/no, only players who go on | +14.0 [+7.2, +20.8] | +16.8 [+11.2, +22.1] | -2.8 [-11.2, +5.9] | -1.6 [-9.5, +6.0] |
| stop playing (pp) | -2.7 [-6.7, +0.9] | -3.4 [-5.6, -1.3] | +0.7 [-3.4, +4.9] | -1.2 [-4.5, +2.0] |
| size of the stake change: 100 x log(next / this stake), who go on | +15.1 [-0.9, +27.7] | +20.2 [+12.3, +28.2] | -5.1 [-22.2, +9.5] | -1.6 [-12.5, +8.8] |
| size of the stake change in pence, who go on | +3.8 [-5.6, +10.3] | +6.8 [+3.9, +10.0] | -3.0 [-12.2, +4.3] | -0.3 [-4.8, +4.0] |
| longer shot next spin yes/no (fewer numbers covered) | -1.2 [-5.0, +1.9] | -0.6 [-2.0, +1.0] | -0.7 [-4.9, +2.8] | -1.5 [-3.8, +0.6] |
| change in win chance, points, who go on (negative = longer shot) | -1.1 [-4.4, +1.7] | +0.9 [-0.2, +1.8] | -1.9 [-5.4, +1.0] | -0.5 [-2.1, +1.0] |
| raise after a loss, only spins where the player is behind the starting balance | +11.9 [+4.3, +18.7] | +3.9 [-0.2, +8.2] | +8.0 [-0.7, +15.7] | +4.1 [-2.0, +9.5] |
| raise, only spins where the previous spin also lost | +13.2 [+6.5, +20.2] | +17.3 [+11.8, +22.7] | -4.1 [-12.7, +4.7] | -3.4 [-11.3, +4.2] |
| raise after two losses in a row, against after two wins in a row | +8.4 [-6.4, +20.9] | +14.1 [+8.4, +20.7] | -5.7 [-20.5, +8.9] | +0.0 [-8.9, +9.0] |

### Is PGSI 8+ selected into the trial spins? (d)

| PGSI | participants | 1+ spin | 5+ spins | 1+ trial spin | mean spins (all, zeros in) | bust share of spinners | trial spins | mean balance before a trial spin | mean stake | mean stake / balance | stop share after a trial spin |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1882 | 74% | 33% | 64% | 5.7 | 12% | 8055 | 4.15 | 0.52 | 0.15 | 11.7% |
| 1-2 | 1271 | 83% | 37% | 72% | 6.6 | 13% | 6228 | 4.30 | 0.53 | 0.15 | 11.2% |
| 3-7 | 1144 | 84% | 39% | 71% | 6.6 | 18% | 5025 | 4.18 | 0.58 | 0.17 | 11.5% |
| 8+ | 483 | 84% | 42% | 72% | 6.8 | 26% | 2283 | 4.23 | 0.63 | 0.18 | 10.2% |

## 9. Other threats (not pre-registered)

### Minimum spins for the lab score

| minimum spins | players | at risk | held-out AUC [95%] |
|---|---|---|---|
| 1 | 1791 | 407 | 0.621 [0.565, 0.679] |
| 3 | 1225 | 301 | 0.634 [0.579, 0.698] |
| 5 | 819 | 202 | 0.609 [0.531, 0.675] |
| 10 | 366 | 93 | 0.593 [0.478, 0.712] |
| 20 | 144 | 32 | 0.469 [0.283, 0.643] |

### One marker against eight (lab)

Direction of each single marker is taken from the fit players. Gain = full model minus the single marker.

| single marker | AUC [95%] | full model minus single marker |
|---|---|---|
| mean_win_chance | 0.615 [0.541, 0.695] | -0.005 [-0.091, +0.070] |
| stake_share | 0.580 [0.507, 0.651] | +0.030 [-0.025, +0.081] |
| bust | 0.582 [0.525, 0.647] | +0.027 [-0.036, +0.080] |

### Self-reported chasing (PGSI item: go back another day to win back money lost)

| group | behavioural chasing effect [95%] | players |
|---|---|---|
| answers Sometimes or more | +16.3 [+11.6, +20.7] | 1490 |
| answers Never | +15.9 [+11.9, +19.7] | 1788 |
| difference | +0.4 [-5.4, +6.3] |  |

99% of PGSI 8+ players and 0% of PGSI 0 players say they chase on this item (PGSI 0 means all items are Never, so this contrast is close to the PGSI contrast).


### Things that cannot be checked here

- The three Newall studies recruited on Prolific. The same person may be in more than one study, and ids cannot be linked, so a person can sit in both the fit and held-out halves.
- The bwin pair ids are not released, so pairing is by rank (as in the report).
- Operator score snapshots are not released with dates.
- The 8+ vs 0 sample is a minority of each group (PGSI 0: 617 of 1,882 have 5+ spins; 8+: 202 of 483). The result is for people who played 5+ spins in a free-money task.
