# Pre-registration (2026-11-09): what does a random poker loss change, beyond the chip stack?

Written **before** any of the estimates below were computed. Committed first, so the time stamp is the proof.

## Why this study

An audit of the project (5 independent reviewers, 2026-11-09) found:

1. The poker all-in experiment is our only large, clean causal asset: 195,794 all-ins whose outcome is random once the chips are in.
2. Its headline ("losers raise about 4 points more than winners") mixes two things:
   - **the outcome** (won or lost), and
   - **the chip stack** (losers have about 141 big blinds fewer; a quarter of "covered" losers are left with under 20).
   Short stacks should raise more often for purely strategic reasons. So the headline is not yet evidence of "tilt".
3. The claim "winners tighten, losers barely move" is not identified. There is no neutral group (split pots were dropped at extraction).
4. The LLM forecast claim ("each model's prior sets the sign") rests on 2 clean cells out of about 11.

## Research question

**After a random loss, does a poker player's play change beyond what the new chip stack explains? If so, does the reaction track the outcome (won or lost), the size of the pot, or the surprise?**

Why it matters: the main theories of risk taking after gains and losses disagree here.

| theory | predicts |
|---|---|
| rational stack play | no effect once the stack is held neutral |
| expectation-based reference point (people judge results against what they expected) | effect grows with surprise and pot size |
| prospect-theory break-even | effect grows with pot size, not surprise, lasts the session |
| emotional tilt | effect grows with surprise, fades fast |
| coarse win/loss coding | effect flat in size and surprise |

## Data

Saved rows only: `outputs/analysis/poker_tilt_rows_v2/*.npz`. No re-scan of the raw hands.

- Sites ABS, FTP, PS (the three that pass the calibration check).
- Heads-up all-ins before the river, both hands shown, matched amount S of at least 20 big blinds.
- **Covered players only** (`covers == 1`): they had more chips than the opponent.
- Equity trimmed to 0.05–0.95.

## Definitions (all fixed before the run-out, so none is caused by the outcome)

- `left_if_lost = stack_bb - s_bb`: chips the player keeps even if they lose.
- **Stack-neutral sample (primary):** `left_if_lost >= 100`. 100 big blinds is the usual maximum buy-in, so winner and loser both still cover a typical opponent. The chips that can actually be won or lost in the next hand are about the same.
- **Stack-shocked sample:** `left_if_lost < 100`.

## Estimator

- Chance of losing is known: `p = 1 - equity`.
- Effect = weighted mean for losers (weights `1/p`) minus weighted mean for winners (weights `1/(1-p)`), weights normalized within each group.
- 95% interval: bootstrap over players (`pid`), 500 repeats.
- Outcomes are position-adjusted as in `analysis/tilt_report.py` (`*_adj`): each hand minus the mean for that seat and table size.

## Primary outcome and hypotheses

Primary outcome: **preflop raise rate, position-adjusted, hands 1–5 after the all-in** (`pfr_adj`), in points.

- **H1 (existence).** In the stack-neutral sample the loser-minus-winner effect is above 0. We call it "meaningful" if the interval lies above +1 point, "absent" if it lies below +1 point.
- **H2 (stack share).** The effect falls as `left_if_lost` rises. Bins: under 20, 20–50, 50–100, 100 and up. We report the stack-neutral effect as a share of the all-covered effect.
- **H3 (surprise).** In the stack-neutral sample, the effect by the player's equity: under 0.4, 0.4–0.6, over 0.6. Plus a linear slope of the effect in equity. "Flat" = the interval of (favorite effect minus underdog effect) lies within ±2 points.
- **H4 (size).** In the stack-neutral sample, the effect for S of 20–50 vs 50 and up, plus a slope in log S.
- **H5 (decay).** In the stack-neutral sample, hands 1–5, 6–10, 11–20, using only players present for all 20 hands.

## Secondary outcomes

- `vpip_adj` (played the hand) and `raise_freq_adj` for H1–H5.
- Leaving: `left_now`, `gone_20`.
- Reload (descriptive): next-hand stack more than 15 big blinds above the expected stack (`stack - S` after a loss, `stack + S` after a win). Auto top-up settings exist, so this is not read as "chasing".

## Checks fixed in advance

1. **Balance:** the same estimator on hands −5 to −1 and −20 to −1 should give about 0.
2. **Difference-in-differences:** post minus pre (hands −20 to −1) as the outcome.
3. **Attrition:** share with no hand in the window, by outcome. If the gap exceeds 1 point, report Lee bounds (trim the group that stays more).
4. **Stricter threshold:** `left_if_lost >= 150`.
5. **Split halves:** player buckets 0–49 vs 50–99. The primary claim must have the same sign in both.
6. **Two independent implementations** from this document. Numbers must agree to 0.1 point.

## Blind forecasts by LLMs (secondary study)

Before any estimate exists, independent LLM forecasters (Claude Opus, Sonnet and Haiku; fresh context; no repo access) get the design and one known anchor (all covered players, S of 50 or more: +4.8 points raising, +4.2 points playing, hands 1–5). They forecast 14 new estimates with 80% intervals.

Scoring, fixed now:
- sign accuracy, on targets whose human interval excludes 0;
- rank correlation across targets;
- mean absolute error, against two simple baselines: "the anchor everywhere" and "zero everywhere";
- share of human estimates inside the 80% intervals.

Because the numbers do not exist yet, the models cannot have memorized them.

## Red team

After the results, two independent reviewers try to overturn the primary claim, whichever way it comes out. They may run any analysis on the saved rows. Their findings go in the report, including ones that hurt.

## Known limits (stated now)

- H1 is partly known: an earlier check on a similar sample (S of 50 or more, 20 hands) gave +2.1 points raising. The new parts are the weighting, the 5-hand window, the stack gradient, and H3–H5 inside the stack-neutral sample.
- No neutral group. We do **not** claim which side moves (winners or losers). That needs split pots and a re-scan of about 2 hours.
- 2009 online players. Site and stake are tangled.
- A winner's opponent busts and a loser's opponent doubles up. The stack-neutral sample does not remove this.
