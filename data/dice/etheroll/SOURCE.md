# Etheroll: real-money crypto dice bets (Apr–Dec 2017)

**Citation:** Meng, J., & Fu, F. (2020). Understanding gambling behaviour and risk attitudes using cryptocurrency-based casino blockchain data. *Royal Society Open Science, 7*(10), 201446. https://doi.org/10.1098/rsos.201446

- **Data:** https://github.com/Orangead/Understanding-Risk-Attitudes (`data/c1.csv`–`c4.csv`), also Zenodo 4044242.
- **License:** Zenodo lists "Other (Open)". Cite it, keep it local.
- **Downloaded:** 2026-10-12 by `./download_data.sh dice`.

## Files

| File | Bets | Dates |
|---|---|---|
| `data/c1.csv` | 3,919 | 2017-04-17 → 04-24 |
| `data/c2.csv` | 5,671 | 2017-04-29 → 05-18 |
| `data/c3.csv` | 132,826 | 2017-05-23 → 10-25 |
| `data/c4.csv` | 43,425 | 2017-10-25 → 12-12 |
| **Total** | **185,841 / 2,652 players** | |

Semicolon-separated. Columns: `Date`, `Player`, `Bet` (ETH, 0.1–133.7, median 0.3), `Chance` (chosen win probability, %), `Result` (`won` / `lost` / `unresolved` / `pending`), `Paid_ETH`, `Paid_USD`, `ID` (row id within file, newest first).

## Caveats

- **Key players on the number after `#`**, not the full `Player` string. The text before `#` (Legend, Professional, Newbie, "All in", "Play it safe", …) is a label that changes; one row has a site prefix (`microetheroll.com#5506`).
- Each file is sorted **newest first**. Re-sort by `Date` before building sequences.
- **7,155 exact duplicate rows** (same date, player, bet, chance, result). Check whether they are real repeat bets in the same second or scrape duplicates before dropping them.
- Drop `unresolved` (1,859) and `pending` (2) rows for outcome-based features.
- The paper says ~250k bets, these files have 185,841. Use the files' count.
- Very skewed: median 7 bets per player, max 5,173. Crypto population with a 0.1 ETH minimum. Cross-game comparisons are population-level only.
- **Use:** within-session risk changes after wins/losses at the bet level (each bet has a stake *and* a chosen risk level).
