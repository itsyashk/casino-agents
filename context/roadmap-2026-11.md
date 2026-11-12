# Roadmap (from 2026-11-09, updated 2026-11-11)

This replaces `direction-2026-11.md` as the current plan. That memo's pilots did not hold up under audit (see `report-bet-trials-2026-11-09.md`, last sections).

## The paper in one sentence

**In pure-chance casino games every bet is a randomized trial, so we can measure what a win or loss really does to a gambler, and then test whether AI agents react the same way.**

## The three parts

| Part | Claim | State |
|---|---|---|
| 1. Human facts | A random loss makes players raise the stake. A win that puts them ahead makes them cash out. A first-bet win brings real-money players back. | Done and red-teamed (#48). Needs a casino data set to confirm (#50). |
| 2. Agents | Do data-fit models and LLMs reproduce these causal reactions, not just average play? | Done and red-teamed (PRs #58, #62, #66). Revised claim: fit models match the heavy-player average, not the typical player or the odds pattern; LLM results depend on the model and the answer format; no agent knows who reacts. A 4B open model (Qwen) fails the fit gate, so it adds no evidence. |
| 3. Why it matters | A simulator that gets levels right and reactions wrong will misjudge any policy that works through reactions (loss limits, stake caps, cool-off prompts). | Next after the data steps below. |

## Rules for every study from here

1. Fix the design in writing and commit it before computing any effect.
2. Two separate implementations for any headline number.
3. A red team tries to overturn it. What it breaks goes in the report.
4. Report effects per typical player as well as per bet. Heavy players are not "people".
5. Compare lab and real money only at matched odds.
6. One ticket per study, one PR per study, merged when verified.

## Main direction since 2026-11-10: copies of at-risk gamblers

The question is now: **can a language model be made to act like an at-risk gambler, measured against real people?** The earlier "three parts" above stay as the base. This is the new main line. Plans and reports: `prereg-addiction-*.md` in this folder and `outputs/analysis/addiction_*.md`. Details and numbers are in `paper-draft-2026-11.md`, Section 9.

**Done** (PR numbers):

- Stage 0: a frozen "addiction score" built from lab roulette play (#69 plan, #71 result, #73 red team). It separates PGSI 8+ people (PGSI is a 9-question screen for gambling problems) from PGSI 0 people only weakly: held-out AUC 0.609.
- Stage 1, route B: small adapter copies of an open model fine-tuned on real sessions. H on PGSI 8+ players; L on PGSI 0 players (#72 plan, #77 result).
- Checks on it: red team of saved files (#78 plan, #79), placebo pair P1 and P2 (#80), study-matched control M (#81 plan, #83), temperature check (#76 plan, #82, #84), repeat copies H2 and H3 (#85 plan, #88 result).
- Replay of the earlier agent study (#74).

**What holds:**

- H scores above all four PGSI 0 copies on the frozen score (+0.28 to +0.42). The repeat copies H2 and H3 do too: the three H copies are exactly the top three of seven copies (1 in 35 by luck). Main number H minus L: +0.379 [+0.195, +0.545]. H picks longer odds and bets a bigger share of its balance.
- It survived the red team, the placebo pair (P1 minus P2 only +0.067), the matched control (H minus M +0.420 [+0.248, +0.578]) and the temperature check (same sign at 0.5, 0.7 and 1.0).
- The earlier agent study mostly replicated; a few small results did not (`agent_reactions_replication_compare.md`).

**Overshoot, softened:** for the first pair, H minus L is about twice the held-out human gap (+0.177 [+0.026, +0.317]). Averaged over all seven copies the gap is +0.285 (plain average, no range): about 1.6 times the human gap and close to the training-session gap (+0.260). The copies mostly pass on the gap in their own training sample; the first H made it look larger.

**Dropped:** "H chases losses more than L". The raise-after-loss effect is +2.2 to +12.3 points across the four PGSI 0 copies, and H (+6.6), H2 (+7.3) and H3 (+5.4) sit inside. All copies react less than people (+16.1).

**Limits:** seven copies is a small number (H2 and H3 score 0.10 to 0.13 below the first H); copies play much shorter sessions than people; the score is weak in people; one lab game; no real individuals.

## Order of work

Done: part 2 (agent reactions), its red team and the addendum; #53 audit fixes (closed); the paper draft (`paper-draft-2026-11.md`); addiction stage 0 and stage 1 with their checks (above); repeat copies H2 and H3 (#88): all three H copies score above all four PGSI 0 copies (H2 +0.098, H3 +0.127, H +0.223; PGSI 0 copies -0.197 to -0.061).

1. **Memory route (stage 1 route A).** The same question without fine-tuning: give a model a memory of randomized early wins or losses and see if it plays more like an at-risk gambler.
2. **Limit breaking and a new-game test.** Needs an agent that can state a limit or switch games.
3. **Policy simulation for part 3.** Test a loss limit or stake cap on agents that get the reactions right. Waits on 1 and 2.
4. **Rebuild local files lost on 2026-11-10.** The small `data/` set is restored. Still missing: the poker data (18 GB), checkpoints, `outputs/cv` and the LLM answer cache.

## Parked

- **#50 Casino log data request and #51 first-bet effect (wallet data).** Wait on the PI (data-request emails, chain-data access).
- **Poker model rebuild.** Poker luck study (#49): solid design, not red-teamed. Useful as a second game later.
- **#70 GAIL device bug** (`agents.train --all` crashes at roulette GAIL on a CUDA machine).
- A stronger open model as the second vendor for the agent study. Needs a Jetson with more free memory, or an API budget.
- Qwen forecast pilots: most numbers have no result files. Not used.
