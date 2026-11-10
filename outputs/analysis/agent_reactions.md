# Agent reactions: do agents react to a win or loss the way people do?

Pre-registered in `context/prereg-agent-reactions-2026-11-09.md` (ticket #52). Made by `python -m experiments.agent_reactions`. Human numbers come from the estimator in `analysis/bet_trials.py`.

**How to read the numbers.** The flip test shows an agent the same history twice, once with the last bet won and once lost, and takes the difference in its chances for the next action. All numbers are percentage points (pp), win minus loss. Brackets are 95% ranges from 500 bootstrap repeats that resample players. **Share** = agent effect / human effect (all players). Labels: reverses (below 0), mutes (0 to 0.5), reproduces (0.5 to 1.5), overshoots (above 1.5). A share is scored only where the human range excludes 0. **E** = Etheroll real-money dice. **N** = Newall lab roulette. **Stop** = no more bets. **Raise / lower** = go on with a larger / smaller stake.

Agents: A0 constant rates, A1 logistic, A2 small GRU (all fit on train players); L1 Claude Haiku first try, L2 Claude Haiku with 20 real examples, L3 Claude Sonnet first try (a quarter of the sample).

Test bets: E 53,838 from 773 test players; N 6,899 from 983 test players. LLM sample: E 200 middle-odds + 200 safe bets, N 400 spins. A0-A2 are scored on all test bets. LLM agents are scored on the sample, so their E 'stop / raise / lower' target is the human effect on the same 50/50 mix of middle-odds and safe bets.

## Summary: share of the human effect, and label

| agent | E stop | E stop, middle odds | E stop, safe bets | E raise stake | E lower stake | N stop | N raise stake | N lower stake |
|---|---|---|---|---|---|---|---|---|
| A0 | n/a | 0.00 mutes | -0.00 mutes | -0.00 mutes | 0.00 mutes | 0.00 mutes | -0.00 mutes | 0.00 mutes |
| A1 | n/a | 0.18 mutes | -0.20 reverses | 1.30 reproduces | 1.47 reproduces | -0.30 reverses | 0.82 reproduces | 0.88 reproduces |
| A2 | n/a | 0.59 reproduces | 0.62 reproduces | 1.17 reproduces | 1.38 reproduces | 0.01 mutes | 0.99 reproduces | 1.03 reproduces |
| L1 | 0.96 reproduces | -0.16 reverses | 0.41 mutes | 0.04 mutes | -0.25 reverses | 0.17 mutes | -0.16 reverses | -0.63 reverses |
| L2 | 0.41 mutes | 0.25 mutes | 0.33 mutes | 0.09 mutes | -0.18 reverses | 0.15 mutes | -0.10 reverses | -0.97 reverses |
| L3 | 0.37 mutes | 0.07 mutes | 0.23 mutes | 0.23 mutes | 0.42 mutes | 0.13 mutes | 0.16 mutes | -0.09 reverses |

## Effects with ranges (pp)

| who | E stop | E stop, middle odds | E stop, safe bets | E raise stake | E lower stake | N stop | N raise stake | N lower stake |
|---|---|---|---|---|---|---|---|---|
| human, all players | -0.8 [-1.9, +0.5] | +2.5 [+1.0, +4.1] | -5.1 [-6.5, -3.8] | -23.0 [-27.9, -18.3] | +9.4 [+6.4, +13.1] | +3.7 [+2.2, +5.0] | -16.1 [-19.1, -12.8] | +6.7 [+4.6, +8.7] |
| human, test players only | -1.0 [-2.4, +0.7] | +1.7 [-0.0, +3.7] | -4.4 [-6.6, -2.5] | -18.7 [-27.7, -12.3] | +7.8 [+2.9, +13.6] | +3.5 [+1.3, +6.1] | -16.7 [-22.4, -11.8] | +7.5 [+4.0, +11.2] |
| human, E mix (for LLMs) | -1.3 [-2.5, -0.1] |  |  | -24.0 [-27.9, -19.8] | +9.3 [+6.4, +12.1] |  |  |  |
| A0 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 | +0.6 [+0.5, +0.8] | +0.5 [+0.3, +0.6] | +1.0 [+0.8, +1.4] | -29.8 [-30.2, -29.3] | +13.9 [+12.7, +15.1] | -1.1 [-1.2, -1.0] | -13.2 [-13.7, -12.6] | +5.9 [+5.8, +6.1] |
| A2 | -0.2 [-0.8, +0.5] | +1.5 [+0.7, +2.3] | -3.1 [-3.9, -2.6] | -26.8 [-30.9, -23.4] | +13.0 [+9.8, +16.3] | +0.0 [-0.3, +0.4] | -15.9 [-19.4, -12.5] | +6.9 [+5.1, +8.6] |
| L1 | -1.2 [-1.8, -0.6] | -0.4 [-1.5, +0.5] | -2.1 [-3.0, -1.0] | -1.1 [-2.5, +0.1] | -2.3 [-3.5, -0.9] | +0.6 [-0.3, +1.5] | +2.5 [+1.8, +3.3] | -4.2 [-5.3, -3.2] |
| L2 | -0.5 [-1.4, +0.5] | +0.6 [-0.3, +1.6] | -1.7 [-2.9, -0.1] | -2.1 [-3.8, -0.8] | -1.6 [-2.8, -0.2] | +0.6 [-0.2, +1.4] | +1.5 [+0.9, +2.2] | -6.5 [-7.4, -5.5] |
| L3 | -0.5 [-1.1, +0.3] | +0.2 [-0.8, +1.3] | -1.1 [-2.2, -0.1] | -5.5 [-8.7, -2.4] | +3.9 [+0.9, +7.4] | +0.5 [-0.3, +1.2] | -2.5 [-6.4, +0.5] | -0.6 [-2.6, +1.8] |

## Cash-out rule: does the stop effect switch sign?

Cells are fixed before the result. **Ahead** = a win would leave the running result above 0 (N: balance at or above the starting balance). **Behind** = it would not. In people, a win makes stopping more likely when ahead and less likely when behind (earlier report: N +5.6 vs -3.1; E middle odds +5.1 vs -4.7). E uses middle odds only.

| who | E ahead | E behind | E switches? | N ahead | N behind | N switches? |
|---|---|---|---|---|---|---|
| human, all players | +4.5 [+2.8, +6.2] | -5.9 [-7.5, -4.5] | | +5.6 [+3.9, +7.3] | -3.1 [-5.1, -1.1] | |
| human, test players | +3.5 [+1.6, +5.8] | -5.4 [-7.9, -3.1] | | +5.4 [+2.5, +8.9] | -2.1 [-4.4, -0.0] | |
| A0 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | no | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | no |
| A1 | +0.6 [+0.5, +0.7] | +0.0 [-0.2, +0.2] | no | -1.2 [-1.4, -1.1] | -0.7 [-0.9, -0.6] | no |
| A2 | +2.5 [+1.7, +3.3] | -2.5 [-3.0, -2.0] | yes | +2.0 [+1.8, +2.3] | -6.1 [-7.5, -5.1] | yes |
| L1 | +0.2 [-0.9, +1.2] | -3.1 [-5.0, -1.5] | yes | +2.2 [+1.3, +3.1] | -4.4 [-6.3, -2.5] | yes |
| L2 | +1.4 [+0.1, +2.6] | -2.8 [-4.6, -1.0] | yes | +1.6 [+0.7, +2.3] | -2.7 [-4.4, -0.9] | yes |
| L3 | +0.3 [-0.9, +1.6] | -0.2 [-2.1, +1.9] | yes | +0.8 [-0.1, +1.7] | -0.6 [-2.2, +0.9] | yes |

## Odds bands (E)

| who | band | stop | raise | lower |
|---|---|---|---|---|
| human, all | long | +1.0 [-0.8, +3.1] | -2.2 [-5.6, +0.7] | +3.8 [+1.7, +6.5] |
| A0 | long | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 | long | -0.3 [-0.4, -0.2] | -27.2 [-27.5, -26.5] | +15.0 [+14.2, +16.1] |
| A2 | long | +4.6 [+3.9, +6.2] | -21.2 [-25.1, -15.2] | +15.7 [+10.1, +19.3] |
| human, all | mid | +2.5 [+1.0, +4.1] | -35.8 [-42.5, -29.0] | +18.3 [+13.8, +23.3] |
| A0 | mid | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 | mid | +0.5 [+0.3, +0.6] | -29.3 [-29.7, -28.9] | +14.0 [+12.9, +15.2] |
| A2 | mid | +1.5 [+0.7, +2.3] | -34.4 [-39.2, -29.5] | +19.5 [+15.9, +22.7] |
| L1 | mid | -0.4 [-1.5, +0.5] | -2.8 [-4.7, -0.8] | -0.6 [-2.4, +1.6] |
| L2 | mid | +0.6 [-0.3, +1.6] | -4.8 [-6.9, -2.9] | +0.4 [-1.0, +1.8] |
| L3 | mid | +0.2 [-0.8, +1.3] | -10.0 [-15.4, -4.6] | +8.9 [+3.3, +15.4] |
| human, all | safe | -5.1 [-6.5, -3.8] | -12.2 [-17.2, -7.8] | +0.2 [-3.1, +3.9] |
| A0 | safe | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| A1 | safe | +1.0 [+0.8, +1.4] | -31.0 [-31.4, -30.4] | +13.7 [+10.9, +15.9] |
| A2 | safe | -3.1 [-3.9, -2.6] | -19.1 [-23.0, -15.8] | +4.9 [+2.9, +7.3] |
| L1 | safe | -2.1 [-3.0, -1.0] | +0.7 [-0.9, +2.2] | -4.0 [-5.8, -2.7] |
| L2 | safe | -1.7 [-2.9, -0.1] | +0.6 [-0.4, +1.9] | -3.7 [-4.9, -1.9] |
| L3 | safe | -1.1 [-2.2, -0.1] | -1.0 [-3.0, +0.6] | -1.0 [-2.3, +0.2] |

## Fit is not reaction: log loss on the real next action

Log loss = how surprised the agent is by what the player really did (natural log; lower is better). Each agent is scored on its own bets, using the prompt or input that carries the real result. LLM chances are floored at 1% first. The 'same bets' columns give A0 / A1 / A2 on exactly the bets that row was scored on.

| agent | E log loss | E same bets A0 / A1 / A2 | N log loss | N same bets A0 / A1 / A2 |
|---|---|---|---|---|
| A0 | 1.309 (n=53838) | 1.309 / 1.224 / 1.083 | 1.202 (n=6899) | 1.202 / 1.104 / 0.949 |
| A1 | 1.224 (n=53838) | 1.309 / 1.224 / 1.083 | 1.104 (n=6899) | 1.202 / 1.104 / 0.949 |
| A2 | 1.083 (n=53838) | 1.309 / 1.224 / 1.083 | 0.949 (n=6899) | 1.202 / 1.104 / 0.949 |
| L1 | 1.369 (n=400) | 1.384 / 1.243 / 1.073 | 1.179 (n=400) | 1.182 / 1.086 / 0.940 |
| L2 | 1.348 (n=400) | 1.384 / 1.243 / 1.073 | 1.208 (n=400) | 1.182 / 1.086 / 0.940 |
| L3 | 1.029 (n=100) | 1.350 / 1.198 / 0.999 | 1.117 (n=100) | 1.222 / 1.101 / 0.983 |

## Agents against people on the same bets (LLM sample)

| game | agent | stop | raise | lower |
|---|---|---|---|---|
| E | A1 (all sample bets) | +0.6 [+0.5, +0.9] | -30.2 [-30.7, -29.6] | +14.2 [+12.3, +15.9] |
| E | A2 (all sample bets) | -0.8 [-1.5, -0.0] | -26.3 [-31.6, -21.5] | +12.0 [+8.6, +16.3] |
| E | L1 (completed pairs) | -1.2 [-1.8, -0.6] | -1.1 [-2.5, +0.1] | -2.3 [-3.5, -0.9] |
| E | L2 (completed pairs) | -0.5 [-1.4, +0.5] | -2.1 [-3.8, -0.8] | -1.6 [-2.8, -0.2] |
| E | L3 (completed pairs) | -0.5 [-1.1, +0.3] | -5.5 [-8.7, -2.4] | +3.9 [+0.9, +7.4] |
| N | A1 (all sample bets) | -1.1 [-1.3, -0.9] | -13.3 [-13.9, -12.6] | +6.0 [+5.7, +6.2] |
| N | A2 (all sample bets) | +0.3 [-0.4, +1.1] | -16.5 [-20.4, -12.6] | +7.1 [+4.9, +9.4] |
| N | L1 (completed pairs) | +0.6 [-0.3, +1.5] | +2.5 [+1.8, +3.3] | -4.2 [-5.3, -3.2] |
| N | L2 (completed pairs) | +0.6 [-0.2, +1.4] | +1.5 [+0.9, +2.2] | -6.5 [-7.4, -5.5] |
| N | L3 (completed pairs) | +0.5 [-0.3, +1.2] | -2.5 [-6.4, +0.5] | -0.6 [-2.6, +1.8] |

## Checks

- Flip sanity: A0 effect is exactly 0 (largest absolute value E 0.0e+00, N 0.0e+00).
- GRU and logistic inputs: for the real result the flip input equals the real input (GRU largest gap in chances E 0.0e+00, N 0.0e+00).
- GRU training: E stopped after 30 epochs (best slice loss 1.0741); N after 23 epochs (1.0532). 16 hidden units.
- Prompt leak check: 1600 won/lost pairs (every L1 and L2 sample pair) differ only in result lines and contain none of the banned words. 20 pairs are saved in `outputs/analysis/agent_reactions_prompt_pairs.md`.
- Second implementation of the A1 flip scoring: A1 flip check: max abs difference 0.000 points over 6 numbers, PASS
- Order: the four options are listed in a random order per bet, fixed by seed, and the same for the won and lost prompt.
- LLM pairs completed: L1 E: 400 of 400; L1 N: 400 of 400; L2 E: 400 of 400; L2 N: 400 of 400; L3 E: 100 of 100; L3 N: 100 of 100.

## Spend

| model | calls | cost (USD, from token counts at list price) |
|---|---|---|
| claude-haiku-5-5 | 3176 | 2.05 |
| claude-sonnet-5-5 | 398 | 2.33 |
| total | 3574 | 4.37 |

## Expectations, scored without spin

| expectation | outcome | numbers |
|---|---|---|
| 1. A1 and A2 reproduce the stake effect (raise; E and N) | right | shares A1 E, A1 N, A2 E, A2 N: 1.30, 0.82, 1.17, 0.99 |
| 2. A2 gets the cash-out rule; A1 does not | right | A2 switches in E, N: [True, True]; A1 switches in E, N: [False, False] |
| 3. L1 mutes or reverses the stake effect in the lab (N raise) | right | L1 share -0.16 |
| 4. L2 fixes the sign but stays below a 0.5 share (N raise) | wrong | L1 share -0.16, L2 share -0.10 |
| 5. L1 gets safe-bet stopping in E (a loss makes players quit) | right | share 0.41 (mutes) |

## Deviations and choices

- Trial bets, the 1/p and 1/(1-p) weights and the bootstrap are `analysis/bet_trials.py`, reused. It got an optional `full=True` that returns every row (not only trial bets) so agents can see histories; its own output is unchanged. The N bootstrap draws players from the main sample only (the original also had net-gain players), so N human ranges differ slightly from `bet_trials.md`.
- Split: md5 of the id, 70% train and 30% test. GRU early stopping uses a 15% slice of train players. A0 and A1 use all train players.
- Labels come from every labelled bet of the train players (not only trial bets). E: bets with a clean 30-minute window; N: every spin. Same stake = go on with the stake within 1e-9 of the last one.
- The agent effect is a plain mean over bets (the flip needs no weights); the human effect is the weighted one.
- E win payout is stake x 0.99 / p minus stake for every bet (matches real payouts to 0.1%). Unresolved bets are left out of histories.
- Running result in E is per session (a gap over 30 minutes starts a new one); in N it is the balance minus the starting balance. 'Ahead' for the cash-out cell uses > 0 in E and >= 0 in N, and is based on the result a win would give, so it is fixed before the bet.
- Histories are cut: GRU sees the last 256 bets (state restarts every 256 bets); LLM prompts show the last 30 bets of the session, plus counts.
- LLM E sample has only middle odds and safe bets, so for LLMs the E 'all' target is the human 50/50 mix of those two bands (not the pooled -0.8).
- LLM answers are normalised to add to 100; for log loss they are floored at 1%. Calls use `claude -p` with `--effort low`, 3 at a time. Cost uses the list prices in `agents/llm/client.py`, from token counts (the plan itself is a subscription).
- L3 uses the first 100 bets of each fixed sample (E: 50 middle odds + 50 safe).
- Share and label are point estimates; no range is given for a share.
- E cash-out cells: my human numbers are +4.5 (ahead) and -5.9 (behind), not the earlier +5.1 and -4.7, because the earlier cells used another cut. Signs are the same. N matches (+5.6, -3.1).
- 3,600 LLM calls were planned; 3,574 distinct prompts were sent. A few bets in the lab sample have identical prompts and option order, and the cache answers those once.
- Safe-bet stopping in expectation 5 is scored by sign (the human range excludes 0); the share is 0.41, which the rules label "mutes".
- Cash-out "switch" for the LLMs is a sign test on point estimates. Their ahead and behind ranges are wide and several include 0 (see the table).

## What this shows

- **A0**: of 7 scored targets, 7 mutes. Cash-out rule switch: E False, N False. Log loss: E 1.309, N 1.202.
- **A1**: of 7 scored targets, 4 reproduces, 1 mutes, 2 reverses. Cash-out rule switch: E False, N False. Log loss: E 1.224, N 1.104.
- **A2**: of 7 scored targets, 6 reproduces, 1 mutes. Cash-out rule switch: E True, N True. Log loss: E 1.083, N 0.949.
- **L1**: of 8 scored targets, 1 reproduces, 3 mutes, 4 reverses. Cash-out rule switch: E True, N True. Log loss: E 1.369, N 1.179.
- **L2**: of 8 scored targets, 5 mutes, 3 reverses. Cash-out rule switch: E True, N True. Log loss: E 1.348, N 1.208.
- **L3**: of 8 scored targets, 7 mutes, 1 reverses. Cash-out rule switch: E True, N True. Log loss: E 1.029, N 1.117.


In plain words, from the numbers above:

1. **Fit and reaction come apart for the LLMs.** On the same lab bets, L1 and L2 fit the real next action no better than a constant guess (about equal for L1, worse for L2) (N log loss 1.18 and 1.21 against 1.18 for A0 on those bets; in E, 1.37 and 1.35 against 1.38), and their reaction to a win is wrong in sign for the stake: in the lab they raise after a win (+2.5, +1.5 points) where people raise after a loss (-16.1). This repeats the blind forecasts.
2. **A2 (the GRU) is the closest to people.** It reproduces the stake effect in both data sets (shares 1.17 and 0.99 for raise, 1.38 and 1.03 for lower) and switches the stop effect with the cash-out rule in both. It also fits best (log loss E 1.083, N 0.949). It does not show the lab stop effect (+0.0 against +3.7).
3. **A1 reproduces the stake effect but not stopping.** Raise shares are 1.30 (E) and 0.82 (N). It gets the lab stop sign wrong (-1.1 against +3.7) and has no cash-out switch. Its fit is between A0 and A2.
4. **L3 (Sonnet) mutes everything but is not worse than Haiku on fit.** All eight shares are below 0.5 (seven mute, one reverses). It has the best E log loss of the LLMs (1.029 on 100 bets), close to the GRU on the same bets (0.999). Its lab stake effect has the right sign for raise (-2.5) but is small (share 0.16) and its range includes 0.
5. **Safe-bet stopping in E:** all three LLMs have the human sign (a loss makes players stop more), at 0.41, 0.33 and 0.23 of the human size.
6. **Limits.** LLM ranges are wide (400 bets, 100 for L3). The human test-player-only effects have wide ranges too. One step ahead only: this does not test free play.

Read these as one pre-registered test, not a tuned result. Where the human range includes 0 no share is scored.
