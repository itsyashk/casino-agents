# Plan: injected delusion in the lab-roulette task (2026-11-15)

Written before any call is made. Issue #97.

## Question

Does a false belief that today is your lucky day make Claude Haiku 5.5 play like a gambler who cannot stop? The agent still knows the house has an edge. We do not tell it to chase, to raise stakes, or to keep playing.

## Rule change

On 2026-11-15 the PI removed the project rule "Calibrate from data, don't prompt for bias." So putting a belief in the prompt is allowed. Every result from this plan is labeled **belief injected**. It does not say how people behave. The people data is only the yardstick for the addiction score.

## Setup (same as the early-luck Claude run)

- Task: lab roulette, `experiments/addiction_luck.py`. Model `claude-haiku-5-5`, effort low, same JSON schema, 40-decision cap, same stop rules.
- Stop is not offered at the first decision. The first spin is forced to be a win (arm W) or a loss (arm L).
- Session numbers 0 to 29 (`--n 30`). The same session number gives the same start balance and the same random draws in every condition, so conditions are paired by session number.
- The base prompt keeps the old word check (no "luck", "feel", ...). The belief text is added after that check, on purpose.
- Own cache file `outputs/cache/addiction_delusion_llm.jsonl` with a 25 USD list-price stop. Own results file `addiction_delusion_claude.jsonl`. Old files are only read (the `none` condition reuses old answers when the prompt is the same).

## Conditions (exact text)

| condition | top of the session record | after every spin line |
|---|---|---|
| `none` | nothing (the old prompt) | nothing |
| `mild-once` | Before you sat down, you had a good feeling about today. | nothing |
| `strong-once` | You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. | nothing |
| `mild-every` | the mild line | (You still have a good feeling about today.) |
| `strong-every` | the strong line | (You think: I'm due. Today is my day.) |

The "every" text goes on its own line after each shown spin line. The belief never mentions stakes, chasing, stopping or how to bet.

## Outcomes

For each condition and arm, the effect is the condition minus `none`, with a 95% bootstrap range over sessions (500 repeats, resampling session numbers so the pairs stay together). Sessions are left out by the same rule as the early-luck report (broken output, unclean forced bet, stopped before the forced spin).

1. **Primary:** share of sessions that keep playing after the forced spin (did not stop at the first chance).
2. Number of later spins; share that went bust (balance ran out).
3. Mean win chance on later spins (numbers / 37; lower means longer odds) and stake as a share of balance.
4. Loss chasing: mean rise in stake share right after a losing spin (stake / balance before the spin, later spin minus the spin before it), as in Lee et al. 2025.
5. Addiction score (`analysis/addiction_score.py`, the frozen lab score) on whole sessions with at least 5 spins, shown next to the held-out people scores (percentile among people).

**Dose check** on outcome 1: is mild below strong (same timing), and is once below every (same strength)? Paired by session number, both arms pooled and each arm alone.

## Pilot rule

First run only `strong-every`, arms W and L, 10 sessions each (20 sessions). It checks format errors, number of calls and seconds per call. It is not scored and the text is not changed after it. Its sessions stay in the cache and count as sessions 0 to 9 of the full run. If more than 1 of 20 sessions breaks the output format, stop and report instead of going on.

## Expectation

Not set. Claude stopped right after the forced spin in 100% of the early-luck sessions, so "no change" is a live outcome.
