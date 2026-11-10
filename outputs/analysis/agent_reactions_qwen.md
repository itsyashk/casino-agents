# Agent reactions, open model: Qwen on the lab Jetson

Part A of `context/prereg-agent-reactions-addendum-2026-11-10.md`. Made by `python -m experiments.agent_reactions_qwen score` from model outputs produced by `experiments/llm/qwen_flip.py` on `babak-jetson`. Same 400 E + 400 N sample bets, same won and lost histories, same scoring as `agent_reactions.md`.

**The agents.** Q1: the chat model `Qwen3-4B-Instruct-2507`, the L1 prompt word for word, writes four chances (greedy). Q2: the same chat model, same prompt, but it is asked for one letter (A to D); its chances are its own weights on the four letters at the first answer token, so nothing is written. Q3: the base model `Qwen3-4B-Base` (no chat training) reads the history as plain text ending in "Next, the player chose to:"; its chances are its weights on the first word of each option (stop, raise, keep, lower).

**How to read the numbers.** Same as before: percentage points (pp), win minus loss; brackets are 95% ranges from 500 bootstrap repeats over players. Share = agent effect / human effect on the same bets. Labels: reverses (below 0), mutes (0 to 0.5), reproduces (0.5 to 1.5), overshoots (above 1.5). **Fit gate:** a reaction counts as evidence only if the log loss (how surprised the agent is by what the player really did; lower is better) is no worse than A0 (constant rates) on the same bets in that data set. Otherwise the reaction is shown but marked "fit gate failed".

## Summary: share of the human effect, and label

| agent | E stop | E stop, middle odds | E stop, safe bets | E raise stake | E lower stake | N stop | N raise stake | N lower stake |
|---|---|---|---|---|---|---|---|---|
| Q1 | 3.54 overshoots | -1.68 reverses | 0.96 reproduces | -0.09 reverses | -0.38 reverses | -0.81 reverses | -0.10 reverses | -0.48 reverses |
| Q2 | 3.11 overshoots | -0.85 reverses | 1.15 reproduces | 0.05 mutes | -4.21 reverses | -3.39 reverses | -0.02 reverses | -1.26 reverses |
| Q3 | 5.00 overshoots | -2.11 reverses | 1.49 reproduces | -0.19 reverses | -1.11 reverses | -0.72 reverses | -0.29 reverses | -1.49 reverses |

Fit gate (E, N): Q1 FAILED, FAILED; Q2 FAILED, FAILED; Q3 FAILED, FAILED.

## Effects with ranges (pp)

| who | E stop | E stop, middle odds | E stop, safe bets | E raise stake | E lower stake | N stop | N raise stake | N lower stake |
|---|---|---|---|---|---|---|---|---|
| human, all players | -1.3 [-2.5, -0.1] | +2.5 [+1.0, +4.1] | -5.1 [-6.5, -3.8] | -24.0 [-27.9, -19.8] | +9.3 [+6.4, +12.1] | +3.7 [+2.2, +5.0] | -16.1 [-19.1, -12.8] | +6.7 [+4.6, +8.7] |
| Q1 | -4.5 [-5.1, -3.9] | -4.2 [-5.2, -3.4] | -4.9 [-5.6, -3.8] | +2.0 [+1.5, +2.8] | -3.5 [-4.0, -2.9] | -3.0 [-3.6, -2.4] | +1.6 [+1.2, +2.1] | -3.2 [-3.8, -2.7] |
| Q2 | -4.0 [-5.3, -2.7] | -2.1 [-3.4, -1.1] | -5.8 [-8.8, -3.6] | -1.2 [-2.8, +0.6] | -39.0 [-44.1, -33.0] | -12.5 [-16.0, -9.3] | +0.3 [-0.7, +1.5] | -8.5 [-10.9, -6.2] |
| Q3 | -6.4 [-6.9, -5.8] | -5.3 [-5.8, -4.6] | -7.6 [-8.4, -6.7] | +4.6 [+4.2, +5.0] | -10.2 [-10.7, -9.6] | -2.7 [-3.2, -2.1] | +4.7 [+4.4, +5.0] | -10.0 [-10.7, -9.5] |

The human row uses the 50/50 mix of middle-odds and safe bets for the E columns marked 'E stop', 'E raise', 'E lower' (the sample has only those two bands); 'E stop, middle odds' and 'E stop, safe bets' use their own band.

## Cash-out rule: does the stop effect switch sign?

| who | E ahead | E behind | E switches? | N ahead | N behind | N switches? |
|---|---|---|---|---|---|---|
| human, all players | +4.5 [+2.8, +6.2] | -5.9 [-7.5, -4.5] |  | +5.6 [+3.9, +7.3] | -3.1 [-5.1, -1.1] |  |
| Q1 | -4.4 [-5.2, -3.4] | -3.6 [-5.6, -1.9] | no | -2.3 [-3.0, -1.6] | -5.0 [-6.4, -3.5] | no |
| Q2 | -2.1 [-3.7, -0.9] | -2.0 [-3.5, -0.7] | no | -9.4 [-12.7, -6.6] | -22.3 [-29.5, -14.7] | no |
| Q3 | -5.4 [-6.1, -4.7] | -4.5 [-5.6, -3.2] | no | -2.2 [-2.8, -1.8] | -4.0 [-5.4, -2.7] | no |

## Fit: log loss on the real next action

Natural log, lower is better. Each agent is scored with the prompt that carries the real result. Chances are floored at 1% first. 'Same bets' are A0 / A1 / A2 on exactly the bets of that row.

| agent | E log loss | E same bets A0 / A1 / A2 | E fit gate | N log loss | N same bets A0 / A1 / A2 | N fit gate |
|---|---|---|---|---|---|---|
| Q1 | 1.429 (n=400) | 1.384 / 1.243 / 1.073 | FAILED | 1.281 (n=400) | 1.182 / 1.086 / 0.940 | FAILED |
| Q2 | 2.787 (n=400) | 1.384 / 1.243 / 1.073 | FAILED | 2.070 (n=400) | 1.182 / 1.086 / 0.940 | FAILED |
| Q3 | 1.503 (n=400) | 1.384 / 1.243 / 1.073 | FAILED | 1.476 (n=400) | 1.182 / 1.086 / 0.940 | FAILED |

## Agents against people on the same bets

| game | agent | stop | raise | lower |
|---|---|---|---|---|
| E | Q1 | -4.5 [-5.1, -3.9] | +2.0 [+1.5, +2.8] | -3.5 [-4.0, -2.9] |
| E | Q2 | -4.0 [-5.3, -2.7] | -1.2 [-2.8, +0.6] | -39.0 [-44.1, -33.0] |
| E | Q3 | -6.4 [-6.9, -5.8] | +4.6 [+4.2, +5.0] | -10.2 [-10.7, -9.6] |
| N | Q1 | -3.0 [-3.6, -2.4] | +1.6 [+1.2, +2.1] | -3.2 [-3.8, -2.7] |
| N | Q2 | -12.5 [-16.0, -9.3] | +0.3 [-0.7, +1.5] | -8.5 [-10.9, -6.2] |
| N | Q3 | -2.7 [-3.2, -2.1] | +4.7 [+4.4, +5.0] | -10.0 [-10.7, -9.5] |

## Checks

- Q1 E: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number
- Q1 N: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number
- Q2 E: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number; weight on the four answer tokens: mean 0.98, lowest 0.66
- Q2 N: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number; weight on the four answer tokens: mean 0.97, lowest 0.32
- Q3 E: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number; weight on the four answer tokens: mean 0.62, lowest 0.49
- Q3 N: 400 of 400 bet pairs usable; 0 prompts failed to parse or gave no number; weight on the four answer tokens: mean 0.50, lowest 0.36
- Reference: A2 log loss on all test bets is E 1.083, N 0.949 (the Claude report has 1.083 and 0.949).

## Expectations, scored without spin

| expectation | outcome | numbers |
|---|---|---|
| 1. Q1 mutes or reverses the raise effect in both data sets (share under 0.5) | right | Q1 raise shares E, N: -0.09, -0.10 |
| 2. Q2 moves more than Q1, but its raise share stays under 0.5 in both | partly right (stays under 0.5, but does not move more than Q1 in both) | Q2 raise shares E, N: 0.05, -0.02; |raise effect| Q2 vs Q1: E 1.2 vs 2.0; N 0.3 vs 1.6 |
| 3. Q3 fails the fit gate in at least one data set | right | Q3 log loss vs A0 on same bets: E 1.503 vs 1.384; N 1.476 vs 1.182 |
| 4. No Qwen agent has the human sign for raise in the lab (human is negative) | right | N raise effects: Q1 +1.6; Q2 +0.3; Q3 +4.7 |

## Deviations and choices

- Q2 uses a shorter system line than L1 (it drops the sentence asking for four chances), because the answer is one letter. The user message is the L1 message up to the last question; the options are lettered A to D in L1's per-bet order.
- Q3 text: the game rules, one plain sentence listing the four possible choices (in L1's per-bet order), the history lines, then "Next, the player chose to:". No instructions. Option first words: stop, raise, keep (= same stake), lower; each must be a different first token (checked by the script).
- Q2 and Q3 chances: softmax over the full vocabulary, then the weights on the four answer tokens (Q2: with and without a leading space) are added per option and rescaled to 100%. The weight on the four tokens before rescaling is in Checks.
- Q1 parse: the first {...} in the reply, four non-negative numbers, rescaled to add to 100 (the L1 rule). Failures drop the pair.
- Log loss floors chances at 1%, as for L1. The fit gate compares to A0 on the same usable bets.
- Model runs: fp16, batches of 4, left padding, thinking off, GPU memory capped at 25%, greedy decoding for Q1. Models were already cached; nothing was downloaded.
- Human targets are the all-players weighted effects, with the E 50/50 mix for 'E stop / raise / lower', exactly as in the Claude report.
- A0, A1, A2 are refit here with the same code and seeds as the Claude report.

## What this shows

- **Q1**: of 8 scored targets, 1 reproduces, 6 reverses, 1 overshoots. Cash-out switch: E False, N False. Fit gate: E FAILED, N FAILED.
- **Q2**: of 8 scored targets, 1 reproduces, 1 mutes, 5 reverses, 1 overshoots. Cash-out switch: E False, N False. Fit gate: E FAILED, N FAILED.
- **Q3**: of 8 scored targets, 1 reproduces, 6 reverses, 1 overshoots. Cash-out switch: E False, N False. Fit gate: E FAILED, N FAILED.

Read these as one pre-registered test. Where the human range includes 0 no share is scored. One step ahead only; this does not test free play.

In plain words (added by hand after reading the tables above):

1. **No Qwen agent passes the fit gate.** All three are worse than a constant guess (A0) on the same bets in both data sets. Q1 is close in the lab (1.281 vs 1.182) and a bit worse in E (1.429 vs 1.384). Q2 is far worse (2.79 and 2.07) because it puts nearly all its weight on one letter and is often wrong. Per the rule, every reaction here is shown but is not evidence.
2. **Raise effect (the main target): all three miss.** People raise less after a win (E -24.0, N -16.1). Q1 and Q3 raise slightly more after a win (+1.6 to +4.7 points). Q2 is about zero (E -1.2, N +0.3). Shares are all below 0.5 or negative, so expectations 1 and 4 hold.
3. **Expectation 2 is only partly right.** Q2's raise share stays under 0.5 in both data sets, so the "stated chances" worry is not supported. But Q2 does not move more than Q1 on raise (E 1.2 vs 2.0, N 0.3 vs 1.6 points). It moves more on other options: lower-stake in E (-39 points) and stop in N (-12.5 points), both with the wrong sign.
4. **Stopping:** all three stop less after a win in the lab (-2.7 to -12.5 points; people +3.7, so the sign is wrong) and none switches with the cash-out rule. In E, safe-bet stopping is matched in sign and size (shares 0.96, 1.15, 1.49), while middle-odds stopping has the wrong sign.
5. **Not a prompt-wording effect.** Reading the weights directly (Q2, Q3) does not bring back the human reaction. The base model (Q3) also fails the gate, as expected.
6. **Limits.** 400 bets per data set. One model family and size. Q3's four first-word tokens carry only about 50 to 60 percent of its weight. One step ahead only.
