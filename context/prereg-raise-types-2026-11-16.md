# Pre-registration (2026-11-16): what kind of raise follows a loss?

Written **before** any number below was computed. Only data formats were checked (payout rule, balance bookkeeping, stake grid). Committed first on branch `t5-raise-types`. Tracking issue: #103.

## Question

After a random loss, players raise the stake more often (bet_trials: +23.0 points in real-money dice "E", +16.1 in lab roulette "N"; loss minus win). **What kind of raise is it?** Is it a doubling system, break-even chasing, or something else? Does the effect survive when each kind is removed? In the lab, is it stronger below the starting balance (break-even seeking, Thaler and Johnson 1990) than above it?

## Data and sample (unchanged from `analysis/bet_trials.py`)

- Same trial bets, same loaded data, same inverse-probability weights (1/p for a win, 1/(1-p) for a loss), same player bootstrap (500 repeats, seed 0, players resampled), same definition of "raise" (go on and the next stake is larger than this stake). A raise needs a next bet within 30 minutes (E) or a next spin (N), as in bet_trials.
- The code imports the loaders from `analysis/bet_trials.py`. Raw data stay out of git.
- Loss effect = weighted share after a loss minus weighted share after a win, in percentage points (pp). This is the sign used in the task, opposite to bet_trials (win minus loss).

## Payout rules (read from the data)

- **E (Etheroll):** win chance p = (Chance - 1) / 100. A win pays stake x 0.99 / p in total, so the net gain on a win is stake x (0.99 / p - 1). Check: Paid_ETH = Bet x 0.99 / p on won rows. A loss costs the stake.
- **N (lab roulette):** a spin covering n of 37 numbers pays stake x 36 / n in total on a win (the data's return column divided by the stake matches this on simple spins). Net gain on a win = stake x (36 / n - 1). Balance after a spin = balance before - stake + return, exactly (checked, no gaps).
- Net odds of the next bet, b: E: 0.99 / p_next - 1; N: 36 / n_next - 1. If b is 0.005 or less, no recovery target exists (type A2 and B are off for that bet).

## Running result

- **E:** no balance is recorded. A session is a run of one player's bets with gaps under 30 minutes. Running result = sum of net gains and losses of the resolved bets in the session, up to and including this bet (unresolved bets count as 0).
- **N:** running result = balance after this spin minus the starting balance (GBP 3, 4 or 5 by study; equal to the balance before the player's first spin).

## The types (mutually exclusive, applied in this order, to every raise)

Let s = this stake, s' = next stake, L = s if this bet lost, R = running result after this bet, b = net odds of the next bet.

- **A1, exact double:** |s' - 2s| <= 1e-9 (the same test bet_trials uses for doublers).
- **A2, recover the last loss:** this bet lost, not A1, and s' is within tolerance of the stake that wins the lost stake back at the next bet's odds: target = L / b. (At even odds this is the double, so A1 takes priority. At other odds it is not 2 x s. This is the "doubling that recovers the last loss", defined from the payout rule above.)
- **B, break-even sizing:** R < 0, not A1, not A2, and s' is within tolerance of the stake that, if the next bet wins, brings the running result back to zero: target = -R / b. For a player who is only one loss down in the session this equals A2, so B counts only cases that need more than the last loss.
- **C, other raises.**
- **Tolerance (fixed now):** |s' - target| <= max(2% of target, half a stake step). The step is GBP 0.10 in N and 0.01 ETH in E, so the half step is 0.05 and 0.005. In N the target is also capped at the money the player has left after this spin (a player cannot stake more than the balance). Sensitivity: 1% and 4% in place of 2% (shares only).
- **Variant for the expectation on B:** "B incl. A2 overlap" = matches the B target and is not A1, even if it also matches A2. It is reported next to B.
- **Fast:** E only. The next bet comes less than 30 seconds after this bet.

## What we report (both data sets; overall and by odds band)

Odds bands as in bet_trials H6: long shot p < 0.3, middle 0.3 to 0.7, safe p > 0.7 (in N, p = n / 37).

1. **Share table:** weighted share of raises after a loss that are A1, A2, B, C, plus the share that is fast (E). The raw (unweighted) share of exact doubles is shown too, to compare with the 44% (E) and 64% (N) quoted earlier. Counts of raises after a loss. 95% ranges from the player bootstrap.
2. **Effect table:** loss effect on raising (all raises); the part of it carried by each type (the four types add up to the total, because a bet is in exactly one type); the effect with A1 removed; with A1 + A2 removed; with all three named types removed (C only); with fast bets removed (E). "Removed" means the raise indicator is set to 0 for bets of that type, after wins and after losses alike. A2 and B apply after a win only for B (R < 0 after a win that still leaves the session down); A2 needs a loss. The share of the effect carried by fast bets = effect on (raise and fast) / effect on raise, with its bootstrap range.
3. **Lab, below versus above the start:** split the N trial spins by the balance **before** the spin: below the starting balance, at it (all first spins), above it. This is fixed before the spin, so the split is not affected by the spin's outcome. Report the loss effect on raising and on A1-removed raising in each group with ranges, and the difference below minus above with its range. Split by balance after the spin is not used, because the spin's result decides it.

## Expectations (copied unchanged from the research lead; each judged on the rule beside it)

1. Exact doubles are the largest type in both data sets.
   *Rule: weighted share of A1 among raises after a loss is larger than the share of each of A2, B and C, overall, in E and in N. We also say whether A1 beats each named type if C is set aside.*
2. Break-even sizing (excluding exact doubles) is under 10% of raises after a loss.
   *Rule: the weighted share of type B (A1 and A2 excluded) is under 10% in E and N. The "B incl. A2 overlap" share is reported, and we say if it flips the verdict.*
3. Without exact doubles, the loss effect on raising stays above +5 points in both data sets.
   *Rule: the point estimate of the loss effect with A1 removed is above +5 in E and in N. We call it firm if the lower end of the 95% range is also above +5.*
4. Fast bets (under 30 seconds) carry under 30% of the real-money effect.
   *Rule: the point estimate of the share carried by fast bets in E is under 30%. We also report the range.*
5. In the lab the loss effect on raising is larger below the starting balance than above it.
   *Rule: the point estimate of (below minus above) is above 0. Firm if the lower end of its 95% range is above 0.*

## Outputs

- Code: `analysis/raise_types.py` (run `python -m analysis.raise_types`); tests in `tests/`.
- `outputs/analysis/raise_types.md` and `outputs/analysis/raise_types.json` (aggregates only; no participant ids).
- Run on the laptop CPU if under 10 minutes (bet_trials-sized work; no GPU).

## Known limits (stated now)

- E has no balance, so "below the start" cannot be tested there. The session running result is only what happened inside one session.
- A catch-all type C is large by construction. Exact doubles and recovery stakes can match by chance when stakes sit on a coarse grid (N); the fixed tolerance and the odds-band split are the guard. We do not model a chance rate.
- Scripts and doubling systems look alike in E. The 30-second rule is a proxy for scripts, not proof.
- Removing a type from the outcome changes what "raise" means; it is not a causal effect of the loss on that type alone, only a split of the same weighted difference.
