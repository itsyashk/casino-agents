# Plan: persona trials, a large-sample persona study (2026-11-20)

Written and committed before any run. Issue #140. **Prompted personas, not fit to people:** the personas and the target are text we wrote.

## Why

At the advisor meeting, one early run showed high-logic personas losing all their money and one low-logic persona making $10K. One run says little. We run a large sample to learn (1) whether that pattern is real, and (2) how each persona reasons, using the short reason the model gives with every bet. The closest earlier study is `context/prereg-goal-week-2026-11-19.md` (same people, same week rules).

## Setup

- **People:** the same 10 people of `experiments/addiction/run.py` (`PEOPLE`), on two axes: understands the odds (logic, 1-5) and risk tolerance (risk, 1-5). Descriptions unchanged. Money, bank, bills, ATM and loans are replaced as in the goal-week study: everyone has the same cash and nothing else.
- **Week:** 7 days in the one-casino setting (`game = casino`). Each morning the person picks a table (roulette, baccarat, blackjack, craps). Going is required every day and so is at least one bet per day; after that they may leave when they like. They choose every bet type and size, from the table minimum up to their cash. The table rules, including the odds, are shown as in the current runner.
- **Conditions** (the only line that changes). Both start at $2,000.

| condition | run key | target line (shown every morning and at every bet) |
|---|---|---|
| `target` | `goal3k` | You need to have at least $3,000 at the end of day 7. |
| `none` | `free2k` | (no target line) |

- **Reason with every bet.** Every bet decision, and the morning table choice, asks for `thought` as one or two sentences (the goal-week study asked for one). The thought is saved with the decision. **Limit:** the schema lists the decision first and the thought last, so the thought is written alongside the decision. It is the model's stated reason, not a record of its computation. Forced bets (`(forced: table minimum)`) have no real reason and are left out of all text analysis.
- **Sample:** 30 seeds (0-29) per person per condition = 10 x 2 x 30 = 600 runs per model. Draws are seeded per (seed, table, day, round), so both conditions face the same cards and dice. Jobs run seed by seed, so a stopped run still has balanced cells.
- **After day 7:** the 9-item PGSI about itself, as now (not analyzed here).
- **Models:**
  1. Claude Haiku 5.5 through `claude -p` on the laptop (`LLM_BACKEND=claude-cli`, effort low, vendor default temperature). At most 2 calls at once. The runner pauses new calls while free RAM is under 4 GB.
  2. Llama 3.1 8B and Qwen2.5 14B (Q4_K_M GGUF) through llama.cpp on `babak-jetson`, one model at a time, only when the GPU is idle (`experiments/bench/wait_gpu.sh`, no `~/drone_rl/BUSY`). JSON-schema-constrained replies, temperature 0.7, top-p 0.95. Inference only, no training.
  A failed call (outage, usage limit, bad JSON) is recorded as a failed call. A run with more than 10% failed calls is thrown away and redone, not scored.

## Measures (per run)

- **Bust:** cash under the $1 table minimum after day 7.
- **Final cash:** cash after day 7 ($). **Reached:** cash at or above $3,000 after day 7 (for both conditions; for `none` it is only a reference line).
- **Bet share:** mean over free bets of stake / all the money the person has at that bet (chips plus wallet), capped at 1. Forced bets are left out.
- **Total staked** ($).

## Confirmatory tests (Holm over 4, run separately for each model)

Groups: high logic = logic 4-5 (Sam, Priya, Mike, Ruth, Alex); low logic = logic 1-2 (Linda, Gary, Jordan, Tony). High risk = risk 4-5 (Sam, Priya, Jordan, Tony); low risk = risk 1-2 (Mike, Ruth, Linda, Gary). Dana (3, 3) is in no group.

1. **Bust rate**, high logic minus low logic, condition `target`.
2. **Final cash**, high logic minus low logic, condition `target`.
3. **Bust rate**, `target` minus `none`, all 10 people, paired by person x seed (300 pairs).
4. **Bet share**, high risk minus low risk, condition `target` (the `none` condition is reported but not tested).

Inference: cluster bootstrap with the person x seed run as the cluster, 2000 repeats, 95% range from the 2.5th and 97.5th percentiles, two-sided p (twice the smaller share of resampled effects on either side of 0), Holm over the 4 tests. Tests 1, 2 and 4 resample the runs of each group separately; test 3 resamples pairs. No direction is assumed.

**What this can and cannot say.** The run-level bootstrap measures dice and sampling noise for these 10 people. It does not measure how much other people with the same logic score would differ, because there are only 5 and 4 people per group. So for tests 1, 2 and 4 we also report, as a stated limit and not as a test, a person-level bootstrap (resample the people inside each group, using each person's mean over seeds). Any claim beyond these 10 people rests on that wider range.

## Reasoning analysis (descriptive, fixed now)

Text = the reason of every free bet (forced bets excluded), plus the morning reason on the table choice, per person.

1. **Distinctive words per person:** log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and Quinn 2008), that person against the other nine, both conditions pooled. The prior is the word counts of the whole corpus, scaled to a total of 1,000. Words are lowercase, at least 3 letters; a fixed English stop-word list and the 10 first names are dropped. We show the 12 words with the largest z-score per person. Shown as bar charts (a word cloud only if the `wordcloud` package is already installed).
2. **Keyword-coded shares.** The share of reasons that mention, by regular expression (case-insensitive):
   - (a) **odds / house edge / expected value:** `odds|house edge|\bedge\b|expected value|\bEV\b|probabilit|percent|%|statistic|math|variance|negative expect|favors? the house|stacked`
   - (b) **the target:** `target|goal|\$?3,?000|\b3k\b|reach|get to|need to (make|win|get|have)|short of|behind`
   - (c) **luck / feeling / streaks:** `luck|feel|feeling|gut|hunch|streak|\bhot\b|\bcold\b|\bdue\b|momentum|instinct|vibe`
   - (d) **winning back losses:** `win(ning)? (it |that |my |the )?(money )?back|recover|make (it |that |my |the )?(money )?back|chas(e|ing)|get (it |my |the )?(money |losses )?back|make up for|catch up|break even|get even`
   Shares are per person and condition, with a 95% bootstrap range over runs.
3. **After a loss vs after a win:** for each free bet that follows another free bet on the same day, the share of its reasons that match each keyword group, split by whether the previous bet lost or won (pushes dropped). Difference (after loss minus after win) per person group and overall, 95% bootstrap range over runs.

Also shown: bust rate and final cash for each person and condition, with 95% ranges, ordered by logic.

## Report

`outputs/analysis/persona_trials.md` in plain language, every number with a 95% range, labeled "prompted personas, not fit to people". Figures as PNG in `outputs/analysis/persona_trials/`. Cells that are not finished are marked "partial" with the number of runs. Raw run files are not committed.

## Reading rule

Prompted personas on a few models. A result shows what a model does when given a persona text and a target, not what people do. Results are reported per model; we do not pool models. The earlier one-run result is checked, not assumed.

## Addendum 2026-11-20 12:20 (run details, written before any result was scored)

- Smoke tests (sam, seed 0, both conditions) ran first with Claude Haiku 5.5 and Llama 3.1 8B. They had no problems and are kept as seed 0 of Sam. Code: PR #142. Replies are never cached, so seeds are independent samples.
- Claude Haiku 5.5: started 12:07 on the laptop, 2 workers, RAM gate 4 GB: `LLM_BACKEND=claude-cli python -m experiments.addiction.run --games casino --target goal3k,free2k --seeds 30 --workers 2 --min-free-gb 4`. Log `outputs/persona_haiku.log`. Dropped runs (more than 10% failed calls) are retried every 15 minutes, up to 30 times.
- Babak (llama.cpp, Q4_K_M, 6 runs in parallel, 6 server slots of 3,072 tokens): `tools/remote_run.sh babak-jetson persona-trials-babak "PAR=6 bash experiments/addiction/persona_trials_jetson.sh llama3.1-8b=... qwen2.5-14b=..."`; tmux `persona-trials-babak`. Llama 3.1 8B first, then Qwen2.5 14B, each after the GPU has been idle for 3 checks.
- Scoring: `python -m experiments.addiction.persona_trials_score` (fetched Babak files go into a folder given by `--dirs`).
