# Roadmap (from 2026-11-09, updated 2026-11-10)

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

## Order of work

Done: part 2 (agent reactions), its red team and the addendum; #53 audit fixes (closed); the paper draft (`paper-draft-2026-11.md`).

1. **#50 Casino log data request.** Drafted. Waiting on the PI to send it.
2. **#51 First-bet effect.** Get wallet data access, to split money left from having won.
3. **A stronger open model as the second vendor.** Needs a Jetson with more free memory, or an API budget.
4. **Policy simulation for part 3.** Test a loss limit or stake cap on agents that get the reactions right.
5. **Rebuild local files lost on 2026-11-10.** The small `data/` set is restored. Still missing: the poker data (18 GB), checkpoints, `outputs/cv` and the LLM answer cache.

## Parked

- Poker luck study (#49): solid design, not red-teamed. Useful as a second game later.
- Addiction study and video: no human benchmark. Not part of the paper unless one is added.
- Qwen forecast pilots: most numbers have no result files. Not used.
