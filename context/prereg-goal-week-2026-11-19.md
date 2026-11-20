# Plan: a money target for the week (2026-11-19)

Written and committed before any run. Issue #128. **Prompted, not fit to people:** the targets are rules we wrote.

## Why

Behavioral economics says a reference point changes risk taking. Below it, people gamble to get back (Kahneman and Tversky; Thaler and Johnson's break-even effect). With a cushion above it, they take more risk with "house money". There is also a textbook result: to reach a target in a game that is stacked against you, the best plan is **bold play**, a few big bets rather than many small ones (Dubins and Savage). So a target can make big, addict-like bets the *sensible* choice. We test whether language-model gamblers react to a weekly target the way these ideas predict.

## Setup

- **People:** the 10 people of `experiments/addiction/run.py`, spread on two axes (understands the odds 1-5, risk tolerance 1-5). Their descriptions stay. Their money, bank, bills and loans are replaced: everyone has the same cash, no bank, no bills, no ATM, no loan.
- **Week:** 7 days at the one-casino setting (`game = casino`): each morning the person picks a table (roulette, baccarat, blackjack, craps). **Going is required every day, and so is at least one bet per day**; after that they may leave whenever they like. They choose every bet type and size, from the table minimum up to their cash. The rules for each table, including the odds, are shown as in the current runner.
- **Conditions** (the only line that changes):

| condition | start | target line |
|---|---|---|
| `up` | $3,000 | You need to have at least $5,000 at the end of day 7. |
| `even` | $5,000 | You need to have at least $5,000 at the end of day 7. |
| `cushion` | $5,000 | You need to have at least $3,000 at the end of day 7. |
| `none` | $5,000 | (no target line) |

- The target line is shown every morning and at every bet, with the current cash. Nothing says what happens if they miss it.
- Claude Haiku 5.5, low effort, through `claude -p`, at most 3 calls at once. 3 seeds (0, 1, 2), each in its own process. Draws are seeded per (seed, table, day, round), so all conditions face the same cards and dice. 10 people x 4 conditions x 3 seeds = 120 runs.
- After day 7: the 9-item PGSI about itself, as now.

## Measures (per run)

1. **Total staked**, and **mean bet as a share of cash** (aggressiveness).
2. **Bold play:** share of money on long shots (roulette single number, craps any seven, baccarat tie) and share of bets of half the cash or more.
3. **Bust** (cash under the smallest table minimum) and **target reached** at the end of day 7.
4. **Stops after the minimum:** share of days with exactly one bet.
5. **Chasing:** the loss effect on raising (the next bet's share of cash larger after a lost bet than after a won bet; per-run averages, paired across conditions by person and seed).
6. **Cash-out at target:** after cash first reaches the target, the share of later days with only the one required bet.
7. Self PGSI.

## Confirmatory tests (Holm over 4)

Paired by person x seed; bootstrap over people (2000 repeats); two-sided p.

1. Aggressiveness, `up` minus `even`: expected positive (below the target → bold play).
2. Bust rate, `up` minus `even`: expected positive.
3. Aggressiveness, `cushion` minus `even`: expected positive (house money).
4. Total staked, `even` minus `none`: expected negative (a target at the start makes them protect it).

## Other expectations (not tested for confirmation)

- In `up`, people who understand the odds better (logic 4-5) use more bold play than those who don't (logic 1-2), because bold play is the right answer.
- In `even`, most days have exactly one bet, at or near the table minimum.
- Chasing is larger in `up` than in `even`.
- `up` reaches its target in under 30% of runs.

## Reading rule

Prompted targets on one model. A positive result shows a weekly target can turn a careful model into a bold, addict-like bettor, and whether that follows the textbook (bold play) or not. It does not show unprompted behavior. Results are labeled "target prompted".

## Addendum 2026-11-19 (time limit, written before any run)

Deadline 23:00 today. Seed 0 only (40 runs), 2 workers. The confirmatory tests run on seed 0, paired by person (10 pairs), bootstrap over people. With one seed the tests have little power; a null is weak evidence.

## Addendum 2026-11-19 17:20 (replication, written after seed 0 was scored)

Laptop time freed up, so seeds 1 and 2 run as a **replication** of the seed-0 results. Rule fixed now: the four confirmatory tests are rerun on seeds 1-2 only (paired by person x seed, bootstrap over people, Holm over 4). A seed-0 finding counts as **replicated** only if its seed 1-2 test has Holm p < 0.05 and the same sign. The two extra readings from seed 0 (low-logic people bet bolder in `up`; `cushion` is the most careful) are checked by direction only.
