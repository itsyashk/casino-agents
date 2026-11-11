# Addiction study, stage 1 red team, check A: placebo pair

Plan: `context/prereg-addiction-stage1-redteam-2026-11-10.md`, check A. Made by `python -m experiments.addiction_ft score_placebo` from the model runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Brackets are 95% ranges from 500 bootstrap repeats (over sessions; over pairs or over players for the flip test, both shown). The H and L numbers are the ones in `addiction_ft.json` (stage 1); where that file holds no range (bust rate and stake share) the point value is rebuilt from it and the range is bootstrapped here.

**The question.** Is the gap between H (trained on PGSI 8+ players) and L (trained on PGSI 0 players) bigger than the gap between two copies trained the same way on two different random halves of the same kind of player (PGSI 0)? A gap between P1 and P2 is copy-to-copy noise: different players in training, same recipe. One placebo pair is one draw of that noise, so this check can weaken the claim but cannot prove it.

**The placebo copies.** The 978 PGSI 0 train players were split at random (seed 1) into two halves with no overlap (489 and 489 players, 3,781 and 3,672 spins). Each half was cut at random, as for L, to 1,867 spins (the same as H and L): P1 has 258 players and 283 text samples, P2 has 220 players and 244 text samples. Same recipe and seed as H and L (rank 16, 3 passes, learning rate 1e-4). Free play: the same session numbers 0 to 299, temperature 1, batch 12. Held-out evaluation items were not run for P1 and P2 (not needed for this check).

Training loss per pass: P1: 0.372 -> 0.095 -> 0.089; P2: 0.356 -> 0.098 -> 0.092 (H: 0.340 -> 0.107 -> 0.101; L: 0.355 -> 0.099 -> 0.092).

## Free-play sessions

| copy | sessions | broken | scored (5+ spins, not broken) | mean spins | mean score | mean win chance | bust rate | stake share |
|---|---|---|---|---|---|---|---|---|
| H | 300 | 40 (13%) | 90 | 5.0 | +0.223 | 0.447 | 0.200 | 0.289 |
| L | 300 | 34 (11%) | 64 | 4.3 | -0.157 | 0.517 | 0.078 | 0.178 |
| P1 | 300 | 30 (10%) | 74 | 4.1 | -0.061 | 0.482 | 0.068 | 0.189 |
| P2 | 300 | 26 (9%) | 57 | 4.1 | -0.128 | 0.479 | 0.088 | 0.169 |

## The five gaps side by side

Gap = first copy minus second copy. The sign of P1 minus P2 depends on which half is called P1, so the comparison is on size (absolute value). Win chance: below 0 means longer shots, the human direction.

| measure | H minus L [range] | P1 minus P2 [range] | P1-P2 size as a share of H-L size | H-L larger in size? |
|---|---|---|---|---|
| mean score | +0.379 [+0.195, +0.545] | +0.067 [-0.083, +0.219] | 0.18 | yes |
| mean win chance | -0.070 [-0.109, -0.032] | +0.003 [-0.044, +0.049] | 0.04 | yes |
| bust rate | +0.122 [+0.013, +0.229] | -0.020 [-0.113, +0.068] | 0.17 | yes |
| stake share of balance | +0.112 [+0.059, +0.162] | +0.020 [-0.034, +0.068] | 0.18 | yes |
| raise effect in the flip test, points (range over players, as in stage 1) | +4.4 [+3.7, +5.2] | +1.3 [+0.8, +1.8] | 0.29 | yes |
| raise effect in the flip test, points (range over pairs, the plan's wording) | +4.4 [+3.9, +4.9] | +1.3 [+0.9, +1.8] | 0.29 | yes |

Share of bootstrap draws in which the H minus L gap is larger in size than the P1 minus P2 gap (independent draws; a rough guide, not a test): mean score 100%; mean win chance 97%; bust rate 89%; stake share of balance 100%; flip raise effect 100%.

## Verdict, in the plan's words

The H minus L gap is larger in size than the P1 minus P2 gap on 5 of the 5 measures (the flip test counted once, over players). It is larger on every measure, so on this check the H minus L gap is more than copy-to-copy noise.
One placebo pair is one draw of the noise, so a 'yes' here does not prove the gap is real and a 'no' weakens it. The P1 minus P2 range of the flip raise effect also excludes 0, so two copies trained the same way do differ somewhat on that measure; the H minus L gap is still larger.

## Expectation 1 from the red-team plan

Plan: the placebo gap in mean score is under half the H minus L gap, but not near zero (above 0.05 in size). Result: P1 minus P2 = +0.067; half of H minus L = 0.190. **Right.**

## Deviations and limits

- Only expectation 1 and check A are done here. Checks B to J are in other reports.
- Eval items (held-out log loss) were not run for P1 and P2.
- The H and L free-play runs are the stage 1 runs (H sessions 0 to 48 came from an earlier attempt of the free-play code, see the stage 1 report); P1 and P2 were run once, in one round per copy.
- The bust-rate and stake-share ranges for H minus L are bootstrapped here (stage 1 saved only each copy's own range); their point values equal the saved ones.

