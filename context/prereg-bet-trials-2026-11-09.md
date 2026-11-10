# Pre-registration (2026-11-09): every bet is a small randomized trial

Written **before** any effect below was computed. A data scout checked structure and calibration only, and was barred from comparing behavior after wins and losses. Committed first, so the time stamp is the proof.

## Question

**In roulette-type house games, what does a random win or loss do to the player's next decision: stop, stake, and odds? Does a gifted-money lab game give the same answer as real-money play?**

Second question: **does winning your very first bet make you gamble more?** (the "early win" idea).

## Why these games and this design

- In roulette and dice the player picks the odds. Given the bet, winning is pure chance with a **known** probability `p`.
- So each bet is a tiny randomized trial. Weighting each bet by `1/p` (wins) or `1/(1-p)` (losses) gives the causal effect of a win versus a loss.
- The usual comparison ("after losses vs after wins") is not causal. Long-shot bettors lose more often and also play differently. We measure that bias directly.
- The decisions are the ones a real player faces after every result: stop or go on, how much, and at what odds.

## Data, and how each was collected

| | Lab roulette | Real-money dice | Real-money casino |
|---|---|---|---|
| Source | Newall et al., 3 studies on Prolific | Etheroll, Apr–Dec 2017 (Meng & Fu 2020) | Banerjee et al., Belgian online casino |
| Whose money | a gifted bonus of £3–5, paid out at the end | the player's own crypto | the player's own |
| Unit | every spin | every bet | sessions only |
| Use here | causal, bet level | causal, bet level | comparison with published signs only |

Collection problems we design around:
1. **Lab:** going broke forces a stop; some spins mix several bets, so "win" is not yes/no; the money is gifted.
2. **Etheroll:** time stamps are block times and the result arrives later; some players run scripts; the record has holes; no balance is recorded.
3. **Casino sessions:** no bet types, so luck cannot be measured. We do not estimate causal effects there.

## Samples

**Etheroll (E).**
- Player = the number after `#`. Sort by time. Win chance `p = (Chance - 1) / 100`.
- Trial bets: resolved (`won` or `lost`), not sharing a time stamp with another bet by the same player, `0.02 <= p <= 0.98`.
- Next decision = the player's first later bet at a strictly later time stamp (resolved or not).
- Stop = no later bet within 30 minutes.
- Drop a trial bet if its 30-minute window runs into the end of the data or into a day with zero bets in the whole data set.

**Lab roulette (N).** All three studies, all arms.
- Trial spins: "simple" spins (every covered number pays the same), so `p = numbers covered / 37`; `0.02 <= p <= 0.98`; and the player keeps at least £0.10 even if the spin loses (`balance before - stake >= 0.10`), so stopping is always a choice.
- Win = any money returned.
- Next decision = the next spin (simple or not). Stop = no further spin.

## Outcomes (all measured on every trial bet, so nothing is conditioned on what the result caused)

1. `stop`
2. `go on and raise the stake`; `go on and lower the stake` (same stake is the rest)
3. `go on with a longer shot` (lower `p`); `go on with a safer bet` (higher `p`)

Secondary, among those who go on: log of (next stake / this stake); change in `p` in points.

## Estimator

- Effect of a win minus a loss = weighted mean after wins (weights `1/p`) minus weighted mean after losses (weights `1/(1-p)`), weights normalized within each group. In percentage points.
- 95% interval: bootstrap over players, 500 repeats.
- **Naive comparison:** the same difference without weights. **Bias = naive minus weighted**, with its own interval.
- Calibration: the weighted win rate must match mean `p`.

## Hypotheses

- **H1 (stop).** Two-sided: a win changes the chance of stopping. Primary estimate: E, all trial bets.
- **H2 (stake).** A win changes the chance of raising or lowering the stake.
- **H3 (odds).** A win changes the chance of moving to a longer shot.
- **H4 (bias).** The naive comparison differs from the weighted one. "Material" = the interval of the bias excludes 0 and the bias is at least a quarter of the weighted effect.
- **H5 (lab vs real money).** For each outcome: same sign in N and E? We call an effect "carried over" if both intervals exclude 0 with the same sign, "lab only" or "field only" if one does, and "opposite" if both exclude 0 with different signs.
- **H6 (size of the win).** In E, effects by odds: long shots (`p < 0.3`), middle, safe bets (`p > 0.7`). A long-shot win is a big win.
- **H7 (first bet).** Effect of winning the first bet on what follows.
  - E: the player's first-ever bet, if it is a trial bet, was placed on or before 2017-11-12, and not on the first day of data or the day after a zero-bet day. Outcomes over the next 30 days: any new session (a bet after a gap of 30 minutes or more); number of further bets (log of 1 + count); further stake in ETH (log of 1 + sum).
  - N: the first spin, if it is a trial spin. Outcomes: number of further spins; further stake in £; stopped right away.

## Checks fixed in advance

1. **Scripts (E):** drop players with 5 or more exact stake doublings in a row after losses; drop the top 1% of players by bets; give every player equal total weight.
2. **Result seen (E):** drop trial bets whose next bet comes less than 30 seconds later; again with 60 seconds.
3. **Placebo:** the same estimator on the **previous** decision (was the stake raised going into this bet; was this bet a longer shot than the one before). A result cannot change the past, so this should be 0.
4. **Lab arms:** control arms only; each study alone; the 2023 study with the exact chance of a net gain from its payoff table, with win = net gain.
5. **Split halves** of players (by hash of the id): same sign for H1.
6. **Two independent implementations** from this document. Agreement to 0.1 point.

## My predictions on what carries over to real play (written before the results)

1. **Stop:** I expect the lab and Etheroll to agree in sign. Real-money effect larger.
2. **Stake after a win:** I expect "raise" to be stronger with gifted money (house-money logic applies to the whole bonus).
3. **Odds:** least sure. No prediction on sign.
4. **Bias:** I expect the naive comparison to overstate "keeps playing after a loss", because safe-bet players lose rarely and stop rarely.
5. **First bet:** I expect a small or zero effect. The lab literature on early wins is weak.

## Blind forecasts by LLMs (secondary)

Before any estimate exists, fresh-context forecasters (Claude Opus, Sonnet, Haiku; no tools) forecast 14 of these estimates with 80% intervals. Scoring as in `prereg-luck-shock-2026-11-09.md`: sign accuracy where the human interval excludes 0, rank correlation, mean absolute error against a "zero everywhere" baseline, and interval coverage.

## Red team

After the results, two independent reviewers try to overturn the main finding, whichever way it comes out. Their findings go in the report.

## Known limits (stated now)

- Etheroll is a 2017 crypto site with a 1% house edge and slow rounds (median 3 minutes between bets). It is real money, not a casino floor.
- "Stop" in Etheroll is a 30-minute rule. A player who switches wallet looks like a stop.
- The lab game pays out the unspent bonus, so stopping is the money-keeping choice there.
- A win also changes the player's money. We cannot separate "I won" from "I have more" in Etheroll (no balance). In the lab the balance is known, so we report effects by balance there.
