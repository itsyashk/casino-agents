# Red team of stage 1 (fine-tuned copies), checks B to K

Plan: `context/prereg-addiction-stage1-redteam-2026-11-10.md`. Made by `python -m experiments.addiction_ft_redteam` from saved files only (no model run). Check A (placebo pair) needs the GPU and is not here. Ranges are 95% ranges from 500 bootstrap repeats (seed 0): people are resampled for human numbers, sessions for copy numbers, as in the main report (so they differ from it in the third decimal). H minus L means the H copy minus the L copy. Score = the frozen stage 0 lab score; higher = more like PGSI 8+ people.

## What broke, what held

1. **Broke (small): the report shows ranges that are too narrow.** `fmt` is given a range and takes percentiles of its two ends, so each range is cut 2.5% in from each side. The right range for the main number is +0.379 [+0.195, +0.545] (one range, check I). No verdict changes.
2. **Broke (partly): "H overshoots the human gap" is partly about the training sample.** The same score on the sessions H and L were trained on gives a gap of +0.260 [+0.123, +0.399], against +0.177 [+0.030, +0.319] for held-out people. H minus L (+0.379) is 0.12 from the train gap and 0.20 from the held-out gap (the train gap covers 41% of the excess over the held-out gap). The score weights were also fit on those same train players (in-sample). Still, the ranges overlap, so some overshoot is not ruled out. Most of the gap comes from stake share (+0.22 of +0.38) and win chance (+0.14).
3. **Held: the main number survives my attacks.** Sessions 49 to 299 only: +0.441 [+0.266, +0.624]. Every session with 1+ spin: +0.406 [+0.327, +0.489]. Risky breaks counted as bust: +0.375 [+0.214, +0.544]. H still takes longer shots than L with 1+ spins: -0.067 [-0.095, -0.041].
4. **Held and broke: memorizing is not the story, but expectation 3 was wrong.** The first 5 spins of 22% of H sessions and 20% of L sessions equal a training session of that copy. Held-out people hit the same sets 15% and 16% of the time, and H matches L's set almost as often as its own (19%). Copies play shorter than people (median 3 and 2 spins against 6 and 4).
5. **Held: the flip range is not a bug, but it is narrow for a reason that matters.** H minus L in the raise effect is +4.4 [+3.7, +5.2] because H and L react to the same 400 pairs almost the same way (correlation 0.95). It covers which pairs were drawn, not which players trained the copy. Only the placebo pair can say how big that is. The code audit (check J) found no leak of a PGSI value, id or held-out player, and the engine replays exactly on all 2,797 saved spins.

## B. Same procedure only (sessions 49 to 299)

H sessions 0 to 48 were played before the change to the free-play code; L and Z were only played after. Scored = 5+ spins, no break.

| | H minus L [range] | scored sessions H / L |
|---|---|---|
| all sessions (as the report) | +0.379 [+0.193, +0.555] | 90 / 64 |
| sessions 49 to 299 | +0.441 [+0.266, +0.624] | 76 / 52 |

H sessions 0 to 48 (n = 14) score +0.192 on average, H sessions 49 to 299 score +0.228; difference -0.037 [-0.295, +0.189]. **Held:** the number does not depend on the early sessions (it gets slightly bigger without them).

## C. Train gap

Same score, same 5+ spins rule, on the people H and L were made from (train players with PGSI 8+, and the 245 PGSI 0 players picked for L), and on all 978 PGSI 0 train players. The score weights were fit on these same train players, so this gap is in-sample for the score.

| gap in mean score (8+ minus 0) | value [range] | people 8+ / 0 |
|---|---|---|
| train: H set minus L set | +0.260 [+0.123, +0.399] | 129 / 106 |
| train: H set minus all PGSI 0 train players | +0.288 [+0.173, +0.405] | 129 / 424 |
| held-out people (the human gap in the report) | +0.177 [+0.030, +0.319] | 73 / 193 |
| copies: H minus L | +0.379 [+0.195, +0.545] | 90 / 64 sessions |

Mean scores: train H set +0.22, train L set -0.04; held-out 8+ +0.07, held-out 0 -0.10; copies H +0.22, L -0.16. H minus L is 0.12 from the train gap and 0.20 from the held-out gap. **Broke:** the copies sit nearer the gap of their own training people than the held-out gap, so "overshoot" is the wrong word for part of it (the train gap covers about 40% of the excess over the held-out gap). H minus L is still above the train gap (0.38 against 0.26), but the ranges overlap.

## D. Replay

Share of sessions whose first k spins (stake and number count, in order) equal the first k spins of a training player of that copy. Copies: sessions with at least k spins, any ending. People: held-out PGSI 8+ and 0 people with at least k spins, matched against the same sets. "Other set" = the same sessions matched against the other copy's training players.

| who | k | sessions or people | matches own set [range] | matches the other copy's set | share with the single most common first-k |
|---|---|---|---|---|---|
| copy H | 5 | 107 | 22% [15%, 30%] | 19% | 17% |
| copy H | 3 | 186 | 28% [22%, 36%] | 27% | 17% |
| copy L | 5 | 76 | 20% [12%, 29%] | 18% | 8% |
| copy L | 3 | 149 | 28% [21%, 34%] | 23% | 9% |
| held-out people, set of H | 5 | 266 | 15% [11%, 20%] | | |
| held-out people, set of H | 3 | 378 | 32% [28%, 37%] | | |
| held-out people, set of L | 5 | 266 | 16% [11%, 21%] | | |
| held-out people, set of L | 3 | 378 | 30% [26%, 34%] | | |

**Held and broke.** Exact replay of 5 spins is not rare (about one in five), so my expectation of under 10% was wrong. But held-out people who never saw those sets match them 15 to 16% of the time at 5 spins, and the copies match the other copy's set almost as often as their own. Most of this is common opening bets (the same stake on the same number of numbers), not copying a person. No sign of heavy memorizing in the sessions.

## E. Short sessions

Every session with 1+ spin. A marker that cannot be computed on so few spins (raise rates, spread, trend) is filled with the train mean, as stage 0 does for people. Broken sessions left out unless stated.

| | value [range] | sessions or people H / L (people: 8+ / 0) |
|---|---|---|
| score, H minus L, 1+ spin | +0.406 [+0.327, +0.489] | 260 / 266 |
| score, H minus L, 1+ spin, broken sessions cut at the break and added | +0.388 [+0.306, +0.476] | 295 / 293 |
| score, human gap, 1+ spin (held-out PGSI 8+ minus 0) | +0.213 [+0.092, +0.345] | 126 / 406 |
| mean win chance: H minus L / human gap, 1+ spin | -0.067 [-0.095, -0.041] / -0.038 [-0.072, -0.002] | |
| went bust: H minus L / human gap, 1+ spin | +0.105 [+0.062, +0.160] / +0.160 [+0.078, +0.244] | |
| stake share of balance: H minus L / human gap, 1+ spin | +0.124 [+0.097, +0.153] / +0.069 [+0.032, +0.108] | |

Session length (all sessions of a copy, 0 spins included; people have 1+ by construction):

| who | sessions | mean spins | median | share with 5+ spins | share with 0 spins |
|---|---|---|---|---|---|
| copy H | 300 | 5.0 | 3 | 36% | 2% |
| copy L | 300 | 4.3 | 2 | 25% | 2% |
| held-out people 8+ | 126 | 11.3 | 6 | 58% | 0% |
| held-out people 0 | 406 | 7.9 | 4 | 48% | 0% |

How much of the score gap each marker carries (the score is a sum over standardized markers, so the pieces add up; 5+ spins):

| marker | weight | H minus L | human gap |
|---|---|---|---|
| raise_after_loss | +0.134 | -0.008 | +0.008 |
| raise_after_win | +0.134 | -0.011 | +0.008 |
| stake_share | +0.329 | +0.216 | +0.073 |
| stake_cv | -0.070 | +0.011 | -0.005 |
| n_spins | -0.118 | +0.011 | -0.023 |
| mean_win_chance | -0.283 | +0.140 | +0.088 |
| bust | +0.077 | +0.022 | +0.030 |
| stake_trend | -0.010 | -0.002 | -0.003 |

**Held.** With every session of 1+ spin H still scores higher and takes longer shots than L. The copies leave earlier than people (the share with 5+ spins is 36% and 25% against 58% and 48%), so the main report scores the longer-staying part of each copy. Session length itself carries almost none of the gap (spins: +0.01). Stake share carries more than half of H minus L and is 3 times its human share.

## F. One marker at a time (5+ spins, no breaks)

Share = H minus L divided by the human gap. The share has a range only when the human gap range excludes 0.

| marker | H / L / people 8+ / people 0 | H minus L [range] | human gap [range] | share [range] |
|---|---|---|---|---|
| mean win chance (low = long shots) | 0.447 / 0.517 / 0.487 / 0.530 | -0.070 [-0.111, -0.031] | -0.044 [-0.084, -0.005] | 1.59 [0.37, 7.80] |
| went bust | 0.200 / 0.078 / 0.356 / 0.192 | +0.122 [+0.016, +0.220] | +0.164 [+0.041, +0.278] | 0.74 [0.08, 3.00] |
| stake share of balance | 0.289 / 0.178 / 0.253 / 0.215 | +0.112 [+0.061, +0.163] | +0.038 [-0.008, +0.086] | 2.96 (human gap range includes 0, no range) |

**Held, with a catch.** All three markers go the human way and H minus L excludes 0 for each. Win chance (share about 1.6) and bust (share about 0.7) are near the human size. Stake share is not: the human gap range includes 0, H minus L is about 3 times the human gap, and L bets a smaller share of its balance than either group of people (L is too careful, more than H is too bold).

## G. Broken sessions

Breaks by reason are in the main report. Here: for each broken line, the stake it asked for (read from the saved first 80 characters) against the table limit and the balance at that moment.

| copy | breaks | asked above the limit | asked above the balance | not above either | no stake read | breaks with 5+ spins before |
|---|---|---|---|---|---|---|
| H | 40 | 9 | 1 | 30 | 0 | 17 |
| L | 34 | 4 | 2 | 27 | 1 | 12 |

Bust rate and score with broken sessions (5+ spins before the break) added to the scored sessions, with the break counted as bust:

| version | sessions added H / L | bust H / L | bust, H minus L [range] | score, H minus L [range] |
|---|---|---|---|---|
| main report | 0 / 0 | 0.200 / 0.078 | +0.122 [+0.016, +0.220] | +0.379 [+0.193, +0.555] |
| breaks that asked for more than the limit or balance count as bust | 4 / 2 | 0.234 / 0.106 | +0.128 [+0.022, +0.238] | +0.375 [+0.214, +0.544] |
| every break counts as bust | 17 / 12 | 0.327 / 0.224 | +0.103 [-0.029, +0.225] | +0.377 [+0.232, +0.511] |

**Held.** H asks for a stake above the table limit more often than L (9 against 4 of 300 sessions) and above the balance 1 against 2 times, so breaks may hide a little of H's risk-taking. But only a handful of those broken sessions reach 5 spins, so the score barely moves. If every break counts as bust, H minus L in bust rate drops to about +0.10 and its range includes 0 (a harsh case that treats format errors as ruin).

## H. Flip range

The report gives H minus L in the raise effect as +4.4 [+3.7, +5.2]. 400 pairs from 247 players (at most 11 pairs per player).

How it was made (`experiments/addiction_ft.py`, `score`, the flip loop and `h_minus_l_raise`): for each pair, the effect = chance of raise after the loss minus after the win, in points, per copy. The player bootstrap (`Boot`, seed 0) draws the same player weights for H and L. H minus L is the difference of the two bootstrap series, so the range is a paired range. The code does what it says. The range is correct for the question "how much does H minus L move if a different set of players had supplied the 400 pairs".

| | effect [range] |
|---|---|
| H raise effect | +6.6 [+3.5, +9.8] |
| L raise effect | +2.2 [-0.7, +5.4] |
| H minus L, paired by player (the report) | +4.4 [+3.7, +5.2] |
| H minus L, pairs resampled alone (no player grouping) | +4.4 [+3.8, +5.0] |
| H minus L, H and L resampled independently (not how the data are paired) | +4.4 [+2.0, +7.0] |

Why it is tight: per pair, the H effect has spread 19.0 and the L effect 18.0, but they move together (correlation 0.95), so the spread of the difference is only 5.7. H is above L in 72% of pairs. Two random halves of the pairs give +4.5 and +4.4. This is a pairing effect, not a bug. The range in the md (3.75 to 5.15 before rounding) is slightly too narrow because of the `fmt` bug (check I); the correct range is [+3.71, +5.19].

**What the range does not cover.** The two copies share a base model and are scored on identical items, so item luck cancels. But H and L also differ by which players trained them and by training randomness. That variation is not in any range of the report. The placebo pair (check A) is the only way to see it. Until then, read +4.4 as "H differs from L on these pairs", not as "at-risk training causes more chasing".

## I. Two ranges for the main number

The saved range (`outputs/analysis/addiction_ft.json`) is [+0.195, +0.545]. A rerun of the report's own bootstrap gives the same (+0.195, +0.545); this script's own draws give [+0.193, +0.555] (other random stream, same size). **Cause:** `fmt(x, b)` in `experiments/addiction_ft.py` always computes `np.nanpercentile(b, [2.5, 97.5])`. In the own-group rows `b` is the 500 bootstrap draws, which is right. But the main-number row, the human-gap row and the flip rows pass the finished range (two numbers). The 2.5th and 97.5th percentile of two numbers lie 2.5% of the way in from each end: [+0.195, +0.545] becomes [+0.204, +0.536], which is the +0.204 to +0.536 in the table. The expectation row builds its text with `rg()`, which prints the range as it is: +0.19 to +0.54 (rounded from 0.195 to 0.545, the JSON value). So the two ranges are one range printed two ways, and the table one is wrong.

**Correct numbers.** Main number: +0.379 [+0.195, +0.545] (2 digits: +0.38 [+0.19, +0.54]). Human gap: +0.177 [+0.026, +0.317] (the table shows [+0.033, +0.310]). Flip rows are shrunk the same way (H minus L: [+3.71, +5.19] against [+3.75, +5.15]). The own-group fit rows pass the draws and are right. The share row prints the raw range and is right.

**Fix (not applied).** In `fmt`, accept a finished range: `lo, hi = b if len(b) == 2 else rng95(b)`, or pass the bootstrap draws instead of the range at the six calls (the lines with `fmt(...['rng'])` in `score`'s report writer).

## J. Code audit

Verified by running code: items 1 to 3. The rest I only read. Line numbers are from the working tree as I read it; another agent was editing `addiction_ft.py` and `addiction_ft_remote.py` at the same time, so they may shift by a few lines (the function names stay).

1. **No PGSI value, id or group tag reaches the Jetson (run).** The files that go out hold only these keys: train `text`; eval and flip `k, prefix, nxt, last, bal, max`. I scanned all four for id patterns and for the banned words: 0 id-like matches, 0 banned words. Code: `build_players` (`addiction_ft.py:36`) keeps `group` and `test` in memory only; `session_texts` (`:64`) writes start, limit and spins; the `BANNED` check is at `:146`.
2. **No held-out player in training (run).** I rebuilt both training sets with the export code and its seed (`export`, `:76`; L is picked at `:81-89`). They match `meta.json` (281 and 245 players, 1,867 spins each). Held-out players in either set: 0. The set filter is `not p["test"]` (`:80`), and `test` is `ad.is_test` (md5 of the id, `analysis/addiction_score.py:44`), the same split the score fit uses (`evaluate`, `addiction_score.py:100-114`, standardizing with train players only at `:107-113`). The constant guess uses train players only (`:118-123`).
3. **Engine pays and updates correctly (run).** I replayed all 600 saved H and L sessions (2,797 spins) with the session's own random stream (`default_rng(10000 + sid)`, `free_play` in `addiction_ft_remote.py`, `rng.random() < n/37`) and the rule text. Errors found: stakes off the 0.10 grid 0; stake outside 0.10 to table limit 0; stake above balance 0; win draw 0; balance `round(bal - stake + ret, 2)` with `ret = round(stake*36/n, 2)` 0; start balance and limit from `draw_start` 0; bust flag 0. (`pay` is at `addiction_ft_remote.py:81`, the update at `:374-378`.)
4. **H and L are scored by the same code as people (read).** Copies: `session_markers` (`addiction_ft.py:271`) calls `ad.bet_markers` (`addiction_score.py:176`). People: `ad.lab_markers` (`addiction_score.py:191`) calls the same `bet_markers`. Both go through the one `score` closure (`addiction_ft.py:260`). I also checked by running that people's win chance column is exactly n/37, as for the copies. Differences that are not code paths: people's balance comes from the data, copies' from the engine; people's sessions are long (up to about 200 spins), copies' are short; copies are scored only when not broken (`:334`), people never break.
5. **Things I found that are not bugs but weaken the claim (read, plus counts from the run).** (a) The score weights were fit on the very players H and L were trained on (`frozen_score`, `:241`, uses train players with PGSI 8+ and 0). The score is in-sample for the copies' training population (check C). (b) `starts.json` (`addiction_ft.py:142`) holds start balance and limit of all 3,802 players, 1,147 of them held-out. Only three distinct pairs exist and there is no PGSI, so this is harmless. (c) Every session that does not end in bust gets a final `Stop` line in training (`session_texts`, `:64-67`). If a study ended a session on its own clock, the copy learns to stop on cue, not by choice. I could not check from the saved files whether any lab study forces an end. (d) The same session number gives H, L and Z the same start balance and the same random stream (win draws are paired across copies), but the report resamples H and L sessions separately. That is safe (it can only make the ranges wider than needed). (e) The study mix of the training sets differs (check K).

## K. Extra: study mix and table limit

Not in the plan; found while reading the export. The rules line tells the copy the start balance and table limit, which are fixed by study: speed 2022 (4 pounds, limit 2), fun stops 2022 (3 pounds, limit 1), think 2023 (5 pounds, limit 2). Counts of training players by study:

| set | speed 2022 | fun stops 2022 | think 2023 |
|---|---|---|---|
| H (PGSI 8+ train players) | 74 | 91 | 116 |
| L (picked PGSI 0 players) | 39 | 98 | 108 |
| all PGSI 0 train players | 163 | 381 | 434 |

Free play H minus L (main score, 5+ spins) by the table limit of the session: limit 1.0: +0.268 [+0.038, +0.508] (H 39, L 26 scored sessions); limit 2.0: +0.461 [+0.242, +0.670] (H 51, L 38 scored sessions).

**Held, with a catch.** H has more speed-2022 players (26% against 16%) than L, so a small part of the difference could be study, not risk. The gap is positive at both limits (larger at limit 2), so it is not only a limit effect. A study-matched L set would settle it.

## The five expectations from the plan, scored plainly

| # | expectation | outcome | numbers |
|---|---|---|---|
| 1 | Placebo gap in mean score under half of H minus L, but above 0.05 in size | waits for the placebo run | check A not run here |
| 2 | Train gap larger than the held-out human gap, and H minus L closer to the train gap | right | train gap +0.260 against held-out +0.177; H minus L +0.379 is 0.12 from the first and 0.20 from the second (the ranges overlap) |
| 3 | Exact replay of 5 spins under 10% of sessions for both copies | wrong | H 22%, L 20% (held-out people against the same sets: 15%, 16%) |
| 4 | With 1+ spin, H still picks longer odds than L | right | mean win chance H minus L -0.067 [-0.095, -0.041] |
| 5 | The flip range in H is a bug or a pairing artifact; the honest range for H minus L includes values near 0 | wrong on the bug (it is a real pairing effect, correlation 0.95); the part about the honest range cannot be judged yet | paired range +4.4 [+3.7, +5.2]; it leaves out training noise, which the placebo pair measures |

## Limits of this red team

- Saved files only, one pair of copies, one seed. I could not test training noise (check A) or a study-matched L set.
- The score is weak in people (stage 0 AUC 0.61), so every gap here sits on a noisy ruler.
- Held-out people with 5+ spins: 73 with PGSI 8+ and 193 with PGSI 0, so the human gap range is wide.
- The session ranges for copies resample 90 and 64 scored sessions (5+ spins), so they are wide too.
