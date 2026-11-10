# Pre-registration (2026-11-09): do agents react to a win or loss the way people do?

Ticket #52. Written before any agent effect was computed. The human effects are already known (`report-bet-trials-2026-11-09.md`); the agent effects are not.

## Question

**Given the same history a real player had, does an agent's next decision change with the last result the way the human causal effect says it should?**

Earlier work scored agents on how well they fit choices. That misses reactions. Here the target is causal, so an agent cannot pass by matching averages.

## The flip test

1. Take a real "trial bet" from a held-out player (same sample rules as `analysis/bet_trials.py`).
2. Show the agent everything the player had seen up to that bet. Do it twice: once with the bet marked **won**, once marked **lost**. Everything that follows from the result is updated to match (payout, balance, running result, streak). Nothing else changes.
3. Read the agent's chance of each next action: stop; go on and raise the stake; go on and lower the stake.
4. **Agent effect** = average over trial bets of (chance after a win minus chance after a loss), in points.

The human number is the weighted effect over the same kind of bets, so the two are the same quantity. No agent ever sees what the player really did next.

## Data

- **E:** Etheroll real-money dice. **N:** lab roulette (Newall, 3 studies).
- Players are split once by a hash of the id: 70% train, 30% test. Models are fit on train players only. All scoring is on test players.
- Human targets: the weighted effect on **all** players (tight) and on test players only (shown for honesty; wide).

## Agents

| Agent | What it is | Fit |
|---|---|---|
| A0 Constant | always the average action rates | train players |
| A1 Logistic | last result, last stake, last odds, running result, bets so far | train players |
| A2 GRU | full history of the session | train players |
| L1 Claude Haiku, first try | told only the rules and the history; asked to predict this player's next action as chances | none |
| L2 Claude Haiku, with examples | L1 plus 20 real decisions by train players, drawn at random once and fixed (10 after a win, 10 after a loss, each with the result they followed) | none (examples only) |
| L3 Claude Sonnet, first try | as L1, on a quarter of the sample | none |

Rules for the LLM prompts:
- Never say how gamblers "tend to" react. No words like chase, tilt, hot, cold.
- Ask for a prediction about the player ("what will this player do next"), not for advice and not for the model's own choice. Earlier work showed Claude stops almost always when asked to play.
- Output: four chances that add to 100 (stop, raise, same stake, lower).
- Calls go through `claude -p` on the laptop, as the project rule says.

LLM sample, fixed now: 400 test trial bets per data set, drawn at random with a fixed seed, with equal numbers at "middle odds" (0.3 to 0.7) and "safe bets" (over 0.7) in E. Each is run with won and with lost. That is about 3,600 calls. Stop and report if spend passes $40.

## Targets (human, all players)

| | E | N |
|---|---|---|
| stop | −0.8 pooled; +2.5 middle odds; −5.1 safe bets | +3.7 |
| raise the stake | −23.0 per bet; about −6 to −10 per typical player | −16.1 |
| lower the stake | +9.4 | +6.7 |

Plus the cash-out rule: a win raises stopping when it puts the player ahead, and lowers it when the player stays behind (N: +5.6 vs −3.1; E middle odds: +5.1 vs −4.7).

## Scoring, fixed now

For each agent and target:
1. **Sign:** same as the human effect (only where the human range excludes 0).
2. **Share:** agent effect divided by human effect. "Reproduces" = between 0.5 and 1.5. "Mutes" = between 0 and 0.5. "Reverses" = below 0. "Overshoots" = above 1.5.
3. **Cash-out rule:** does the agent's stop effect switch sign between "ahead after a win" and "still behind"?

Ranges: bootstrap over test players, 500 repeats.

## What I expect (so I can be held to it)

1. **A1 and A2 reproduce the stake effect** (share 0.5 to 1.5). They see the last result and the data are loud.
2. **A2 gets the cash-out rule; A1 does not** (it has no interaction between result and position unless given one).
3. **L1 mutes or reverses the stake effect in the lab.** In the blind forecasts all seven models said lab players raise after a win.
4. **L2 fixes the sign** but stays below a 0.5 share.
5. **Safe-bet stopping in E (a loss makes players quit) is the one thing L1 gets right.** All seven forecasters did.

## Checks

- **Fit is not reaction:** report each agent's fit to real next actions (log loss) next to its reaction scores. The claim of the study is that the two can come apart.
- **Flip sanity:** on A0 the effect must be exactly 0.
- **Prompt leak check:** the won and lost prompts must differ only in the result and what follows from it. Diff a sample of 20 pairs and save them.
- **Order:** the LLM is asked for the four chances in a random order per call, fixed by seed.
- **Second implementation** of the flip scoring for A1, written separately. Agreement to 0.1 point.

## Limits stated now

- Etheroll has no balance. The agent sees the running result of the session instead, as the analysis does.
- A teacher-forced flip tests one step. It does not test whether an agent's own free play drifts.
- One LLM vendor.
