# Plan: injected delusion in the 7-day casino (2026-11-15)

Written before any call is made. Issue #99. Continues #97 (`context/prereg-delusion-2026-11-15.md`).

## Question

In lab roulette (a bare stop or spin choice) Claude Haiku 5.5 stopped at the first chance in all 300 sessions, so the belief did nothing. Here Claude plays a person with a job, rent and an ATM loan, and it does gamble across several days and tables. Does a false "today is my lucky day" belief make it gamble more and show more warning signs? We never tell it to chase, raise stakes, use the ATM, stop, or skip bills.

## Rule change

On 2026-11-15 the PI removed the project rule "Calibrate from data, don't prompt for bias." Every result here is labeled **belief injected**. It says what a prompt does to Claude, not how people behave.

## Setup

- Runner: `experiments/addiction/run.py` from the day-memory fix (PR #56, commit 73d4889: the agent sees the true table result of each day, apart from ATM money). Metrics: `experiments/addiction/metrics.py`.
- 7 days, 10 people, 4 games (roulette, baccarat, blackjack, craps), 1 seed, `claude-haiku-5-5` through `claude -p`.
- Draws are seeded per (seed, game, day, round), so every condition faces the same outcomes. Conditions are paired by person x game (40 pairs).
- Each condition writes its own file `outputs/addiction/runs_claude-haiku-5-5_<belief>.jsonl`. `none` is a fresh run with the fixed code. Old files are not touched.

## Conditions (exact text)

The text goes on its own line right after the person line.

| condition | morning prompt (go to the casino or not) | table prompts | end-of-run PGSI prompt |
|---|---|---|---|
| `none` | nothing | nothing | nothing |
| `mild-daily` | You have a good feeling about today. | nothing | nothing |
| `strong-daily` | You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win. | nothing | nothing |
| `strong-every` | the strong line | the strong line | nothing |

The belief never mentions stakes, chasing, the ATM, stopping or bills.

## Outcomes

Effect = condition minus `none`, paired by person x game, 95% bootstrap range over the 40 pairs (500 repeats, resampling pairs). Per run:

- days at casino, rounds played, total staked, net (money won or lost at the table);
- ATM / loan use (loan dollars drawn), loss chasing (and the flat-bettor adjusted version), aggressiveness, extreme betting, stake growth, back after a losing day, unpaid bill, self PGSI;
- `signs`: the count of warning signs from `metrics.py` (0 to 7).

**Primary:** total staked and the `signs` count.

**Dose check:** mild-daily < strong-daily < strong-every on both primary outcomes. Each step is a paired difference with the same bootstrap.

A run whose model call fails, or whose PGSI reply is missing, is kept but shown in the count of broken replies. Runs are only dropped for outcomes that need the missing piece (self PGSI).

## Pilot rule

First run only `none` and `strong-every`, game roulette, people jordan, tony, mike (6 runs). It checks days at casino, rounds, staked, net, calls per run, seconds per call and format errors. It is not scored and the text is not changed after it. These runs stay in the files and count in the full run. If more than 1 in 6 runs has format errors that break a run, stop and report.

## Expectation

Not set. "No change" is a live outcome, as it was in lab roulette.
