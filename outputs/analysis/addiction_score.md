# Addiction score, stage 0: build it on people and check it on held-out people

Pre-registered in `context/prereg-addiction-2026-11-10.md`. Made by `python -m analysis.addiction_score`. AUC = the chance that the score ranks a random at-risk player above a random other player (0.5 is a coin flip). PGSI = Problem Gambling Severity Index, a 9-question self-report (0-27; 8+ is the usual cut for problem gambling).

## Step 0: what each label is (written before any marker or effect was computed)

### (a) Lab roulette: PGSI

PGSI total = sum of the 9 items (Never 0, Sometimes 1, Most of the time 2, Almost always 3), after the same participant filters as `analysis/bet_trials.py`. Participants with any item missing get no PGSI. Includes people who never spun.

| study | PGSI 0 | 1-2 | 3-7 | 8+ | no PGSI | all |
|---|---|---|---|---|---|---|
| fun stops 2022 | 620 | 381 | 342 | 157 | 0 | 1500 |
| speed 2022 | 327 | 259 | 300 | 116 | 0 | 1002 |
| think 2023 | 935 | 631 | 502 | 210 | 0 | 2278 |
| all three | 1882 | 1271 | 1144 | 483 | 0 | 4780 |

Palmer slots Study 3 (extra): PGSI 0: 146, 1-2: 52, 3-7: 21, 8+: 0 (everyone was screened to PGSI 7 or less), all 219. Lab money was a gift of 3 to 5 pounds, so even PGSI 8+ people played with free money.

### (b) Banerjee casino: `addiction_score` and `group_levels`

What the files say (code `CDA_Code/data_preprocessing/code/03` to `05`, the paper's Rmd):

- `addiction_score` is **not made by the authors**. It comes from a separate table the operator supplied (`addiction_score.parquet`, columns `gaming_id`, `score_date`, `addict_gaming_score`). The code calls it "the mean addiction score assigned to the player by the operator".
- The operator table holds dated snapshots, written once a day at 01:00 or 02:00 (a batch job). In roulette the score stayed the same from one snapshot to the next 99.7% of the time. The authors take each player's **mean over snapshots**. Range 0 to 5.
- **Not every player has a score.** The code comments say 2,027 of 2,832 blackjack players and 1,431 of 1,939 roulette players have one. The authors give everyone else a score of **0** ("attributed as low addiction score of 0"). So a 0 can mean "scored low" or "never scored".
- `group_levels` is **High-involvement** if the mean score is 3 or more, otherwise Low-involvement.
- **How the operator computes the score is not in any file** (no read-me, codebook or code says). So I cannot say it is built from the same play data. I also cannot say it is external: an operator risk score is most likely computed from play, and the daily batch fits that. Treat it as a **probably play-based, undocumented operator risk flag**, and see the check at the end for how much it follows how much people play.
- All four game files are used (blackjack, roulette, slots, Mystery Arena dice); player ids are per game and never linked.

| game | players | score is 0 | score 25% / 50% / 75% / 90% | High (score 3+) | median sessions per player |
|---|---|---|---|---|---|
| blackjack | 2,635 | 55% | 0 / 0 / 1.12 / 2.72 | 207 (8%) | 2 |
| roulette | 1,938 | 50% | 0 / 0 / 1.41 / 2.91 | 185 (10%) | 8 |
| slots | 3,961 | 17% | 0.18 / 1.57 / 3 / 3.99 | 1,042 (26%) | 32 |
| dice (Mystery Arena) | 3,231 | 21% | 0.24 / 1.68 / 3.04 / 4 | 969 (30%) | 44 |

`group_levels` equals (score >= 3) for every player in every game: True.

### (c) bwin: operator responsible-gambling (RG) alert

Transparency Project "RG case vs control" (Gray, LaPlante & Shaffer 2012). 2,068 players had an RG event between Nov 2008 and Nov 2009 (cases) and 2,066 controls made a first deposit on the same day as a case and had none. The label is the alert, **not a diagnosis**. The first event of the cases was (event id: count) 1: 23, 2: 932, 3: 19, 4: 308, 6: 41, 7: 10, 8: 20, 9: 274, 10: 334, 11: 105, 12: 1, 13: 1 (2 closure or reopening for problem gambling, 4 manual deposit-limit change, 9 partial block for problem gambling, 10 problem reported, 11 request for a higher limit, 6 fair-play complaint, 1 third-person contact, 3 cancelled withdrawal, 7 block of a payment method, 8 minor).

Files: the codebook gives the alert date per case (`RGFirst_Date`, raw set III; 3 cases have none). **It does not give a pair id**: the match was on first-deposit day. Casino = product ids 4, 8, 17 (the ones Gray et al. use for casino, with valid stakes).

## Choices fixed before any AUC was looked at

- Minimum play to compute markers: **5 spins** (lab), **3 sessions** (Banerjee), **5 active casino days before the alert** (bwin). Palmer: everyone has 60 spins.
- A marker that cannot be computed for a player (for example raise rate after a win when the player never won and then bet again) is set to the mean of the fit players for that marker. The share missing is in each marker table.
- Split: md5 of the id, 70% fit and 30% held out (same formula as `experiments/agent_reactions.py`). Lab ids carry the study prefix; Banerjee ids are game plus player id.
- Model: logistic regression on markers standardized with fit-player means, written in numpy (sklearn is not installed). No penalty unless the plain fit failed (regularization used is stated per model). Bootstrap: 500 repeats over held-out players, seed 0, percentile range.
- Pass mark: AUC >= 0.60 and the 95% range excludes 0.50.
- Raise = next stake larger than this stake. Win (lab) = the spin paid something back (as in `bet_trials.py`); (slots) = outcome W; Banerjee loss session = net outcome below 0; bwin loss day = hold above 0.
- Banerjee stake = mean stake per round in the session (sessions with stake 0 skipped for stake markers). Hours until next session is on the log scale (mean of log hours after a loss minus after a win), because the gaps are very skewed.
- bwin markers use casino days (products 4, 8, 17) with at least one bet, summed over the three products by day, strictly before the case's first alert date. Controls get the alert date of the case paired with them.
- Single-marker AUC: raw direction (below 0.5 means the at-risk players score lower). "Top 3" = farthest from 0.5.

## Lab roulette (three Newall studies)

| model | train players / at-risk | held-out players / at-risk | held-out AUC [95% range] | pass mark | top 3 markers (single-marker AUC, farthest from 0.5) | Spearman with reference |
|---|---|---|---|---|---|---|
| PGSI 8+ vs 0 (primary) | 553 / 129 | 266 / 73 | 0.609 [0.531, 0.675] | PASS | mean_win_chance, bust, stake_share | +0.14 |
| PGSI 3+ vs 0 (separate fit) | 868 / 444 | 394 / 201 | 0.571 [0.514, 0.624] | FAIL | mean_win_chance, stake_share, bust | +0.13 |

Spearman column: each score against the PGSI total (8+ row: over all 528 held-out players with PGSI, all groups; 3+ row: over its own held-out players). The primary score (fit on 8+ vs 0) applied to held-out 3+ vs 0: AUC 0.592. Regularization (primary): none.

Players dropped by the minimum of 5 spins, by PGSI group (before is after the study filters, including never-spinners):

| PGSI | before | with 1+ spin | with 5+ spins | dropped |
|---|---|---|---|---|
| 0 | 1,882 | 1,384 | 617 | 1,265 |
| 1-2 | 1,271 | 1,052 | 470 | 801 |
| 3-7 | 1,144 | 959 | 443 | 701 |
| 8+ | 483 | 407 | 202 | 281 |

Markers, primary model (held-out players):

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| mean_win_chance | 0.385 | -0.283 | 0% |
| bust | 0.582 | +0.077 | 0% |
| stake_share | 0.580 | +0.329 | 0% |
| stake_trend | 0.573 | -0.010 | 0% |
| n_spins | 0.543 | -0.118 | 0% |
| stake_cv | 0.528 | -0.070 | 0% |
| raise_after_loss | 0.519 | +0.134 | 4% |
| raise_after_win | 0.516 | +0.134 | 4% |

### Causal loss chasing (lab trial spins, bet_trials weighting)

Raise the stake after a loss minus after a win, in percentage points (pp), win and loss weighted by 1/chance as in `bet_trials.py`. Positive = more raising after a loss (chasing). 95% range from 500 bootstrap repeats over players (seed 0, same draws for both groups).

| group | after loss minus after win [95%] | raise rate after loss / after win | n loss / win spins | players |
|---|---|---|---|---|
| PGSI 8+ | +13.1 [+6.7, +19.3] | 28.0 / 14.9 | 1,293 / 990 | 348 |
| PGSI 0 | +15.6 [+10.6, +20.7] | 29.8 / 14.2 | 4,284 / 3,771 | 1,199 |
| 8+ minus 0 | -2.5 [-10.5, +5.4] |  | 1,293 / 990 | 1,547 |

## Palmer slots Study 3 (extra, small)

Markers that vary in this task: raise after loss, raise after win, stake share of balance (500 credits to start, a win pays 5x the bet), stake spread, stake trend. Spins (60), win chance (not chosen), and bust (impossible) are constant, so they are left out. PGSI is 0 to 6 here: label is PGSI 3+ vs 0; 8+ cannot be tested. The win/loss order is fixed by the experiment, not drawn by chance per bet, so no causal test is run.

| model | train players / at-risk | held-out players / at-risk | held-out AUC [95% range] | pass mark | top 3 markers (single-marker AUC, farthest from 0.5) | Spearman with reference |
|---|---|---|---|---|---|---|
| PGSI 3+ vs 0 (extra, small) | 123 / 18 | 44 / 3 | 0.671 [0.276, 0.977] | FAIL | stake_trend, raise_after_loss, raise_after_win | +0.15 |

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| stake_trend | 0.252 | -0.077 | 0% |
| raise_after_loss | 0.618 | -0.025 | 0% |
| raise_after_win | 0.618 | +0.186 | 0% |
| stake_cv | 0.614 | -0.110 | 0% |
| stake_share | 0.443 | -0.145 | 0% |

## Banerjee casino sessions

Label: High-involvement (operator score 3+) vs the rest. Reference for Spearman: the operator score itself, over held-out players.

| model | train players / at-risk | held-out players / at-risk | held-out AUC [95% range] | pass mark | top 3 markers (single-marker AUC, farthest from 0.5) | Spearman with reference |
|---|---|---|---|---|---|---|
| blackjack | 810 / 62 | 354 / 50 | 0.580 [0.492, 0.665] | FAIL | stake_cv, session_minutes, log_gap_loss_minus_win | +0.15 |
| roulette | 1,258 / 130 | 560 / 47 | 0.591 [0.504, 0.684] | FAIL | n_sessions, stake_cv, stake_trend | +0.21 |
| slots | 2,764 / 713 | 1,181 / 329 | 0.673 [0.644, 0.708] | PASS | n_sessions, stake_cv, session_minutes | +0.36 |
| dice (Mystery Arena) | 2,173 / 658 | 924 / 257 | 0.694 [0.647, 0.730] | PASS | stake_cv, log_gap_loss_minus_win, n_sessions | +0.37 |
| pooled (markers standardized within game) | 7,005 / 1,563 | 3,019 / 683 | 0.672 [0.649, 0.696] | PASS | stake_cv, n_sessions, log_gap_loss_minus_win | +0.32 |

Players dropped by the minimum of 3 sessions:

| game | High before | High with 3+ sessions | rest before | rest with 3+ sessions |
|---|---|---|---|---|
| blackjack | 207 | 112 | 2,428 | 1,052 |
| roulette | 185 | 177 | 1,753 | 1,641 |
| slots | 1,042 | 1,042 | 2,919 | 2,903 |
| dice (Mystery Arena) | 969 | 915 | 2,262 | 2,182 |

Markers, blackjack:

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| stake_cv | 0.572 | +0.447 | 0% |
| session_minutes | 0.428 | -0.196 | 0% |
| log_gap_loss_minus_win | 0.445 | -0.186 | 27% |
| stake_trend | 0.534 | -0.133 | 0% |
| n_sessions | 0.534 | +0.367 | 0% |
| stake_chg_loss_minus_win | 0.519 | -0.122 | 27% |

Markers, roulette:

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| n_sessions | 0.647 | +0.382 | 0% |
| stake_cv | 0.597 | +0.063 | 0% |
| stake_trend | 0.574 | +0.058 | 0% |
| session_minutes | 0.558 | -0.431 | 0% |
| log_gap_loss_minus_win | 0.450 | -0.259 | 22% |
| stake_chg_loss_minus_win | 0.519 | +0.066 | 22% |

Markers, slots:

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| n_sessions | 0.648 | +0.537 | 0% |
| stake_cv | 0.615 | +0.246 | 0% |
| session_minutes | 0.558 | +0.068 | 0% |
| log_gap_loss_minus_win | 0.462 | -0.161 | 7% |
| stake_chg_loss_minus_win | 0.537 | +0.023 | 7% |
| stake_trend | 0.523 | +0.001 | 0% |

Markers, dice (Mystery Arena):

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| stake_cv | 0.667 | +0.335 | 0% |
| log_gap_loss_minus_win | 0.428 | -0.034 | 12% |
| n_sessions | 0.570 | +0.462 | 0% |
| stake_chg_loss_minus_win | 0.560 | +0.062 | 12% |
| stake_trend | 0.527 | +0.030 | 0% |
| session_minutes | 0.482 | -0.006 | 0% |

Markers, pooled (markers standardized within game):

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| stake_cv | 0.629 | +0.262 | 0% |
| n_sessions | 0.590 | +0.435 | 0% |
| log_gap_loss_minus_win | 0.445 | -0.119 | 13% |
| stake_chg_loss_minus_win | 0.533 | +0.042 | 13% |
| session_minutes | 0.515 | -0.003 | 0% |
| stake_trend | 0.515 | +0.007 | 0% |

Check on how the operator score follows volume (descriptive, all players with at least 1 session): share with score 0 by number of sessions, and Spearman of the score with number of sessions.

| game | 1 | 2 | 3-4 | 5-9 | 10-29 | 30+ | Spearman |
|---|---|---|---|---|---|---|---|
| blackjack | 58% | 57% | 62% | 54% | 54% | 29% | +0.10 |
| roulette | 71% | 68% | 57% | 52% | 50% | 33% | +0.19 |
| slots | 60% | 64% | 43% | 37% | 23% | 9% | +0.32 |
| dice (Mystery Arena) | 20% | 25% | 21% | 12% | 26% | 20% | +0.09 |

## bwin RG cases vs controls (casino days before the first alert)

Pairs: 2,063 cases and 2,063 controls were paired on first-deposit day (5 cases dropped: no control or no alert date). Of these, 952 cases and 428 controls have any casino day before the alert.

| model | train players / at-risk | held-out players / at-risk | held-out AUC [95% range] | pass mark | top 3 markers (single-marker AUC, farthest from 0.5) | Spearman with reference |
|---|---|---|---|---|---|---|
| RG case vs control | 538 / 437 | 213 / 161 | 0.635 [0.558, 0.730] | PASS | stake_per_day, n_days, loss_per_day | +0.20 |

Players dropped by the minimum of 5 active days: cases 952 -> 598; controls 428 -> 153.

Markers:

| marker | held-out single-marker AUC | fitted coefficient (standardized) | share missing, imputed |
|---|---|---|---|
| stake_per_day | 0.653 | -0.095 | 0% |
| n_days | 0.600 | +0.760 | 0% |
| loss_per_day | 0.590 | +0.412 | 0% |
| bets_per_day | 0.575 | +0.623 | 0% |
| stake_per_day_cv | 0.573 | +0.183 | 0% |
| stake_trend30 | 0.528 | -0.033 | 0% |
| stake_chg_loss_minus_win | 0.490 | -0.087 | 8% |

## How far "how much someone plays" alone gets (diagnostic)

Same split and pass rule, but the model sees only volume markers (lab: spins; casino: sessions and session minutes; bwin: active days, bets per day, stake per day). Compare with the full model on the same players. Below 0.5 means the direction learned on the fit players did not hold on the held-out players.

| volume-only model | held-out AUC [95% range] | full model AUC |
|---|---|---|
| lab (spins only) | 0.457 [0.385, 0.531] | 0.609 |
| casino blackjack (sessions, session minutes) | 0.582 [0.493, 0.667] | 0.580 |
| casino roulette (sessions, session minutes) | 0.568 [0.472, 0.665] | 0.591 |
| casino slots (sessions, session minutes) | 0.653 [0.618, 0.691] | 0.673 |
| casino dice (Mystery Arena) (sessions, session minutes) | 0.569 [0.522, 0.614] | 0.694 |
| bwin (active days, bets per day, stake per day) | 0.620 [0.540, 0.703] | 0.635 |

## The six expectations (prereg numbering; the file lists 6 before 5)

| # | expectation | result | verdict |
|---|---|---|---|
| 1 | Lab held-out AUC between 0.55 and 0.65. | 0.609 | **right** |
| 2 | Stake as a share of balance is the strongest single lab marker. | top marker: mean_win_chance | **wrong** |
| 3 | Loss chasing is larger for PGSI 8+ than PGSI 0, and the range of the difference includes 0. | 8+ +13.1 pp, 0 +15.6 pp, difference -2.5 [-10.5, +5.4] | **wrong** |
| 4 | The casino score reaches a higher AUC than the lab one (judged on the mean of the four per-game AUCs). | casino mean 0.634 vs lab 0.609 | **right** |
| 5 | Number of sessions is the strongest casino marker (judged: top single marker in at least 3 of the 4 games). | top marker is n_sessions in 2 of 4 games | **wrong** |
| 6 | bwin held-out AUC between 0.60 and 0.70, strongest single marker is bets per active day or number of active days. | AUC 0.635, top marker stake_per_day | **wrong** |

## Deviations and limits

- No pair id in the bwin files: pairing is by rank of user id inside each first-deposit day (see Choices). Two cases with no control and three with no alert date are dropped.
- bwin controls are cut at the alert date of their paired case. A control who has no casino play in that window is dropped like a case would be.
- Lab markers use all spins of a player, not only the trial spins; the causal test uses only trial spins (as in `bet_trials.py`).
- Palmer: all 219 posted participants used (the paper's exclusion cannot be reproduced from the file).
- Session-level hours until next session is on the log scale (see Choices).
- Held-out ranges describe luck in which players landed in the held-out 30%. They do not cover the choice of markers or of the split.
- Nothing here is clinical: PGSI is self-report, the casino score is an undocumented operator flag, the bwin label is a company alert.


## In plain words

- **Lab: a weak signal.** The score ranks a PGSI 8+ player above a PGSI 0 player about 61% of the time (range 53% to 68%). That just clears the pass mark. It does not carry to PGSI 3+ vs 0 (0.571, fail). The best single clues are choosing longer shots and betting a larger share of the balance, not how long people play (a spins-only model gets 0.457, no signal).
- **Casino: it partly measures how much someone plays.** Number of sessions is the top marker in roulette and slots. Sessions plus session length alone get 0.582, 0.568, 0.653, 0.569 (blackjack, roulette, slots, dice) against the full model's 0.580, 0.591, 0.673, 0.694. Blackjack and roulette are the weakest, and fail the pass mark.
- **The casino label is a black box.** `addiction_score` is an operator number, not documented, and half of blackjack and roulette players have a 0 that may mean "never scored". In slots the share of zeros falls from 60% to 9% as sessions go up; in dice it does not move. So the score is not a clean ruler for addiction, and it may be built from the same play.
- **bwin: money and days per player carry it.** AUC 0.635, led by stake per day and number of active days; volume markers alone reach 0.620. The label is a company alert, which heavy play can trigger by itself. Only a small part of the matched pairs has casino play before the alert.
- **Loss chasing does not separate the groups.** After a loss, PGSI 8+ players raise the stake +13 points more than after a win, and PGSI 0 players +16. The difference is -2.5 [-10.5, +5.4], so people at all PGSI levels chase a little in this lab game. None of these scores measures addiction itself: they measure a self-report, an operator flag and a company alert.
