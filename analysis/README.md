# analysis

Human-data analyses that produce **targets** for the agent brains. Nothing here imports from or
trains an agent: it measures what people did, so the brains can be scored against it later.

## Poker tilt natural experiment (ticket #16)

Once both players are all-in before the river, the rest of the board is random. Two players with the
same equity at that moment differ only by luck in whether they lost, so comparing **equity-matched
losers vs winners** on their next hands at the same table gives a near-causal tilt estimate.

```bash
python -m analysis.handeval                       # self-check: evaluator vs pokerkit (~5 s)
python -m analysis.poker_tilt --minutes 80        # extract shocks, 4 workers, resumable (all 15.6M hands: ~40 min)
python -m analysis.tilt_report                    # ~2 min -> outputs/analysis/poker_tilt.{md,json}
```

Needs the poker data (`./download_data.sh poker`) and numpy (pokerkit only for the self-check).

**What counts.** Heads-up showdowns where the last bet came before the river and both hands were
shown, with matched all-in amount S >= 20 BB. Chops are dropped. Duplicate hand IDs are skipped.
iPoker is never read (no stacks, opponents' cards never shown). ONG and PTY are scanned but dropped by
a **calibration check**: there the busted short stack "wins" far more often than its equity says
(ONG: 3% vs 34% expected), i.e. hands where the short stack busts are often missing. That is
selection on the outcome, so only ABS, FTP and PS (where loss rate = 1 - equity within 0.01) are used.
"Big shock" = S >= 50 BB. Equity is exact on the flop and turn and a 10k-board Monte Carlo
preflop (SE <= 0.5 pp).

**Outcomes** (the player's next <= 20 hands at that table, cut at a 30-min gap): VPIP, PFR,
bets+raises per decision, raise size (fraction of the pot), hands played, and leaving (absent from
the table's next 3 hands; absent from table hands +16..+20). Each is reported over the next 20 and
10 hands, per hand (decay), by stake, by the loser's equity (surprise) and by S (size). The previous
<= 20 hands give a balance check that should be ~0. Breakdowns use *covered* players (they had the
opponent covered, so a loss never busted them) and position-adjusted rates (`*_adj`: each hand minus
the mean for its seat and table size), because the seat rotation changes after an opponent busts.

**Is it tilt or mechanics? (ticket #37, 2026-11-04)** Covered players, next 20 hands, S >= 50 BB, position-adjusted:

| check | VPIP | PFR | raises per decision |
|---|---|---|---|
| headline, loser minus winner | +3.3 [+2.5, +4.0] | +3.7 [+3.2, +4.2] | +3.9 [+3.4, +4.3] |
| only later hands with a full table (at least as many players as the shock hand) | +2.7 | +3.2 | +3.4 |
| matched on stack size in the next hand | +1.3 [-0.3, +2.8] | +3.7 [+2.4, +5.0] | +3.1 [+2.2, +4.2] |
| within player (5,786 players who both won and lost one; player mean removed) | +1.5 [+0.9, +2.0] | +1.9 [+1.5, +2.4] | +2.2 [+1.8, +2.7] |
| placebo: bystanders at the same table (should be 0) | -0.2 | -0.2 | -0.3 |
| pre-trend: each 5-hand window before the shock (should be 0) | -0.0 to +0.8 | -0.5 to +0.7 | -0.4 to +0.6 |
| who moved: winners, after minus before | -2.1 | -1.6 | -1.8 |
| who moved: losers, after minus before | +0.6 | +1.8 | +1.8 |

1. **Raising more after a loss holds up.** It survives a full table, stack matching and a placebo of about 0, with no pre-trend. A short-handed table explains only about 15% of it.
2. **Calling more (VPIP) is mostly the shorter stack.** It drops to +1.3, with a range that includes 0, once stacks are matched. Matching on the stack after the shock is a check on the mechanism, not a clean causal estimate.
3. **About half the gap is winners tightening, half losers getting more aggressive.** Both groups were picked just after an all-in, so part of each change may be drift back to normal. The bystander row says the table itself doesn't drift.
4. **Within the same player the effect is about half as big** (PFR +1.9). These are players who get all-in often, not a random sample, and they may simply tilt less.

**Targets.** `outputs/analysis/poker_tilt.json -> results.{all,test_split}`; `test_split` uses the
same held-out players and days as `agents/poker/train.py` (crc32 bucket >= 90 or day >= 20), so a
brain is scored on players it never trained on.

## Files

| File | What |
|---|---|
| `handeval.py` | numpy 7-card evaluator + heads-up equity; `python -m analysis.handeval` checks it against pokerkit |
| `poker_tilt.py` | step 1: parse PHH HandHQ, find all-in shocks, follow both players -> `outputs/analysis/poker_tilt_rows/*.npz` |
| `tilt_report.py` | step 2: equity-matched effects + player-clustered bootstrap CIs -> `poker_tilt.md` / `.json` |

## Caveats

- **Busted losers must rebuy.** A loser who was all-in for their whole stack starts the next hand
  shorter or after a rebuy. The "covered only" table (players who covered their opponent) removes that.
- **Selection into all-ins is not random, the run-out is.** The estimate is the effect of losing
  *among players who get all-in*, not for the average hand.
- **Partial observation.** HandHQ is an observer scrape: tables can drop out, so leaving is
  censored (NaN) unless the table's next 3 (or 20) hands were recorded without a 30-min gap.
- **Same table only.** Players' other tables are not followed (player IDs are per site; the scrape
  covers a subset of tables).
- Per-site player IDs are crc32-hashed before anything is written; raw IDs never leave memory.
