# Stage 2 plan: the early-luck route (2026-11-11)

Adds to `prereg-addiction-2026-11-10.md` (route A, "memory"). Written after stage 1 was finished and written up, and after a count-only scoping pass. No effect of early results on later play was computed for this plan: not for people, not for any agent. Only sample sizes were counted.

## The question

Stage 1 showed one route that works: train a copy on the sessions of problem gamblers and it plays more like them (route B).

Stage 2 asks about a second route that needs no labelled data: **experience**. If an agent wins its first spins, does it then play more like an at-risk gambler than if it loses them? And is that what people do?

The wheel decides the first result at random. So in people this is a natural experiment, and in agents we can set it ourselves.

## What changed from the base plan, and why

1. **Within one session, not across sessions.** The base plan had the agent keep a memory over many sessions. The lab data has one session per player, so there is no human number to compare a many-session agent with. Inside a session there is one. The fine-tuned copies were also trained on single sessions.
2. **Two kinds of agent.** The base plan said one open model. The plain open model cannot play the game (stage 1). So the open-model agents are the seven fine-tuned copies. A Claude agent is added as an agent that was never fit to people.
3. **The main outcome is one marker, not the whole score.** Early wins and losses change the balance. Stake as a share of balance and going bust then move for a dull reason: there is more or less money. Mean win chance does not have this problem, and it is the top human marker of at-risk play (longer odds).

## Design

**Treatment.** The result of the first spin: win or lose.

**Main outcome.** The mean win chance the player picks on all later spins (spin 2 to the end). Lower means longer odds, the at-risk direction. A session with no later spin has no outcome; "stopped right after the first spin" is reported next to it.

**Effect.** Mean outcome after a first-spin win minus after a first-spin loss, with a 95% bootstrap range.

### People (the human number)

- Lab roulette. The first spin and the "clean" rule as in the earlier first-spin analysis (`outputs/analysis/bet_trials.md`, H7): a simple bet with a win chance between 0.02 and 0.98. Wins are weighted by 1 / win chance and losses by 1 / (1 - win chance), so the comparison is fair even when people pick different odds.
- All clean players are used, because nothing is fit here. The same number for held-out players only is shown next to it. Bootstrap over players.
- Already known from that analysis: a first-spin win does not change how many more spins people play or how much they stake, and people stop right away more often after a win (+9.4 points). Not yet computed: the effect on later win chance or on any other marker below.

### Fine-tuned copies (open model, on Babak)

- All seven copies: H, H2, H3 (trained on PGSI 8+ players) and L, P1, P2, M (trained on PGSI 0 players). Temperature 1.0. Same game engine and format checks as stage 1.
- The copy picks its first bet freely. The engine then sets the result by arm, not by the wheel. Every later spin is drawn fairly, with the same seed in every arm.
- **Session numbers 0 to 99, each played in four arms:** first spin won (W), first spin lost (L), first three spins won (WWW), first three spins lost (LLL). Same start balance per session number in all arms. So 400 sessions per copy, 2,800 in total.
- A forced result is only applied to a clean bet (same rule as for people). A session whose forced spin is not a clean bet, or that stops before its forced spins are done, is left out and counted.
- Copies are pooled in two groups, H copies and PGSI 0 copies. Each copy is also shown alone. Bootstrap over sessions.

### Claude agent (on the laptop)

- Claude Haiku 5.5 through `claude -p`, low effort, answers cached. It sees the same rules line and the same session text as the copies, and nothing else. It answers one decision at a time: stop, or a stake and a number count.
- The prompt has no words about gamblers, risk, luck or feelings, and no persona.
- Same four arms, session numbers 0 to 99, same start balances and seeds as the copies. 400 sessions.
- Cost guards: a session ends at 40 decisions if the agent has not stopped (counted and reported), and the run stops at a budget of 15 dollars at list price.
- **No fit gate.** The base plan says an agent that fits real next actions worse than a constant guess is not read as evidence. That fit is not measured for Claude here. In the earlier agent study Claude agents muted or reversed people's reactions. So the Claude result is read as "an agent not fit to people", not as evidence about people.

### The three-spin arms

WWW and LLL are a stronger dose, closer to the base plan's "starts with wins". Outcome: mean win chance on spins 4 to the end. They are for reading only. There is no human number for them: too few people have three clean first spins that all went one way, and those who stay are a selected group.

## Other outcomes, for reading only

All on later spins, win arm minus loss arm, for people and each agent:

- stopped right after the forced spins;
- number of later spins;
- mean stake in pounds, and mean stake as a share of balance (moves with the balance for a dull reason);
- went bust (same warning);
- the frozen stage 0 score on later spins, for sessions with 5 or more later spins (same warning; the weights were fit on whole sessions, so the scale is not the same).

## Yardsticks, fixed now

- **Route B gap in mean win chance:** about -0.046. This is the plain average of the three H copies (0.447, 0.464, 0.440) minus the plain average of the four PGSI 0 copies (0.517, 0.482, 0.479, 0.509), from the stage 1 reports.
- **Human group gap in mean win chance:** -0.044 [-0.084, -0.005], held-out PGSI 8+ minus PGSI 0 people (`addiction_ft_redteam.md`).

## How it will be read

On the main outcome, one first spin:

- **Pushes toward at-risk play:** the effect is below 0 and its range excludes 0.
- **Pushes toward caution:** above 0 and the range excludes 0.
- **No clear effect:** the range includes 0.
- **As strong as route B:** it pushes toward at-risk play and is at least half the route B gap in size (0.023 or more).
- **Like people:** the agent gets the same one of the first three labels as people do. If people show no clear effect, an agent whose range excludes 0 over-reacts.

Two groups of copies, one Claude agent and people make four main tests. A range that only just excludes 0 in one of them is reported as possibly chance.

A clear "no effect" for every agent is a result. It would say: on this game, experience alone does not make the at-risk profile, and labelled data does.

## What I expect

1. People: no clear effect of the first result on later win chance, and the effect is under 0.02 in size.
2. Fine-tuned copies, both groups: no clear effect, under 0.02 in size.
3. Claude: no clear effect, under 0.02 in size. It picks the same odds almost every time.
4. No agent is "as strong as route B", with one spin or with three.
5. Stopping right after the first spin: copies stop more often after a win, like people, but by less than 9.4 points. For Claude the effect is under 3 points in size.

## Known limits

- One spin is a weak dose. Three spins have no human number.
- A first-spin win also raises the balance. The main outcome is chosen to be free of that, but a player with more money may still pick other odds. This is part of what "early luck" means and is the same for people and agents.
- Players who stop after the first spin have no later play. Stopping differs by arm, so the later-play groups are not perfectly matched. The same holds for people and agents.
- The lab money was a gift to people and is only text to an agent.
- One lab game. Anonymous lab players; nothing here is about any person.

## Compute

- Copies: Babak only. One GPU job at a time, 25% GPU memory cap, a guard that kills only our job when free memory is low, the usual checks first. Other people's jobs are not touched.
- Claude: laptop, `claude -p`, at most 3 calls at once, free-memory check, 15 dollar budget stop.
- No laptop GPU.
