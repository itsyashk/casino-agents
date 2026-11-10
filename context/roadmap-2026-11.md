# Roadmap (from 2026-11-09)

This replaces `direction-2026-11.md` as the current plan. That memo's pilots did not hold up under audit (see `report-bet-trials-2026-11-09.md`, last sections).

## The paper in one sentence

**In pure-chance casino games every bet is a randomized trial, so we can measure what a win or loss really does to a gambler, and then test whether AI agents react the same way.**

## The three parts

| Part | Claim | State |
|---|---|---|
| 1. Human facts | A random loss makes players raise the stake. A win that puts them ahead makes them cash out. A first-bet win brings real-money players back. | Done and red-teamed (#48). Needs a casino data set to confirm (#50). |
| 2. Agents | Do data-fit models and LLMs reproduce these causal reactions, not just average play? | **Next: #52.** Pre-registered in `prereg-agent-reactions-2026-11-09.md`. |
| 3. Why it matters | A simulator that gets levels right and reactions wrong will misjudge any policy that works through reactions (loss limits, stake caps, cool-off prompts). | After part 2. |

## Rules for every study from here

1. Fix the design in writing and commit it before computing any effect.
2. Two separate implementations for any headline number.
3. A red team tries to overturn it. What it breaks goes in the report.
4. Report effects per typical player as well as per bet. Heavy players are not "people".
5. Compare lab and real money only at matched odds.
6. One ticket per study, one PR per study, merged when verified.

## Order of work

1. **#52 Agent reactions.** Score logistic, GRU and Claude on the causal targets. Running.
2. **#53 Audit fixes.** Clean up the earlier studies so the repo does not contradict itself. Running.
3. **#51 First-bet effect.** Is it money left or having won? Needs wallet balances; check first whether the data has wallet addresses.
4. **#50 Casino log.** Needs a data request to another research group. Draft only; the PI sends it.
5. **Paper draft.** Start when part 2 has a red-teamed result.

## Parked

- Poker luck study (#49): solid design, not red-teamed. Useful as a second game later.
- Addiction study and video: no human benchmark. Not part of the paper unless one is added.
- Qwen forecast pilots: most numbers have no result files. Not used.
