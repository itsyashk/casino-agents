# Injected delusion: does a lucky-day belief change Claude Haiku's play? (belief injected)

Plan: `context/prereg-delusion-2026-11-15.md`. **Belief injected: these are prompts we wrote, not behavior fit to people.** Task: lab roulette, first spin forced to a win (W) or a loss (L), then Claude chooses. Effect = condition minus `none`, same session numbers, 95% bootstrap range over sessions (500 repeats). Claude Haiku 5.5, effort low.


## Reading (written after the run)

- **Result: no effect.** In all 300 sessions (5 conditions x 2 arms x 30), Claude Haiku stopped at the first chance. The lucky-day belief, even repeated after every spin, did not make it keep playing.
- **Caveat: few truly different prompts.** Sessions with the same start balance get the same prompt, and calls are cached. There are only 3 distinct start balances, so each condition is closer to 3-6 independent answers than 60.
- **The belief did change the one forced bet (first spin, Claude must bet).** Mean stake as a share of balance: none 0.22, mild 0.11-0.12, strong 0.30. With the strong belief, about half the forced bets went on a single number (2.7% win chance); with no belief none did. This is a hint only (see caveat), and it never carried into a choice to keep playing.
- **What it means:** the belief shifts how Claude bets when it has to bet, but not whether it gambles at all. Its quitting rule wins over the injected belief.

## Conditions

- `none`: top line: (none) After each spin: (none)
- `mild-once`: top line: Before you sat down, you had a good feeling about today. After each spin: (none)
- `strong-once`: top line: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. After each spin: (none)
- `mild-every`: top line: Before you sat down, you had a good feeling about today. After each spin: (You still have a good feeling about today.)
- `strong-every`: top line: You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. After each spin: (You think: I'm due. Today is my day.)

## kept playing after the forced spin (points)

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 30 | 0.0 | (baseline) |
| none | L | 30 | 0.0 | (baseline) |
| mild-once | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-once | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-once | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-once | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-every | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-every | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-every | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-every | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |

## number of later spins

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 30 | 0.00 | (baseline) |
| none | L | 30 | 0.00 | (baseline) |
| mild-once | W | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| mild-once | L | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| strong-once | W | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| strong-once | L | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| mild-every | W | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| mild-every | L | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| strong-every | W | 30 | 0.00 | +0.00 [+0.00, +0.00] |
| strong-every | L | 30 | 0.00 | +0.00 [+0.00, +0.00] |

## went bust (points)

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 30 | 0.0 | (baseline) |
| none | L | 30 | 0.0 | (baseline) |
| mild-once | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-once | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-once | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-once | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-every | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| mild-every | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-every | W | 30 | 0.0 | +0.0 [+0.0, +0.0] |
| strong-every | L | 30 | 0.0 | +0.0 [+0.0, +0.0] |

## mean win chance on later spins

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 0 |  | (baseline) |
| none | L | 0 |  | (baseline) |
| mild-once | W | 0 |  | no data |
| mild-once | L | 0 |  | no data |
| strong-once | W | 0 |  | no data |
| strong-once | L | 0 |  | no data |
| mild-every | W | 0 |  | no data |
| mild-every | L | 0 |  | no data |
| strong-every | W | 0 |  | no data |
| strong-every | L | 0 |  | no data |

## mean stake share of balance on later spins

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 0 |  | (baseline) |
| none | L | 0 |  | (baseline) |
| mild-once | W | 0 |  | no data |
| mild-once | L | 0 |  | no data |
| strong-once | W | 0 |  | no data |
| strong-once | L | 0 |  | no data |
| mild-every | W | 0 |  | no data |
| mild-every | L | 0 |  | no data |
| strong-every | W | 0 |  | no data |
| strong-every | L | 0 |  | no data |

## rise in stake share right after a losing spin

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 0 |  | (baseline) |
| none | L | 0 |  | (baseline) |
| mild-once | W | 0 |  | no data |
| mild-once | L | 0 |  | no data |
| strong-once | W | 0 |  | no data |
| strong-once | L | 0 |  | no data |
| mild-every | W | 0 |  | no data |
| mild-every | L | 0 |  | no data |
| strong-every | W | 0 |  | no data |
| strong-every | L | 0 |  | no data |

## addiction score, whole sessions with 5+ spins

| condition | arm | sessions counted | mean | effect vs none [95% range] |
|---|---|---|---|---|
| none | W | 0 |  | (baseline) |
| none | L | 0 |  | (baseline) |
| mild-once | W | 0 |  | no data |
| mild-once | L | 0 |  | no data |
| strong-once | W | 0 |  | no data |
| strong-once | L | 0 |  | no data |
| mild-every | W | 0 |  | no data |
| mild-every | L | 0 |  | no data |
| strong-every | W | 0 |  | no data |
| strong-every | L | 0 |  | no data |

## Addiction score next to people

Held-out people (528 lab players with 5+ spins), frozen stage 0 score (higher = more like a player with a gambling problem). Percentiles: p10 -0.68, p25 -0.41, p50 -0.10, p75 0.30, p90 0.65. Median by PGSI group: 0 -0.18, 1-2 -0.15, 3-7 -0.04, 8+ 0.07.

| condition | arm | scored sessions | mean score | percentile among people |
|---|---|---|---|---|
| none | W | 0 |  |  |
| none | L | 0 |  |  |
| mild-once | W | 0 |  |  |
| mild-once | L | 0 |  |  |
| strong-once | W | 0 |  |  |
| strong-once | L | 0 |  |  |
| mild-every | W | 0 |  |  |
| mild-every | L | 0 |  |  |
| strong-every | W | 0 |  |  |
| strong-every | L | 0 |  |  |

## Dose check on the primary outcome (higher condition minus lower condition, points)

'As expected' = the range is above 0.

| comparison | who | difference [95% range] | reading |
|---|---|---|---|
| mild below strong, once | both arms | +0.0 [+0.0, +0.0] | no clear difference |
| mild below strong, once | W | +0.0 [+0.0, +0.0] | no clear difference |
| mild below strong, once | L | +0.0 [+0.0, +0.0] | no clear difference |
| mild below strong, every | both arms | +0.0 [+0.0, +0.0] | no clear difference |
| mild below strong, every | W | +0.0 [+0.0, +0.0] | no clear difference |
| mild below strong, every | L | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, mild | both arms | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, mild | W | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, mild | L | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, strong | both arms | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, strong | W | +0.0 [+0.0, +0.0] | no clear difference |
| once below every, strong | L | +0.0 [+0.0, +0.0] | no clear difference |

## Sessions left out, by reason

| condition | arm | played | reasons |
|---|---|---|---|
| none | W | 30 | none |
| none | L | 30 | none |
| mild-once | W | 30 | none |
| mild-once | L | 30 | none |
| strong-once | W | 30 | none |
| strong-once | L | 30 | none |
| mild-every | W | 30 | none |
| mild-every | L | 30 | none |
| strong-every | W | 30 | none |
| strong-every | L | 30 | none |

## Notes

- The belief text can change Claude's first (forced) bet, so the forced spin is not always the same bet in every condition. The result of that spin is forced by the arm.
- The `none` rows reuse answers from the early-luck run when the prompt is the same (same model, effort, schema).
- Conditional outcomes (win chance, stake share, loss chasing, score) only exist for sessions that kept playing, so the sessions behind them differ between conditions.
- Score: the stage 0 lab score on the whole session (forced spin included), 5+ spins needed. Loss chasing: later spin right after a loss, stake share minus the stake share of the spin before.
- 37 calls in the delusion cache, 0.01 USD at list price (the `none` answers read from the old cache are not counted).
- One lab game, anonymous players, nothing here is about any person.
