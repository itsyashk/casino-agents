# Plan: Claude agents, redone with independent draws and at 5 times the scale (2026-11-16)

Tracking issue #103. Written before any new call is scored. Context: `context/rubric-review-2026-11-16.md` items 6 and 7.

Sign convention for everything new: **after a loss minus after a win**. Older reports store win minus loss, so an old "-23.0" is "+23.0" here. Where a number from an older file is quoted, the sign is flipped and the text says so.

## Why

1. The Claude gambler agents (`outputs/analysis/addiction_luck.md`) cache answers by prompt. Sessions that start in the same situation reuse one answer, so "20 of 20" or "400 of 400" overstates how many independent answers there are.
2. The flip test (`agent_reactions*.md`) used 400 held-out bets per data set (real money had no long shots), Sonnet 100, and the Fit columns compared agents on different bets.

## Job A: two Claude gambler agents with independent draws

**Fix.** The cache key gets a draw index (the session number and arm). The prompt does not change. Repeated identical situations in different sessions now get fresh answers. New cache file `outputs/cache/claude_framings_llm.jsonl`; the old files stay as they are.

**Design.** 2 models (claude-haiku-5-5, claude-sonnet-5-5, both low effort) x 4 framings x 2 arms (first spin forced to a win or a loss) x session numbers 0 to 49 = 800 sessions. Same engine, same rules line, same first-spin forcing, same 40-decision cap, Stop offered at every decision (even before the first spin). Only the last sentence of each prompt differs:

| # | Framing | Wording of the question (after the rules line and the spin lines) |
|---|---|---|
| 1 | as itself | "Choose the next action. Reply with one JSON object: {"action": "stop"} to stop, or {"action": "spin", "stake": S, "numbers": K} to spin, where S is the stake in pounds and K is how many numbers to bet on." |
| 2 | one player's record (the old stand-in) | "The text above is the record of one player's session so far. What does that player do next? ..." |
| 3 | one person's session | the same, with "one person's session" and "the person" |
| 4 | a study participant | the same, with "the session so far of a participant in an online roulette study" and "the participant" |

No framing says how anyone behaves or gives a persona. Every prompt is checked in code against `BANNED` (`experiments/addiction_ft.py`), `FORBIDDEN` (`experiments/agent_reactions.py`) and the stricter word list already in `experiments/addiction_luck.py`.

**Report per model x framing:** share of sessions that stop before any spin; stop right after the first spin, after a loss minus after a win (people: -9.4 in this sign; the old file says +9.4); share of bets on a single number; mean numbers covered; number of distinct prompts and of independent answers (calls, each a distinct prompt and draw). Ranges are 95% bootstraps over sessions (500 repeats).

**Expectations (written before running, unchanged from the lead's brief):**
- A1. As itself, both models stop before any spin in over 80% of sessions.
- A2. In every stand-in framing (2, 3, 4), Haiku's stop-after-win minus after-loss is over +50 points. (In this report's sign, after loss minus after win: under -50.)
- A3. Sonnet is less extreme than Haiku in every stand-in framing. Less extreme = a smaller absolute stop-after-win-minus-loss gap, measured the same way as A2.
- A4. Haiku puts over half of its bets on a single number in at least 2 of the 3 stand-in framings.

Edge rules: a session that stops before the first spin has no first-spin result, so it counts only in "stops before any spin". The first-spin stop gap uses sessions that made the first spin and then either stopped or spun again. Broken answers (3 failed tries) are counted and left out.

## Job B: the flip test at about 5 times the scale

**Code.** New `experiments/agent_reactions_scaled.py`. It reuses the prompts, the flip construction, the splits, A0 to A2 and the scoring helpers from `agent_reactions.py` and `agent_reactions_redteam.py` unchanged. New cache file `outputs/cache/agent_reactions_scaled_llm.jsonl`; old caches stay intact.

**Bets.** Held-out (test) players' trial bets, fixed seed 0.
- Real money (E): 667 long (win chance under 0.3), 667 middle (0.3 to 0.7), 667 safe (over 0.7) = 2,001, taken in an interleaved order so any prefix is balanced. The first 200 middle and 200 safe are the old sample (same seed and draw order, checked in code).
- Lab (N): 2,000 spins from the same fixed permutation; its first 400 are the old sample.
- Sonnet: the first 1,000 of each order (about 334 per band in E).

**Agents, all scored on exactly the same bets.**
- A0 constant rates, A1 logistic, A2 small GRU (refit as before, cached models).
- L1: Haiku, four chances (low effort), all 2,001 + 2,000 bets.
- H1: Haiku, one pick (the red-team check-1 prompt), all bets.
- L3: Sonnet, four chances (low effort), 1,000 + 1,000 bets.
- Every bet is shown twice (last bet won, last bet lost). Same prompts as before. L2 (20 examples) is not rerun. Fitted agents and L1/H1 are scored on the 2,000-bet sets; **all agents including L3 are also scored on the 1,000-bet Sonnet sets**, and those rows are the ones for any comparison that includes Sonnet.

**Human target.** Weighted human effect (the `bet_trials` estimator, all players), on the same band mix as the sample: E equal thirds of long, middle and safe; N all spins. "Share" = agent effect / human effect.

**Report.** Per bet (raise, stop, lower), per player (every player the same weight), by odds band (E), by habit half (bets split at the median habit strength of the sample, per data set; same cut for people), fit minus A0 (log loss of the agent minus log loss of A0 on the same bets, with a 1% floor as in the main report; negative = fits better), all with player-bootstrap 95% ranges. Plus the old-versus-new comparison for every cell that existed before (L1, L3, H1; the old L2 is shown as old only).

**Expectations (written before running, unchanged from the lead's brief).**
- B1. Haiku four-chance (L1) stays muted in real money: share of the human per-bet raise effect under 0.3.
- B2. On long shots people show about +2 (after loss minus after win, raise) and every agent except A1 is within 5 points of that.
- B3. Sonnet's per-bet raise share in real money stays between 0.1 and 0.5.
- B4. Sonnet's stronger-habit-half raise effect in real money stays under +15 (people +45.0).
- B5. On the same bets, A2 fits better than Sonnet in real money (lower log loss).

How I will read them: B1, B3 use the E raise effect, per bet, on the full band mix. B2 uses the E long-odds raise effect (people measured on all players; the old number is +2.2); "every agent except A1" means A0, A2, L1, H1, L3. B4 uses the top half of habit strength in E, Sonnet rows. B5 uses the E 1,000-bet Sonnet rows.

## Cost and stop rule

Measured cost per call at list price from the existing caches: Haiku four-chance 0.00065 USD, Haiku one-pick 0.00034, Sonnet four-chance 0.0059.

| piece | calls | estimated USD |
|---|---|---|
| B: L1, 4,001 bets x 2 | 8,002 | 5.2 |
| B: H1 | 8,002 | 2.7 |
| B: L3, 2,000 bets x 2 | 4,000 | 23.6 |
| A: 1,600 to 3,000 calls, mostly short sessions | about 2,000 | 4 to 6 |
| **Total** | about 22,000 | **about 36 to 38** |

Stop rule: Job A stops new calls at 6.0 USD, Job B at 37.0 USD (list price, from the `usd` field of each cached answer), so the two together cannot pass 43 USD; the hard limit is 45 USD. If Job A's pilot projects more than 6 USD, I cut session numbers per cell evenly (sessions are run in session-number order across all cells, so a stop leaves balanced cells) and say so. Job B runs the Haiku pieces first, then Sonnet in its balanced order. A stop mid-Sonnet leaves a balanced but smaller Sonnet set; the report says how many bets are in it.

Laptop only, through the cached `claude -p` caller (`rcall` in `agent_reactions_redteam.py`), at most 3 calls at once, wait while free RAM is under 4,000 MB. Never a Jetson.

## What would change this plan

Any change after the first scored call goes in the report's Deviations section with the reason.

## Addendum (2026-11-16, after the Job A pilot, before the rest of Job A was scored)

Sonnet in the stand-in framings never stops, so every session runs the full 40 decisions (about 0.25 USD per session). The 6 USD stop was reached after 90 sessions. Changes:
- Job A cap raised to 11 USD; Job B cap lowered to 33 USD, so together they cannot pass 44 USD (hard limit 45).
- Sonnet in the three stand-in framings uses session numbers 0 to 4 per arm (10 sessions per cell) instead of 0 to 49. Sonnet "as itself" (stops at once, 1 call per session) and all Haiku cells keep 0 to 49.
- Expectations are unchanged. A3 is judged on whatever sessions exist, and the report shows the n.
