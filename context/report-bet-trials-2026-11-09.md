# Report (2026-11-09): every bet is a small randomized trial

Design fixed in advance: `context/prereg-bet-trials-2026-11-09.md`. Code: `analysis/bet_trials.py`. Tables: `outputs/analysis/bet_trials.md`. Locked model forecasts: `outputs/analysis/bet_trials_forecasts.json`.

## The question

In roulette-type house games, what does a random win or loss do to the player's next decision: stop, stake, odds? Does a gifted-money lab game give the same answer as real-money play?

## The method in three lines

1. In roulette and dice the player picks the odds. Given the bet, winning is pure chance with a known probability.
2. So each bet is a tiny randomized trial. Weighting by that known chance gives the causal effect of a win versus a loss.
3. We ran the same estimate on lab roulette (Newall, gifted bonus, 21,591 spins, 3,278 players) and on real-money dice (Etheroll 2017, 164,454 bets, 2,642 players).

A search of about 30 papers found no earlier use of this weighting for the next decision, no first-bet test of the "early win" idea in real-money data, and no lab-versus-real-money comparison of the same causal effect in gambling.

## What the evidence supports

All numbers are the effect of a win minus a loss, in percentage points, with 95% ranges. Two analysts built the analysis separately and agree. Two red-team reviewers then tried to break each claim.

### 1. A random loss makes players raise the next stake. Holds in the lab and in real money.

| | real money | lab |
|---|---|---|
| goes on and raises the stake, per bet | −23.0 [−27.9, −18.3] | −16.1 [−18.9, −12.9] |
| same, every player counted equally | −6.0 [−7.6, −4.1] | (not run) |

- **Survived:** dropping the 24 players with a run of 5 or more doublings after losses (−18.81 [−23.28, −14.73], from `outputs/analysis/bet_trials.md`; an earlier red-team figure of 146 players, −16.7, has no saved result file), exact matching on the chosen odds (−22.9), redrawing every outcome from its known chance (p < 0.001), removing any single heavy player.
- **Cut down by the red team:** the per-bet size is driven by heavy players. For a typical player it is about 6 to 10 points, not 23.
- **What it looks like:** a doubling system on near-even bets. It is −35.8 at middle odds and about zero on long shots. 44% of raises after a loss are exactly double (64% in the lab). It fades within about 5 bets.
- **Not new as a description:** Meng & Fu (2020) saw stakes rise after losses in this data. New here: it is causal, it survives matching on the bet, and it appears in both settings.

### 2. Winning your first real-money bet makes you come back.

- A first-bet win raises the chance of a new session within 30 days by **+19.0 [+13.1, +24.2]** points, and the number of further bets by about 57 log points.
- **Survived everything:** balance on stake, odds, date and hour; windows of 7, 14 and 60 days (+19.4, +20.1, +19.6); matching on odds (+19.3); counting only activity after the first day (+17.0); p < 0.001 when outcomes are redrawn.
- **Open:** it grows with the first stake (+10 at the 0.1 minimum, +34 above it). So part of it may be money left in the wallet, not the feeling of winning. Etheroll records no balances, so we cannot split the two.
- It is not only a first-deposit effect: luck on the first bet of later sessions still gives +6.6 [+5.2, +8.2].
- **In the lab there is nothing:** +0.1 further spins [−1.4, +1.4]. A lab first-spin win makes players stop right away (+9.4 points). The lab cannot study coming back at all.

### 3. Stopping follows one rule in both settings. My first reading was wrong.

- First reading: "lab winners stop more (+3.7), real-money players show no effect (−0.8), so stopping does not carry over." **The red team overturned this.**
- At matched even-money odds the two agree: real money +3.6 [+2.1, +5.3], lab +3.0 [+2.0, +4.1].
- The raw gap came from the odds people choose. 42% of real-money bets are safe bets; 2.7% of lab spins are.
- The shared rule: **a win that puts the player ahead makes them cash out; a loss that leaves them down early makes them quit.**
  - Lab: +5.6 when the win restores the starting balance, −3.1 when it does not.
  - Real money, middle odds: +5.1 when already ahead, −4.7 when still behind.
- For a typical real-money player a win makes stopping less likely: −7.5 [−10.7, −4.7] with every player counted equally. The pooled −0.8 was flattened by a few heavy players.

### 4. The usual "after losses versus after wins" comparison is biased, but modestly.

- Bias on stopping in real money: +1.5 points [+0.6, +2.4]. It is "material" by the pre-set rule for stopping and odds, not for stakes.
- I first wrote that the naive number has the wrong sign. That does not hold: the flip comes only from bets with extreme odds.

## What failed or stays weak

- **Odds after a win:** no clear effect in real money. The small lab effect (+1.5) does not survive a stricter definition of a win.
- **Two "cannot change the past" checks missed zero** in real money (−0.7 and +0.6). Cause found: a handful of heavy players happened to win a little more than their odds. Inside each player and bet type the check is −0.08. Corrected for the number of checks, it fits chance.
- **A bug in my pre-set equal-weight check**, in both implementations: it divided by a total that depends on the outcomes. Fixed in `analysis/bet_trials.py`; the numbers above use the fix.
- **The two implementations differ by 0.13–0.21 points on three lab numbers** (80 spins counted differently). That misses my 0.1-point rule. No conclusion changes.
- **Players see the result about 50 seconds after betting.** The pre-set cut-offs of 30 and 60 seconds bracket this; it touches about 3% of bets.

## How collection shapes each finding, and what should carry over to a casino

| finding | lab bias | Etheroll bias | expect on a casino floor? |
|---|---|---|---|
| raise the stake after a loss | stake caps and a small bonus hold it down | system players and scripts inflate the per-bet size | **Yes, in direction.** Same sign in two very different settings. Expect the typical-player size (roughly 6–10 points), concentrated on even-money bets such as red/black, and gone within a few rounds. |
| cash out after a win that puts you ahead | "ahead" is clear because the balance is on screen and paid out | no balance recorded; we use the running result as a stand-in | **Likely.** Same rule in both. A casino player's reference point (the buy-in) is as visible as the lab bonus. |
| quit after an early or large loss | going broke is excluded by design | fits a wallet running dry | **Partly.** It is a budget effect. It should appear wherever players bring a fixed amount. |
| first-bet win brings you back | cannot be studied: one paid session | real, but part may be wallet money; crypto site, 2017 | **Direction plausible, size unknown.** This is the result most in need of a test on casino data. |
| which odds people pick | 2.7% safe bets | 42% safe bets | **Do not carry over levels.** Menus differ. Compare only at matched odds. |

Two cautions apply to everything above:
1. Neither sample is ordinary casino players. One is paid volunteers with gifted money. The other is early crypto users on a slow game with a 1% house edge.
2. The casino session data we hold (Banerjee) has no bet types, so luck cannot be measured there. The test that would settle carry-over is this same estimate on a licensed casino's bet-level roulette log.

## Can models forecast this? (secondary)

Seven fresh-context models (3 Opus, 2 Sonnet, 2 Haiku) forecast 14 estimates before any existed.

| | poker study | house-game study |
|---|---|---|
| sign right, Opus | 13 of 14 | 7–8 of 10 |
| sign right, Haiku | 13–14 of 14 | 4–5 of 10 |
| real estimate inside the 80% range, Opus | 100% | 57% |

- **All seven got the lab stake sign wrong.** Each predicted that lab players raise the stake after a win (the "house money" story). They raise after a loss.
- **Sizes were far too small:** −2 forecast against −23 for raising the stake; +4 against +19 for the first bet.
- **None foresaw that the lab-versus-field gap in stopping would be an odds-mix effect.** Neither did I.
- This is 7 forecasters and 14 targets per study. Read it as a pilot.

## My own predictions, scored

1. Stop: same sign in lab and real money. **Right at matched odds, wrong on the raw numbers.**
2. Raising after a win stronger with gifted money. **Wrong:** both raise after a loss.
3. Odds: no prediction.
4. Naive comparison overstates "keeps playing after a loss". **Right in direction, small in size.**
5. First bet: small or zero. **Wrong in real money (+19), right in the lab.**

## The poker side study (parked, not red-teamed)

Before the pivot: `context/prereg-luck-shock-2026-11-09.md`, `outputs/analysis/luck_shock.md`.
- About half the old "tilt" headline was the chip stack. With the stack held neutral, losers raise +2.1 points more [+1.5, +2.6].
- It does not depend on surprise (bad beats are no worse), it grows with pot size, and it fades.
- More winners than losers drop out of the window. The pre-set bounds put the effect between +0.4 and +2.9.

## What the earlier project work got wrong (audit, 5 reviewers)

1. The poker "tilt" headline mixed the outcome with the chip stack.
2. "Each model's prior sets the sign" rests on 2 clean cells out of about 11. Most pilot numbers have no result files.
3. The addiction study has no human benchmark, one run per cell, and a memory bug that hides losses after ATM use.
4. The speed-limit effect is reported as +7.2, +8.9 and +13.0, each on a different sample.
5. Scorecard signs are checked against human effects that are not different from zero.

## Next steps, in order of value

1. Get bet-level roulette data from a licensed casino (Gaming1 or PlayNow) and run `analysis/bet_trials.py` on it. This is the carry-over test.
2. Split the first-bet effect into "money left" and "having won", using wallet balances from the public Ethereum chain.
3. Score the project's agents (GRU, LLM players) on the same weighted effects. The estimator gives a causal target for each of the three decisions.
