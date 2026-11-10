# Addiction-Marker Data Search: Everything Except Academic Archives

> Searched 2026-11-10. Web search and page reads only. Nothing downloaded except a 600-byte header peek of one file.
> Already in `papers.md` / `more-data.md` and not repeated: Banerjee session CSVs (has `addiction_score`), Newall roulette sets (PGSI), Palmer near-miss (PGSI), Etheroll (Meng and Fu), Bustabit, Transparency Project.
> Status words: VERIFIED = I opened the real data page or API today. NOT VERIFIED = could not open it.

## Short answer

Nothing clean exists. No public file has **every bet** plus a **clinical addiction label** per player.
The best open option is a **SatoshiDice Bitcoin dice** file with a **behavior-based risk label** (not clinical).
The best clinical label at bet level is the Banerjee file we already have (session level, not bet level).

## Candidates

| # | Name | Link | Label | Players (labelled) | Resolution | Games | Win/loss per bet | Access / licence | Size |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SatoshiDice bets (Sandor and Bako) | https://zenodo.org/records/5600259 (VERIFIED, API listed 5 files) | **Behavior-based, not clinical.** Trimmed k-means, 2 clusters on first 10 days. "Intensive" cluster = proxy for problem gambling. No outside check that they are problem gamblers (authors say so) | 1,002 / 2,114 / 3,405 / 3,432 / 1,400 per 21-day sample. 14 to 35% pass the retention filter. 6 to 17% are in the intensive cluster (paper tables) | **Every bet** (timestamp, stake, payout, odds, status, player ID) | Bitcoin dice, player picks the odds. Not a house game like roulette | **Yes** (`status` = win or loss; header checked) | Free download. **CC BY 4.0** | 90 MB, 5 CSV files (~120k to 330k bets each; 87k to 329k in paper) |
| 1b | Label code for #1 | https://github.com/sampaat/problem_gambler_prediction (VERIFIED) | Same as above (R code, H2O autoML) | Same | n/a | n/a | n/a | Licence not stated in README | Small |
| 2 | Scholten, Zendle and Walker 2020, Ethereum dice (dice2.win, etheroll, fck.com) | https://osf.io/8bfyj/ (VERIFIED, API lists 7 raw CSVs + measures table + notebook) | **No problem-gambling label.** Only "top 5% by money wagered" (n = 518) | 24,234 addresses raw. 10,357 players after cleaning. 2.23M bets raw | Bet level, but **no reliable ordering**. Paper says loss-chasing analysis was not possible | Dice, coin flip | Only by matching bet to payout. Not stated in files I read | Public OSF project. Licence NOT VERIFIED | ~740 MB (7 x ~105 MB) + 3.5 MB measures |
| 3 | Aggregated payment records, UNLV (Mendeley 6xtgb5cx3z) | https://data.mendeley.com/datasets/6xtgb5cx3z (VERIFIED) | **None.** The page has no harm label | 2,286 casino + 5,580 sports customers | **One row per customer** (16 columns). Payments, not bets | Online casino, sports | No | Free. **CC BY 4.0** | Not stated |
| 4 | Cholewick and Bennett 2025, simulated slot task | https://real.mtak.hu/221838 (VERIFIED page; DOI 10.1556/2006.2025.00003) | **PGSI** per person | 100 (Prolific) | Trial level in the study (choice + emotion rating) | 2 simulated slot machines | Outcomes shown | **No open data link found.** NOT VERIFIED whether the supplement holds data | n/a |
| 5 | Clark lab datasets at UBC Open Collections (slot machine studies, e.g. Ferrari habit study, n = 60) | https://open.library.ubc.ca/collections/researchdata/items/1.0385130 and others | Unknown | Unknown | Unknown | Real and simulated slots | Unknown | Search snippets say CC BY-NC 4.0 for some | **NOT VERIFIED.** UBC blocked my reads ("unusual activity"). Open in a browser and check for PGSI and trial files |
| 6 | Kaggle: Aviator Casino Dataset (waruingugi) | https://www.kaggle.com/datasets/waruingugi/aviator-casino-dataset | None seen | Not per player | Round payouts over 30 days | Crash game | n/a | NOT VERIFIED (page text did not render) | NOT VERIFIED |
| 7 | Kaggle: Casino Gaming Data (willianoliveiragibin) | https://www.kaggle.com/datasets/willianoliveiragibin/casino-gaming-data | None seen | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED |
| 8 | Kaggle: Online Casino Games Dataset 1.2M | https://www.kaggle.com/datasets/igormerlinicomposer/online-casino-games-dataset-1-2m-records | None | n/a | Game records (RTP, provider) | Many | n/a | PRO listing | **Looks synthetic.** Skip |
| 9 | Hugging Face `slreport/slot-database` | https://huggingface.co/datasets/slreport/slot-database | None | 0 players | 5,669 slot game specs (RTP, volatility) | Slots | n/a | CC BY 4.0 | Small. Game rules only, no behavior |
| 10 | Who is Gambling? (Ethereum gambling addresses) | https://github.com/AwesomeHuang/Bitcoin-Gambling-Dataset (VERIFIED) | Labels "gambling related" vs not, **for contracts and addresses, not harm** | Counts not stated | **No bets** | n/a | No | No licence stated | Two CSVs |

## Leads that ended without open data

- **Massachusetts Gaming Commission.** The research page lists a **request form** for anonymized casino player-card data and for grant datasets. It lists no public download and no PlayMyWay file (VERIFIED: https://massgaming.com/about/research-agenda/). Terms, fees and eligibility are not on the page. Worth one email, but not "this week".
- **Swedish, Norwegian, Danish operators (Svenska Spel, Playscan, Norsk Tipping).** Papers use their account data (Andersson et al. 2025: 4.5 years of data, low-risk vs higher-risk labels; Norsk Tipping: 2% random draw). No public release found. Norwegian regulator open data is aggregate reports only.
- **BC PlayNow (Zhang, Clark).** Under NDA. Code only.
- **UK Gambling Commission.** Only an FOI record where a researcher asked for individual-level online data. Not a release.
- **GAMSTOP, Spelpaus.** Nothing public found.
- **Patent data** (2,431 customers labelled by a psychologist as No / Observe / Possible problem gambling): described in a US patent. No data released.
- **Other on-chain sites.** Primedice, Stake and similar run on private servers, so no public bet history exists. dice2win and SatoshiDice are the public-ledger cases. A Medium post analyzes dice2win but I found no dataset.
- **Lab tasks with problem gamblers (IGT, Cambridge Gambling Task, two-step, reversal learning).** Many papers, but I found no open trial-level file with a gambler group. The only open IGT set is Steingroever (healthy people, already in `more-data.md`).
- **Loot box and daily fantasy.** Open loot-box **surveys** with PGSI exist (UK review pooled six; a Spanish data note). Survey only, no per-bet behavior. A 2025 DFS and sports study used operator records. No public release found.
- **arXiv 2511.21658** argues the field needs a benchmark for risk detection. It has no data. It supports the point that none exists.

## Flags

- **Consent.** Blockchain data (#1, #2) is public, but the wallet owners did not agree to research. IDs are numbers, not names. Hash or keep them out of outputs, as in our rules.
- **Label risk (#1).** The label is "plays a lot, often, with wide odds and high stakes". That is the behavior we want an agent to copy, so using it as proof of "addicted" is circular. Say this in any write-up.
- **Population.** 2012 to 2013 Bitcoin users, a dice game. Not a casino floor.
- **Mismatch in #2.** The paper gives n = 23,365 in one place and 10,357 in another.

## Ranking: best yardstick for "addicted" play at bet or day level, obtainable this week

1. **SatoshiDice (Zenodo 5600259) + the authors' label code.** Free, CC BY 4.0, every bet, win or loss recorded, five separate periods (train on some, hold out others). Weakness: behavior-based label, one dice game. Use it as a **behavioral yardstick** (high-intensity vs normal players), not as a clinical one. About 1 hour to load and rebuild the label.
2. **Banerjee session CSVs (already held), using `addiction_score`.** The only clinical-style score per player found. Session level, not bet level. Pair with #1: #1 gives bet-level shape, this gives the label meaning.
3. **Scholten OSF dice set (osf.io/8bfyj).** Largest (10k players), but no harm label and no order, so only "top 5% by spend" is possible. Backup only.

Nothing found fits "every bet + clinical label + house game". Closing that gap needs a data-access request (Massachusetts player card data, or an operator such as Svenska Spel) and will take weeks.
