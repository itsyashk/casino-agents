# Addendum to the early-luck plan: the Claude agent (2026-11-11)

Adds to `prereg-addiction-early-luck-2026-11-11.md`. Written while the copies' run on Babak was about one seventh done. No effect of the first result on later play has been read for people or for the copies. The people numbers were computed by the script but not opened.

## What happened

The Claude agent in the plan does not play.

1. **As planned** (rules, session so far, "choose the next action"): it chose Stop at the first decision in 20 of 20 test sessions. There is no play to measure.
2. **First decision changed to "choose the first bet"** (Stop not offered at decision 1): it bet once, then stopped, in 400 of 400 sessions, in all four arms.
3. **Extra run, Stop only offered after 6 spins:** it stopped at exactly spin 6 in 400 of 400 sessions.

This is a finding and it stays in the report: **given only the rules and no goal, Claude Haiku does not gamble.** The game loses money on average, and it stops as soon as it may. The first result made no difference to that, because there was nothing left to differ.

So the planned Claude arm cannot answer the question. Expectation 3 of the plan is recorded as "cannot be judged" for it.

## What is added

**A second Claude agent, "Claude as a stand-in for a player".** The same model (Claude Haiku 5.5, low effort) and the same text. Only the question changes. The agent is told that the text is the record of one player's session so far, and is asked for that player's next action.

- This is how the earlier agent study asked its questions. It says nothing about how players behave. The word checks on the prompt stay.
- Stop is offered at every decision, also the first, as for the copies.
- Same four arms, session numbers 0 to 99, same start balances and seeds. Same 40-decision cap and the same budget stop.
- **One try only.** If this agent also stops before any later spin in more than 90% of sessions, that is reported and no other prompt is tried.

It is read by the plan's rules, as a third kind of agent. As before, it has no fit gate, so it says nothing about people on its own.

## Not scored

The run where Stop was only offered after 6 spins is not scored for effects. Its play was forced by us, not chosen. It is kept only as the evidence in point 3 above.

## What I expect

1. The stand-in agent plays on: fewer than half of its sessions stop before a later spin.
2. No clear effect of the first result on its later win chance, and the effect is under 0.02 in size. It bets on 18 numbers almost every time.
3. Stopping right after the first spin differs by less than 3 points between a win and a loss.

## Other choices made during the build, accepted here

- Each copy picks its first bet once per session number, and all four arms start from that same bet. This makes the arms identical up to the first result.
- A forced bet counts as clean only if the player would have at least 0.10 pounds left after losing it, as in the earlier first-spin analysis of people.
- "Possibly chance" means: the 95% range excludes 0 but a 98.75% range (which allows for four main tests) includes it.
