# Every bet is a randomized trial: what a win or a loss does to gamblers, and whether AI agents know who reacts

Draft 1, 2026-11-10; Section 9 and appendix rows 79 to 101 added 2026-11-11. Every number comes from a committed report; the appendix lists each with its source file.

> **Framing note (2026-11-11).** The main question of the project has moved. Sections 1 to 8 ask what a win or loss does to gamblers and whether agents react the same way. Since 2026-11-10 the main question is whether a language model can be made to act like an at-risk gambler, measured against real people. Section 9 tells that study. The earlier sections stay as the base: the same lab roulette data and the same flip test are used.

## Abstract

In dice and roulette the player picks the odds, so each bet is a small randomized trial with a known win chance. Weighting wins by 1/p and losses by 1/(1-p) gives the causal effect of a result on the next decision. We apply this to real-money crypto dice (164,454 bets) and lab roulette (21,591 spins). A random loss makes players raise the stake (-23.0 points per bet in real money, -16.1 in the lab). A win that leaves a player ahead brings a cash-out. Winning a first real-money bet brings players back (+19.0 points). The reaction is concentrated: -45.0 points where the player's own history shows a staking habit, -3.2 where it does not. We show AI agents the same history twice, with the last bet won, then lost. Fitted models match the heavy-player average but overshoot for typical and new players and at the wrong odds. Haiku is muted, partly because of the answer format. Sonnet fits well and is close to the typical real-money player. An open 4-billion-parameter model (Qwen) fits worse than a constant guess, so its reactions are not evidence. No agent knows who reacts. Policy simulators need these targets; we ran none.

## 1. Introduction

Gambling policy often works through a reaction. A loss limit assumes players want to go on after a loss. A stake cap assumes they want to raise the stake. A cool-off prompt assumes someone is about to chase. To test such a policy before a casino runs it, we want simulated players that react to wins and losses as real players do.

Two things stand in the way. First, it is hard to say what a win or loss does to a person. Long-shot bettors lose more often and also play differently, so a plain comparison of "after a loss" with "after a win" mixes the result with the kind of player and bet. Second, agents are usually scored on how well they fit what players did. A model can fit well and still react wrongly.

This paper does two things. It **measures the reaction** with a randomized-trial design. And it **tests whether agents reproduce it**: we show an agent the same real history twice, with the last bet marked won and then lost, and take the change in its predicted next action as its reaction.

The reaction is not spread evenly. It sits in players with a staking habit, and the typical player reacts far less than the per-bet average. No agent knows who reacts: fitted models apply the heavy-player average to everyone, and language models read the habit far too weakly.

We first claimed that language models are muted and fitted models reproduce the reaction. Our own red team broke half of that claim. Section 5 tells it as claim, attack and what survived. Section 6 is an argument, not a result.

## 2. Data and how it was collected

We use two bet-level data sets. Their biases differ, so a finding that holds in both is less likely to be an artifact of collection.

**Real-money dice (Etheroll, "E").** A crypto dice site, April to December 2017, studied before by Meng and Fu (2020). It has 185,841 bets by 2,652 players. Players use their own crypto and pick their own win chance. The game is slow (median 3 minutes between bets) with a 1% house edge. Collection problems:

- Players see the result about 50 seconds after betting. Some run scripts, and the record has holes.
- No wallet balance is recorded, so "I won" cannot be told from "I have more money".
- "Stop" means no later bet within 30 minutes; a player who switches wallet looks like a stop.

**Lab roulette (Newall, "N").** Three online studies of UK players recruited on Prolific: 29,875 spins by 3,802 players. Players get a gifted bonus and keep what is left. Collection problems:

- The money is a gift, and stake caps may hold down raises.
- Going broke forces a stop, so we use only spins after which the player keeps at least £0.10 even on a loss. Stopping is then a choice.
- Some spins cover several bets. We use only "simple" spins (every covered number pays the same), 75.0% of spins.

The trial samples are 164,454 bets by 2,642 players (E) and 21,591 spins by 3,278 players (N).

**Matched odds.** The menus differ: 42% of real-money bets are safe bets, against 2.7% of lab spins. We never compare levels across settings, only effects at matched odds. Our first reading of stopping failed on exactly this point (Section 4.2).

We also hold session totals from a Belgian online casino. They have no bet types, so luck cannot be measured, and we estimate no causal effect from them. No casino bet log is in hand yet.

## 3. Method

**The trial.** A trial bet is one whose win chance p is known before the result. In dice, p comes from the chance the player chose. In roulette, p is the count of covered numbers divided by 37. We keep p between 0.02 and 0.98. Given the bet, winning is pure chance.

**The estimate.** Each win is weighted by 1/p and each loss by 1/(1-p) (inverse-probability weighting), so winners and losers stand for the same mix of bets. The effect is the weighted share after a win minus the weighted share after a loss, in percentage points (pp). A negative effect on "raise the stake" means a loss makes raising more likely. Ranges are 95% intervals from 500 bootstrap repeats that resample players. After each bet we look at the next decision: stop, go on and raise the stake, go on and lower the stake, or go on with a longer or safer shot.

**Built-in checks.** The weighted win rate matches mean p (real money 61.93% against 61.81%; lab 45.50% against 46.04%). A placebo runs the same estimator on the previous decision, which a result cannot change, so it should give zero. The naive comparison without weights is shown beside the weighted one. Players are also counted equally, so heavy players do not stand for everyone.

**Process.** The design was committed before any effect was computed. Two analysts built the analysis separately and agree. Two red-team reviewers then tried to overturn each claim. We found a bug in our own equal-weight check (it divided by a total that depends on the outcomes) and fixed it in both implementations. The implementations differ by 0.13 to 0.21 points on three lab numbers because 80 spins were counted differently. That misses our 0.1-point rule; no conclusion changes.

## 4. Human results

All effects are win minus loss in pp, with 95% ranges.

**Table 1. Human effects of a win versus a loss (pp).**

| | Real money (E) | Lab (N) |
|---|---|---|
| Raise the stake, per bet | -23.0 [-27.9, -18.3] | -16.1 [-18.9, -12.9] |
| Raise the stake, every player equal | -6.0 [-7.6, -4.1] | not run |
| Lower the stake | +9.4 [+6.4, +13.1] | +6.7 [+4.7, +8.6] |
| Stop, all bets | -0.8 [-1.9, +0.5] | +3.7 [+2.2, +5.2] |
| Stop, matched even-money odds | +3.6 [+2.1, +5.3] | +3.0 [+2.0, +4.1] |
| Stop, win leaves player ahead | +4.5 [+2.8, +6.2] (middle odds) | +5.6 [+3.9, +7.3] |
| Stop, win leaves player behind | -5.9 [-7.5, -4.5] (middle odds) | -3.1 [-5.1, -1.1] |
| First bet won: new session in 30 days | +19.0 [+13.1, +24.2] | not possible |
| First spin won: further spins | not applicable | +0.1 [-1.4, +1.4] |

### 4.1 A random loss makes players raise the stake

After a loss, 41.40% of real-money bets are followed by a bigger stake, against 18.43% after a win. In the lab the figures are 29.76% and 13.68%. The effect survives the checks set in advance: dropping 24 players who double five or more times in a row after losses (-18.81 [-23.28, -14.73]); dropping the top 1% of players by bets (-20.76 [-23.86, -17.49]); dropping bets whose next bet comes within 30 or 60 seconds (-23.42 and -23.72); matching on the chosen odds (-22.9); and redrawing outcomes from their known chance (p < 0.001; the last two are from the report).

It looks like a doubling system on near-even bets: -35.76 [-42.46, -29.01] at middle odds, and about zero on long shots (-2.25 [-5.59, +0.71]). Of raises after a loss, 44% are exactly double in real money and 64% in the lab. It fades within about 5 bets. Meng and Fu (2020) saw stakes rise after losses in the same data. What is new is that the effect is causal, survives matching on the bet, and appears in the lab too.

The per-bet size is not the size for a typical person. With every player counted equally the real-money effect is -6.0 [-7.6, -4.1], about a quarter of the per-bet number. The report puts the typical size at about 6 to 10 points. Heavy players drive the average.

### 4.2 The cash-out rule

We first wrote that lab winners stop more (+3.7), real-money players show no effect (-0.8), so stopping does not carry over. The red team overturned this. The raw gap came from the odds people choose. At matched even-money odds the two agree: +3.6 in real money and +3.0 in the lab.

One rule fits both. A win that puts the player ahead makes them cash out; a win that leaves them behind makes them stay. In the lab the stop effect is +5.6 when the win restores the starting balance and -3.1 when it does not. In real money at middle odds it is +4.5 when ahead and -5.9 when still behind. For a typical real-money player a win makes stopping less likely: -7.5 [-10.7, -4.7] with every player equal. The pooled -0.8 was flattened by a few heavy players.

### 4.3 A first-bet win brings real-money players back

Winning the first real-money bet raises the chance of a new session within 30 days by +19.0 [+13.1, +24.2] points. It survives windows of 7, 14 and 60 days (+19.4, +20.1, +19.6), matching on odds (+19.3), and counting only activity after day one (+17.0).

One part is open. The effect grows with the first stake: about +10 at the 0.1 minimum and +34 above. So part may be money left in the wallet, not the feeling of having won. Etheroll records no balances, so we cannot split the two. In the lab there is nothing (+0.1 further spins [-1.4, +1.4]); a first-spin win only makes players stop right away (+9.4). The lab cannot study coming back, because it has one paid session.

### 4.4 The reaction is not spread evenly

This finding matters most for what follows. The average hides who reacts.

- **By habit.** For each bet we measure the habit in the player's earlier bets: raise rate after a loss minus raise rate after a win, over the last 30 bets. Where the history shows a strong habit, the real-money raise effect is -45.0 [-49.4, -39.5]. Elsewhere it is -3.2 [-6.1, -0.2]. In the lab: -40.8 and -0.4.
- **By odds.** In real money: -2.2 on long shots, -35.8 at middle odds, -12.2 at safe odds.
- **Typical player or per bet.** -6.0 against -23.0.
- **New players.** With fewer than 5 earlier bets the raise effect is -9.1 [-13.6, -4.5]; with 5 or more it is -19.3 (test players only).

### 4.5 Smaller points

The naive comparison is biased, but modestly: +1.50 [+0.63, +2.43] for real-money stopping, +7.51 for a longer shot, -5.28 for a safer one, and -2.72 for stake raises. A win does not clearly change the next odds in real money. Two placebo checks missed zero (-0.71 and +0.64) because a handful of heavy players won a little more than their odds; inside each player and bet type the check is -0.08, and after correcting for the number of checks it fits chance.

### 4.6 Secondary: a poker all-in study (not red-teamed)

Once the chips are in, a poker all-in is random given the cards. We use 152,821 player-rows from 52,732 players, covered players only, pots of at least 20 big blinds. The outcome is the preflop raise rate in the next five hands, adjusted for seat. The study was pre-registered but **not red-teamed**. Read it as a second game that points the same way.

- The old "tilt" headline mixed the result with the chip stack. Over all covered players, losers raise +4.3 [+4.1, +4.6] points more than winners. With the stack held neutral (at least 100 big blinds left after a loss) it is +2.1 [+1.5, +2.6], about half.
- It does not depend on surprise (favorites minus underdogs +0.2 [-1.1, +1.4]). It grows with the pot (+1.6 for 20 to 50 big blinds, +3.4 for 50 and up) and fades (+2.1, +1.2, +0.9 over hands 1 to 5, 6 to 10, 11 to 20).
- More winners than losers leave the window. The pre-set bounds put the effect between +0.4 and +2.9.

## 5. Agent results: claim, attack, what survived

### 5.1 The flip test

Take a real trial bet from a held-out player. Show the agent all the player saw, twice: bet marked won, then lost, with payout, balance, running result and streak updated to match. Nothing else changes. The agent's reaction is its average chance after a win minus after a loss. No agent sees what the player did next.

Players were split once by a hash of the id, 70% train and 30% test. Models were fit on train players; all scoring is on test players (53,838 real-money bets from 773 players; 6,899 lab bets from 983 players). Agents: **A0** always the average rates; **A1** a logistic model of last result, stake, odds, running result and bets so far; **A2** a small GRU (a neural network that reads the session in order); **L1** Claude Haiku, first try, told the rules and history and asked for four chances (stop, raise, same stake, lower); **L2** Haiku with 20 real examples from train players; **L3** Claude Sonnet, first try, on a quarter of the sample.

Prompts never say how gamblers tend to react and never use words like chase or tilt. The language-model sample is 400 test bets per data set (100 for Sonnet). We also report fit: log loss on the real next action (how surprised the agent is by what the player did; lower is better).

### 5.2 The claim

Pre-registered, then stated before the red team: **"LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good; models fit to data reproduce it."**

The first run supported it. Raise shares of the human effect were 1.30 (A1) and 1.17 (A2) in real money and 0.82 and 0.99 in the lab (0.5 to 1.5 counts as reproducing; below 0.5 as muting; below 0 as reversing). The GRU also switched its stop effect with the cash-out rule in both data sets. Haiku with four chances was nearly flat in real money (-1.1 against -24.0) and in the lab raised after a win (+2.5) where people raise after a loss (-16.1). Four of five pre-registered expectations were right; the wrong one was that examples would fix the lab sign.

### 5.3 The attack and what survived

The addendum fixed eight checks in advance: one pick instead of chances; does the model read the player; odds bands; the typical player; new players; a code audit; ranges for the shares; and effort.

**Table 2. Raise-the-stake effect of a win versus a loss (pp), and fit.**

| Who | E, per bet | E, typical player | E, habit in history | N, per bet | E fit against constant guess |
|---|---|---|---|---|---|
| Human | -23.0 (LLM mix -24.0) | -6.0 (LLM mix -6.1) | -45.0 | -16.1 | n/a |
| A1 logistic | -29.8 | -27.5 | -31.2 | -13.2 | -0.085 |
| A2 GRU | -26.8 | -18.8 | -37.2 | -15.9 | -0.226 |
| L1 Haiku, four chances | -1.1 | -0.0 | -3.4 | +2.5 | -0.015 |
| L2 Haiku, examples | -2.1 | -1.8 | -4.3 | +1.5 | -0.036 |
| H1 Haiku, one pick | -18.5 | -18.1 | -39.2 | -5.5 | not scored |
| L3 Sonnet | -5.5 | -5.6 | -9.5 | -2.5 | -0.321 |

"Typical player" gives every player equal weight. "Habit" is the half of bets whose shown history has a strong raise-after-loss pattern. The last column is log loss minus the constant guess (below zero is better); ranges are in the source report.

**Fitted models: broken, except on the average.**

- Their "reproduces" label is firm only for the lab raise effect (and the logistic model's lab lower effect).
- The odds pattern is wrong (Table 3). The logistic model is flat across odds. The GRU overshoots at long and safe odds. "Reproduces" holds at middle odds only.
- They overshoot for the typical real-money player: human -6.0, A1 -27.5 (5.41 times the human size), A2 -18.8 (3.70 times). For new players the GRU gives -16.6 against -9.1.
- The logistic model ignores history: -31.2 in both halves of the habit split. The GRU reads history (-37.2 against -20.0) but far less than people do (-45.0 against -3.2).
- Lab stopping is missed: A1 -1.1 and A2 +0.0 against +3.7.

**Table 3. Real-money raise effect by odds band (pp). Human = test players only.**

| Band | Human | A1 | A2 |
|---|---|---|---|
| Long shots | -2.1 | -27.2 | -21.2 |
| Middle | -32.8 | -29.3 | -34.4 |
| Safe | -5.9 | -31.0 | -19.1 |

**Haiku: partly the answer format, and no better than a constant guess.**

- Asked for one pick instead of four chances, Haiku restores most of the real-money effect: -18.5 [-23.9, -13.5] against -24.0, share 0.77 (it picks "raise" 27% of the time after a loss and 8% after a win). It does not restore the lab effect (-5.5, share 0.34), the lower-stake effect, or stopping (it never picks stop). One pick also overshoots the typical real-money player (-18.1 against -6.1).
- Its fit is no better than a constant guess: -0.015 [-0.064, +0.032] in real money and -0.003 [-0.051, +0.046] in the lab (L1). "Muted despite a good fit" does not describe Haiku.

**Sonnet: fits well, close to the typical real-money player, muted in the lab.**

- Its fit beats a constant guess: -0.321 [-0.456, -0.197] in real money and -0.105 [-0.210, -0.005] in the lab, on 100 bets each. It fits worse when shown the wrong result, so it uses the result.
- Per bet in real money it is -5.5 (share 0.23). For the typical player it is -5.6 (share 0.92). In the lab it is -2.5 with a range that includes zero. At default effort on 50 pairs the picture is the same (-7.8 and -2.9).

**Language models read the habit, too weakly.**

- Across bets, the habit in the history correlates negatively with the model's own flip, as for people: -0.28 (Haiku, four chances), -0.47 (Sonnet), -0.55 (GRU).
- Where the habit is clearest, the real-money raise effect is -45.0 for people, -3.4 for Haiku with four chances and -9.5 for Sonnet. The red team puts this at 3 to 8 times too weak.
- One-pick Haiku reads the habit well in real money (-39.2 against -4.8) but not in the lab (-12.5 against -1.3, human -40.8 against -0.4).

**What did not break.** The code audit found no leak: prompts rebuilt after deleting all later rows are identical (3,200 of 3,200), splits are disjoint, and rerunning the GRU one bet at a time gives the same chances. A second implementation of the A1 flip agrees to 0.000 points. Minor: 5 of 9,824 lab winning spins pay unlike the simple rule.

**The claim, as it now reads.** Haiku with four chances shows almost no reaction, and in the lab it reacts the wrong way; that is a statement about Haiku in this format. Sonnet fits well and is closer to people. Fitted models match the heavy-player average but not the typical player, the odds pattern, new players or stopping. Fit and reaction come apart. No agent knows who reacts.

### 5.5 Blind forecasts of the human effects

Before any estimate existed, seven fresh-context models (3 Opus, 2 Sonnet, 2 Haiku) forecast 14 estimates in each of two studies. Read this as a pilot.

| | Poker study | House-game study |
|---|---|---|
| Sign right, Opus | 13 of 14 | 7 to 8 of 10 |
| Sign right, Haiku | 13 to 14 of 14 | 4 to 5 of 10 |
| Real value inside the 80% range, Opus | 100% | 57% |

All seven got the lab stake sign wrong: each predicted that lab players raise after a win (the "house money" story). Sizes were far too small: -2 forecast against -23 for raising the stake, +4 against +19 for the first bet. None foresaw that the lab-versus-field gap in stopping was an odds-mix effect. The authors' own predictions were mixed: wrong on raising after a win and on the real-money first bet, right on stopping only at matched odds.

### 5.6 Open model (Qwen): none passes the fit gate

The design was fixed on 2026-11-10 before any Qwen number was computed. It closes two gaps: all language models so far are from one vendor, and we asked them to write chances, which may make a model hedge. Models: `Qwen/Qwen3-4B-Instruct-2507` and `Qwen/Qwen3-4B-Base`, run on the lab's Jetson, with the same 400 plus 400 sample bets and histories as L1.

| Agent | What it is |
|---|---|
| Q1 | Chat model, the L1 prompt word for word, written chances |
| Q2 | Chat model, asked for one letter (A to D); chances read from the model's weight on each letter at the first answer token |
| Q3 | Base model, history as plain text ending in "Next, the player chose to:"; chances read from the weight on each option's first token |

Scoring is as before, plus a **fit gate**: a model's reaction counts as evidence only if its log loss is no worse than A0 (the constant guess) on the same bets; otherwise it is reported and marked "fit gate failed".

**All three Qwen agents fit worse than a constant guess in both data sets. Under the fit gate, their reactions do not count as evidence.** We report them anyway.

**Table 4. Qwen raise-the-stake effect of a win versus a loss (pp), share of the human effect, and fit. 400 bets per data set.** Human effect: E -24.0 [-27.9, -19.8], N -16.1 [-19.1, -12.8]. Log loss is shown beside A0 on the same bets (lower is better).

| Agent | Data | Raise effect | Share | Log loss | A0 same bets | Fit gate |
|---|---|---|---|---|---|---|
| Q1 | E | +2.0 [+1.5, +2.8] | -0.09 | 1.429 | 1.384 | failed |
| Q1 | N | +1.6 [+1.2, +2.1] | -0.10 | 1.281 | 1.182 | failed |
| Q2 | E | -1.2 [-2.8, +0.6] | 0.05 | 2.787 | 1.384 | failed |
| Q2 | N | +0.3 [-0.7, +1.5] | -0.02 | 2.070 | 1.182 | failed |
| Q3 | E | +4.6 [+4.2, +5.0] | -0.19 | 1.503 | 1.384 | failed |
| Q3 | N | +4.7 [+4.4, +5.0] | -0.29 | 1.476 | 1.182 | failed |

Q1 and Q3 raise slightly more after a win, where people raise less. Q2 is near zero. Q2 fits worst because it puts nearly all its weight on one letter and is often wrong. None of the three switches its stop effect with the cash-out rule. In real money, stopping on safe bets matches in sign and size (shares 0.96, 1.15, 1.49), but stopping at middle odds has the wrong sign.

Two points are still informative:

- **Reading chances straight from the model did not bring back the stake reaction.** Q2's raise share is 0.05 in real money and -0.02 in the lab. So in this model the mute is not caused by writing numbers. This is weak evidence, because the model fails the fit gate.
- **A 4-billion-parameter open model is too weak to be the second vendor.** The "one language-model vendor" limit stands (Section 7).

**Expectations, fixed in advance, scored without spin.** (1) Q1 mutes or reverses the raise effect in both data sets: right (shares -0.09 and -0.10). (2) Q2 moves more than Q1 but its raise share stays under 0.5 in both: partly right. The shares stay under 0.5 (0.05 and -0.02), but Q2 does not move more than Q1 on raise (1.2 against 2.0 in real money, 0.3 against 1.6 in the lab). (3) Q3 fails the fit gate in at least one data set: right (it fails in both). (4) No Qwen agent has the human raise sign in the lab: right (+1.6, +0.3, +4.7).

Limits: 400 bets per data set, one model family and size, and Q3's four first-word tokens carry only about 50 to 60 percent of its weight.

## 6. What a simulator needs

**This section is an argument. We ran no policy simulation.**

Suppose a casino wants to test a loss limit, a stake cap or a cool-off prompt on simulated players. A stake cap matters only to players who would raise after a loss. A cool-off prompt aimed at chasers matters only if the simulator can say who they are. A simulator judged on fit or on an average effect can fail in three ways:

1. **Right average, wrong person.** The fitted models match the per-bet average (GRU -26.8 against -23.0) but are 3.7 to 5.4 times too strong for the typical real-money player. A cap tested on them would look far more effective than it is for most players.
2. **Good fit, no reaction.** Haiku fits no better than a constant guess and reacts near zero. A policy that works through a reaction would look useless.
3. **Missing who reacts.** The reaction sits in players with a staking habit (-45.0 against -3.2). No agent finds this group, so a targeted policy cannot be tested on its target.

**Proposed benchmark.** Score each agent in the flip test on four heterogeneity targets, and report fit beside them:

1. **By habit:** reaction where the shown history has the habit and where it does not.
2. **By odds:** long, middle and safe.
3. **Typical player and per bet:** both weightings.
4. **New players:** fewer than 5 earlier bets.

Compare lab and real money only at matched odds, report the share of the human effect with its range, and call a label firm only when the whole range sits inside it.

## 7. Limits

> **Earlier project claims we retracted** (audit by five reviewers, 2026-11-09).
> 1. The poker "tilt" headline mixed the outcome with the chip stack.
> 2. "Each model's prior sets the sign" rested on 2 clean cells out of about 11; most pilot numbers have no result files.
> 3. The addiction study has no human benchmark, one run per cell, and a memory bug that hides losses after ATM use.
> 4. The speed-limit effect was reported as +7.2, +8.9 and +13.0, each on a different sample.
> 5. Scorecard signs were checked against human effects that are not different from zero.
>
> Two readings in this work were also withdrawn: "stopping does not carry over from the lab" and "the naive comparison has the wrong sign".

- **One dice site from 2017.** A slow crypto game with a 1% house edge, not a casino floor.
- **Lab money was a gift**, and the players are paid volunteers.
- **One step ahead only.** The flip test does not show whether an agent's own free play drifts.
- **Small language-model samples:** 400 bets per data set for Haiku and 100 for Sonnet. Ranges are wide and firm labels are rare.
- **One language-model vendor so far.** The open-model test (Section 5.6) ran, but a 4-billion-parameter Qwen model fits worse than a constant guess, so it cannot serve as a second vendor. A stronger open model or an API from another vendor is still needed.
- **No casino log yet.** The test that would settle carry-over is this estimator on a licensed casino's bet-level roulette log. A data request is drafted.
- **First-bet effect** may be partly money left; wallet balances from the public chain could split it.
- **Human references differ a little.** Fitted models are scored against test players, language models against all players on a matched mix.

## 8. Related work

- **Chasing.** Zhang and colleagues (2024) found that, in an online casino (PlayNow), people bet more after a single loss, and bet less and quit sooner when down overall; their data are under an NDA. Banerjee and colleagues (2026) found people return sooner after wins in session data. A review (Banerjee and colleagues, 2023) maps how studies define chasing. None uses the known win chance of a bet. A search of about 30 papers found no earlier use of this weighting for the next decision, no first-bet test in real-money data, and no lab-versus-real-money comparison of the same causal effect. Meng and Fu (2020) studied the Etheroll data; Newall and colleagues (2022, 2023) made the lab data.
- **Poker.** Smith, Levere and Kurtzman (2009) found looser play after big losses; Eil and Lien (2014) found experienced players take more risk when down. Our all-in study adds a known win chance and separates the effect from the chip stack.
- **AI agents.** Henning and colleagues (2025) found that LLM agents do not replicate human traders: they price near fundamental value and show no bubbles. Hansen and colleagues (2026) found that GPT-4o mini playing real forecasters matches median forecasts but shows less disagreement. Both fit our result: agents get the middle and miss the spread across people.

## 9. Can a model be made to act like an at-risk gambler?

This section is newer than Sections 1 to 8. It uses one lab roulette game (the Newall studies) and no casino data. Plans: `context/prereg-addiction-2026-11-10.md` and `context/prereg-addiction-stage1-2026-11-10.md`. Every claim has its number and its report file next to it (codes in the appendix). We write "differs from", not "causes": we compare copies trained on different people, and we do not claim that the training data alone caused the difference.

PGSI (the Problem Gambling Severity Index) is a 9-question screen for gambling problems. A score of 8 or more is the usual cut for problem gambling. The labels are self-report from anonymous lab players. Nothing here says anything about any person.

### 9.1 Stage 0: a frozen score from lab play

We built a score from how people play the lab game (long shots, stake as a share of balance, going bust, and a few more markers). The weights were fit on 70% of the players and then frozen. We never refit it on agents. The other 30% of players are the held-out people.

- It separates PGSI 8+ people from PGSI 0 people only weakly. Held-out AUC (the chance that it ranks a random PGSI 8+ player above a random PGSI 0 player; 0.5 is a coin flip) is 0.609 [0.531, 0.675] over 266 players, 73 of them PGSI 8+ (AS).
- The same kind of score for PGSI 3+ against 0 does not pass the pre-set mark: 0.571 [0.514, 0.624] (AS).
- The best single clues are long shots and a bigger share of the balance. Number of spins alone gives 0.457, so it is not just how long people play (AS).
- Loss chasing does not tell the groups apart in people. The raise-after-loss minus raise-after-win effect is +13.1 points for PGSI 8+ and +15.6 for PGSI 0. The difference is -2.5 [-10.5, +5.4] (AS).

So the score is a weak ruler. Every number below sits on it.

### 9.2 Stage 1: small copies of an open model, fine-tuned on real sessions

We fine-tuned small adapters (a few extra trainable weights; the base model stays frozen) on Qwen3-4B-Base. The training text is a rules line, one line per spin and a final Stop line. Nothing in it names a group.

- H: trained on sessions of PGSI 8+ train players (281 players, 1,867 spins).
- L, P1, P2, M: trained on PGSI 0 players with the same recipe. L is a random pick down to H's spin count (245 players). P1 and P2 are two random halves of the PGSI 0 players (the placebo pair). M copies H's mix of studies.
- Z: the untrained base model.

Each copy plays 300 sessions of the lab game against a rule-checking engine at temperature 1.0 (FT).

**Claim 1: H plays more like at-risk people.**

| Number | Value | Report |
|---|---|---|
| H minus L, mean frozen score | +0.379 [+0.195, +0.545] | FT |
| H minus each PGSI 0 copy: L, P1, P2, M | +0.379, +0.283, +0.350, +0.420 | FT, MT |
| Mean win chance, H against L (lower = longer shots, the human direction) | 0.447 against 0.517; difference -0.070 [-0.109, -0.032] | FT |
| Stake as a share of balance, H against L | 0.289 against 0.178 | FT |
| Went bust, H against L | 0.200 against 0.078 | FT |
| Held-out people, PGSI 8+ minus PGSI 0 (the human gap) | +0.177 [+0.026, +0.317] | FT |

Scored sessions are those with 5 or more spins and no format break: 90 for H and 64 for L (FT). The plain model Z cannot play. It breaks the format in 169 of 300 sessions and stops at once in the rest (FT). So Z is no yardstick.

**Claim 2: it survived our attacks.**

- Red team of the saved files (checks B to K): sessions 49 to 299 only +0.441 [+0.266, +0.624]; every session with 1+ spin +0.406 [+0.327, +0.489]; format breaks counted as bust +0.375 [+0.214, +0.544]. The engine replays all 2,797 saved spins exactly, and no PGSI value, id or held-out player reached the model (FR).
- Placebo pair: two copies trained the same way on two halves of the PGSI 0 players differ by only +0.067 [-0.083, +0.219]. H minus L is larger on all five measures (PL).
- Study-matched control: M has H's mix of studies. H minus M is +0.420 [+0.248, +0.578] (MT). So the mix of studies does not explain the gap.
- Temperature: see the appendix note after the claims table. The sign holds at 0.5, 0.7 and 1.0 (TP).
- Repeat copies of H: H2 and H3 use the same training text and recipe as H and differ only in the training seed. Mean scores are H +0.223, H2 +0.098, H3 +0.127. All three H copies score above all four PGSI 0 copies (L -0.157, P1 -0.061, P2 -0.128, M -0.197). The three H copies are exactly the top three of seven, which happens by luck in 1 of 35 ways (0.029). All 12 gaps of an H copy minus a PGSI 0 copy have ranges that exclude 0. The smallest is H2 minus P1, +0.158 [+0.008, +0.316] (HR).

**Claim 3: the copies pass on the gap in their own training sample, and the first H made it look larger.** For the first pair, H minus L, the gap is about twice the held-out human gap (share 2.14, range 0.80 to 8.99; FT). With all seven copies the picture is milder. A plain average over copies gives +0.285 (mean of the three H copy means, +0.149, minus the mean of the four PGSI 0 copy means, -0.136; no range). That is about 1.6 times the held-out human gap of +0.177 [+0.026, +0.317] and close to the gap in the training sessions, +0.260 [+0.123, +0.399] (HR, FT, FR). The 2.14 share belongs to that one pair only. Stake share still carries most of the excess in the first pair: H minus L is +0.112 against a human gap of +0.038, and the human range includes 0 (FR). L bets a smaller share of its balance than either group of people.

### 9.3 What did not hold

- **"H chases losses more than L" is dropped.** The raise-after-loss effect (chance of raising the stake after a loss minus after a win, in points) was +6.6 for H and +2.2 for L, so H minus L was +4.4 [+3.7, +5.2] (FT). That range was narrow only because both copies read the same 400 pairs and move together (FR). The other PGSI 0 copies show +9.7 (P1), +8.4 (P2) and +12.3 (M) (MT). H (+6.6) sits inside the range of the four PGSI 0 copies, and L was the odd one out. The repeat copies sit mixed in with the PGSI 0 copies (H2 +7.3, H3 +5.4; HR). All copies react less than people do (+16.1 [+12.8, +19.1]; FT). People in the two groups do not differ either (Section 9.1). We claim no difference in loss chasing.
- **Three of the five stage 1 expectations were wrong** (FT). Own-group fit for PGSI 8+ people was +0.049 [+0.022, +0.080] and the other copy fit PGSI 0 people equally well. The overshoot share was above 0.5 (2.14). The loss-chasing expectation failed.
- **Small results of the earlier agent study did not replicate** when every language-model answer was drawn again (RC). The main picture did: the three language-model agents still mute or reverse the stake reaction, and the fitted models still reproduce it. These small cells changed:
  - L2, stop effect at middle odds, real-money data: +0.6 to -0.0 points.
  - L3, lower-stake effect, lab data: -0.6 to +0.1 points.
  - Check 1, raise share, lab data: 0.34 to 0.59 (not firm in either run).
  - Check 1, lower-stake effect, lab data: -1.0 to +2.5 points.
  - Check 8, stop share for Sonnet at low effort, real-money data: 0.64 to 0.17. It no longer reproduces the human effect.
  - L1 cash-out switch, real-money data: found, then not found.

  Read these as noise at 50 to 400 items per cell. Sections 5.2 to 5.4 should be read with this in mind.

### 9.4 Limits

- **Three training runs of H, seven copies in all.** H, H2 and H3 differ only in the training seed. H was the highest of the three; H2 and H3 score about 0.10 to 0.13 lower (+0.098 and +0.127 against +0.223). The spread among the three H copies is 0.125 and among the four PGSI 0 copies 0.137. Seven copies is a small number: the best the copy-level test can show is 1 in 35. The H copies share training players, and the PGSI 0 copies share a seed and some players, so the copies are not independent draws (HR).
- **The copies play much shorter sessions than people.** Mean spins are 5.0 (H) and 4.3 (L) against 11.3 (held-out PGSI 8+) and 7.9 (PGSI 0). Medians are 3 and 2 against 6 and 4 (FR). The score is read on the longer-staying part of each copy.
- **Replay.** The first 5 spins of 22% of H sessions and 20% of L sessions equal a training session of that copy. Held-out people match the same sets 15% and 16% of the time, and H matches L's set almost as often as its own (19%). Most of this is common opening bets (FR).
- **The score is weak in people** (AUC 0.609), and its weights were fit on the train players, who are also the players H and L were trained on (AS, FR).
- **The gap is clearer at table limit 2 than at limit 1.** H minus M is +0.552 [+0.326, +0.790] at limit 2 and +0.225 [-0.041, +0.484] at limit 1 (MT). H minus L at limit 1 is +0.268 [+0.038, +0.508] (FR).
- **The untrained base model cannot play the game.** One lab game only. The data are anonymous, so nothing is said about any person or about other games.
- **Not tested:** limit breaking, a new game, and the memory route.

### 9.5 What comes next

1. Memory route (stage 1 route A): the same question without fine-tuning, giving a model a memory of randomized early wins or losses. The memory is set by chance, from a plan. We never tell a model to chase losses.
2. Limit breaking and a new-game test.

## Appendix: claims table

Every number used in the paper, with the file it comes from. Source codes:

- **R** = `context/report-bet-trials-2026-11-09.md`
- **BT** = `outputs/analysis/bet_trials.md`
- **AR** = `outputs/analysis/agent_reactions.md`
- **RT** = `outputs/analysis/agent_reactions_redteam.md`
- **LS** = `outputs/analysis/luck_shock.md`
- **PB** = `context/prereg-bet-trials-2026-11-09.md`
- **AD** = `context/prereg-agent-reactions-addendum-2026-11-10.md`
- **QW** = `outputs/analysis/agent_reactions_qwen.md`
- **AS** = `outputs/analysis/addiction_score.md`
- **FT** = `outputs/analysis/addiction_ft.md`
- **FR** = `outputs/analysis/addiction_ft_redteam.md`
- **PL** = `outputs/analysis/addiction_ft_placebo.md`
- **MT** = `outputs/analysis/addiction_ft_matched.md`
- **TP** = `outputs/analysis/addiction_ft_temperature.md`
- **RC** = `outputs/analysis/agent_reactions_replication_compare.md`
- **HR** = `outputs/analysis/addiction_ft_hrep.md`

Where two reports differ, the corrected or red-team value is used and the row says so. The body rounds to one decimal, as R does.

| # | Number | Where used | Source |
|---|---|---|---|
| 1 | 164,454 trial bets, 2,642 players (E) | Abstract, 2 | BT |
| 2 | 21,591 trial spins, 3,278 players (N) | Abstract, 2 | BT |
| 3 | 185,841 bets by 2,652 players (E, all) | 2 | BT |
| 4 | 29,875 spins by 3,802 players (N, all) | 2 | BT |
| 5 | 75.0% of lab spins are simple | 2 | BT |
| 6 | 42% safe bets (E), 2.7% (N) | 2 | R |
| 7 | median 3 minutes between bets, 1% house edge | 2 | PB |
| 8 | result seen about 50 seconds after betting | 2 | R |
| 9 | win rate 61.93% against mean p 61.81% (E) | 3 | BT |
| 10 | win rate 45.50% against mean p 46.04% (N) | 3 | BT |
| 11 | implementations differ by 0.13 to 0.21 points, 80 spins | 3 | R |
| 12 | E raise -22.97 [-27.90, -18.25] | Abstract, Table 1 | BT |
| 13 | N raise -16.08 [-18.90, -12.89] | Abstract, Table 1 | BT |
| 14 | E raise equal weight -5.95 [-7.62, -4.07]; R and RT write -6.0 [-7.6, -4.1] | Table 1, 4.1 | BT, R, RT |
| 15 | E lower +9.44 [+6.38, +13.10] | Table 1 | BT |
| 16 | N lower +6.72 [+4.67, +8.56] | Table 1 | BT |
| 17 | E stop -0.82 [-1.93, +0.53] | Table 1, 4.2 | BT |
| 18 | N stop +3.68 [+2.24, +5.24] | Table 1, 4.2 | BT |
| 19 | matched even-money stop: E +3.6 [+2.1, +5.3], N +3.0 [+2.0, +4.1]; in no output table | Table 1, 4.2 | R |
| 20 | Cash-out, E middle odds ahead +4.5 [+2.8, +6.2], behind -5.9 [-7.5, -4.5]; R gives +5.1 and -4.7 on a different cut, same signs, AR used | Table 1, 4.2 | AR |
| 21 | Cash-out, N ahead +5.6 [+3.9, +7.3], behind -3.1 [-5.1, -1.1] | Table 1, 4.2 | AR, R |
| 22 | First bet new session +18.98 [+13.13, +24.20] | Abstract, Table 1, 4.3 | BT |
| 23 | First bet windows +19.4, +20.1, +19.6; matching +19.3; after day one +17.0 | 4.3 | R |
| 24 | First bet by stake: about +10 at the 0.1 minimum, +34 above | 4.3 | R |
| 25 | N first spin further spins +0.11 [-1.35, +1.35] | Table 1, 4.3 | BT |
| 26 | N first spin stop right away +9.41 | 4.3 | BT |
| 27 | E raise after loss 41.40%, after win 18.43% | 4.1 | BT |
| 28 | N raise after loss 29.76%, after win 13.68% | 4.1 | BT |
| 29 | No doubling players -18.81 [-23.28, -14.73], 24 players with a run of 5 or more doublings dropped; R's earlier red-team figure (146 players, -16.7) has no saved result file and is not used; BT used | 4.1 | BT |
| 30 | No top 1% -20.76 [-23.86, -17.49] | 4.1 | BT |
| 31 | Next bet 30 s or 60 s later: -23.42, -23.72 | 4.1 | BT |
| 32 | Exact odds matching -22.9; redraw p < 0.001 | 4.1 | R |
| 33 | E middle odds raise -35.76 [-42.46, -29.01] | 4.1, 4.4 | BT |
| 34 | E long shots raise -2.25 [-5.59, +0.71] | 4.1, 4.4 | BT |
| 35 | E safe raise -12.19 [-17.16, -7.83] | 4.4 | BT |
| 36 | 44% exact doubles (E), 64% (N); fades within about 5 bets | 4.1 | R |
| 37 | Typical size about 6 to 10 points | 4.1 | R |
| 38 | E equal-weight stop -7.49 [-10.68, -4.74] | 4.2 | BT |
| 39 | Habit top half E -45.0 [-49.4, -39.5]; bottom -3.2 [-6.1, -0.2] | Abstract, 4.4, Table 2 | RT |
| 40 | Habit N top -40.8 [-45.9, -34.4]; bottom -0.4 [-2.5, +1.7] | 4.4 | RT |
| 41 | New players E under 5 earlier bets -9.1 [-13.6, -4.5]; 5 or more -19.3 [-28.0, -12.2] (test players) | 4.4 | RT |
| 42 | Naive bias E stop +1.50 [+0.63, +2.43]; longer shot +7.51; safer -5.28; raise -2.72 | 4.5 | BT |
| 43 | E placebo raise -0.71, longer +0.64; within player and type -0.08 | 4.5 | BT, R |
| 44 | Poker: 152,821 rows, 52,732 players | 4.6 | LS |
| 45 | Poker all covered +4.3 [+4.1, +4.6]; stack-neutral +2.1 [+1.5, +2.6] | 4.6 | LS |
| 46 | Poker favorites minus underdogs +0.2 [-1.1, +1.4] | 4.6 | LS |
| 47 | Poker pot 20-50 +1.6, 50 and up +3.4 | 4.6 | LS |
| 48 | Poker hands 1-5 +2.1, 6-10 +1.2, 11-20 +0.9 | 4.6 | LS |
| 49 | Poker Lee bounds +0.4 to +2.9 | 4.6 | LS, R |
| 50 | Test set: E 53,838 bets from 773 players; N 6,899 from 983; RT lists 774 E test players | 5.1 | AR, RT |
| 51 | Agent raise: A1 E -29.8, N -13.2; A2 E -26.8, N -15.9 | Table 2 | AR |
| 52 | Raise shares: A1 1.30 (E), 0.82 (N); A2 1.17 (E), 0.99 (N) | 5.2 | AR |
| 53 | L1 E raise -1.1, N +2.5; L2 E -2.1, N +1.5; L3 E -5.5, N -2.5 | Table 2 | AR |
| 54 | LLM-mix human E raise -24.0 [-27.9, -19.8]; typical -6.1 [-7.9, -4.3] | Table 2 | AR, RT |
| 55 | Typical E raise: A1 -27.5 (5.41), A2 -18.8 (3.70), L1 -0.0, L2 -1.8, L3 -5.6 (0.92), H1 -18.1 | Table 2, 5.4 | RT |
| 56 | Habit top half E: A1 -31.2, A2 -37.2, L1 -3.4, L2 -4.3, L3 -9.5, H1 -39.2 | Table 2 | RT |
| 57 | Habit bottom half E: A1 -31.2, A2 -20.0, H1 -4.8 | 5.4 | RT |
| 58 | H1 N raise -5.5 [-9.4, -1.8], share 0.34; H1 E raise -18.5 [-23.9, -13.5], share 0.77; picks 27% and 8% | 5.4 | RT |
| 59 | Fit minus A0, E: A1 -0.085, A2 -0.226, L1 -0.015 [-0.064, +0.032], L2 -0.036, L3 -0.321 [-0.456, -0.197] | Table 2, 5.4 | RT |
| 60 | Fit minus A0, N: L1 -0.003 [-0.051, +0.046], L3 -0.105 [-0.210, -0.005] | 5.4 | RT |
| 61 | Odds bands, test players: human -2.1, -32.8, -5.9; A1 -27.2, -29.3, -31.0; A2 -21.2, -34.4, -19.1 | Table 3 | RT |
| 62 | New players: A2 -16.6 | 5.4 | RT |
| 63 | Lab stop: A1 -1.1, A2 +0.0, human +3.7 | 5.4 | AR |
| 64 | Habit correlation (E): L1 -0.28, L3 -0.47, A2 -0.55 | 5.4 | RT |
| 65 | One-pick Haiku habit split, N: -12.5 top, -1.3 bottom | 5.4 | RT |
| 66 | Sonnet default effort E raise -7.8, N raise -2.9 | 5.4 | RT |
| 67 | Code audit: 3,200 of 3,200; 5 of 9,824 lab wins; A1 flip agreement 0.000 | 5.4 | RT, AR |
| 68 | "3 to 8 times too weak" | 5.4 | RT |
| 69 | Forecasts: 13 of 14, 7 to 8 of 10, 4 to 5 of 10, 100%, 57%; -2 against -23; +4 against +19 | 5.5 | R |
| 70 | Four of five pre-registered expectations right | 5.2 | AR |
| 71 | Qwen design, expectations, fit gate | 5.6 | AD |
| 73 | Qwen raise effects: Q1 E +2.0 [+1.5, +2.8], N +1.6 [+1.2, +2.1]; Q2 E -1.2 [-2.8, +0.6], N +0.3 [-0.7, +1.5]; Q3 E +4.6 [+4.2, +5.0], N +4.7 [+4.4, +5.0] | Table 4 | QW |
| 74 | Qwen raise shares: Q1 -0.09, -0.10; Q2 0.05, -0.02; Q3 -0.19, -0.29 | Table 4, 5.6 | QW |
| 75 | Qwen log loss (E, N) against A0 on same bets: Q1 1.429 and 1.281 against 1.384 and 1.182; Q2 2.787 and 2.070; Q3 1.503 and 1.476; fit gate failed in all six | Abstract, Table 4 | QW |
| 76 | Qwen stop on safe bets in E, shares 0.96, 1.15, 1.49; no cash-out switch | 5.6 | QW |
| 77 | Qwen expectations: right, partly right, right, right; Q2 raise size 1.2 against 2.0 (E), 0.3 against 1.6 (N) | 5.6 | QW |
| 78 | Qwen human raise targets E -24.0 [-27.9, -19.8], N -16.1 [-19.1, -12.8] | 5.6 | QW |
| 72 | Audit list of earlier claims | 7 | R |
| 79 | Stage 0 lab AUC 0.609 [0.531, 0.675]; 266 held-out players, 73 PGSI 8+ | 9.1 | AS |
| 80 | PGSI 3+ against 0: 0.571 [0.514, 0.624], fail | 9.1 | AS |
| 81 | Spins-only model AUC 0.457 | 9.1 | AS |
| 82 | People raise after loss minus win: PGSI 8+ +13.1, PGSI 0 +15.6, difference -2.5 [-10.5, +5.4] | 9.1, 9.3 | AS |
| 83 | H trained on 281 players, 1,867 spins; L on 245 players, 1,867 spins | 9.2 | FT |
| 84 | Z breaks the format in 169 of 300 sessions; scored sessions H 90, L 64 | 9.2 | FT |
| 85 | H minus L score +0.379 [+0.195, +0.545]; human gap +0.177 [+0.026, +0.317]; share 2.14 [0.80, 8.99] | 9.2 | FT |
| 86 | H minus P1 +0.283, H minus P2 +0.350, H minus M +0.420 [+0.248, +0.578] | 9.2 | MT |
| 87 | Mean win chance H 0.447, L 0.517, difference -0.070 [-0.109, -0.032] | 9.2 | FT |
| 88 | Stake share H 0.289, L 0.178; bust H 0.200, L 0.078; stake share H minus L +0.112, human gap +0.038 (range includes 0) | 9.2 | FT, FR |
| 89 | Red team: sessions 49 to 299 +0.441 [+0.266, +0.624]; 1+ spin +0.406 [+0.327, +0.489]; breaks as bust +0.375 [+0.214, +0.544] | 9.2 | FR |
| 90 | Engine replays 2,797 saved spins with no error; no leak of PGSI value, id or held-out player | 9.2 | FR |
| 91 | Placebo P1 minus P2 +0.067 [-0.083, +0.219]; H minus L larger on 5 of 5 measures | 9.2 | PL |
| 92 | Train gap +0.260 [+0.123, +0.399] | 9.2 | FR |
| 93 | Raise effect after loss minus win: H +6.6 [+3.5, +9.8], L +2.2, P1 +9.7, P2 +8.4, M +12.3; people +16.1 [+12.8, +19.1]; H minus L +4.4 [+3.7, +5.2] | 9.3 | FT, MT |
| 94 | Own-group fit, PGSI 8+ +0.049 [+0.022, +0.080]; stage 1 expectations right, wrong, wrong, right, wrong | 9.3 | FT |
| 95 | Replication changes: L2 E stop middle odds +0.6 to -0.0; L3 N lower -0.6 to +0.1; check 1 N raise share 0.34 to 0.59; check 1 N lower -1.0 to +2.5; check 8 E stop low effort share 0.64 to 0.17; L1 cash-out switch in E True to False | 9.3 | RC |
| 96 | Mean spins H 5.0, L 4.3, people PGSI 8+ 11.3, PGSI 0 7.9; medians 3, 2, 6, 4 | 9.4 | FR |
| 97 | Replay of first 5 spins: H 22%, L 20%, held-out people 15% and 16%, H on L's set 19% | 9.4 | FR |
| 98 | By table limit: H minus M limit 2 +0.552 [+0.326, +0.790], limit 1 +0.225 [-0.041, +0.484]; H minus L limit 1 +0.268 [+0.038, +0.508] | 9.4 | MT, FR |
| 99 | Temperature, H minus L, first 150 sessions: 0.5 +0.51 [+0.33, +0.69]; 0.7 +0.13 [-0.14, +0.42]; 1.0 +0.29 [+0.07, +0.50] | Appendix note | TP |
| 100 | Broken sessions H and L: 0.5 3% and 1%; 0.7 3% and 2%; 1.0 13% and 10%; 1.3 31% and 23%; 1.6 52% and 49%; Z 49% to 61% at every temperature | Appendix note | TP |
| 101 | Fitted temperature H 0.95, L 1.00; at each copy's fitted value H minus L +0.30 [+0.08, +0.52] | Appendix note | TP |
| 102 | Repeat copies mean score: H +0.223, H2 +0.098, H3 +0.127; L -0.157, P1 -0.061, P2 -0.128, M -0.197 | 9.2 | HR |
| 103 | H copies are the top three of seven; chance by luck 1 in 35 (0.029); all 12 gaps exclude 0; smallest H2 minus P1 +0.158 [+0.008, +0.316] | 9.2 | HR |
| 104 | Average over copies: H copies +0.149, PGSI 0 copies -0.136, gap +0.285 (plain average, no range; computed from the means in row 102) | 9.2 | HR |
| 105 | Raise effect of repeat copies: H2 +7.3, H3 +5.4 | 9.3 | HR |
| 106 | Spread of mean score: three H copies 0.125, four PGSI 0 copies 0.137 | 9.4 | HR |

### Appendix note: temperature check (Section 9)

Temperature controls how random the model's writing is: below 1 it picks its top choices more often, above 1 it picks unlikely choices more often. The main result stays at temperature 1.0. This check was not in the first plan (`context/prereg-addiction-temperature-2026-11-10.md`; report TP). H, L and Z played at 0.5, 0.7, 1.0, 1.3 and 1.6, with 150 sessions per cell (session numbers 0 to 149), so the ranges are wide.

- **H minus L in mean score keeps its sign where both copies can play** (row 99): +0.51 [+0.33, +0.69] at 0.5, +0.13 [-0.14, +0.42] at 0.7 and +0.29 [+0.07, +0.50] at 1.0. At 0.7 the range includes 0. At each copy's own fitted temperature the gap is +0.30 [+0.08, +0.52] (row 101).
- **No reading at 1.3 and 1.6.** There both copies break the game format in over 20% of sessions (row 100). Part of the reason is dull: the win chance must match the number count.
- **No noise yardstick.** The plain model Z cannot play at any temperature, so we cannot say how far the score moves by chance alone.
- **Limits.** One run per cell, one seed. At 0.5 the copies rarely stop and play up to the 200-spin cap.

## Self-check log

Each number above was searched for, with its sign, in its source file before commit; all were found. Numbers that exist only in the report text and in no output table: rows 6, 8, 11, 19, 23, 24, 32, 36, 37, 69, 72. Source conflicts are noted in rows 14, 20, 29 and 50. Rows 73 to 78 were checked against `agent_reactions_qwen.md` on 2026-11-10.
