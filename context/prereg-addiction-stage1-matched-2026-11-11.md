# Study-matched control for stage 1 (2026-11-11)

Adds to `prereg-addiction-stage1-redteam-2026-11-10.md`. Written after the placebo result (`outputs/analysis/addiction_ft_placebo.md`) and before the control copy below was trained or any of its numbers existed.

## Why

The red team found one hole that saved files could not close (check K in `outputs/analysis/addiction_ft_redteam.md`).

- The training text tells the copy its start balance and table limit. Both are fixed by the study a player came from: speed 2022 (4 pounds, limit 2), fun stops 2022 (3 pounds, limit 1), think 2023 (5 pounds, limit 2).
- Copy H was trained on more speed 2022 players than copy L (26% against 16%).
- So part of the H minus L gap could come from **which study the players were in**, not from how at-risk they are.

The placebo pair does not cover this. P1 and P2 were random halves of the same pool, so their study mix is about the same.

## The control

**Copy M ("matched").** Trained like L, on PGSI 0 train players only, but picked so its study mix copies H's.

1. Count the spins in H's training set per study (three numbers).
2. For each study, take PGSI 0 train players at random (seed 2) and keep each player while the study's spin count stays at or under H's count for that study. This is the same "keep while it fits" rule used for L.
3. If a study has too few PGSI 0 spins to reach H's count, take all of them and report the shortfall. Do not top up from another study.
4. Same recipe and training seed as H and L. Same 300 free-play session numbers, temperature 1.0. Same flip pairs.
5. Held-out players are not used anywhere.

The report shows the study mix of H, L and M, in players and in spins.

## What is reported

1. **H minus M** on the five measures of the placebo report (mean score, mean win chance, bust rate, stake share, raise effect in the flip test), each with a range. Next to it: H minus L, and P1 minus P2.
2. **L minus M** on the same measures. Both are PGSI 0 copies, so this is a second draw of copy-to-copy noise, plus the effect of the study mix.
3. **H against every PGSI 0 copy.** H minus L, H minus P1, H minus P2 and H minus M in mean score, side by side. No new runs for the first three.
4. H minus M in mean score split by table limit, as in check K.

## How it will be read

Fixed now, on mean score:

- **Holds:** the H minus M range excludes 0, and H minus M is larger in size than the placebo gap (0.067).
- **Study mix explains part:** it holds, but H minus M is under half of H minus L (under 0.19).
- **Study mix explains it:** the H minus M range includes 0.

The main number in the paper stays H minus L from stage 1. If "explains part" or "explains it" comes out, the paper says so next to the main number, and H minus M becomes the number to trust.

## What I expect

1. H minus M in mean score is between +0.20 and +0.40, and its range excludes 0.
2. L minus M in mean score is under 0.15 in size.
3. H minus M in mean win chance is below 0 (H picks longer odds).
4. H minus M in stake share is smaller than H minus L (+0.112). L bet an unusually small share of its balance, smaller than either human group.
5. H minus M in the flip raise effect is between +2 and +6 points.

## Known limits

- One control copy, one seed.
- Matched on study only. Age, sex and anything else may still differ between the groups.
- M shares training players with L, P1 and P2 (all drawn from the same PGSI 0 pool). The four PGSI 0 copies are not independent draws.
- The stage 0 score weights were fit on the train players. That is the same for every copy, so it does not favor H over M.

## Compute

Babak only, after the temperature job ends. One GPU job. GPU memory cap 25%. A guard that kills our job when free memory is low. The usual checks first: no drone work running, enough free memory.
