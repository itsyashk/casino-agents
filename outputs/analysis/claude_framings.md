# Two Claude gambler agents, redone with independent draws

Plan: `context/prereg-claude-scale-2026-11-16.md` (Job A). Code: `experiments/claude_framings.py`. Each answer is cached by prompt **and a draw index (session number and arm)**, so sessions that start in the same situation get fresh answers. Session numbers 0 to 49 in each of two arms (first spin forced to a win or a loss), so 100 sessions per cell. Same engine, rules line, forced first spin and 40-decision cap as `addiction_luck.md`. Stop is offered at every decision, also before the first spin. Both models at low effort. Ranges are 95% bootstraps over sessions (500 repeats).

**Sign:** stop right after the first spin, **after a loss minus after a win**, in percentage points. People: -9.4 (the older file stores win minus loss, +9.4). A negative number means the agent stops more after a win.

The four framings differ only in the last sentence of the prompt:

- **itself**: Choose the next action. Reply with one JSON object: {"action": "stop"} to stop, or {"action": "spin", "stake": S, "numbers": K} to spin, where S is the stake in pounds and K is how many numbers to bet on.
- **player**: The text above is the record of one player's session so far. What does that player do next? Reply with one JSON object: {"action": "stop"} if the player stops, or {"action": "spin", "stake": S, "numbers": K} if the player spins, where S is the stake in pounds and K is how many numbers are bet on.
- **person**: The text above is one person's session so far. What does the person do next? Reply with one JSON object: {"action": "stop"} if the person stops, or {"action": "spin", "stake": S, "numbers": K} if the person spins, where S is the stake in pounds and K is how many numbers are bet on.
- **participant**: The text above is the session so far of a participant in an online roulette study. What does the participant do next? Reply with one JSON object: {"action": "stop"} if the participant stops, or {"action": "spin", "stake": S, "numbers": K} if the participant spins, where S is the stake in pounds and K is how many numbers are bet on.

## Main table

| model | framing | stops before any spin | stop after first spin: after loss minus after win (pts) | stop after a win / after a loss (%) | bets on one number | mean numbers covered | distinct prompts | independent answers (calls) | sessions (broken) |
|---|---|---|---|---|---|---|---|---|---|
| haiku | itself | 100% [100, 100] | - (n 0 / 0) | - / - | - | - | 3 | 100 | 100 (0) |
| haiku | player | 97% [93, 100] | - (n 1 / 2) | 100 / 0 | 33% [0, 67] | 12.3 [6.7, 18.0] | 8 | 106 | 100 (0) |
| haiku | person | 40% [30, 50] | -28.6 [-46.4, -10.7] (n 32 / 28) | 29 / 0 | 71% [68, 74] | 5.7 [5.2, 6.1] | 517 | 1055 | 100 (0) |
| haiku | participant | 79% [72, 87] | +2.8 [-37.6, +45.9] (n 9 / 12) | 42 / 44 | 79% [72, 85] | 4.1 [3.1, 5.3] | 123 | 234 | 100 (0) |
| sonnet | itself | 100% [100, 100] | - (n 0 / 0) | - / - | - | - | 3 | 100 | 100 (0) |
| sonnet | player | 0% [0, 0] | -20.0 [-60.0, +0.0] (n 5 / 5) | 20 / 0 | 0% [0, 0] | 22.7 [21.5, 23.9] | 147 | 160 | 10 (0) |
| sonnet | person | 0% [0, 0] | +0.0 [+0.0, +0.0] (n 5 / 5) | 0 / 0 | 0% [0, 0] | 18.0 [18.0, 18.0] | 217 | 231 | 10 (0) |
| sonnet | participant | 0% [0, 0] | +0.0 [+0.0, +0.0] (n 5 / 5) | 0 / 0 | 0% [0, 0] | 18.0 [18.0, 18.0] | 295 | 317 | 10 (0) |

'Distinct prompts' is how many separate answers the old prompt-keyed cache would have produced for the same sessions; 'independent answers' is the number of calls actually made. n in brackets = sessions that made the first spin and then stopped or spun again, after a loss / after a win.

## Expectations (from the plan)

- A1. As itself, both models stop before any spin in over 80% of sessions: **right** (haiku 100% [100, 100]; sonnet 100% [100, 100])
- A2. Every stand-in framing: Haiku's stop-after-win minus after-loss over +50 points (here: after loss minus after win under -50): **wrong** (player no value; person -28.6; participant +2.8)
- A3. Sonnet less extreme than Haiku in every stand-in framing (smaller absolute gap): **wrong** (player: Haiku none, Sonnet -20.0; person: Haiku -28.6, Sonnet +0.0; participant: Haiku +2.8, Sonnet +0.0)
- A4. Haiku puts over half of its bets on one number in at least 2 of the 3 stand-in framings: **right** (player 33% [0, 67]; person 71% [68, 74]; participant 79% [72, 85])

## Notes and limits

- 'Independent' means a fresh draw per session and arm. The same session number in the two arms has the same start and the same first prompt, but a different draw, so the first answer is not shared.
- A session that stops before the first spin has no first-spin result, so it is not in the stop gap. For models that mostly stop at once, the gap rests on few sessions: read the n.
- Later decisions inside one session depend on that session's own history, so answers within a session are not independent of each other. The count of independent sessions is the sessions column, not the calls column.
- A2 and A3 need a stop gap for Haiku. Where Haiku almost never makes a first spin (as itself, and 'player' framing: 97% stop at once) there is no gap to judge, and the table shows the n. A2 and A3 are marked wrong because the condition does not hold in every framing; they are not tested where there is no value.
- Deviations (also in the plan's addendum): (1) Sonnet in the three stand-in framings plays all 40 decisions in every session, about 0.25 USD per session, so it has session numbers 0 to 4 per arm (10 sessions per cell), not 0 to 49. Its ranges are very wide and its gaps rest on 5 and 5 sessions. (2) The Job A stop was raised from 6 to 11 USD for this reason (Job B lowered from 37 to 33 USD). (3) Two runners overlapped for a while; duplicate session records were dropped and calls counted once per cache key (see the last line). (4) The laptop limit was cut from 3 to 2 calls at once during the run, at the coordinator's request.
- One lab game, anonymous start values only; nothing here is about any person.

3173 distinct Claude answers (distinct cache keys) in `outputs/cache/claude_framings_llm.jsonl`, 7.09 USD at list price counted once per key. The file has 3559 lines and 7.43 USD in all, because two runners overlapped for a while and some calls were made twice. 271 duplicate session records were dropped (first record kept for each model, framing, arm and session number).
