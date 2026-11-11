# Red team plan for stage 1, fine-tune route (2026-11-10)

Adds to `prereg-addiction-stage1-2026-11-10.md`. Written after the stage 1 report (`outputs/analysis/addiction_ft.md`) and before any number below was computed.

## The claim to break

**"A copy trained on problem gamblers' sessions (H) plays more like at-risk people than a copy trained the same way on players with no problems (L)."**

Stage 1 said: H scores +0.38 above L on the frozen human score. The human gap is +0.18. H picks longer odds, goes bust more and bets a bigger share of its balance.

## Why I do not trust it yet

1. **One pair of copies.** The range around +0.38 only covers which sessions were played. It does not cover which players went into training, or the training seed. Two copies trained on two random sets of the *same* kind of player may differ this much too.
2. **Heavy memorizing.** Training loss fell to about 0.1 on under 300 samples. H may be replaying a few real sessions, not acting like the group.
3. **H overshoots.** Its gap to L is twice the human gap. And H chases losses more than L (+4.4 points), while real PGSI 8+ and PGSI 0 people do not differ. So the copies may exaggerate the groups, like a cartoon.
4. **Few scored sessions.** Only 90 of 300 (H) and 64 of 300 (L) reach 5 spins.
5. **Mixed procedure.** H sessions 0 to 48 were played before a change to the free-play code.

## Checks, fixed now

**A. Placebo pair (needs the GPU).** Train two more copies, P1 and P2, on two random halves of the PGSI 0 train players that do not overlap (fixed seed). Same recipe as H and L. Each is cut to the same number of spins, 1,867 if the data allow it, else the most both can have. Each plays the same 300 sessions.
- Report P1 minus P2 for: mean score, mean win chance, bust rate, stake share, and the raise effect in the flip test.
- **Reading:** the H minus L gap counts as more than copy-to-copy noise only if it is larger in size than the P1 minus P2 gap on the same measure. One placebo pair is one draw of the noise, so this can weaken the claim but cannot prove it.

**B. Same procedure only.** Recompute the main number with sessions 49 to 299 for both copies.

**C. Train gap.** The human gap in the report is from held-out people. Compute the same gap between the train sessions H and L were made from. If H minus L is close to the train gap, the copies are passing on their own training sample, and "overshoot" is the wrong word.

**D. Replay.** Share of free-play sessions whose first 5 spins (stake and number count) match a training session of that copy exactly. Also the share whose first 3 spins match. Compare with how often a held-out person's first spins match a training session.

**E. Short sessions.** Markers on every session with at least 1 spin, not only 5 or more, for copies and for people. Session length for copies next to people (mean, median, share with 5 or more spins).

**F. One marker at a time.** H minus L next to the human gap for mean win chance, bust rate and stake share, each with a range and a share.

**G. Broken sessions.** Do breaks hide risky play? Count breaks by reason and by copy where the broken line asked for a stake above the limit or the balance. Recompute bust rate counting those as bust.

**H. Flip range.** The report gives H minus L in the raise effect as +4.4 [+3.7, +5.2], much tighter than either copy's own range. Check how it was computed and whether it is right.

**I. Number check.** The report quotes two different ranges for the main number (+0.204 to +0.536 and +0.19 to +0.54). Find out why and make it one.

**J. Code audit.** Can a PGSI value, a player id or a held-out player reach training or the score fit? Does the engine pay and update the balance correctly? Are H and L scored with exactly the same code path as people?

## What I expect

1. The placebo gap in mean score is under half the H minus L gap, but not near zero (above 0.05 in size).
2. The train gap is larger than the held-out human gap, and H minus L is closer to the train gap.
3. Exact replay of 5 spins is rare (under 10% of sessions) for both copies.
4. With all sessions of 1 or more spins, H still picks longer odds than L.
5. The flip range in H is a bug or a pairing artifact; the honest range for H minus L includes values near 0.

## Rules

- Checks B to J use the saved result files. No new model runs.
- Check A runs on Babak: one GPU job, 25% memory cap, a guard that kills our job when free memory is low.
- Whatever breaks goes in the report.
