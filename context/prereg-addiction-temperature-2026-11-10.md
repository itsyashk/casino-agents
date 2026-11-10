# Temperature ablation for stage 1 (2026-11-10)

Adds to `prereg-addiction-stage1-2026-11-10.md`. Asked for by the PI on 2026-11-10, for the appendix.

Written while the stage 1 job was still running: before its free-play sessions existed, and before any stage 1 number was read. No ablation number existed.

**This is an ablation (a check of one setting). It was not in the original plan.** The main stage 1 result stays the run at temperature 1.0.

## Why

Temperature is the setting that controls how random the model's writing is. At 1.0 the model samples from its own chances as they are. Below 1.0 it picks its top choices more often. Above 1.0 it picks unlikely choices more often.

Stage 1 free play used 1.0 and nothing else. Two worries follow.

1. **The result may depend on that one setting.**
2. **More noise can look like more risk.** A noisier player makes more odd bets and goes bust more. The stage 0 score rewards both. So a higher temperature may raise the score for any copy, with nothing learned about at-risk people.

So the number to watch is the **gap between copy H and copy L**, not the level of either copy.

## Design

1. **Same copies.** H, L and Z as trained in stage 1. No retraining.
2. **Grid.** Free play at temperature 0.5, 0.7, 1.0, 1.3 and 1.6. The 1.0 cell is the stage 1 run, reused and not run again.
3. **Where temperature acts.** On every written token: the stop-or-spin choice, the stake, the number count and the rest of the line. Nothing else changes (no top-k, no top-p, same first-token rule, same game engine, same format checks).
4. **Same sessions.** Each cell plays the same session numbers as the stage 1 run. So every cell has the same starting balances and the same seed for the game's draws.
5. **Sessions per cell.** 300, as in stage 1. If the stage 1 free play (900 sessions) took more than 40 minutes, each new cell plays the first 150 session numbers and the 1.0 cell is also read on those 150. This rule depends on run time only.
6. **Fitted temperature.** One value per copy:
   - Items: 600 next-action decisions drawn at random (fixed seed) from PGSI 8+ train players, and 600 from PGSI 0 train players. H is fit on the first set, L on the second, Z on both.
   - For each temperature from 0.30 to 2.00 in steps of 0.05, divide the model's token weights by the temperature, then compute the four chances (stop, raise, same, lower) as in stage 1.
   - Keep the temperature with the lowest log loss (how surprised the model is by what people did; lower is better).
   - Freeze it. Then run free play at that value, unless it is already a grid value.
   - Held-out players are never used to pick it.
7. **Held-out fit, for reading only.** After the fitted values are frozen, report each copy's held-out log loss at 1.0 and at its fitted temperature, next to the constant guess.

## What is reported

Per copy and temperature:
- mean stage 0 score (the frozen human score from stage 0);
- mean win chance chosen, bust rate, stake as a share of balance;
- share of broken sessions, with the same "cannot play" line as stage 1 (more than 20%);
- mean number of spins.

Per temperature:
- the H minus L gap in mean score, with a bootstrap range, next to the human gap. Share = agent gap / human gap.

Two extra lines:
- **Noise yardstick.** How far copy Z's mean score moves from temperature 0.7 to 1.3. Z knows nothing about either group, so this is what noise alone does.
- **Fitted temperatures.** Each value, and whether it is above or below 1.

## How it will be read

- The claim in the paper rests on temperature 1.0. No other temperature may replace it.
- **Holds up:** the H minus L gap has the same sign as at 1.0 in every cell where both copies can play.
- **Fragile:** the sign changes in any such cell.
- Five temperatures give five chances for a gap to show up by luck. A gap whose range excludes 0 at one temperature only is reported as likely chance.
- If the noise yardstick is bigger than the H minus L gap at 1.0, the report says so plainly: on this score, "more at-risk" and "more random" cannot be told apart.

## Known limits

- **The fitted temperature is biased low for H and L.** They were trained on the same train players the temperature is fit on. A model that has seen the data looks too cautious on it, so the fit will want a lower temperature. Z has no such bias. There is no clean way around this without holding back train players and retraining.
- **Broken sessions will rise with temperature for a dull reason.** The model must write a win chance that matches its number count. Noise breaks that match. This is format failure, not gambling behavior.

## What I expect

1. Broken sessions rise with temperature. At 1.6 at least one copy passes 20% and is marked "cannot play".
2. The mean score rises with temperature for all three copies, mostly through bust rate and stake share.
3. If the gap at 1.0 has a range that excludes 0, the gap keeps its sign at 0.7 and 1.3. If the range at 1.0 includes 0, no temperature gives a range that excludes 0.
4. Fitted temperature is below 1 for H and for L, and above 1 for Z.
5. The noise yardstick is bigger than the H minus L gap at 1.0.

## Compute

Babak only, after the stage 1 job ends. One GPU job. GPU memory cap 25%. The usual checks first: no drone work running, enough free memory. LLM calls to Claude are not used.
