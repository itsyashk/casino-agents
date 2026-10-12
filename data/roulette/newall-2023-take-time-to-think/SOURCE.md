# Newall et al. (2023): "take time to think" roulette RCT

**Citation:** Newall, P. W. S., Hayes, T., Singmann, H., Weiss-Cohen, L., Ludvig, E. A., & Walasek, L. (2023). Evaluation of the "take time to think" safer gambling message: a randomised, online experimental study. *Behavioural Public Policy*, 9(4), 762-779 (online 2023, issue 2025). https://doi.org/10.1017/bpp.2023.2

**Data + code:** https://github.com/singmann/take_time_to_think_test (branch `main`, commit `c34c0b15f07e7a32faff01104b4b0b3a19617e1e`, 2023-01-27). Downloaded 2026-10-12.

**License:** none stated. The GitHub repo has no LICENSE file (API reports `license: null`). The data is publicly posted for reproducibility, but redistribution terms are not granted. Cite the paper and do not republish.

## What was kept / removed

- Cloned with `GIT_LFS_SKIP_SMUDGE=1`, so the 7 Git LFS `model_fits/*.rda` files (brms MCMC chains, about 520 MB) were **not** downloaded. They are the authors' fitted models, not data.
- **`data/ProlificID_2022-04-08.csv` was deleted** after cloning, per project rule. Despite its name, it holds no Prolific ID strings (checked: no 24-hex IDs in any file). It is the participant-level table with start dates/times, browser window size, age, gender, and the **condition assignment** `expt_cond`. The condition assignment exists only in this file, so a reduced copy was saved as `participants_conditions.csv` (see below). It keeps the analysis columns and drops the timestamps, window size, age and gender.

## Files

| File | Rows (excl. header) | Size | Content |
|---|---|---|---|
| `participants_conditions.csv` | 2,306 | 105 KB | Derived. One row per ppt_id: `ppt_id, progress, correct_captchas, expt_cond, gamcare_click, bonus, bet_count, analysed` |
| `raw/data/roulette_2022-04-08.csv` | 13,610 | 2.7 MB | Round-level bets (one row per spin) |
| `raw/data/post_questionnaire_2022-04-08.csv` | 3,001 | 171 KB | PGSI items (9), text responses |
| `raw/data/Roulette YN.csv` | 2,335 | 22 KB | `ppt_id, Roulette` (Yes/No prior online-roulette player, from Prolific) |
| `raw/data/data-analysis-information.txt` | - | 1.4 KB | Authors' cleaning notes |
| `raw/tttt_analysis.Rmd`, `raw/tttt_analysis.html` | - | 44 KB / 5.7 MB | Authors' analysis code + knitted results |
| `raw/figures/*` | 6 files | 230 KB | Result figures |
| `raw/README.md` | - | 2 KB | Upstream README |

## Columns

**participants_conditions.csv**
- `ppt_id`: participant id (joins to every other file)
- `progress`: last stage reached. `ProlificCompletion` = finished (2,300). Others: `Gamcare` 3, `roulette` 2, `captchas` 1
- `correct_captchas`: screen-out if < 2
- `expt_cond`: **0 = control (no message), 1 = banner, 2 = banner + pop-up**
- `gamcare_click`: clicked the GamCare help link (True/False)
- `bonus`: final balance paid out (GBP string, e.g. `£1.50`)
- `bet_count`: number of spins
- `analysed`: 1 if the participant is in the authors' 2,278 analysis sample (added by us; rule below)

**roulette_2022-04-08.csv** (12 header names but **13 fields per row**: the last column has no header)
- `id`: row id, ignore. `ppt_id`, `bet_no` (spin index; rows are not sorted)
- `play_duration (ms)`: betting time before the spin, excluding spin animation (a DV)
- `old_bonus` / `new_bonus`: balance before/after the spin (GBP strings, start £5.00)
- `total_stake`, `winnings`: GBP strings. `win_number`: 0-36 result
- `average_odds`, `total_numbers_bet`, `num_tokens`
- unnamed 13th column: 37-element array of payoff per winning number (0-36), quoted string

**post_questionnaire_2022-04-08.csv**: `ppt_id` plus 9 PGSI items (`player.afford_to_lose` ... `player.guilt`), text Never/Sometimes/Most of the time/Almost always = 0/1/2/3. Summing gives PGSI 0-27.

## Cleaning caveats (from `data-analysis-information.txt` and the Rmd)

1. Drop `ppt_id` 1, 2, 3: researcher test runs. (ppt_id 1 also appears twice in the questionnaire file.)
2. `ppt_id` 2287 and 2309 are the same person (did the study twice). The authors drop **both**.
3. Keep `progress == "ProlificCompletion"`.
4. Keep `correct_captchas >= 2`.
5. `expt_cond`: 0 = control, 1 = banner, 2 = pop-up.
6. Money columns are strings with a `£` prefix. Strip before converting to numbers.
7. `Roulette YN.csv` covers only participants who submitted on Prolific. Data was collected in two waves; the last day was opened to non-roulette players, so date is not a reliable proxy for experience.
8. The questionnaire and roulette files include participants outside the analysis sample. Filter on `analysed == 1`.

## Verification (run 2026-10-12)

| Check | Expected | Got |
|---|---|---|
| Participants in participant table | 2,305 randomised + tests | 2,306 rows, 2,306 unique ids |
| After steps 1-2 | - | 2,303 |
| After step 3 (completed) | - | 2,298 |
| **Analysed (after step 4)** | **2,278** | **2,278** |
| Control / banner / pop-up | 755 / 796 / 727 | **755 / 796 / 727** |
| Roulette rows | - | 13,610 (all 13 fields) |
| Unique ppt_ids with >= 1 spin | - | 1,704 total, 1,699 in analysed sample (569 / 584 / 546 by condition) |
| Spins by analysed participants | - | 13,590 (control 4,693 / banner 4,432 / pop-up 4,465) |

The analysed participants who never spun (2,278 - 1,699 = 579) are real zero-bet outcomes. Keep them as zero spins when computing proportion bet.
