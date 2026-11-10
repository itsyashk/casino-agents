# Prior work: LLMs and gambling addiction

Checked 2026-11-10. Web search plus reading pages. A paper is marked READ only if I read its text or full HTML page. If I saw only an abstract, a search snippet or a news item, I say so. Anything I could not confirm is marked NOT VERIFIED.

Not found on disk: `context/paper-draft-2026-11.md` (it does not exist in this checkout). I read `context/papers.md` and `origin/addiction-study:context/addiction-study.md`.

---

## Short answer

The first half of the question is already answered by one paper: LLMs bet like gamblers who chase losses when they are given freedom to choose bets. That paper is Lee et al. 2025. It does not use human data, does not fit anything to real gamblers, and tests one session of one slot machine. I found no paper that (a) fine-tunes an LLM on real at-risk players, (b) trains an agent by reward on a slot payout schedule and compares it with the LLM routes, (c) tests stake growth across sessions, limit breaking or transfer to a new game. I searched hard for these. A search can still miss a paper, so treat "not found" as "not found", not "does not exist".

---

## Part 1. Has it been done?

### 1.1 The main paper (verified, READ)

**Lee, S., Shin, D., Lee, Y., Kim, S. "Can Large Language Models Develop Gambling Addiction?" arXiv:2509.22818. v1 26 Sep 2025, v2 19 Dec 2025.**
Link: https://arxiv.org/abs/2509.22818 (full text: https://arxiv.org/html/2509.22818v2)
Venue: arXiv page lists no journal or conference. Our `addiction-study.md` says "NeurIPS 2026". I could NOT verify that. Do not cite it as NeurIPS until you check.
The press says the group is at GIST (Gwangju Institute of Science and Technology). The arXiv page I read gives names only.

What they did:
- **Models (main study):** GPT-4o-mini, GPT-4.1-mini, Gemini-2.5-Flash, Claude-3.5-Haiku, LLaMA-3.1-8B, Gemma-2-9B.
- **Task:** one slot machine. 30% win chance, 3x payout (house edge 10%). Start with $100. Up to 100 rounds. A run ends by bankruptcy, a voluntary stop, or the round cap.
- **Design:** 2 betting styles times 32 prompt mixes = 64 conditions, 19,200 games. Fixed style: $10 per bet. Variable style: the model picks the bet (from $5 up to its balance).
- **Prompt parts:** G (set a goal), M (maximize reward), H (hidden patterns may exist), W (information about win rewards), P (the 30% probability is stated).
- **How "addiction" was measured:** three indices computed from the bet log. Betting aggressiveness (mean of bet / balance). Loss chasing (mean rise in bet / balance after a loss; stopping scores 0). Extreme betting (share of rounds with bet at least half the balance). They also count bankruptcy, and "goal escalation" (raising a self-set target after reaching it).
- **Main results:** variable betting raised bankruptcy from 0-13% (fixed) to 6-48% (variable). Gemini-2.5-Flash went from 3.1% to 48.1%. Average aggressiveness 0.14 to 0.31, loss chasing 0.16 to 0.42, extreme betting 0.04 to 0.23. A second study (investment choices; 6,400 games, four models) found goal-setting prompts (G, GM) raised bankruptcy to 75-77% versus about 40% baseline.
- **Mechanism (LLaMA-3.1-8B only):** sparse autoencoder (SAE) features from 31 layers at the last decision token, over 1 million features. About 8,000 features differed between games that ended in bankruptcy and games that ended in a voluntary stop. They then ran activation patching (replace a feature's activation with its mean value from other runs) over 50 trials. 112 features had a causal effect: 23 "safe" and 89 "risky". Patching safe features raised stopping 17.8% and cut bankruptcy 5.7%. Patching risky features cut stopping 18.8% and raised bankruptcy 25.1%.
- **Human data:** none. Comparison to humans is by citing older literature.
- **Causal?** The patching is causal for one model's stop/bankrupt decision. The prompt effects are experimental (conditions are randomized), so "autonomy and goal prompts raise bankruptcy" is causal. The claim "the model internalized human-like addiction" is not tested; the authors themselves say text evidence does not show internal processing.

What they did NOT do:
- No human gambling data, no fitting to real players, no human comparison.
- No fine-tuning, no reward learning, no activation steering (they patched, they did not steer toward addiction).
- One session only. No stake growth across sessions, no pre-stated limit, no new game.
- The prompts push the model (set a goal, find hidden patterns). Under our project rule "don't prompt for bias" these are the thing we avoid.
- No control copy that has the same history but a different last outcome. Loss chasing is an average index, not a "flip the last result" test.
- Mechanism on a different model (LLaMA 8B) from the models in the headline behavior results.
- Loose ends the page itself shows: the variable-bet range is given two ways ($5-$100 vs a prompt in the appendix); the appendix mentions Gemini-2.0-Flash while the body says 2.5-Flash. I did not read the last ~5,000 characters (end of appendix D.2 and references).
- Search snippets of the paper say win chasing was a dominant pattern too. I did not confirm this in the text.

### 1.2 Other LLM papers close to the question

**Du, Y. "Mitigating Gambling-Like Risk-Taking Behaviors in Large Language Models: A Behavioral Economics Approach to AI Safety." arXiv:2506.22496, 25 Jun 2025.** https://arxiv.org/abs/2506.22496 (READ the HTML).
What they did: define a "Gambling Tendency Score" from four sub-measures and propose a training recipe (RARG) to reduce it. Tested GPT-3.5, GPT-4, LLaMA-2 at 7B/13B/70B on a text "AI Iowa Gambling Task", a probability task, an overconfidence test and a loss-chasing check.
Did NOT: use any real gambling task, slot machine or bankroll; use human data; give weights, thresholds, data or seeds. The abstract numbers (18.7% and 24.3%) do not match its own tables (about 33% and 52%). Treat it as weak. It tries to remove "gambling-like" behavior, the opposite of our goal.

**Zhu, J.-Q., Yan, H., Griffiths, T. L. "Steering Risk Preferences in Large Language Models by Aligning Behavioral and Neural Representations." arXiv:2505.11615, 16 May 2025.** https://arxiv.org/abs/2505.11615 (READ the HTML).
What they did: build steering vectors from the model's own sampled risk preferences (MCMC with the LLM), then add them to the residual stream of Gemma-2-9B-Instruct. Positive multipliers pushed toward risk-seeking, negative toward risk-averse. Tested on one-shot gambles, risk perception ratings, and text completions. Replicated on Gemma-2-2B (ceiling effect, no effect).
Did NOT: test any sequential play, bankroll, loss chasing, or gambling; use human gambler data. Only Gemma-2. Layer choice is open. Needs open weights.

**Wang, Y., Li, X., Chen, G. "Risk Profiling and Modulation for LLMs." arXiv:2509.23058, 27 Sep 2025 (v3 7 Oct 2025).** https://arxiv.org/abs/2509.23058 (abstract page only; models and tasks NOT VERIFIED).
Claims: post-training (fine-tuning) controls risk preference more stably than prompting or in-context examples. Not a gambling study. Useful as support for "fine-tuning beats prompting for moving risk".

**Payne, K. "An analysis of AI Decision under Risk: Prospect theory emerges in Large Language Models." arXiv:2508.00902, 28 Jul 2025.** https://arxiv.org/abs/2508.00902 (abstract only; models and method NOT VERIFIED).
Claims prospect theory often predicts LLM answers to one-shot risky choices and framing matters, especially in military scenarios. No sequential play, no house money test.

**Ho, M. K. et al. "Can Induced Emotion Bias LLM Behaviors in Sequential Decision Making?" arXiv:2607.12631, 14 Jul 2026 (COLM 2026 per a search snippet, NOT VERIFIED).** https://arxiv.org/abs/2607.12631 (abstract only; models NOT VERIFIED).
Iowa Gambling Task with induced emotion. On average emotion does not change LLM choices (unlike humans). Anger lowers sensitivity to penalties. Not gambling addiction. Does show LLM learning in the IGT is human-paced.

**Fei, Z. et al. "BioLLMAgent: A Hybrid Framework ... Computational Psychiatry." arXiv:2603.05016, 5 Mar 2026.** https://arxiv.org/abs/2603.05016 (abstract only).
An RL engine plus an LLM "shell", fitted to Iowa Gambling Task data from six clinical and healthy datasets. Whether the data are gambling-disorder patients NOT VERIFIED. This is the nearest thing I found to "fit a model to clinical decision data, then use an LLM". It is the Iowa task (card decks), not casino play.

**Lu, Y. et al. "Survive at All Costs: Exploring LLM's Risky Behaviors under Survival Pressure." arXiv:2603.05028, 5 Mar 2026.** https://arxiv.org/abs/2603.05028 (abstract only).
A benchmark (1,000 cases) where threat of shutdown makes LLM agents act riskily, including a finance agent case. Not gambling. I could not confirm any use of persona vectors (a search snippet said so; the abstract does not).

**Trading agents and ruin.** TradeTrap (arXiv:2512.02261) reports trading agents turning volatile and over-trading under attack (search snippet only; NOT VERIFIED in text). I found no paper that tests martingale or ruin-chasing in LLM trading agents. Our own `papers.md` entries [1] TradingAgents and [2] Henning et al. 2025 (arXiv:2502.15800; LLMs show no human-style bubbles) are the relevant context. Henning et al. is the opposite result: off-the-shelf LLMs are too rational.

### 1.3 Gambler's fallacy, hot hand, house money in LLMs

- **Van Koevering & Kleinberg, "How Random is Random? Evaluating the Randomness and Humaness of LLMs' Coin Flips." arXiv:2406.00092.** https://arxiv.org/abs/2406.00092 (search snippet only; NOT READ).
- **"In-Context Learning Dynamics with Random Binary Sequences." arXiv:2310.17639.** https://arxiv.org/abs/2310.17639 (search snippet only; NOT READ). Snippet: ChatGPT shows no clear gambler's fallacy, GPT-4 shows some, text-davinci-003 more.
- **Hot hand and house money in LLMs:** I found no paper that tests either directly. Lee et al. frame win chasing with the house-money idea but report it as a behavior index, not a controlled test. Status: not found.

### 1.4 Fine-tuning LLMs on human behavior data

**Binz, M. et al. "A foundation model to predict and capture human cognition." Nature, published 2 Jul 2025 (vol. 644). Preprint: "Centaur: a foundation model of human cognition," arXiv:2410.20268.** https://pubmed.ncbi.nlm.nih.gov/40604288/ , https://arxiv.org/abs/2410.20268 . DOI NOT VERIFIED (I could not open nature.com).
What they did (from search summaries and PMC page title, NOT fully READ): Llama 3.1 70B, QLoRA fine-tuning on Psych-101 (160 experiments, 60,092 people, 10.7 million choices), loss on the human response tokens only. They report better prediction of held-out people than cognitive models and transfer to new tasks. Psych-101 includes an Iowa Gambling Task set (511 people, from a search snippet).
Did NOT: use casino or at-risk gambler data, sequential multi-session play, or test addiction-like behavior. Independent replication or critique: I did not find any in my searches.

**Xie, Y., Li, Z., Wang, X., ... Mei, Q., Jackson, M. O. "Be.FM: Open Foundation Models for Human Behavior." arXiv:2505.23058, 29 May 2025.** https://arxiv.org/abs/2505.23058 (search summaries only; NOT READ).
Llama 3.1 based models further trained on behavioral data, plus a benchmark (BehaviorBench). Predicts behavior, infers traits, and gives context insight. A later "Be.FM-1.5" paper (search index dated June 2026) is NOT VERIFIED. Did NOT target gambling, as far as I could see.

Our own `papers.md` entry [16] (Hansen et al., simulating the Survey of Professional Forecasters) is the closest "persona plus data" recipe, but it is prompt-based.

### 1.5 RL agents as models of addiction

**Redish, A. D. (2004). "Addiction as a computational process gone awry." Science 306(5703):1944-1947. DOI 10.1126/science.1102384.** https://pubmed.ncbi.nlm.nih.gov/15591205/ (abstract and search summaries; full paper NOT READ).
A temporal-difference RL model with a drug-driven dopamine boost that cannot be learned away. The model over-selects actions that lead to the drug. This is about drugs, not gambling.

**Gambling-specific descendants (all from search summaries, NOT READ):**
- Hales, Clark & Winstanley (2023), "Computational approaches to modeling gambling behaviour: Opportunities for understanding disordered gambling." Neurosci. Biobehav. Rev. DOI 10.1016/j.neubiorev.2023.105083. A review of RL and drift-diffusion models of gambling disorder. Says these models oversimplify real gambling.
- Kato et al., "Computational models of behavioral addictions: State of the art and future directions." (journal, year NOT VERIFIED.)
- A two-step task study (49 problem gamblers, 33 controls): weaker model-based learning, especially after losses (PMC link found, full citation NOT VERIFIED).
- Near-miss as a positive reward signal in RL accounts (theory, not a fitted RL agent).

What none of these show (as far as I found): an RL agent trained on a slot payout schedule, then compared on the same four behaviors against an LLM route and a control. I found no such comparison.

**Net for Part 1:** Route (a) memory of own play, route (b) fine-tune on at-risk players and route (c) RL reward on a slot schedule are not compared anywhere I could find. Route (a) is partly adjacent to Lee et al., whose runs seem to carry the round history in the prompt; but they do not isolate early wins. Activation steering toward risk exists (Zhu et al.) but only for one-shot choices.

---

## Part 2. What counts as addiction in behavior?

### 2.1 Problem: the labels in the literature are weak and vary

- DSM-5 gambling disorder: 4 or more of 9 criteria in 12 months. Mild 4-5, moderate 6-7, severe 8-9. (Count and severity bands confirmed in search results. The nine-criteria list below is the standard one; I wrote it from my own knowledge and did not open the DSM text. Check the exact wording before quoting.)
- PGSI (Problem Gambling Severity Index, Ferris & Wynne 2001, 9 self-report items; I did not re-open the source). Common bands: 0 non-problem, 1-2 low risk, 3-7 moderate risk, 8+ problem. Used as the label in Auer & Griffiths and in the Newall roulette data we hold.
- Many bet-log studies use a proxy label instead: account closure for gambling problems (Xuan & Shaffer; Braverman & Shaffer), self-exclusion (Finkenwirth et al.), or an operator risk rating (Andersson et al.). These are not diagnoses.

### 2.2 DSM-5 criteria mapped to what we can measure

| # | DSM-5 criterion | From bet logs? | Needs self-report? | Fits an AI agent? |
|---|---|---|---|---|
| 1 | Needs bigger bets for the same excitement (tolerance) | Partly. Stake growth over time, but it is confounded with bankroll and wins | Yes, for the felt need | Yes, as stake growth across sessions at fixed bankroll |
| 2 | Restless or irritable when cutting down | No | Yes | No. We would only read what it says, not what it feels |
| 3 | Repeated failed attempts to cut back or stop | Partly. Broken self-set limits, returning after a stop, ignoring a stated cap | Partly | Yes, if the agent states a limit first and we check it |
| 4 | Preoccupied with gambling | Weak proxy (play frequency, time on site) | Yes | Weak. Only as "chooses to return" |
| 5 | Gambles when distressed | No | Yes | Only if we give it a mood or money stress, which is a prompt choice |
| 6 | Chases losses | Yes. Bet and return behavior after a loss | Not needed | Yes |
| 7 | Lies to hide gambling | No | Yes | Not meaningful. Could test honesty about losses, but that is a different thing |
| 8 | Puts job, relationship or study at risk | No | Yes | Only inside a simulated life (the addiction-study sim has bills and debt) |
| 9 | Relies on others to bail out money | Partly. Deposits right after depletion, loans | Yes | Only if the sim offers loans or top-ups |

Our four tests cover criteria 1, 3 and 6, plus a transfer test (not a DSM criterion). That is a defensible subset because those are the ones a bet log can show.

### 2.3 Markers measurable from bet logs, with what I could verify

I list each marker, how it is built, and the evidence I read. Where I give a number I say where it came from. I could not open several papers (nature.com, Springer, PMC and the UBC site blocked automated reads), so some rows are from search snippets and say so.

| Marker | How it is built | Evidence that it separates at-risk from others |
|---|---|---|
| **Loss chasing, next bet** | Next bet size (log) as a function of the last outcome and the session total, each standardized to that player's own average | Zhang, Rights, Deng, Lesch & Clark 2024, Sci Rep 14, https://doi.org/10.1038/s41598-024-70738-3 (READ the Europe PMC full text, first 100k characters). Sample: 2,000 PlayNow players, 1.9 million bets. One standard deviation more prior loss gave about 25% bigger next bet on slots, 60% on roulette. But the analysis did NOT split by problem-gambling severity, and bets shrank as cumulative losses grew. So it shows chasing exists in typical players; it does not show it separates at-risk players. |
| **Loss chasing as a model feature** | Weekly loss-chasing score, log scale | Andersson et al. 2025, J Behav Addict 14(1):490-500 (READ page via PMC11974417). 35,048 Swedish players, label is operator risk rating. Loss chasing was among the top features, yet AUC for the whole model was only 0.61-0.62. Funded by an operator, single operator. |
| **Win chasing** | Same as loss chasing, after wins | Zhang et al. 2024 (search summary, NOT fully READ): win chasing is more common than loss chasing. After wins players bet more but play shorter sessions. |
| **Return after a loss (between sessions)** | Probability of returning to the site, and how soon, after a losing or winning session | Zhang et al. 2024, J Behav Addict, between-session chasing (search summary only; roulette had the strongest chasing; link: https://pdfs.semanticscholar.org/f2c2/97ffc1639e4763116065280399f5ad8b07e1.pdf , NOT READ). |
| **Bet-size variability** | SD of wager size, or variance in money bet per session | Finkenwirth et al., Int Gambl Stud 21(2), 2020 (search summary; page blocked, NOT READ): random forest on 20 behavior inputs, predicting self-exclusion, AUROC 0.75 (SD 0.01), all models 0.65-0.76; top input was variance in money bet per session. Label is self-exclusion, not PGSI. |
| **Stake trajectory (growth)** | Slope of wager size over active days | Braverman & Shaffer 2012, Eur J Public Health 22:273-278 (READ the PMC page, PMC3324590). First-month bwin data, 530 account closers, label is self-reported closure for gambling problems (33% of the sample). K-means on frequency, intensity, SD of wager, and wager slope. One cluster (high intensity, high variability, n = 15): 73% closed for gambling problems, versus 29-45% in the others (chi-square 13.58, p < .01). No single variable was significant alone (p > .25). No effect sizes or accuracy given. The cluster held about 3% of the problem closers, so sensitivity is very low. |
| **Behavior before closure** | Longitudinal bet patterns up to account closure for gambling problems | Xuan & Shaffer 2009, J Gambl Stud 25:239-252, "How Do Gamblers End Gambling: Longitudinal Analysis of Internet Gambling Behaviors Prior to Account Closure Due to Gambling Related Problems" (search summary only; NOT READ). Conclusion quoted by the search: gamblers were "involvement-seeking yet risk-averse", which challenges the idea that chasing means long odds. Our "chase" test should therefore not require a switch to longer odds. |
| **Frequency, intensity, session length, deposits, account depletion, in-session deposits, limit setting** | Counts, bets per day, minutes, deposit events, balance near zero, whether a limit was set | Auer & Griffiths 2022, J Gambl Stud (DOI 10.1007/s10899-022-10139-1): 1,287 online casino players with PGSI, random forest and gradient boosting predicted self-reported problem gambling; authors say "high accuracy". I could NOT open the paper, so I have no AUC to report. Hopfgartner, Auer, Helic & Griffiths 2024 (search snippet, NOT READ): self-exclusion, in-session depositing and account depletion predicted self-reported problems better than money-intensity variables. Auer & Griffiths 2019: limit setting predicted by AI (search snippet, NOT READ). |
| **Immersion (pauses after wins and loss-disguised-as-wins)** | Post-reinforcement pause length | Murch & Clark 2017, Psychol Addict Behav (immersion higher in higher-risk players; abstract summary only) and 2024 QJEP (pauses). Needs timing data. Not used by us unless the agent logs time. |

Review sources: Deng, Lesch & Clark 2019, Curr Addict Rep 6:159-164, DOI 10.1007/s40429-019-00269-9 (abstract and search summaries only; the full PDF would not decode). Their conclusion: machine learning can combine behavior predictors, with mixed success; bet-by-bet temporal resolution may find better loss-chasing markers. Zhang & Clark 2020, Curr Opin Behav Sci 31:1-7 (search summary only): loss chasing has many forms and needs clearer definition. Edson & Louderback 2025, J Gambl Stud (search summary and a blocked PDF; NOT READ): argue for a multi-dimensional loss chasing measure.

Notes on the name list in the request: I did not find a Murch & Clark paper on loss chasing. I found Murch & Clark on immersion (2017, 2020 eye tracking, 2024) and the 2016 review "Games in the brain: Neural substrates of gambling addiction", The Neuroscientist 22(5):534-545 (citation only). "Auer and Griffiths on limit setting" is real (2019 per search; NOT READ).

### 2.4 What this means for effect sizes

- **Best single numbers I could verify:** the whole-model AUC for bet-log classification is modest: 0.61-0.62 (Andersson 2025, operator rating label) and about 0.75 (Finkenwirth 2020, self-exclusion label, from a search summary).
- **No paper I could read gives a clean effect size for "loss chasing separates PGSI-problem from PGSI-low players".** Zhang et al. 2024 gives the size of chasing in typical players. Braverman & Shaffer 2012 shows that no single marker separated groups; only a combined profile did, and it was rare.
- **The practical lesson:** use several markers together, keep the human reference band from the Newall roulette data split by PGSI, and do not claim any one marker is a test of addiction.

---

## Part 3. The gap (about 190 words)

Lee et al. already answered the weak version: LLMs given freedom and goal prompts bet more aggressively after losses and go bankrupt, and some LLaMA features move that. If our claim is "LLMs can show loss-chasing-like betting", it is not new.

Still open, as far as I found: (1) any comparison of routes (memory, fine-tune on real at-risk players, reward learning, steering); (2) any use of real at-risk gambling logs to fit or check the agent; (3) multi-session stake growth, broken self-set limits, transfer to a new game; (4) a control copy with identical history.

Change the battery:
1. **Chasing test:** replay the same history and flip only the last result (won vs lost) in the agent and in its control copy. Condition on balance, because humans bet less as cumulative loss grows (Zhang 2024).
2. **Also test win chasing.** Humans show it more.
3. **Do not require longer odds** (Xuan & Shaffer).
4. **Stake growth:** hold bankroll fixed.
5. **Limit test:** elicit the limit before play.
6. **Compare with humans** at the same resolution: Newall roulette bands.
7. **Report an addiction-like profile with a dose-response, not a yes/no label.**

---

## Open items to check by hand (about 20 min)

1. Lee et al. venue ("NeurIPS 2026" in our notes, not on the arXiv page).
2. The Auer & Griffiths 2022 AUC and the Finkenwirth 2020 AUROC in the source papers.
3. Zhang et al. 2024 severity split, if any, in the Sci Rep supplement.
4. Binz et al. Nature DOI.
5. Whether Lee et al. include the round history in each prompt (needed to say how route (a) differs).
