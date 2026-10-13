# More Human Data: Candidates

> Searched and link-checked on 2026-10-12 (OSF/GitHub/HF/OpenML APIs, HEAD requests, ≤400-byte header peeks). Nothing was downloaded.
> ✅ = link and contents checked · ⚠️ = caveat or still to verify by hand · ❓ = not verified.
> Already in `papers.md` and not repeated here: PHH HandHQ, Banerjee session CSVs, Newall 2022/2023 roulette, Palmer near-miss.

## TL;DR: top 5, most useful first

1. **Newall et al. 2022 "When the fun stops, stop" roulette RCT** ([GitHub](https://github.com/singmann/gambling_messages_fun_stops)). Third round-level roulette RCT with the same Prolific paradigm and the same bet-file schema as `roulette_timing`. It gives us **another null-effect intervention** to hold out, plus more control-arm players to train on. Cheapest win.
2. **Pluribus 10k hands** (already inside the PHH Zenodo/GitHub). **Every hole card is shown** for 5 human pros (checked `data/pluribus/100/0.phh`). That makes teacher-forced poker decisions possible with the true hands known, which HandHQ can't do.
3. **Banerjee, Noël & Chen 2025 streaks OSF** ([osf.io/nu4e6](https://osf.io/nu4e6)). Per-player × streak-length summaries for a dice game (~4k players, ~71M bets): quit probability, stake change and RT after win/loss streaks of 1, 2, 3+. Direct **targets for signature #1** (cumulative vs. single loss). CC BY 4.0.
4. **Etheroll dice (Meng & Fu 2020)** ([GitHub](https://github.com/Orangead/Understanding-Risk-Attitudes)). The only free, real-money, **bet-level** casino log we found: ~250k bets, ~2.6k players, each with a chosen win probability. Lets us model within-session risk changes after wins/losses.
5. **Transparency Project (bwin/Entain)** ([site](http://www.thetransparencyproject.org/download_index.php)). Real-money **daily** per-player aggregates for casino (2005–07), poker (2005–07 and a 2015 cohort) and sports. Useful for between-day chasing and session-return targets. Registration is requested and an IRB data-use step applies (see caveats).

## Table

| # | Name | Link | Unit · size | Helps | Access / license | Caveats |
|---|------|------|-------------|-------|------------------|---------|
| 1 | Newall et al. 2022, *Lancet Public Health* 7(5):e437, "when the fun stops" (Exp 2 roulette) ✅ | github.com/singmann/gambling_messages_fun_stops · doi 10.1016/S2468-2667(21)00279-6 | **Bet**: `e2_roulette_study/data/bets_anon.csv` (613 KB), `participants_anon.csv`, `questions_anon.csv` (PGSI) | Roulette; sig #5 (2nd null message); voluntary stopping | Public; **no license file** → cite, don't republish | `exp_cond` = None/Yellow/White logo. `participants_anon` has browser/screen quasi-identifiers. Start bonus £3. N not checked. Exp 1/3 are football bets (off-scope) |
| 2 | Pluribus vs. 5 pros (Brown & Sandholm 2019) ✅ | github.com/uoftcprg/phh-dataset → `data/pluribus/` | **Action/hand**: 10,000 6-max NLHE hands | Poker; teacher-forced action likelihood with known hole cards | MIT (GitHub) / CC BY 4.0 (Zenodo) | Stacks reset to 10,000 every hand, so no bankroll carry-over for tilt. 5 elite pros, not typical players. Opponent is a bot |
| 3 | Banerjee, Noël & Chen 2025 streaks (Mystery Arena dice) ✅ | osf.io/nu4e6 | **Player × streak summary**: `quit_df`, `stake_change_df`, `rt_df`, `descriptives_df` (exploratory + confirmatory splits, ~1–4 MB each) | Dice; sig #1 (streaks → quit/stake/speed); split matches our hold-out rule | Public, CC BY 4.0 | **Not raw bets.** Gaming1 forbids sharing round-level data. Group = high/low involvement |
| 4 | Chen, Doekemeijer, Noël & Verbruggen 2022, *PLoS ONE* e0273359 ⚠️ | osf.io/vuy5d | Per-player summary (2,713 players, Mystery Arena) | Dice; sig #1 | Project is public | OSF API listed **no files**. Check in a browser. Probably superseded by #3 |
| 5 | Etheroll dice (Meng & Fu 2020, *R. Soc. Open Sci.*) ✅ | github.com/Orangead/Understanding-Risk-Attitudes · zenodo 4044242 | **Bet**: `data/c1–c4.csv` (~14 MB): timestamp, player, stake (ETH), win prob, payout. Apr–Dec 2017 | Dice-like house game; within-session chasing, risk choice per bet | Zenodo "Other (Open)"; check terms | Crypto population, 0.1 ETH minimum bet. Bet count differs between text (~250k) and tables (~186k). IDs are wallet addresses → hash them |
| 6 | Bustabit crash game ✅ | openml.org/d/43364 (parquet 1.6 MB) | **Bet**: 50,000 rows, 4,149 users, 42,152 games; Bet, CashedOut, Bonus, Profit, BustedAt, PlayDate | Crash game; cash-out risk per round | GPL-2 (OpenML) | Only ~12 bets per user, so sequences are thin. Sample from a DataCamp project; sampling rule unknown. Kaggle copy ❓ not located |
| 7 | Transparency Project: Virtual Casino 2005–07 ✅ | thetransparencyproject.org (codebook `Codebook_for_Virtual_Casino_Gambling.pdf`) | **Player-day**: bets, stake, winnings; >4,000 bwin casino players | Casino (games pooled); between-day chasing, duration | Free download; **registration + local-IRB data-use certification**; "all rights reserved" | Daily totals only, no game breakdown ❓. 20 years old |
| 8 | Transparency Project: poker (LaPlante 2009 DS4; Tom et al. 2022 "Second Session") ✅ | same site; `SecondSeshData2CashGames.csv` (1.6 MB), `…3Tournaments.csv` | **Player-day**: UserID, Date, Windows/Trnmnts, Stakes, Winnings (2015 cohort); 2005–07 aggregates | Poker; between-session chasing, quitting after big days | As #7 | No hands or actions. Can't be linked to PHH |
| 9 | Transparency Project: live-action sports (LiveMonth) ✅ | same site; `LiveMonthLiveAction.csv` (26.7 MB) | **Player-day** live bets | Off-game; fast-paced betting as a chasing comparison | As #7 | Sports, not casino |
| 10 | IRC Poker Database (Maurer) ✅ link / ⚠️ contents | poker.cs.ualberta.ca/irc_poker_database.html → `IRC/IRCdata.tgz` (1.02 GB) | **Hand/action**: >10M hands, 1995–2001, many variants | Poker; extra tilt sample, long player histories | No license stated (© UAlberta CPRG page) | ⚠️ Mostly **play money**, so tilt/money effects are weak (verify). Cards probably shown only at showdown ❓ |
| 11 | Steingroever et al. 2015 IGT many-labs ✅ | osf.io/8t7rm · doi 10.5334/jopd.ak | **Trial**: 617 healthy people, 10 studies, 95–150 trials each; `IGTdataSteingroever2014.zip` (273 KB) | Lab risky choice; RL baselines, win/loss sensitivity | Public; JOPD article CC BY; OSF has no license | Not gambling money. Payoff schemes vary by study. Also inside Psych-101 |
| 12 | Basel-Berlin Risk Study (Frey et al. 2017, *Sci. Adv.*) ✅ | osf.io/rce7g | **Trial**: N=1,507 (+109 retest). BART (`bart_pumps.csv`), Columbia Card Task, lotteries, DfE/DfD, MPL | Persistence-style risk (BART ≈ "one more spin"), stable person-level risk traits | CC BY 4.0 | Authors ask to be contacted before new projects. Lab task, not gambling |
| 13 | CPC18 raw (CPC15 is a subset) ✅ | zenodo.org/records/2571510 | **Trial**: 694,500 choices, 65 MB CSV + dictionary | Description vs. experience gambles with feedback | CC BY 4.0 | One-shot lotteries, no bankroll or stopping |
| 14 | choices13k (Peterson et al. 2021, *Science*) ✅ | github.com/jcpeterson/choices13k | **Problem aggregate**: 13,006 problems, `bRate`, `n`, feedback/block | Prior for risk attitudes; textbook-vs-data check | **No license file** | Not per-person, so no hold-out players |
| 15 | Psych-101 (Centaur training set) ✅ | huggingface.co/datasets/marcelbinz/Psych-101 | **Trial as text**: 160 experiments, 60,092 people, 10.7M choices, 859 MB JSONL | LLM-ready prompts for IGT (`steingroever2015data`), BART/CCT (`frey2017*`), choices13k, CPC | Apache-2.0 | ⚠️ **Contamination risk**: Centaur and maybe other LLMs trained on it, so don't use it as held-out validation for LLM agents |

## Not found / rejected

- **Blackjack hit/stand by real players: no public dataset found.** Bennis 2004 (UChicago thesis) only has tabulated violation rates. GameLab sells "human gameplay data" (commercial; blackjack coverage ❓). Blackjack decisions stay out of reach.
- **Kaggle "Online Casino Games Dataset 1.2M"** is synthetic by its own description. "Online Slot Games: Players, Sessions & Spins" ❓ is unverified and probably synthetic. Don't use either.
- **SatoshiDice** (~1M bets, 2012–13, on the Bitcoin chain): public in principle, but it needs chain extraction. No packaged dataset found ❓.
- **UNLV payment-transaction sets** (Mendeley 9j5gcygnwg / 6xtgb5cx3z): deposits/withdrawals only, no bets.
- **Luke Clark lab:** no new open trial-level slots data beyond Palmer 2024. **Singmann** `slots-model-brms` holds model fits, not new data.

## Caveats

1. **Transparency Project terms.** Files download directly, but the FAQ says users "should register", and the Safety page says downloaders must get **local IRB permission** for "limited datasets". Get that sign-off before use. Don't redistribute ("all rights reserved"), and cite with the required acknowledgement line.
2. **Resolution:** #3, #4 and #7–9 are summaries (player × streak or player × day). Validate session- and day-level behaviour with them only, never bets (project rule).
3. **Population confounds** grow with each source (crypto gamblers, 2005 bwin, Prolific, poker pros), so cross-game comparisons stay population-level.
4. **Licenses missing** for #1, #10 and #14. Keep raw files out of git and cite the source.
5. **Identifiers:** hash wallet addresses (#5) and usernames (#6). Drop the browser/screen columns (#1).
