# Plan: four deeper looks at the loss reaction (2026-11-19)

Written and committed before any of these numbers exist. Issue #124.

**Why.** The paper reports the loss effect on the next stake, its split by habit, odds and ahead or behind the start. Econ readers will ask four more questions. Does a bigger loss push harder? Do losing streaks matter? Does the effect survive a standard regression with player fixed effects? Does it rise with problem-gambling score?

**Data and method (unchanged).** The same trial bets, inverse-probability weights (win 1/p, loss 1/(1-p)), outcome definitions (raise, keep, lower, stop) and player bootstrap (500 repeats, seed 0) as `analysis/bet_trials.py`. **E** = Etheroll real-money dice, **N** = Newall lab roulette. Every effect is loss minus win, in points. Script: `analysis/loss_depth.py`. Report: `outputs/analysis/loss_depth.md/.json`.

## 1. Loss size

Split trial bets by the stake relative to the player's own median stake (over all their bets), in terciles set separately per data set. Report the loss effect on raise and on stop in each tercile. The stake is chosen before the result, so each tercile is still a clean win-versus-loss comparison.

Expectation: no strong prior. A doubling rule predicts a similar raise effect in every tercile. Break-even seeking predicts larger effects after larger losses. We expect the three terciles within 10 points of each other on raise in both data sets.

## 2. Losing streaks

Split trial bets by the number of losses in a row just before this bet, within the session: 0, 1, 2, 3 or more. Report the loss effect on raise and stop in each group. The streak happened before this bet, so each group is still a clean comparison.

Expectation: a doubling rule keeps doubling through a streak, so the raise effect at 1 and 2 prior losses is at least as large as at 0. We expect it to fall at 3 or more, as bankrolls and nerve run out, in at least one data set.

## 3. Regression table

Linear probability model, outcome = 100 if the next action is a raise (and separately, a stop), weighted by the inverse-probability weights, standard errors clustered by player. Columns:

1. loss only (equals the plain weighted difference);
2. plus controls: win-chance decile dummies, log of stake over the player's median stake, log of bet number in the session;
3. plus player fixed effects;
4. column 3 plus loss times habit (the player's own raise-after-loss minus raise-after-win over their last 30 bets, as in the paper, standardized);
5. N only: column 3 plus loss times above the starting balance.

Expectation: the loss coefficient in columns 2 and 3 is within 5 points of column 1 in each data set, because the result is random given the bet. Loss times habit is positive with its 95% interval above 0 in both data sets. Loss times above start is positive in N.

## 4. Problem-gambling gradient (N only)

Loss effect on raise and on stop by PGSI band: 0 (no problem), 1-2 (low risk), 3-7 (moderate risk), 8+ (problem). Also the slope of the loss effect on the PGSI score (0-27): the loss-times-PGSI term in a regression of column-1 form.

Expectation: no rising pattern. The paper found 8+ minus 0 at -2.5 [-10.5, +5.4]. We expect the slope's 95% interval to include 0.

## Reading rule

These are added after the main results, so they are labeled as further analysis, not confirmatory. No numbers in the paper's main results change. If an expectation fails, the paper says so in "We got wrong".
