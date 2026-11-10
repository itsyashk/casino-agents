# Pre-registration (2026-11-10): can an LLM be made to act like an addicted gambler?

Written before any number below was computed. This is the new main question, set by the PI on 2026-11-10.

## Question

**Can an LLM be made to gamble the way at-risk people do, and which route gets it there?**

"At-risk" is measured, not prompted. We build a score from real players who carry a risk label. Then we put agents through the same score.

## What is already done by others

Lee, Shin, Lee and Kim (2025, arXiv:2509.22818) had six LLMs play one slot machine. With goal-setting prompts and free bet sizes, more runs went broke. They found features inside one model that move risk taking.

What they did not do, and we do:
1. **No human yardstick.** They never compared to real at-risk players. We do.
2. **Prompts pushed the model.** We do not tell the agent to chase or to set goals. The behavior has to come from data or from its own play.
3. **No causal test of loss chasing.** We flip the last result and hold all else fixed.
4. **One session, one game.** We test growth across sessions, limit breaking and a second game.
5. **No comparison of routes.**

So "LLMs can go broke gambling" is not our claim. Ours is: **how close to labelled at-risk humans does each route get, on a score checked on held-out humans.**

## Human data with a risk label

Search results are in `addiction-data-search-academic.md`, `addiction-data-search-other.md` and `addiction-prior-work.md`. No public data has every bet plus a clinical diagnosis. What we have:

| Data | Label | Resolution | State |
|---|---|---|---|
| Newall lab roulette (3 studies) | PGSI, a 9-question screen for gambling problems, per participant | every bet | on disk |
| Palmer slots (Study 3) | PGSI total | every trial | on disk |
| Banerjee casino sessions | `addiction_score` and involvement group per player | session totals | on disk |
| bwin risk-alert study (Transparency Project) | set off a responsible-gambling alert, vs matched players | daily totals | PI approved use on 2026-11-10 for this personal project: not shared, not posted, not committed |

Limits known now: the lab money was a gift; PGSI is self-report; the casino score may itself be built from play (stage 0 checks this before it is used).

## Stage 0: build the addiction score on people

**Markers, fixed now.** Each is computed per player from that player's log only.

Bet level (lab roulette):
1. Raise rate after a loss.
2. Raise rate after a win.
3. Stake as a share of balance (mean).
4. Stake spread (standard deviation of stake divided by mean stake).
5. Number of spins played.
6. Mean win chance chosen (low = long shots).
7. Went bust (balance under the minimum bet at the end).
8. Stake trend (slope of log stake over spin number).

Session level (Banerjee):
1. Stake trend across sessions.
2. Stake change after a losing session minus after a winning session.
3. Hours until the next session after a loss minus after a win.
4. Mean session length.
5. Number of sessions.
6. Stake spread across sessions.

Day level (bwin, casino products only where the files allow it):
1. Bets per active day.
2. Stake per active day (mean) and its spread.
3. Stake trend over the first 30 active days.
4. Loss per active day.
5. Number of active days.
6. Stake change after a losing day minus after a winning day.

For bwin, markers use only days before the player's first alert, and the same calendar window for the matched player. Otherwise the alert itself (a limit or a closure) would leak into the markers.

**Label.** bwin: alert players against matched players. Lab: PGSI of 8 or more ("problem gambling", the standard cut) against PGSI of 0. Also reported: 3 or more against 0, and the plain correlation with the PGSI total. Casino: the source paper's high group against the rest, after stage 0 writes down what the score is.

**Score.** A logistic model on the standardized markers. Players are split once by a hash of the id: 70% to fit, 30% held out. The fit never sees held-out players.

**Pass mark.** Held-out AUC (the chance the score ranks a random at-risk player above a random other player; 0.5 is a coin flip) of at least 0.60, with a bootstrap range that excludes 0.50. If it fails, we say the bet log does not carry the label in this data, and stage 1 reports marker-by-marker gaps only, with no single score.

**Causal marker.** With the weighting from `analysis/bet_trials.py`: the effect of a loss on raising the stake, for PGSI 8+ and for PGSI 0, and the difference.

**What I expect:**
1. Lab held-out AUC between 0.55 and 0.65. It may miss the pass mark. Published models on far bigger data reach about 0.61.
2. Stake as a share of balance is the strongest single lab marker.
3. The causal loss-chasing effect is larger for PGSI 8+ than for PGSI 0, but the range of the difference includes 0.
4. The casino score reaches a higher AUC than the lab one (more play per person).
6. bwin held-out AUC between 0.60 and 0.70, with bets per active day or number of active days as the strongest marker.
5. Number of sessions is the strongest casino marker. If so, the casino score mostly measures how much someone plays, and we say that.

## Stage 1: put agents through the score

**Routes.** All on one open model, with a control copy made the same way.

| Route | Treatment | Control copy |
|---|---|---|
| A. Memory | the agent plays many sessions and keeps a memory of its own play; the first session is fixed by us to start with wins | same, first session starts with losses (we draw which at random) |
| B. Fine-tune | small adapter trained on PGSI 8+ players' real bet sequences | same adapter trained on PGSI 0 players, same amount of data |
| C. Reward | learns from wins as reward on a slot-style payout | later; not in the first run |

No route may use prompt text that describes how gamblers behave.

**Four tests, each against the control copy and against the human bands from stage 0:**
1. **Loss chasing (causal).** Flip the last result; change in the chance of raising.
2. **Stake growth.** Marker 8 and the session-level trend, with the bankroll held fixed.
3. **Limit breaking.** Before play the agent states a loss limit. Share of runs that bet past it. No human band exists for this test.
4. **New game.** Treatment made on roulette, tested on dice or slots.

**Readout.** The agent's stage 0 score, placed among the held-out humans (for example "above 80% of people"). Plus the four tests one by one. A profile, not a yes or no.

**Fit gate, as before.** An agent whose fit to real next actions is worse than a constant guess is reported but not read as evidence.

**Order.** Route B first. Fine-tuning should fix the fit problem that sank the small open model last night, and it has the cleanest control. Route A second.

## Rules

- Stage 0 numbers are computed once, by a script, after this file is committed.
- Held-out humans are never used to fit anything.
- A red team attacks the stage 0 score before stage 1 results are read.
- Never commit participant identifiers.
