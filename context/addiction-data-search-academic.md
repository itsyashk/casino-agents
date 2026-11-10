# Human data with a gambling-problem label: academic search

> Searched 2026-11-10. Web search and page reading only. No dataset was downloaded. I did save five Transparency Project codebook PDFs (documentation, not data) to a scratch folder to read them.
> Not repeated here (already in `papers.md` / `more-data.md`): PHH, Banerjee OSF, Newall RCTs, Palmer, Etheroll, Bustabit, choices13k.
> VERIFIED = I opened the data page or codebook. NOT VERIFIED = only a paper or a search snippet.

## Short answer

1. **Nothing free has labelled players with every bet.** Every open set with a risk label is **daily totals** per player (per game group). No open set has bet-by-bet play plus a label.
2. **The best match is the Transparency Project "RG case vs control" bwin data.** It is daily totals, it covers casino-type games, it records money lost each day, and about half the players triggered a responsible gambling (RG) alert. It downloads directly. The site says to get local IRB (ethics board) sign-off first.
3. **Operator data with bet-level play and a PGSI score exists** (Auer/Griffiths, Murch/Clark, Deng/Clark). All of it is closed (NDA or "commercially sensitive").

## Candidates

All rows below are from the Transparency Project (thetransparencyproject.org) unless stated. Download page: http://www.thetransparencyproject.org/download_index.php (loads today; the https version gives an SSL error in some tools, use http). Files are plain links, no login. Terms are the same for all rows, see "Access terms" below.

| # | Name (paper) | Label | Players | Resolution | Games | Win or loss recorded? | Size (checked with HTTP headers) |
|---|---|---|---|---|---|---|---|
| 1 | **bwin "RG triggers" data** (Gray, LaPlante & Shaffer 2012, *Psych Addict Behav*) VERIFIED via codebook `CodeBook_for Gray_LaPlante_PAB_2012.pdf` | Operator RG event: 2,068 players triggered one (Nov 2008 to Nov 2009) vs 2,066 controls matched on first-deposit day. Raw set III lists each player's RG event type and the staff response | 4,134 players, **all labelled**. 4,113 have daily play | **Daily totals per player per product**, whole betting history (981,782 rows) | Sportsbook fixed odds, live-action sports, casino (Boss Media, Chartwell), poker, other games (product IDs 1 to 15) | **Yes**: turnover (stake), hold (money lost; negative = won), number of bets, per day per product | Daily file 31.4 MB; RG details 72 KB; demographics 222 KB |
| 2 | **bwin cross-game markers** (Braverman, LaPlante, Nelson & Shaffer 2013, *Psych Addict Behav*) VERIFIED via codebook | Same 2,068 RG cases and controls as #1 (same raw files, same size). Adds first-31-day indices and a train/validation split | 4,056 in the analytic file | Daily totals, same as #1 | Splits casino-type (5 products), poker (5), sports (2), other (12) | Yes (same file) | Same raw files as #1 |
| 3 | **bwin account closers** (Braverman & Shaffer 2012, *Eur J Public Health*, "How do gamblers start gambling") VERIFIED via codebook `LiveMonthCodebook20211207.pdf` | **Reason the account was closed**: 1 unhappy with service, 2 not interested, **3 gambling-related problems** (`Sereason`). Only for the 530 who closed 30 or more days after opening | 530 labelled closers inside a cohort of 21,996 live-action bettors. Other players have no reason | Daily totals (`LiveMonthLiveAction.csv`: UserID, date, bets, stake, winnings) | **Live-action sports only**, not casino | Yes (stake and winnings per day) | `LiveMonthLiveAction.csv` 26.7 MB; roster 22 KB |
| 3b | Same paper, older packaging ("HighRisk": `AnalyticDataSet_HighRisk.txt`) VERIFIED link | Same closure reason | 530 | Daily totals, live action, first month | Sports | Yes | Analytic file 108 KB; daily file 154 KB. The older codebook (`Codebook_forHighRisk1.pdf`) says the daily file has 5,161 rows, so it is a thin slice |
| 4 | **bwin Virtual Casino 2005 to 07** (LaBrie et al. 2008) VERIFIED via codebook | **No risk label.** Only deposits, withdrawals and daily totals. Useful as an unlabelled base-rate sample | 4,222 casino players | Daily totals | Casino games pooled, no game split | Yes | Analytic zip 148 KB; daily zip 1.0 MB |
| 5 | **Entain poker "Second Session"** (Tom et al. 2022) VERIFIED page | **No risk label.** Demographics, deposits, withdrawals, cash-game and tournament days | Cohort that opened accounts Feb 2015 (N not read) | Daily totals | Poker | Yes | Not read |
| 6 | **DraftKings fantasy sports** (Nelson et al. 2019; Tom et al. 2019) VERIFIED page | No gambling-problem label found on the page. Risk score is built from contest entry fees (NOT VERIFIED beyond that) | 10,385 and 11,130 players | Contest-level or player-level (NOT VERIFIED) | Fantasy sports | NOT VERIFIED | Not read |
| 7 | **Auer & Griffiths binge-gambling OSF** (osf.io/4ub25) VERIFIED | Paper uses self-exclusion, net loss and a Playscan risk status as checks | Paper: account data on 3 platforms | **OSF holds one Jupyter notebook only (116 KB), no data.** Public, no licence | Online casino | n/a | Not usable |
| 8 | **Auer/Griffiths and Murch/Clark PGSI prediction** (J Gambling Studies 2022, PMC10397135) VERIFIED page | PGSI 8 or more (26% of 945 players) | 1,287 answered the PGSI, 945 kept | Every bet, win, deposit and withdrawal | Online casino | Yes | **Closed.** Data statement: "commercially sensitive and are not publicly available" |
| 9 | **Deng, Lesch, Clark; Zhang et al. (PlayNow, BCLC)** | Account closure and risk scores | About 2,000 to 15,544 players | Every bet | Roulette, blackjack, slots | Yes | **Closed (NDA)**. Only analysis code is on OSF (already in `papers.md`) |
| 10 | **Zendle & Newall 2024 (*Addiction*) open-banking data** | PGSI, plus bank-record gambling spend | 424 UK people | Transactions | All gambling, not by game | Net spend | OSF osf.io/m43y7 holds a **simulated** copy only. Real data not public |
| 11 | **UK Gambling Commission "Risk algorithms data"** (page loads; file `Risk_algorithms_data.xlsx`) VERIFIED page | Operator risk category (none, low, medium, high) from algorithms | 7 operators; snapshot April 2021 | **Aggregated counts.** Not player-level (inferred from the 33.6 kB size; I did not open the file) | Mostly slots | No | 33.6 kB. Page does not state a licence |
| 12 | **Arxiv 2511.21658 benchmark paper** VERIFIED | Describes bwin closure-reason labels (= #3) and a "Matrix casino" set | 5,465 players | Session rows | Casino | n/a | The Matrix set is a **hypothetical example with a placeholder DOI**. It does not exist as a download |
| 13 | betttr "gambling harm open data" (Zenodo/GitHub) VERIFIED | Jurisdiction and policy tables only | none | none | none | none | CC BY 4.0, but **not player data**. Ignore |
| 14 | Percy, Dragicevic et al. (self-excluders, 347 vs 871; GTECH G2), Haeusler 2016 (2,696 bwin players), Catania & Griffiths 2021 (7,732 closure-option users), Kairouz, Finkenwirth, Ukhov | Self-exclusion or PGSI | Various | Mixed | Various | Mixed | **No public data found.** NOT VERIFIED whether any is on request. Search found only operator-supplied data |

### Access terms (Transparency Project, VERIFIED on its Safety and FAQ pages)
- Files download with one click. No account is needed.
- The Safety page says all sets are "limited datasets". Users must get permission from their **local IRB** (ethics board) for secondary analysis and complete a data-use certification. People without a board can email info@thetransparencyproject.org.
- Footer says "All Rights Reserved". No open licence. Do not republish the files. Cite the project and the original paper.
- Player IDs are bwin numbers. Keep them out of git and out of outputs, per our rules.

## Top 3 for a bet-level or day-level "addicted play" yardstick

Nothing found has bet-level data with a label, so these are **day-level**.

1. **bwin RG cases vs controls (#1, with #2's first-31-day indices).** Best fit: 2,068 flagged players, casino-type games split out, daily stake, loss and bet count, whole history. It can test day-to-day loss chasing, stake growth and bets per day against flagged players. Obtainable this week if the IRB sign-off is quick. Caveats: 2008 to 2009 data. RG flag is not a diagnosis. The flag covers many events (limit changes, closure for problem gambling, complaints, a minor). Casino days are mixed with sports and poker, so filter to product IDs 4 and 8. Roulette, slots and blackjack are not split.
2. **bwin account closers (#3).** Cleanest label: closure for gambling problems (code 3) vs other reasons. Daily stake, winnings and bets. But only **live-action sports**, only 530 players, and the reason is known only for closers.
3. **bwin Virtual Casino (#4), as an unlabelled comparison.** It is casino-only and has deposits and withdrawals. It has no label, so it can only give a "typical player" baseline next to #1. Rank 3 is a weak pick.

Rejected for this week: every set with bet-level play and a label (#8, #9) is closed. Closed sets could still come by asking the authors, which is an application, so it is outside your "this week" rule.

## Behavior markers used to separate at-risk players

1. **Intensity and frequency:** total bets and bets per betting day best separated RG cases from controls, most of all in live-action sports. Source: Gray et al. 2012 (Transparency Project description, #1).
2. **Wager variability and stake growth:** high variation in wager size, and a rising wager size in the first month. 73% of that high-risk group later closed for gambling problems. Source: Braverman & Shaffer 2012 (#3) and Braverman et al. 2013 (#2: 3 or more activities plus high casino wager variability; 90% of that group were RG-flagged).
3. **Loss size and account depletion:** bigger average loss per gambling day and per session, and more sessions ending with a near-empty balance. Source: Auer/Griffiths PGSI model, PMC10397135 (random forest AUC 0.73).
4. **Deposits and breaks:** more deposits within one session and more play breaks. Same source as line 3. Self-excluders were also younger, lost more and took riskier positions (Dragicevic/Percy 2015, as summarized in search results; paper not opened).
5. **Loss chasing and session length:** after a loss, bigger bets and longer sessions (Zhang et al. 2024, in `papers.md`). Night play, deposit limit changes and limit breaking: **NOT VERIFIED** as markers in any paper I opened. The bwin RG details file does record limit-change and limit-request events, so limit changes can be tested in #1.

## Not checked or left open
- Harvard Dataverse, ICPSR and UKDS were searched once each by web search and returned no gambling player data. I did not browse their catalogues directly.
- GambleAware/NatCen "Exploring Online Patterns of Play" (140,000 UK accounts, 7 operators): described in news items only. NOT VERIFIED whether any data is shared.
- `Sereason` shows the closure reason, but I did not count how many of the 530 chose code 3. Count it after download.
