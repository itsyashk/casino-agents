# Newall et al. 2022: speed-of-play limit, online roulette RCT

## Citation

Newall, P. W. S., Weiss-Cohen, L., Singmann, H., Boyce, W. P., Walasek, L., & Rockloff, M. J. (2022).
A speed-of-play limit reduces gambling expenditure in an online roulette game.
*Addictive Behaviors*, 127, 107229. https://doi.org/10.1016/j.addbeh.2021.107229

- Data + code: https://github.com/singmann/roulette_timing (branch `master`)
- Downloaded: 2026-10-12, raw files from `master` via raw.githubusercontent.com

## License

The GitHub repo has **no LICENSE file** (the GitHub API reports `license: null`). Default copyright applies.
The authors published the data openly alongside the paper for reproducibility. Treat it as
"public for research use, cite the paper". Don't relicense or redistribute it as if it were our own data.

## What was downloaded

Only the data and the upstream README. Not downloaded: the knitted HTML (~12 MB), the `figures/` PNGs and
`model_fits/*.rda` (brms MCMC chains, ~125 MB). Those are the bulk of the ~270 MB repo and hold no raw data.

| File | Size (bytes) | Data rows | Unique `ppt_id` |
|---|---|---|---|
| `data/bets_anon.csv` | 211,374 | 4,692 | 812 |
| `data/participants_anon.csv` | 370,651 | 1,186 | 1,186 |
| `data/questions_anon.csv` | 89,477 | 1,002 | 1,002 |
| `README_upstream.md` | 1,808 | n/a | n/a |

## Verification against the paper

- Analysis sample = `participants_anon.csv` filtered to `progress == "outro"` and `exp_cond != "NULL"`
  (this is the upstream `bayesian_analysis.Rmd` filter). It gives **1,002 participants: 500 `normal` / 502 `delay`**,
  which matches the paper.
- The same 1,002 IDs appear in `questions_anon.csv`. Every questions ID is in participants.
- `bets_anon.csv`: 4,688 of the 4,692 rows belong to the analysis sample (810 bettors). The other 4 rows
  come from 2 participants outside the analysis sample. 192 analysis participants never bet (`bet_count == 0`).
- Row count per participant in bets equals `participants.bet_count` for every bettor (0 mismatches).
  Also `max(bet_no) == n rows` per participant, so there are no gaps.
- Bookkeeping holds for every row: `new_bonus == old_bonus + total_amt_bet + win`. Every participant's first bet has `old_bonus == 4`.
- Fieldwork was 24–25 Feb 2021. Analysis sample ages are 18–77. Sex: 661 Male / 340 Female / 1 blank.

## Privacy check

- IDs are anonymised (`P0001`-style). A regex scan for Prolific-style 24-hex IDs, `@` and "prolific" found
  **0 hits** in all three files. No files were deleted, because none contained personal identifiers.
- Quasi-identifiers remain in `participants_anon.csv`: full browser user-agent string, window/screen size,
  time-zone string (localised, so it reveals OS language), age, sex and timestamps. These come from the authors'
  public release, but don't join them to other data or publish them in derived outputs.

## Columns

### `bets_anon.csv`: one row per roulette spin a participant bet on
| Column | Meaning |
|---|---|
| `ppt_id` | Anonymised participant ID (`P####`) |
| `bet_no` | Spin index within participant (1..n) |
| `bet_time` | Wall-clock time of the bet, `HH:MM:SS` (no date). Upstream computes inter-bet time as the diff from the previous bet, starting from bet 2 |
| `old_bonus` | Balance before the spin (£). Starts at 4 |
| `total_amt_bet` | Total stake on the spin, **negative** (−0.1 to −2.0, steps of 0.1) |
| `win` | Amount returned by the spin (0 if lost) |
| `new_bonus` | Balance after the spin = old_bonus + total_amt_bet + win |
| `average_odds` | Average odds across the chips placed on the spin |
| `total_numbers_bet` | How many of the 37 roulette numbers the bet covered |
| `no_tokens` | Number of chips/tokens placed |

### `participants_anon.csv`: one row per person who started (including captcha failures)
| Column | Meaning |
|---|---|
| `ppt_id` | Anonymised ID |
| `progress` | Last stage reached: `outro` (finished), `questions`, `game` |
| `start_date`, `time_zone` | Browser-reported date / time-zone string |
| `start_time`, `consent_time`, `captchas_time`, `instructions_time`, `roulette_time`, `questions_time` | Time each stage was reached (`HH:MM:SS`). Blank if the stage wasn't reached |
| `check_consent` | Always `true` |
| `correct_captchas` | Captcha score, e.g. `7/10` |
| `exp_cond` | `normal` (control), `delay` (slowed: at most 1 spin per 60 s), `NULL` (failed captchas, never randomised) |
| `bonus` | Final payout/balance (£) |
| `bet_count` | Number of spins bet on |
| `browser`, `window_size`, `screen_size` | User agent and display dimensions |
| `age`, `Sex` | Demographics |

### `questions_anon.csv`: one row per analysed participant
| Column | Meaning |
|---|---|
| `ppt_id` | Anonymised ID |
| `PGSI.Afford`, `PGSI.Excitement`, `PGSI.WinBack`, `PGSI.Borrowed`, `PGSI.Problem`, `PGSI.Health`, `PGSI.Criticised`, `PGSI.Financial`, `PGSI.Guilty` | The 9 Problem Gambling Severity Index items. Text values `Never`/`Sometimes`/`MostTime`/`Always` code to 0/1/2/3. The upstream total `pgsi` is their sum (0–27) |

## Cleaning caveats

- **Use the upstream filter** (`progress == "outro" & exp_cond != "NULL"`) to get N = 1,002. The raw participants
  file has 1,186 rows, 182 of them `NULL` (failed captcha).
- Drop the 4 bet rows from the 2 participants outside the analysis sample.
- Participants with 0 bets don't appear in `bets_anon.csv`. Left-join and fill amount/wins with 0.
- `total_amt_bet` is negative. Use `abs()` for the amount wagered.
- The upstream outcome "proportion bet" is `sum(abs(total_amt_bet)) / (3 + sum(win))`, capped at 1. The
  denominator uses 3, even though the starting balance in the bets file is 4. Mirror this if you're reproducing the paper.
- `bet_time` has no date. Inter-bet times are only valid within participant and order. Some gaps exceed 300 s
  (mostly in `delay`).
- Note for `context/papers.md`: PGSI is in `questions_anon.csv`, **not** `participants_anon.csv`.
