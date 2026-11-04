# Papers & Data Sources

> Every entry below was checked against a real source page (arXiv, Crossref, PMC, OSF, GitHub) on 2026-10-12.
> ⚠️ = a caveat or something we still need to check by hand.

## TL;DR

- **16 sources** in 4 groups: agent design, datasets, human targets and background.
- **Public data we can actually download:** PHH poker, Banerjee session CSVs, Newall "take time to think", Newall speed-of-play, Palmer near-miss.
- **Code only, no data (NDA):** Zhang et al. 2024 (both papers).

---

## 🔧 Citation fixes for the proposal

1. **"Banerjee et al. (2025, 2026)" is CORRECT for the blackjack/roulette session CSVs.** The review note that suggested Zhang et al. is wrong.
   - The OSF files contain 37,784 blackjack sessions/1,567 players and 60,455 roulette sessions/1,900 players, which match the proposal exactly.
   - Banerjee is at **ULB (Brussels)**, not UBC. Co-authors: Noël, Zhu, Chen.
   - Zhang et al. 2024 used a *different* dataset (BCLC PlayNow, 2014–15) that is under an NDA, so only its analysis code is public.
2. **PHH dataset:** cite the **Zenodo record**, not the PHH format paper (Kim 2024). The format paper never mentions the HandHQ hands.
3. **Palmer near-miss:** 13,140 trials / 219 participants is the **raw** Study 3 file. The paper reports **n = 172 after exclusions** that we can't reproduce. Say so in the proposal.
4. **Newall speed-of-play (2022):** the data **is public**, which gives us the matched intervention pair (one that works, one that doesn't). Cite by DOI, not the Kingston eprints link.
5. **Newall "take time to think":** online 2023, but the formal issue is BPP 9(4), **2025**. Pick one year and use it consistently.
6. **Henning et al.:** the full title has a subtitle: *"…: Evidence From Experimental Finance"*.

**Suggested 10 references for the proposal:** [1] [2] [3] [5] [7] [8] [9] [11] [12] [13]

---

## 1. Agent design (the ML side)

### [1] TradingAgents: Multi-Agents LLM Financial Trading Framework
- **Who:** Yijia Xiao, Edward Sun, Di Luo, Wei Wang (Tauric Research), 2024
- **Where:** arXiv 2412.20138 (workshop oral, no archival venue)
- **Link:** https://arxiv.org/abs/2412.20138 · **Code:** https://github.com/TauricResearch/TradingAgents
- **What:** LLM agents set up like a trading firm: fundamentals/sentiment/news/technical analysts, a bull vs. bear debate, a trader, a risk team (risky/neutral/safe) and a fund manager.
- **Why we care:** This is our **architecture template**. We swap the analysts for game-analysis, memory and risk modules. The open-source repo gives us a starting point for orchestration.
- ⚠️ Its backtest is only ~3 months, so don't quote its Sharpe ratios as meaningful.

### [2] LLM Agents Do Not Replicate Human Market Traders: Evidence From Experimental Finance
- **Who:** Thomas Henning, Siddhartha M. Ojha, Ross Spoon, Jiatong Han, **Colin F. Camerer**, 2025
- **Where:** arXiv 2502.15800 (preprint)
- **Link:** https://arxiv.org/abs/2502.15800 · **Code:** not released yet
- **What:** Six LLMs were tested in classic experimental asset markets. They priced near fundamental value (price MSE ~0.5–0.8 for Claude/GPT-4o vs **~430 for humans**). **No human-style bubbles**, and their strategies were much less varied.
- **Why we care:** This is our **main warning**. Off-the-shelf LLMs act near-rationally. It motivates our core question: does structured deliberation push agents *further* from humans?

### [3] Recording and Describing Poker Hands (PHH format)
- **Who:** Juho Kim (sole author), 2024
- **Where:** IEEE Conference on Games (CoG) 2024 · arXiv 2312.11753 · DOI 10.1109/CoG60054.2024.10645611
- **Link:** https://arxiv.org/abs/2312.11753 · **Spec:** https://github.com/uoftcprg/phh-std
- **What:** A standard text format for poker hand histories, parsed by **PokerKit**.
- **Why we care:** Log our agents' poker play in PHH so simulated and real hands use the **same tooling**.
- ⚠️ This paper does **not** describe the 21.6M HandHQ hands. Use [4] for those.

### [16] Simulating the Survey of Professional Forecasters
- **Who:** Anne Lundgaard Hansen, John J. Horton, Sophia Kazinnik, Daniela Puzzello, Ali Zarifhonarvar. Draft June 2026 (first draft April 2024)
- **Where:** SSRN 5066286 (working paper)
- **Link:** https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5066286
- **What:** GPT-4o mini plays each real SPF panelist. The prompt has 3 inputs: the forecaster's real traits (education, job, employer), real-time macro data, and last quarter's median SPF forecast. The synthetic panel matches human median forecasts and accuracy fairly well. But it shows **less disagreement** and **moves more toward the consensus** than humans do. Ablations: dropping the traits barely hurts. Dropping the real-time data hurts more, and dropping the lagged median hurts most (errors up >70%).
- **Why we care:** It gives a tested prompt recipe (traits + real-time data + crowd signal) and an ablation design. We copy it on Newall roulette in `experiments/llm/panel.py`. Traits = PGSI. Crowd = how training players behaved at the same spin.
- ⚠️ The task differs: SPF forecasters *predict* a number, but our agents *are* the gambler. See `experiments/llm/panel.py` for the "act" vs "predict" framing.

---

## 2. Datasets (what we validate against)

| Game | Source | Public? | Link |
|------|--------|---------|------|
| Poker | [4] PHH dataset | ✅ | https://github.com/uoftcprg/phh-dataset |
| Blackjack + roulette sessions | [5] Banerjee et al. | ✅ (view-only OSF link) | see [5] |
| Roulette rounds + RCT | [7] Newall 2023 | ✅ | https://github.com/singmann/take_time_to_think_test |
| Roulette rounds + RCT | [8] Newall 2022 | ✅ | https://github.com/singmann/roulette_timing |
| Slots trials | [9] Palmer 2024 | ✅ | https://osf.io/phqrk/ |

### [4] PHH Dataset (A Dataset of Poker Hand Histories)
- **Who:** Juho Kim / UofT Computer Poker Research Group, 2024 (Zenodo v3, 2025)
- **Link:** https://doi.org/10.5281/zenodo.10796885 · **GitHub:** https://github.com/uoftcprg/phh-dataset
- **What:** **21,605,687 NLHE hands**, HandHQ, July 1–23 2009, 25NL–1000NL.
  - By site: PokerStars 8.3M · iPoker 6.0M · PartyPoker 3.1M · Ongame 1.6M · Full Tilt 1.3M · Absolute 1.3M. *(The upstream README swaps PokerStars and PartyPoker; these numbers follow the `venue` field in the files.)*
  - The Zenodo version also has 10k Pluribus hands and ~620M ACPC bot hands.
- **Why we care:** Ground truth for poker: ordered actions, stacks, timestamps, anonymized player IDs, and all-in showdowns for the tilt tests.
- ⚠️ License: GitHub says MIT, Zenodo says CC BY 4.0. Hole cards are only known at showdown (~15–20% of hands).
- ⚠️ **iPoker (6M hands, 28%) is unusable for money analyses**: its stacks are `inf`, winnings are 0 and no cards are shown. Use the other 5 sites for P&L and tilt.
- ⚠️ There are 400 duplicate iPoker hand IDs (raw count 21,606,087). Timestamps are per hand, with no per-action timing. **~18 GB on disk.**

### [5] Between-session chasing via time of return in online eCasino gambling ← **source of our session CSVs**
- **Who:** Nilosmita Banerjee, Xavier Noël, Jiahao Zhu, Zhang Chen, 2026 (preprint 2025)
- **Where:** *J. Behavioral Addictions* (advance online, Aug 2026) · preprint doi 10.31234/osf.io/fa5q2_v1
- **Link:** https://doi.org/10.1556/2006.2025.00454
- **Data:** https://osf.io/64q29/?view_only=d266b2121b564b628e02e095425549e7
- **What:** Preregistered study. 11,156 gamblers, ~170M bets, 2020–2022, across dice, blackjack, roulette and slots. People **return sooner after wins** than after losses, and sooner as the outcome gets bigger in *either* direction.
- **Files:** `data/blackjack/blackjack_session_df.csv` (37,784 sessions / 1,567 players), `data/roulette/roulette_session_df.csv` (60,455 / 1,900), plus slots, dice and combined files (~230 MB).
- **Columns:** player_id, session_order, group_levels, addiction_score, age, gender, game_type, session_gap_hr, session_stake, session_win, net_outcome, prev_net_outcome, session_duration_min, start/end timestamps.
- ⚠️ The OSF project is **private, behind a view-only link**, and that link may break, so ask the authors for a stable one. License: **CC BY 4.0** (per the OSF API).
- ⚠️ `player_id` restarts per game, so key on `(game_type, player_id)`. The "11,156 gamblers" figure doesn't match the files (10,585 players in the analysis files). Times are UTC, but the `*_date`/`*_time` columns are Belgian local time.

### [6] Between-session Chasing via Session Wager and Duration in Online eCasino Gambling
- **Who:** Nilosmita Banerjee, Xavier Noël, Zhang Chen, 2026
- **Where:** PsyArXiv preprint (May 2026, not peer-reviewed)
- **Link:** https://doi.org/10.31234/osf.io/v26gt_v1 · **Data:** https://osf.io/u4rdf/overview?view_only=074ec8f00340455a8cea407d8ee373d0
- **What:** Companion to [5] on the **same dataset**. After winning sessions, people **wager more and play longer** next time.
- **Why we care:** Gives wager and duration targets on the same CSVs as [5].

### [7] Evaluation of the "take time to think" safer gambling message
- **Who:** Philip W. S. Newall, Ty Hayes, Henrik Singmann, Leonardo Weiss-Cohen, Elliot A. Ludvig, Lukasz Walasek, 2023
- **Where:** *Behavioural Public Policy* 9(4), 762–779 (online 2023, issue 2025)
- **Link:** https://doi.org/10.1017/bpp.2023.2 · **Data + code:** https://github.com/singmann/take_time_to_think_test
- **What:** Incentivised online roulette with UK gamblers on Prolific. 2,305 randomised, **2,278 analysed** (755 control / 796 banner / 727 banner + pop-up). **No credible effect** on proportion bet, speed, spins or help clicks.
- **File:** `data/roulette_2022-04-08.csv`, round-level: ppt_id, bet_no, play_duration (ms), stake, winnings, numbers bet, per-number payoffs.
- **Why we care:** Our **held-out intervention test**. Fit on the control arm and predict about **zero** effect in the message arms.
- ⚠️ Cleaning: drop ppt_id 1–3 (researcher tests). ids 2287 and 2309 are the same person. expt_cond: 0 = control, 1 = banner, 2 = pop-up. 579 analysed people never spun, so count them as 0 bets.
- ⚠️ `download_data.sh` deletes `ProlificID_*.csv` and keeps only the non-identifying columns (including the condition) in `participants_conditions.csv`. No license is stated, so cite it and don't republish.

### [8] A speed-of-play limit reduces gambling expenditure in an online roulette game
- **Who:** Philip W. S. Newall, Leonardo Weiss-Cohen, Henrik Singmann, W. Paul Boyce, Lukasz Walasek, Matthew J. Rockloff, 2022
- **Where:** *Addictive Behaviors* 127, 107229
- **Link:** https://doi.org/10.1016/j.addbeh.2021.107229 · **Data + code:** https://github.com/singmann/roulette_timing
- **What:** 1,002 UK roulette players, £4 endowment. The slowed game allowed max 1 spin per 60 s. It **credibly reduced** proportion bet (~−4%) and spins (~−1.6). Bet size barely changed.
- **Files:** `data/bets_anon.csv`, `participants_anon.csv`, `questions_anon.csv` (PGSI is here)
- ⚠️ "Proportion bet" upstream = sum(|bet|) / (3 + winnings), even though the start balance is £4. 192 analysed people never bet. `participants_anon.csv` has quasi-identifiers (user agent, screen size), so keep them out of outputs.
- **Why we care:** The **"intervention that works"** half of our matched pair. Together with [7], a good simulator should get **both** right.

### [9] The near-miss effect in online slot machine gambling: A series of conceptual replications
- **Who:** Lucas Palmer, Mario A. Ferrari, Luke Clark, 2024
- **Where:** *Psychology of Addictive Behaviors* 38(6), 716–727
- **Link:** https://doi.org/10.1037/adb0000999 · **Data:** https://osf.io/phqrk/
- **What:** 3-reel slot simulator with 60 trials each (50% loss, 1/6 win, 1/6 near-miss-above, 1/6 near-miss-below).
  - Study 1a/1b (n=169/148): near-misses increased motivation to keep playing.
  - Study 2 (n=170): **faster** spin after near-misses.
  - Study 3 (n=172): **bigger bets** after near-misses.
- **File:** `Study 3 Data.csv` (PID, trial, outcome, bet, age, PGSI_Total)
- ⚠️ The raw file has 13,140 rows / 219 PIDs, and the paper's n=172 is after exclusions. The rule comes from the preprint, not the readme: drop people with "no variability in wagering". That **can't be reproduced** from the posted file (only 11 people bet a constant amount, which leaves 208), so **use 219 or 208 and say which**.
- ⚠️ License: CC BY-NC 4.0.

---

## 3. Human behavior targets (what agents should reproduce)

### [10] Within-session chasing of losses and wins in an online eCasino
- **Who:** Ke Zhang, Jason D. Rights, Xiaolei Deng, Tilman Lesch, Luke Clark (UBC), 2024
- **Where:** *Scientific Reports* 14, 20353
- **Link:** https://doi.org/10.1038/s41598-024-70738-3 · **Code only:** https://osf.io/9n37d/
- **What:** BCLC PlayNow, 2,000 gamblers, ~1.9M bets.
  - **After a single loss:** bet more, play longer. The slope varies by game: roulette +60%, blackjack +28.5%, slots +24.6% per SD.
  - **When down cumulatively:** bet **less**, quit **sooner**.
  - **Wins:** bet more but end the session sooner.
- **Why we care:** **Signature #1.** The memory ablation targets this directly, because an agent that only sees its last outcome can't produce the cumulative effect.
- ⚠️ Data under NDA, not public.

### [11] Between-session chasing of losses and wins in an online eCasino
- **Who:** Ke Zhang, Jason D. Rights, Xiaolei Deng, Tilman Lesch, Luke Clark (UBC), 2024
- **Where:** *J. Behavioral Addictions* 13(2), 665–675
- **Link:** https://doi.org/10.1556/2006.2024.00022 · **Code only:** https://osf.io/dcv65/
- **What:** 1.9M sessions, 15,544 gamblers. Most games: **slower** return after losses and **faster** after wins. Roulette is the exception, with faster return after both. Conclusion: **limited loss chasing, clear win chasing**.
- **Why we care:** **Signature #2.** It goes against the textbook "losses drive returns" story that an LLM is likely to follow.
- ⚠️ Data under NDA, not public.

### [12] Poker Player Behavior After Big Wins and Big Losses
- **Who:** Gary Smith, Michael Levere, Robert Kurtzman, 2009
- **Where:** *Management Science* 55(9), 1547–1555
- **Link:** https://doi.org/10.1287/mnsc.1090.1044
- **What:** Full Tilt $25/$50 NLHE players play **looser after big losses** (≥$1,000), consistent with prospect theory's break-even effect. The looser play wasn't profitable.
- **Why we care:** **Signature #6**, and the poker tilt baseline. We can re-test it on the PHH data.
- ⚠️ Sample sizes (~226k 6-max / ~340k heads-up hands) came from search summaries, so check the PDF before quoting.

### [13] The Near-Miss Effect in Slot Machines: A Review and Experimental Analysis Over Half a Century Later
- **Who:** Jeffrey M. Pisklak, Joshua J. H. Yong, Marcia L. Spetch, 2020 (online 2019)
- **Where:** *J. Gambling Studies* 36(2), 611–632 (open access)
- **Link:** https://doi.org/10.1007/s10899-019-09891-8
- **What:** Pigeons and humans (178 analysed): **no near-miss effect on persistence**.
- **Why we care:** **Signature #4.** It counters [9], so test bet size and persistence **separately**.

### [14] Staying ahead and getting even: Risk attitudes of experienced poker players
- **Who:** David Eil, Jaimie W. Lien, 2014
- **Where:** *Games and Economic Behavior* 87, 50–69
- **Link:** https://doi.org/10.1016/j.geb.2014.04.008
- **What:** Break-even effect in experienced online players. When **down**, they keep playing and get more aggressive. When **up**, they cut back on risk.
- **Why we care:** A second poker precedent, for the "play looser until back to even, then leave" question.
- ⚠️ Dataset details are unverified (paywalled), so check before quoting.

---

## 4. Background / concepts

### [15] Behavioural expressions of loss-chasing in gambling: A systematic scoping review
- **Who:** Nilosmita Banerjee, Zhang Chen, Luke Clark, Xavier Noël, 2023
- **Where:** *Neuroscience & Biobehavioral Reviews* 153, 105377
- **Link:** https://doi.org/10.1016/j.neubiorev.2023.105377
- **What:** Maps how studies define chasing: between-session (39 studies: return time, next stake) vs. within-session (38 studies: persistence, stakes, speed).
- **Why we care:** Justifies our chasing metrics.

### Also found (optional)
- **Banerjee, Noël & Chen (2025).** *Effects of winning and losing streaks on within-session chasing in online gambling.* Int. Gambling Studies. https://doi.org/10.1080/14459795.2025.2494598 · Data: https://osf.io/nu4e6. Dice game, 4,308 gamblers: longer losing streaks → **less** persistence and smaller stakes.
- **Lambrecht.** *More skill, less bias? Breaking down break-even effects in poker.* Helsinki GSE Discussion Paper 10. Not verified.
