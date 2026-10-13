# Newall et al. 2022: "When the fun stops, stop" roulette RCT (Exp 2)

**Citation:** Newall, P. W. S., Weiss-Cohen, L., Singmann, H., Walasek, L., & Ludvig, E. A. (2022). Impact of the "when the fun stops, stop" gambling message on online gambling behaviour: a randomised, online experimental study. *Lancet Public Health, 7*(5), e437–e446. https://doi.org/10.1016/S2468-2667(21)00279-6

- **Data:** https://github.com/singmann/gambling_messages_fun_stops (`e2_roulette_study/data/`). Exp 1 (football bets) is off-scope and not downloaded.
- **License:** none stated. Cite it, keep it local, don't republish.
- **Downloaded:** 2026-10-12 by `./download_data.sh roulette`.

## Files

| File | Rows | Notes |
|---|---|---|
| `data/bets_anon.csv` | 11,688 bets / 1,295 people | One row per spin |
| `data/participants_anon.csv` | 1,819 | `browser`, `window_size`, `screen_size` **removed at download** (quasi-identifiers) |
| `data/questions_anon.csv` | — | Questionnaire answers (PGSI) |
| `data/Data Fields.txt`, `data/Data Comments.txt` | — | Upstream codebook and missing-data notes |

## Columns (bets)

`ppt_id`, `bet_no`, `bet_time` (participant's local clock), `old_bonus` (balance before the spin, £), `total_amt_bet` (negative = stake, £0.10–£1.00), `win` (£ returned), `new_bonus` (balance after), `average_odds`, `total_numbers_bet` (1–37), `no_tokens` (1–10 tokens of £0.10).

## Caveats

- **Start balance £3.** Same Prolific roulette paradigm and bet schema as `newall-2022-speed-of-play`.
- **Arms (`exp_cond`):** `none` 500 / `yellow` 501 / `white` 501 (logo colour of the message). 317 rows have `exp_cond` NULL (did not reach the game).
- Participants who reached the game but never spun have no rows in `bets_anon.csv`. Count them as 0 spins (voluntary stopping at 0).
- `correct_captchas` ranges 6/10–10/10. Check the paper for the exclusion rule before reporting N.
- `Data Comments.txt`: P0181 is missing one bet, P1476 is missing questionnaire answers.
- **Use:** a second null-effect message (signature #5 hold-out). Fit on `none`, predict `yellow`/`white`.
