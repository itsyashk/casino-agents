# Banerjee et al. eCasino session data

Session-level data from one Belgian online casino operator. It covers 4 products from Dec 2019 to Jul 2022: Mystery Arena (a dice game), European Blackjack, European Roulette and Slots. The operator's raw round-level data is proprietary and **not** released. What is released is the authors' processed **session** tables plus their R code.

| Folder | OSF | Paper | Contents |
|---|---|---|---|
| `banerjee-2026-return/` | [64q29](https://osf.io/64q29/?view_only=d266b2121b564b628e02e095425549e7) (private, view-only link) | Banerjee, Noël, Zhu & Chen (2026). *Between-session chasing via time of return in online eCasino gambling.* J. Behavioral Addictions. https://doi.org/10.1556/2006.2025.00454 (preprint 10.31234/osf.io/fa5q2_v1) | All session CSVs |
| `banerjee-2026-wager/` | [u4rdf](https://osf.io/u4rdf/?view_only=074ec8f00340455a8cea407d8ee373d0) (private, view-only link) | Banerjee, Noël & Chen (2026). *Between-session chasing via session wager and duration in online eCasino gambling.* PsyArXiv. https://doi.org/10.31234/osf.io/v26gt_v1 | Only the files that are not in 64q29: wager/duration decile cut-points, code, docs, EDA PDFs |
| `banerjee-2025-streaks/` | [nu4e6](https://osf.io/nu4e6) (public) | Banerjee, Noël & Chen (2025). *Effects of winning and losing streaks on within-session chasing in online gambling.* Int. Gambling Studies. https://doi.org/10.1080/14459795.2025.2494598 | Per-player × streak-length summary tables (no bet-level data), plus code |

**License:** OSF lists **CC BY 4.0** for all three nodes (license id 563c1cf88c5e4a3877f9e96a). Attribute the paper and the OSF project. `context/papers.md` says there is no explicit license, but the OSF API says otherwise. The two 2026 projects are still private behind view-only keys, and those keys can be revoked. Keep a copy.

**Reproduce:** run `bash data/sessions/download_sessions.sh` from the repo root (about 1.1 GB, roughly 20 min). It is idempotent and skips any file already present at the expected size. To also fetch the optional ~403 MB model-fitting splits, run `FETCH_SPLITS=1 bash data/sessions/download_sessions.sh`. `manifest.tsv` lists every downloaded file with its OSF size, sha256 and URL. `skipped_duplicates.tsv` lists the 191 OSF files that were skipped and why. All 154 files matched OSF's sha256 after download.

## Main files (banerjee-2026-return/CDA_Code/data_preprocessing/data/)

`player_id` is a study-assigned integer that restarts **per game**. The same id in two games is not the same person, so use (`game_type`, `player_id`) as the key.

| File | Rows (sessions) | Players | Notes |
|---|---|---|---|
| `blackjack/blackjack_session_df.csv` | 37,784 | 1,567 | **Analysis file.** Matches the expected 37,784 / 1,567 |
| `blackjack/session_df.csv` | 40,419 | 2,635 | Before dropping each player's first session and single-session players |
| `roulette/roulette_session_df.csv` | 60,455 | 1,900 | **Analysis file.** Matches the expected 60,455 / 1,900 |
| `roulette/session_df.csv` | 62,393 | 1,938 | Pre-filter |
| `slots/slots_session_df.csv` | 322,193 | 3,956 | **Analysis file** |
| `slots/session_df_final.csv` | 326,154 | 3,961 | Pre-filter. Equals `session_df_eda` + `session_df_cda` |
| `slots/session_df_eda.csv` / `session_df_cda.csv` | 79,817 / 246,337 | 991 / 2,970 | Exploratory/confirmatory player split. **`gaming_id` dropped**, see caveats |
| `mystery_arena/dice_game_session_df.csv` | 448,482 | 3,162 | **Analysis file** (dice, confirmatory 75% sample) |
| `mystery_arena/session_df.csv` | 451,713 | 3,231 | Pre-filter |
| `session_df_all.csv` | 880,679 | per game: 2,635 / 3,231 / 1,938 / 3,961 | All 4 pre-filter files stacked (32 cols) |
| `session_df_all_final.csv` | 868,914 | per game: 1,567 / 3,162 / 1,900 / 3,956 | Rows with NA `session_gap_hr` removed (32 cols, no `*_cat`) |
| `*/session_descriptive_df*.csv` | 1 row per player | | Per-player summaries: n_session, stake max/min/mean/median, win/loss magnitudes, win_prob, sess_RTP, total_spent |
| `return_boundaries_df.csv`, `_15min.csv` | 11 | | Decile cut-points of session_gap (mins/hours/days) used for `return_cat` |
| `../../../EDA_Code/data/session_df.csv` | 140,992 | 1,077 | Dice-game **exploratory** 25% sample (has `sess_dur2` and `holiday_label`, no `game_type`) |

Each analysis file (`*_session_df.csv`, 35 columns) has these columns: `player_id, session_id, session_order_id, session_order_id_log, sess_order_id, group_levels, addiction_score, age, gender, game_type, session_gap_min, session_gap_hr, session_stake, prev_stake, session_win, prev_sess_win, net_outcome, prev_net_outcome, outcome, prev_outcome, session_duration_min, session_duration_hr, session_dur_round_num, session_start, session_end, session_start_date, session_end_date, session_start_time, session_end_time, session_start_hour, session_weekday, session_weekend, return_cat, wager_cat, duration_cat`. The pre-filter and combined files have the first 32 of these, in a slightly different order, and do not have the three `*_cat` columns.

What the columns mean (from `code/03-processed_dataframes_blackjack.Rmd`):
- **Session definition:** a new session starts when the gap between consecutive rounds is **≥ 30 min**. As a result, `session_gap_hr` is always ≥ 0.5.
- `session_gap_min/hr` is the time from the end of the previous session to the start of this one (the "time to return").
- `session_stake` is the sum of the stakes in the session and `session_win` is the sum of the winnings. `net_outcome = session_win − session_stake`. `outcome` is win, loss or break-even. The `prev_*` columns hold the previous session's values (lag).
- `session_dur_round_num` is the number of rounds in the session. `session_duration_min/hr` is the wall-clock length of the session.
- `group_levels` is High- or Low-involvement, defined as High when the mean operator `addiction_score` is ≥ 3. `addiction_score` is the operator's internal risk score on a 0–5 scale.
- `session_order_id` is the chronological index of the session for that player. `session_order_id_log` is its log.
- `session_start_hour` is a day-part bucket: Morning, Early Day time, Late Day time or Night.
- `return_cat`, `wager_cat` and `duration_cat` are decile bins (1–10) of the gap, stake and rounds, pooled across all 4 games. The cut-points are in `return_boundaries_df.csv` and, in the wager folder, `wager_cat_df.csv` and `duration_cat_df.csv`.

## banerjee-2026-wager (u4rdf)
Every large CSV in u4rdf (session_df_all*, per-game session files, descriptive files and splits) is **byte-identical (same sha256)** to its 64q29 copy, so none of them was downloaded again. We kept only the files unique to u4rdf: `Confirmatory_Data_Analysis/data_preprocessing/data/wager_cat_df.csv` and `duration_cat_df.csv` (11 rows each, decile cut-points for session stake and rounds per session), the wager/duration R code, the documentation .docx files and two EDA PDFs.

## banerjee-2025-streaks (nu4e6)
This project has no session- or bet-level data, only per-player summary tables for the dice game (Mystery Arena). The exploratory sample has 1,077 players and the confirmatory sample 3,231, which adds up to the 4,308 in the paper. It is the same player pool as the dice files above. Files are under `code_share/{Exploratory,Confirmatory}_analysis/<analysis>/summary_data/`:
- `quit_df.csv` (`group_levels, player_id, curr_streak_len, outcome, total_count, quit_count, quit_prob_outcome, quit_prob_overall`): the probability of quitting after a win or loss streak of length k. The main confirmatory file has 18,360 rows and 3,060 players.
- `stake_change_df.csv` (`… prev_outcome, prev_streak_len, n_round, n_round_change, stake_change_prop, stake_change_size_overall, mean_stake, sum_stake, stake_change_size_overall_sd, stake_change_level_overall, stake_change_size, stake_change_level`): the stake change after a streak.
- `rt_df.csv` (`… prev_outcome, prev_streak_len, n_round, rt_mean, rt_z_mean`): the speed of play after a streak.
- `descriptives_df.csv`: one row per player with demographics, stakes, win/loss stats and rtp.
- Variants: `loss_only_analysis`, `extreme_inv_analysis` and `wealth_effect_analysis`. The wealth-effect files add `curr_money_status` / `prev_money_status`.

## Caveats
- **Identifier removed:** OSF's `slots/session_df_eda.csv`, `session_df_cda.csv`, `session_descriptive_df_eda.csv` and `session_descriptive_df_cda.csv` contain `gaming_id`, which is the operator's account UUID. The download script drops that column right after download, so the local sizes and hashes of these 4 files differ from OSF (flagged in `manifest.tsv`). No other file has gaming_id, Prolific IDs, names or emails. `player_id` is a study-assigned integer.
- **Skipped:**
  - PNG figures (results plots).
  - The `data_divided` / `data-divided` / `divided_data` model-fitting splits. These are player-partitioned subsets of the analysis files plus 7 derived `prev_netOutcome_*` scaling columns. For blackjack, the 5 splits cover 36,793 of 37,784 sessions and 1,548 of 1,567 players. They can be fetched with `FETCH_SPLITS=1`.
  - Byte-identical duplicates: `CDA_Code/time_of_return_analysis/data/*` duplicates `data_preprocessing/data/*`.
- `session_start` and `session_end` are ISO strings with a `Z` suffix. The `*_date` and `*_time` columns appear to be about 1 h later, consistent with Belgian local time. Check this before doing time-of-day work.
- `gender` is coded M/F/Unknown in the session files and Male/Female in the descriptive files. `age` is NA for 2,904 sessions (the 2 Unknown-gender players, 1 in roulette and 1 in slots).
- Slots can have `session_stake == 0` (bonus rounds). The other games have stake > 0.
- Money amounts are in operator currency units, presumably EUR. The papers do not state this explicitly here.
- `context/papers.md` gives "11,156 gamblers". The released pre-filter files have 2,635 + 3,231 + 1,938 + 3,961 = 11,765 per-game players and the analysis files 10,585. Per-game ids cannot be linked across games.
