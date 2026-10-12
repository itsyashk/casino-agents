# New Sources (beyond the proposal)

> Found by a 3-agent search team; a separate verifier opened every link and checked each claim (2026-10-12).
> Of 44 leads: **30 KEEP · 13 MAYBE · 1 DROP**. Duplicates are merged below.
> Not downloaded yet. To add one, append a block to `download_data.sh`.

## TL;DR: the 5 that matter most

| # | Source | Fills which gap | Access |
|---|--------|-----------------|--------|
| 1 | **Transparency Project: cross-game bwin data** | The only data where the **same person's** casino + poker + sports play is linked | Free, sign a data use agreement (DUA) |
| 2 | **DeepStack vs. pro players logs** | Poker with **hole cards on every hand**, not just at showdown | Public, 16 MB |
| 3 | **Etheroll dice bet logs** | Real-money, bet-by-bet, **free stopping and free risk choice** | Public, 14 MB |
| 4 | **Psych-101 + Centaur** | Strongest "LLM fit to human choices" baseline, plus IGT/risk-task data | Public, 859 MB |
| 5 | **Lee et al. 2025, "Can LLMs develop gambling addiction?"** | Closest prior work: LLM slots with voluntary stopping, but **no human data** (we add that) | Paper |

**Still no fix for:** blackjack hit/stand decisions by humans. Nothing public exists. The best lead is to email the Division on Addiction (Tom & Edson) about real Entain card-by-card data.

---

## Gaps we were trying to fill

- **(a)** No human blackjack decision data
- **(b)** Poker hole cards only at showdown, and the data is from 2009
- **(c)** Slots have a fixed trial count, so no voluntary stopping
- **(d)** Roulette sessions lack bet positions
- **(e)** No human data linked across games
- **(f)** Zhang et al. data is NDA-only
- **(g)** Need LLM-vs-human simulation methods

---

## 1. Human gambling data

### 🔥 Transparency Project: cross-game behavioral markers (bwin), fills (e)
- **Link:** http://www.thetransparencyproject.org/Availabledataset.htm · [codebook](http://www.thetransparencyproject.org/codebooks/CodeBook_for%20Braverman_LaPlante_PAB_2013.pdf)
- **What:** 4,134 real-money bwin subscribers (2,068 flagged by responsible gambling + 2,066 controls). 981,782 rows of **daily** turnover, hold and bet count per user × product (25 product types: casino, poker, sports), 2000–2010.
- **Catch:** daily granularity, so no within-session dynamics. A DUA requires non-commercial use and no re-identification, and **may need IRB approval**.
- **Get:** contactus.php?download=yes → accept the terms → "Using Cross-game Behavioral Markers…"

### Transparency Project: bwin Feb-2005 casino + poker cohort, supports signature #2
- **What:** Casino: 4,222 players, 102k user-days (stake, winnings, bets), 2005–07. Poker: per-user **totals** only (4,459 poker players).
- **Why:** Independent operator; day-level persistence and quitting. The UserIDs might join with the cross-game set (confirm after download).

### Transparency Project: Second Session at the Virtual Poker Table (Entain 2015)
- **What:** 5,028 players. Daily cash and tournament play, plus **timestamped deposits (including failed ones) and withdrawals**.
- **Why:** The only source for poker **re-deposit after losses**, i.e. between-session chasing for poker.

### 🔥 DeepStack vs. IFP pros (Moravčík et al. 2017, *Science*), fills (b)
- **Link:** https://webdocs.cs.ualberta.ca/~games/poker/data/17science/DeepStack_vs_IFP_pros.zip (16 MB)
- **What:** 44,852 heads-up NLHE hands, 33 professionals vs. DeepStack, 2016. **Both players' hole cards on every hand**, plus timestamps.
- **Catch:** the opponent is a bot; chips are play money with prize incentives; only ~15 players played 2,500+ hands. Players multi-tabled, so **sort by timestamp**.

### 🔥 Etheroll blockchain dice (Meng & Fu 2020, *R. Soc. Open Sci.*), fills (c)(f)
- **Link:** https://github.com/Orangead/Understanding-Risk-Attitudes · Zenodo 10.5281/zenodo.4044242
- **What:** 185,841 real-money ETH bets, 2017. Players choose **stake and win chance (1–99%)** and **stop when they want**.
- **Why:** The best open stand-in for within-session chasing and voluntary stopping (it partly replaces the NDA-only Zhang data). Also good for gambler's fallacy and Martingale tests.
- **Catch:** recompute USD from ETH (the stored USD uses a later rate); some accounts may be bots; crypto gamblers are a niche population.

### Iowa Gambling Task, 617 participants (Steingroever et al. 2015)
- **Link:** https://osf.io/8t7rm/ (273 KB)
- **Why:** Trial-level outcome learning and loss sensitivity. Cheap calibration, with many existing model fits. Not a casino game.

### Basel-Berlin Risk Study (Frey et al. 2017)
- **Link:** https://osf.io/rce7g/ (CC BY 4.0)
- **What:** 1,507 people × 39 risk measures (BART, Columbia Card Task, lotteries…).
- **Why:** The **same person across many gambling-like tasks** partly covers (e). People were **not** consistent across tasks, which is a key human benchmark.

### choices13k (Peterson et al. 2021, *Science*)
- **Link:** https://github.com/jcpeterson/choices13k (3 MB, no license, so cite and don't redistribute)
- **Why:** The standard human risky-choice benchmark. A quick pre-game check of whether an agent's risk attitude is human-like or EV-rational.

### Twin-2K-500 (Toubia et al. 2025)
- **Link:** https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500 (CC BY 4.0)
- **What:** 2,058 people × ~500 questions over 4 waves, including **individual lottery certainty equivalents and loss aversion**, with a retest ceiling.
- **Why:** Checks whether persona-conditioned agents keep a person's risk-preference ranking.

### MAYBE
- **IRC Poker Database** (1995–2001, 10M+ hands, 1 GB): play money, old, undocumented format. https://poker.cs.ualberta.ca/irc_poker_database.html
- **Wang & Pleimling 2019** skin/crypto gambling logs (0.3–19M bets each): **on request** only. Partly covers (d) through color-betting wheels. Email the authors.
- **BlackjackMix** (Tom & Edson 2024): an R blackjack engine + tendency classifier, but **bot data, not human**. Useful on our agents' logs. https://osf.io/6hdy2/

---

## 2. LLM-as-human-simulator papers

### 🔥 Psych-101 + Centaur (Binz et al. 2025, *Nature*)
- **Links:** https://huggingface.co/datasets/marcelbinz/Psych-101 (859 MB, Apache-2.0) · https://doi.org/10.1038/s41586-025-09215-4 · code: https://github.com/marcelbinz/Llama-3.1-Centaur-70B
- **What:** 160 experiments, 60k people, 10.7M choices as text with choices marked `<<like this>>`. Includes the IGT, Columbia Card Task, choices13k and Basel-Berlin. Centaur is Llama-3.1-70B fine-tuned on it.
- **Why:** The strongest baseline agent, a ready text format for turning our logs into training/eval prompts, and an `openloop` folder with generative-validation code.

### Not Yet AlphaFold for the Mind (Namazova et al. 2025), arXiv 2508.07887
- Centaur predicts the next action well but **diverges when it generates whole sequences on its own**. This supports our teacher-forced vs. free-generation split.

### 🔥 Lee et al. 2025, "Can LLMs Develop Gambling Addiction?", arXiv 2509.22818
- 6 LLMs, negative-EV slots, voluntary stopping, 19,200 games. Bankruptcy rises from 0–13% (fixed bets) to 6–48% (variable bets). Defines loss-chasing and extreme-betting indices.
- **Our angle:** apply **their indices to our human data** to test whether the LLM "addiction" looks like real human behavior.

### LLMs Assume People are More Rational than We Really Are (Liu et al., ICLR 2025), arXiv 2406.17055
- LLMs expect humans to be EV-maximizers (tested on choices13k). This **predicts our main failure mode**. Its simulate-vs-predict two-protocol design is easy to copy.

### LLMs Can Predict the Results of Social Science Experiments (Ashokkumar et al. 2026, *Nature*)
- https://doi.org/10.1038/s41586-026-10742-x. 70 experiments, 469 effects: GPT-4 correlates with the true effects but **overestimates effect sizes**.
- **Template for our held-out intervention test** (Newall speed-limit vs. message null).

### SimBench (Hu et al., ICLR 2026), arXiv 2510.17516
- A standard distribution-matching metric for "LLM simulates humans". The best model scores 40.8/100, and **more inference compute doesn't help**, which is evidence for our deliberation ablation. CC BY-NC-SA.

### Generative agents of 1,000+ people (Park et al.), arXiv 2411.10109
- Agents reach 83–86% of a person's own two-week test-retest consistency (vs. 74% from demographics alone). Gives a **retest-ceiling normalization**: score agents against how consistent a player is with themselves.

### Gambler's fallacy in LLMs
- **Van Koevering & Kleinberg**, arXiv 2406.00092, and **Bigelow et al.**, arXiv 2310.17639. LLMs over-alternate in random sequences. Their alternation-rate metrics carry over to roulette. Nobody has done an LLM-vs-human casino gambler's fallacy study yet, so **that's an open niche**.

### Also worth citing
- **Horton et al.**, *Homo Silicus*, arXiv 2301.07543: the framing citation for LLMs as simulated subjects.
- **SpinGPT** arXiv 2509.22387 / **PokerGPT** arXiv 2401.06781: poker behavior cloning reaches an ~80% imitation ceiling. No code. Nobody has built a "Maia for poker" by skill/stake, which is an opening for us.
- MAYBE: Wang et al. arXiv 2601.14268 (LLM affect decay in a gambling task); prospect theory instability in LLMs, arXiv 2508.08992; Zhu et al. Arithmetic-GPT, arXiv 2405.19313.

---

## 3. Tools & methods

| Tool | Use in CasinoAgents | License | Status |
|------|---------------------|---------|--------|
| **PokerKit** 0.7.7 | PHH parser + **all-in equity** (`calculate_equities`) for the tilt test | MIT | ✅ active |
| **lifelines** 0.30.3 | Survival curves for quit hazard and return time | MIT | ✅ active |
| **OpenSpiel** 2.0.2 | CFR/exploitability, for "distance from rational play" | Apache-2.0 | ✅ active |
| **Gymnasium** 1.4.0 | Common env API (its built-in Blackjack is too simple to use as-is) | MIT | ✅ active |
| eval7 0.1.11 | Fast heads-up equity, as a cross-check on PokerKit | MIT | optional |
| sbi 0.27.0 | Simulation-based calibration of agent params (costly with LLMs) | Apache-2.0 | optional |
| phevaluator 0.6.0 | Backup hand evaluator | Apache-2.0 | optional |
| ~~RLCard~~ | Unmaintained, and redundant with the above | MIT | ❌ drop |

### Method papers
- **Dertwinkel-Kalt et al. 2024**, *GEB* 147:460–484, https://doi.org/10.1016/j.geb.2024.08.007 (open access). 4.45M online-poker **all-in cashout** choices at known equity show strong skewness preference. This is **real human data on our exact equity-matched design**; ask the authors for the data.
- **Kainulainen 2021**, *J Gambl Stud*, https://doi.org/10.1007/s10899-020-09974-x. Survival model of return time after losses (horse racing): bettors stay away ~27% longer after a losing day. **Copy this spec** for Banerjee `session_gap_hr`.
- MAYBE: Guo et al. 2019 (luck vs. skill decomposition per hand); Narayanan & Manchanda 2012 (casino panel finding gambler's fallacy, but no hot hand).
