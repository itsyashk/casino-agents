# Ablation, not in the original plan. The main result stays temperature 1.0.

Plan: `context/prereg-addiction-temperature-2026-11-10.md`. Made by `python -m experiments.addiction_ft score_temp` from the runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Temperature controls how random the model's writing is: below 1 it picks its top choices more often, above 1 it picks unlikely choices more often. The same three copies as stage 1 (H trained on PGSI 8+ players, L on PGSI 0 players, Z the plain base model) play the lab game at several temperatures. Brackets are 95% ranges from 500 bootstrap repeats over sessions. Score = the frozen stage 0 human score; the human gap is the one from stage 1 (+0.177 [+0.026, +0.317], held-out PGSI 8+ minus PGSI 0 people).

**Sessions per cell.** Stage 1 free play took far more than 40 minutes (900 sessions), so by the plan every new cell plays session numbers 0 to 149, and the 1.0 cell is read on sessions 0 to 149 of the stage 1 file (not rerun). H sessions 0 to 48 at 1.0 come from an earlier attempt of the free-play code (see the stage 1 report); the rest came from the resumed run with the same settings. Same session numbers means the same start balances and the same game draws in every cell. Sessions with under 5 spins are not scored and broken sessions are left out, as in stage 1; a copy with over 20% broken sessions in a cell is marked 'cannot play' there.

## 1. Fitted temperatures

Each copy's temperature was picked on 600 random next-action decisions of train players (H on PGSI 8+ players, L on PGSI 0 players, Z on both sets), by the lowest log loss (how surprised the model is by what people did; lower is better) over 0.30 to 2.00 in steps of 0.05, chances floored at 1%. Then it was frozen. Held-out players were never used to pick it. Limit from the plan: H and L were trained on these same train players, so their fitted value is biased low.

| copy | fitted temperature | above or below 1 | fit-set loss at 1.0 | fit-set loss at fitted | held-out loss at 1.0 | held-out loss at fitted [range of the change] | constant guess |
|---|---|---|---|---|---|---|---|
| H | 0.95 | below | 0.966 | 0.965 | 1.077 | 1.081 (+0.003 [+0.001, +0.006]) | 1.298 |
| L | 1.00 | equal | 0.975 | 0.975 | 1.091 | 1.091 (+0.000 [+0.000, +0.000]) | 1.298 |
| Z | 2.00 | above | 1.196 | 1.104 | 1.504 | 1.292 (-0.211 [-0.244, -0.177]) | 1.298 |

Check: at temperature 1.0 the grid code gives the same chances as the stage 1 run to within 0.00e+00 (largest absolute difference over 5727 item-copy pairs).

## 2. Free play by temperature

| temperature | copy | sessions | broken | scored | mean spins | mean score | mean win chance | bust rate | stake share |
|---|---|---|---|---|---|---|---|---|---|
| 0.50 | H | 150 | 5 (3%) | 83 | 17.7 | +0.01 | 0.478 | 0.614 | 0.289 |
| 0.50 | L | 150 | 2 (1%) | 74 | 33.5 | -0.51 | 0.482 | 0.419 | 0.173 |
| 0.50 | Z (cannot play) | 150 | 91 (61%) | 0 | 0.0 | - | - | - | - |
| 0.70 | H | 150 | 4 (3%) | 61 | 11.4 | +0.03 | 0.465 | 0.410 | 0.271 |
| 0.70 | L | 150 | 3 (2%) | 38 | 7.5 | -0.11 | 0.457 | 0.263 | 0.211 |
| 0.70 | Z (cannot play) | 150 | 78 (52%) | 0 | 0.0 | - | - | - | - |
| 0.95 (fitted) | H | 150 | 18 (12%) | 36 | 5.0 | +0.17 | 0.434 | 0.139 | 0.267 |
| 1.00 | H | 150 | 19 (13%) | 43 | 5.1 | +0.16 | 0.460 | 0.140 | 0.278 |
| 1.00 | L | 150 | 15 (10%) | 35 | 4.5 | -0.13 | 0.523 | 0.114 | 0.190 |
| 1.00 | Z (cannot play) | 150 | 85 (57%) | 0 | 0.0 | - | - | - | - |
| 1.30 | H (cannot play) | 150 | 47 (31%) | 14 | 2.3 | +0.26 | 0.387 | 0.214 | 0.227 |
| 1.30 | L (cannot play) | 150 | 35 (23%) | 19 | 2.6 | -0.09 | 0.542 | 0.105 | 0.243 |
| 1.30 | Z (cannot play) | 150 | 73 (49%) | 0 | 0.0 | - | - | - | - |
| 1.60 | H (cannot play) | 150 | 78 (52%) | 2 | 1.4 | +0.35 | 0.465 | 0.500 | 0.372 |
| 1.60 | L (cannot play) | 150 | 74 (49%) | 0 | 1.2 | - | - | - | - |
| 1.60 | Z (cannot play) | 150 | 82 (55%) | 0 | 0.0 | - | - | - | - |
| 2.00 (fitted) | Z (cannot play) | 150 | 81 (54%) | 0 | 0.0 | - | - | - | - |

## 3. H minus L gap in mean score, by temperature

Only where both copies can play. Share = gap divided by the human gap (usable as a ratio only if the human range excludes 0: it does).

| temperature | H minus L [range] | share of the human gap | range excludes 0? |
|---|---|---|---|
| 0.50 | +0.51 [+0.33, +0.69] | 2.90 | yes |
| 0.70 | +0.13 [-0.14, +0.42] | 0.75 | no |
| 1.00 | +0.29 [+0.07, +0.50] | 1.63 | yes |

No gap at: 0.95, 1.30, 1.60, 2.00 (a copy cannot play there or the cell is missing).

Each copy at its own fitted temperature (H 0.95, L 1.00): H minus L = +0.30 [+0.08, +0.52].

## 4. Noise yardstick

Z knows nothing about either group, so how far its mean score moves with temperature is what noise alone does. 
Z has no usable cells (it cannot play), so there is no yardstick from Z.

For comparison, the move from 0.7 to 1.3 in the mean score: H +0.23 [-0.06, +0.57]; L +0.02 [-0.32, +0.34].

## 5. How it reads

- **Holds up** (the plan's rule: the H minus L gap keeps the sign it has at 1.0 in every cell where both copies can play): gap signs at 0.50 +0.51, 0.70 +0.13, 1.00 +0.29.
- The paper's claim rests on temperature 1.0. No other temperature replaces it.

## 6. The five expectations, scored plainly

| expectation | outcome | numbers |
|---|---|---|
| 1. Broken sessions rise with temperature; at 1.6 at least one copy is over 20% broken | right for H and L, wrong for Z (Z breaks the format at every temperature) | H: 0.5 3%, 0.7 3%, 1.0 13%, 1.3 31%, 1.6 52%; L: 0.5 1%, 0.7 2%, 1.0 10%, 1.3 23%, 1.6 49%; Z: 0.5 61%, 0.7 52%, 1.0 57%, 1.3 49%, 1.6 55% |
| 2. Mean score rises with temperature for all three copies, mostly through bust rate and stake share | score rises for H, L, but not through bust rate and stake share; Z not testable (under 3 cells with 10+ scored sessions) | rank correlation of temperature with score / bust / stake share: H +1.00 / -0.80 / -0.80 (4 cells); L +0.80 / -1.00 / +0.80 (4 cells); Z +nan / +nan / +nan (0 cells) |
| 3. If the gap at 1.0 excludes 0, it keeps its sign at 0.7 and 1.3; if it includes 0, no temperature excludes 0 | right | gap at 1.0 +0.29 [+0.07, +0.50] (excludes 0); 0.50: +0.51 [+0.33, +0.69]; 0.70: +0.13 [-0.14, +0.42] |
| 4. Fitted temperature is below 1 for H and for L, above 1 for Z | wrong | H 0.95, L 1.00, Z 2.00 |
| 5. The noise yardstick is bigger than the H minus L gap at 1.0 | not testable (no Z yardstick) |  |

## Deviations and limits

- Temperature acts on every written token in free play (`temperature=T` in `generate`); the first-token rule (Stop or Spin only, sampled from their own weights) now uses those weights divided by T, nothing else changed. In the chance method the logits are divided by T before every log_softmax (the stop-vs-spin position and each stake token).
- Broken sessions rise with temperature partly for a dull reason (the win chance must match the number count); this is format failure, not gambling behavior.
- One run per cell, one seed; 150 sessions per cell (session numbers 0 to 149, as the plan's 40-minute rule says; the 1.0 cell is read on the same session numbers), so the ranges are wide.
- Cells with an unfinished set of sessions are left out of the tables (none in this version). The 0.50 cells were run last and finished in a later job: at 0.5 the copies rarely stop and play up to the 200-spin cap, so these cells took many hours. Their runs were stopped by the memory guard twice (another user's jobs took the shared memory) and resumed; only unfinished sessions were lost.
- Where H and L both cannot play (1.3 and 1.6) no gap is shown, so expectation 3 rests on 0.7 and 1.0 only. Z cannot play at any temperature (it breaks the format in about half of the sessions and stops at once in the rest), so there is no Z noise yardstick; the moves of H and L are shown instead.
- Z's fitted temperature is the top of the grid (2.00), so the true best value may be higher. L's fitted value is exactly 1.00, so it needed no extra run.
- Free play ran with batch 12 as in stage 1. Runs with batch 24 and 16 stopped with a GPU memory error (the long prompts of the low temperatures), were restarted, and lost only unfinished sessions; sessions are independent and resumable.

