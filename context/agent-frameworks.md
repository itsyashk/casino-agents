# Agent Frameworks: what should drive the brains?

> Design argument for the agent brains in `agents/`. Read with `project-overview.md` (scorecard, rules), `future-plans.md` (training notes) and `papers.md` (data caveats).
> Papers are cited by short name + year. PDFs are in `research/`. Two references are **outside** `research/` and are marked *(verify)*. Check them before quoting them in the report.
> Written 2026-10-12. Hardware assumed: RTX 3050 Ti Laptop (4 GB VRAM), 32 GB RAM, 4-core/8-thread i7.

## TL;DR

- **TradingAgents is a template for orchestration, not for fidelity.** It has no training step and it was built to maximize returns. Henning 2025 shows that this kind of LLM setup comes out *more* rational than humans.
- **Core brains: imitation (A) plus hierarchy and player embeddings (B).** They are the only options that fit the data directly, run on this laptop and can be scored at the resolution each dataset supports.
- **LLM arm: TradingAgents-style deliberation with a data-fit "gut" analyst (C).** We use it to measure how far deliberation pulls behavior away from humans. It is not expected to win.
- **RL comes after imitation and is never rewarded with money.** In negative-EV house games, money-RL learns to quit at once. RL is only useful as KL-regularized or moment-matching refinement.
- **Fine-tuned LLM (E) needs a cloud GPU.** An 8B QLoRA does not fit in 4 GB. We park it as a stretch arm.
- **Everything in A+B fits in one 6–8 h overnight run.** The long pole is parsing PHH poker on CPU, not training.

---

## 1. TradingAgents in one screen, and why it fails as-is

**What it does** (Xiao 2024, arXiv 2412.20138):
1. **Analyst team.** Fundamentals, sentiment, news and technical analysts call tools in ReAct style. Each one writes a **structured report** into a shared state, which avoids the "telephone effect" of one long chat.
2. **Researcher debate.** A bull and a bear agent argue for *n* rounds, and a facilitator picks the view that prevails.
3. **Trader.** Reads the reports and the debate, then outputs buy/sell/hold with a rationale.
4. **Risk team.** Risky, neutral and safe agents debate the trade. A **fund manager** approves or edits it.
5. **Two model tiers.** A quick-think model (gpt-4o-mini/4o) handles retrieval and summaries. A deep-think model (o1-preview) handles the decisions. The repo adds a **reflection memory**: after a trade closes, it writes a one-paragraph lesson that the manager reads next time.
6. **No ML training at all.** It costs about 11 LLM calls plus 20+ tool calls per decision. The backtest covers about 3 months, and the authors themselves flag their Sharpe ratios as above the plausible range.

**Why it is a poor fit for *reproducing* humans:**
- **Objective mismatch.** Every layer is tuned for returns. In negative-EV house games, that pushes toward minimum bets and early quitting.
- **Henning 2025 is the direct warning.** LLM agents in experimental asset markets behave in a "textbook-rational" way. They price near fundamental value (MSE about 0.5–6 vs about 430 for human markets), show only muted bubbles, and use less varied strategies. Debate and risk layers add more of the same deliberation.
- **Reflection is a de-biasing loop.** A note like "I lost because I chased" corrects the very biases we want to keep. Humans do not reliably learn from their sessions in this way (Zhang 2024; Banerjee 2025).
- **No calibration hook.** Nothing ties the outputs to a human distribution. All behavior comes from text priors, and those priors are fragile: small vignette changes send GPT-3 astray (Binz 2023), aligned models show "hyper-accuracy" (Aher 2023), and LLM behavior can be steered by endowing it with preferences (Horton 2023).
- **Prompt sensitivity cuts both ways.** Lee 2025 shows that LLMs in a slot game with variable bets *do* chase losses and go bankrupt (6–48% vs 0–13% with fixed bets), and that the effect is amplified by goal-setting prompts. So an unfitted LLM can come out too rational (Henning) or a caricature (Lee) depending on the prompt. Neither result is calibrated.

**What we keep:** structured reports in a shared state, the two model tiers, analyst roles and a memory module. **What we change:** one analyst becomes a *data-fit gut model*, and memory becomes a structured session summary (last outcome, streak, cumulative P/L) instead of free-text lessons.

---

## 2. What "better" means here

Ranked by what the project is graded on:
1. **Scorecard.** Each of the six signatures gets the **sign right** on held-out players, with a small effect-size error.
2. **Teacher-forced likelihood.** NLL of the human's action at recorded states, for unseen players and later observations.
3. **Free-generation realism.** Bet and session-length distributions, Kaplan–Meier survival curves, and **between-player variance** (Henning: LLMs are too homogeneous).
4. **Rule safety.** No future, no hidden cards, no tuning on held-out data.
5. **Cost** on this machine and in API spend, measured as fidelity per dollar.

**Data resolution limits what any framework can fit:**

| Game | Fit at | Data | Signatures it can score |
|---|---|---|---|
| Slots | trial (bet 1–5) | Palmer 2024, 13,140 trials / 219 people, 60 fixed trials | #3 (and #1's bet half) |
| Roulette (RCT) | spin (stake, stop) | Newall 2023 (+ Newall 2022 speed limit) | #1, #5 |
| Blackjack / roulette (eCasino) | **session only** | Banerjee 2025/2026 CSVs, 98k sessions | #2 |
| Poker | action | PHH, 21.6M hands (hole cards at showdown only) | #6 |
| (#4 near-miss persistence) | none | Palmer has fixed trials; Pisklak 2020 is the target | free generation only |

Two consequences:
- Blackjack hit/stand and per-hand eCasino bets **cannot be imitated**. Whatever a brain does per hand, it can only be scored on session totals.
- Signature #1's source data (Zhang 2024) is under an NDA, so we test its *direction* on Newall roulette and Palmer slots.

---

## 3. Candidate frameworks

### (A) Behavioral cloning sequence models: Markov, logistic, GRU, transformer *(contrast: TradingAgents with training and no prompting)*
- **How:** predict the human's next action from the visible history. Logistic/Markov on the last-k outcomes, then a small causal GRU (house games), then a causal transformer (poker only). The loss is the NLL of the human action. In the simulation, the brain *samples* from that distribution instead of taking the argmax.
- **Data:** per-decision rows with only the features visible at that moment (bankroll, last outcomes, cumulative P/L, stake, near-miss flag, message arm).
- **Compute here:** logistic in seconds on CPU. A GRU (≤64 units) takes minutes per house game. Poker transformer (~5–20M params, fp16) at 6·N·D: about 2e16 FLOPs for ~300M action tokens, so **about 2–4 h on the 3050 Ti**. That fits the 4 GB VRAM easily. Parsing PHH (18 GB of text) is the bottleneck at **about 2–5 h of CPU** for a 3–5M-hand subset that excludes iPoker. Do it once and cache it to `data/processed/`.
- **Expected fidelity:** good on #1, #3 and #6 *if* the history window is long enough. A last-outcome-only model **cannot** produce the cumulative-loss half of #1. #4 and #5 pass trivially: near-miss and message are not quit-hazard inputs, so the model predicts zero by construction. Variance between players is underestimated without (B).
- **Leakage risks:** a bidirectional pass over the whole session; normalizing with statistics from the test split. In poker, own hole cards are only known at showdown, so either (i) train a card-blind policy and map its action frequencies onto hand-strength ranges at play time, or (ii) train on the showdown subset and accept the selection bias. Never feed opponents' cards.
- **Cost:** about $0. **Evidence:** Maia 2020 trained on human games instead of engines: >52% move match vs much less for Stockfish and Leela, and rating-conditioned models peak at their own rating bin (our analogue is the stakes gradient). Tiny RNNs 2025: 1–4-unit GRUs beat classical cognitive models, even with about 350 trials per subject when pooled. Dezfouli 2019: RNNs fit individual choice sequences better than Q-learning and can be simulated on-policy. Kolumbus 2019: sequence nets beat behavioral-economics models in repeated games. Peterson 2021: unconstrained nets win only once data is large, which argues for **logistic or tiny GRUs on slots**.

### (B) Hierarchical imitation with player embeddings *(contrast: TradingAgents' roles, here learned from data instead of named in prompts)*
- **How:** the (A) model plus (i) a **learned per-player vector** (dimension 4–16, L2-shrunk; a mixed-effects logistic is its linear special case), and (ii) a **two-level hierarchy**. A session-level model (whether to return and when, session budget and duration) sits above the round-level model (bet, quit). Clusters of the fitted embeddings become the town's "types" ("win chaser", "early quitter"). These types come *from data*, not from a persona prompt.
- **Data:** the same as (A) plus player IDs, with one embedding space **per dataset**, because IDs cannot be linked across games. The eCasino CSVs drive the session level.
- **Compute here:** about the same as (A) plus 10–30%. Inferring a test player's vector takes a few gradient steps on their **first k rounds only**.
- **Expected fidelity:** the best fit on #2 (return-time and wager response to the previous session's outcome) and on survival-curve spread and between-player variance. Otherwise the same as (A).
- **Leakage risks:** fitting embeddings on test players' full histories. Fix: test players get the population mean or a vector inferred from rounds before k, and we score only rounds after k. The "later observations" split must also stay out of embedding fitting.
- **Cost:** about $0. **Evidence:** Kolumbus 2019 (per-player history beats pooled models); tiny RNNs 2025 (multi-subject training with individual differences); Miller 2023 (bottlenecked RNNs keep latent variables interpretable, so the embedding axis can be read as a "chasing slope").

### (C) TradingAgents-style deliberating LLM with a data-fit gut analyst
- **How:** each turn has five parts.
  - **Game analyst** (code, not LLM): odds and EV.
  - **Gut analyst** (the (A)/(B) model): "humans here usually bet 3 (p=0.41)".
  - **Memory analyst** (code): streak and cumulative P/L.
  - **Risk analyst** (quick-think LLM).
  - **Decider** (deep-think LLM).

  We log every decision where the decider **overrides the gut**.
- **Data:** none for training. It inherits (A)/(B) as a tool.
- **Compute here:** none locally. With analysts in code, it costs 2–3 LLM calls per decision (about 3–5k tokens), compared with 11 + 20 tool calls in TradingAgents. One 60-trial slots session is about 150 calls. Score a **stratified sample** (e.g. 30–50 held-out players per game, a few thousand post-shock poker decisions) and state the token budget up front. Price it at current API rates when the budget is set.
- **Expected fidelity:** worse than its own gut whenever it overrides. It will probably get the *cumulative* half of #1 right for the wrong reason (the risk analyst shrinks bets when down) and miss the immediate-loss half. It will likely over-react on #5 (it reads the message literally) and probably invent a #4 persistence effect from folk wisdom. Poker should come out tighter than 2009 humans (#6 too small).
- **Leakage risks:** the LLM may have the papers' findings in its training data, which would make it right for the wrong reason. The gut model must be the one trained without held-out players. The prompt must never contain words like "gambler" or "chase".
- **Evidence:** Henning 2025 (deliberating LLMs are too rational); Lee 2025 (prompt-induced chasing); Park 2023 (memory and reflection make agents *believable*, which is judged by raters, not by fit to data).

### (D) LLM + retrieval of real human trajectories *(TradingAgents' tool use, with the "tool" being a lookup into human data)*
- **How:** embed the current state, pull the k=5–20 most similar **training-player** states, and show what those people did next as few-shot examples. Use a single LLM call.
- **Data:** the (A) feature tables as a kNN index (numpy, CPU, minutes).
- **Compute and cost:** 1 call per decision, with longer prompts. Cheaper than (C).
- **Expected fidelity:** better than a plain LLM, but bounded by kNN. Without the LLM at all, the retrieved actions alone *are* a nonparametric BC model. The interesting test is whether the LLM **deviates from the retrieved humans toward its textbook priors**. That is the "textbook vs data" ablation in its cleanest form.
- **Leakage risks:** the index must exclude held-out players and later observations, and the current session must not be retrieved.
- **Evidence:** indirect only. Centaur 2025 shows that in-context or fine-tuned human data shifts LLMs toward humans. Binz 2023 shows the priors are strong.

### (E) Fine-tuned LLM on human decisions (Centaur-style)
- **How:** serialize each decision state as text, use the human's choice as the target, and train with QLoRA (rank 8). This is how Centaur fine-tuned Llama 3.1 70B on Psych-101: 160 experiments, 60k people, 10.7M choices, 254M tokens.
- **Compute:** Centaur took **about 5 days on one A100 80 GB**. An 8B model (Minitaur-scale) in 4-bit needs about 5+ GB just for its weights, so it **does not fit 4 GB**. Cloud estimate, scaled from Centaur (rough): about 6–12 A100-hours for about 100M tokens, i.e. **tens of dollars**. 1–3B models can run QLoRA locally, but slowly, and they are weak. Inference in the simulation also needs a GPU server.
- **Expected fidelity:** possibly the best LLM-based arm. Centaur beats domain cognitive models on held-out participants (NLL 0.44 vs 0.56). But Centaur was compared against *cognitive models*, not against a tuned GRU on the same data, and our per-game data is 10–1000x smaller than Psych-101. We have no evidence that it beats (A)/(B).
- **Leakage risks:** player-level splits inside the text corpus; the same pretraining contamination as (C).
- **Evidence:** Centaur 2025; Minitaur (8B) is weaker but usable (same paper, Extended Data).

### (F) RL: money reward, and RL refined from imitation
- **Money RL:** in slots and roulette, every bet loses money in expectation, so the optimal policy is **bet the minimum or quit at once**. Blackjack converges to basic strategy plus minimum bets. Poker needs self-play or CFR-scale compute (days on a many-core server for Pluribus-class bots). The result is degenerate for our goal; this is the reason the overview sets the "imitation first" rule.
- **RL from imitation:** start from the (A)/(B) policy and optimize reward minus β·KL(π‖π_BC) (piKL, Jacob 2022 *(verify)*). The useful rewards here are **not money**. Instead:
  - (i) **moment matching** against session-level targets where per-decision labels do not exist (eCasino blackjack/roulette totals, GAIL-style, Ho & Ermon 2016 *(verify)*).
  - (ii) Poker opponents that stay human-like but do not leak chips trivially in self-play.
- **Compute here:** PPO on house games takes GPU minutes to hours. Poker against fixed BC opponents takes hours.
- **Expected fidelity:** cannot beat (A)/(B) on the scorecard unless the reward *is* a scorecard moment, and then the scorecard must be held out from the reward to stay honest.
- **Leakage risk:** tuning β or rewards on held-out signatures.

---

## 4. Comparison

Fidelity key: **yes** = likely right sign; **?** = uncertain; **no** = likely wrong; **triv** = passes by construction (uninformative).

| | A: BC seq | B: hier + emb | C: deliberate LLM | D: LLM + retrieval | E: fine-tuned LLM | F: RL (money) |
|---|---|---|---|---|---|---|
| #1 immediate vs cumulative loss | yes (k>1 memory) | yes | half (cumulative only) | ? | ? | no |
| #2 win > loss chasing (return) | ? (needs session level) | yes | no (textbook) | ? | ? | no |
| #3 near-miss → bet | yes | yes | ? | ? | yes? | no |
| #4 near-miss ↛ persistence | triv | triv | no (invents effect) | ? | ? | triv |
| #5 message has no effect | triv | triv | no (over-reacts) | ? | ? | triv |
| #6 poker looser after big loss | yes | yes | no (too tight) | ? | ? | no |
| Between-player variance | low | **human-like** | low (Henning) | medium | medium | none |
| Trains on this laptop | yes, < 6 h | yes, < 7 h | no training | no training | **no (cloud)** | yes (house) |
| Marginal cost | $0 | $0 | highest API | medium API | GPU rental + serving | $0 |
| Interpretable | logistic yes, GRU partly | yes (embeddings) | reads as text, often unfaithful | partly | no | no |
| Main leakage risk | BiGRU, poker hole cards | test-player embeddings | contamination | index hygiene | split inside text corpus | tuning on held-out |

**Why A+B wins:** these are the only options that (1) are fit by likelihood to the exact data each signature is scored on, (2) respect data resolution by construction (session level vs round level), (3) produce real between-player heterogeneity, (4) run free overnight on this machine, and (5) give a non-LLM bar that every LLM design has to beat. Every paper in `research/related` that models choice data (Maia, tiny RNNs, Dezfouli, Kolumbus, Peterson) finds that fitted sequence models beat theory-driven or engine policies at predicting humans.

## 5. Recommendation (evaluating the build decision)

**Build decision:** (A)+(B) are the core trained brains; (C) is the TradingAgents arm, compared against them; RL is a later refinement on top of imitation; (E) is deferred to cloud. **I agree, with three amendments:**
1. **Per-game model size follows data size.** Slots and Newall roulette: mixed-effects logistic and a ≤32-unit GRU. Ship whichever wins validation NLL; don't ship the GRU just because it exists (Peterson 2021). Poker: transformer. eCasino: session-level model only.
2. **(C) must log the override rate and the gut's probability for every decision.** That turns secondary RQ1 into a number instead of an anecdote. Run (C) with **gut on and gut off** so we know how much the data-fit analyst buys.
3. **Retrieval (D) becomes a switch inside (C).** Gut = model or kNN of real humans. This costs one config flag, not a new brain.

Registry mapping: `baseline` = (A) logistic, `gru` = (A)+(B) GRU, `transformer` = (A) poker transformer (house games fall back to the GRU), `llm` = single call with no gut, `llm_deliberate` = (C), `human_replay` = the replay of held-out human sessions that everyone is scored against.

## 6. Dissent (where the evidence pushes back)

- **(E) is the strongest *LLM* option on paper and is cheap in absolute terms.** Tens of dollars of cloud GPU vs potentially hundreds of dollars of API spend for (C) at full sample. If the question is "can an LLM behave like humans", a fine-tuned 8B is the fairer test than a prompted one, and Centaur 2025 is the only paper here with held-out-participant evidence for LLMs. Deferring it is a budget call, not an evidence call. **Proposal:** after (A)/(B) are validated, spend one cloud session on Minitaur-scale QLoRA for slots and roulette.
- **Pure BC is weak exactly where we have no per-decision labels.** For eCasino blackjack and roulette we only have session totals, so a per-hand brain is unidentified. A moment-matching (simulation-based) fit is the principled way to calibrate it, and that is RL-flavoured. "RL only later" should become "**simulation-based fitting where labels are missing**".
- **#4 and #5 do not discriminate among imitation brains.** They pass by construction. The real test for (A)/(B) is the matched pair: they must predict the speed-of-play limit's *mechanical* effect (Newall 2022: about 4% less bet, about 1.6 fewer spins). If they cannot, "passing #5" is hollow.

## 7. Falsifiable predictions for the scorecard

Each is stated so that it can come out false:
1. **Memory ablation.** A last-outcome-only model (Markov k=1) gets the cumulative-loss half of #1 at about zero or with the wrong sign. The GRU with full-session memory gets the sign right on held-out Newall roulette players.
2. **Single LLM fails #1 in one of two ways:** flat or minimum bets (Henning-type, effect about 0) or escalation when down (Lee-type, wrong sign). *Which one* it does is itself a reportable result.
3. **Deliberation moves bets toward EV.** Compared with `llm`, `llm_deliberate` has lower mean stake and higher quit hazard, and its effect-size error is ≥ the gut model's on at least 4 of 6 signatures. If (C) beats its own gut anywhere, deliberation helped there.
4. **Nudge over-sensitivity (#5).** With the message in the prompt, both LLM arms predict a drop in spins outside the human RCT's credible interval. The imitation brains predict about 0.
5. **Near-miss (#3 vs #4).** (A)/(B) reproduce higher bets after near-misses vs full misses on held-out Palmer players. LLM arms predict a near-miss increase in persistence, which Pisklak 2020 says does not exist.
6. **Win chasing (#2).** (B)'s session model predicts faster return after winning sessions than after losing ones. `llm` predicts the textbook reverse.
7. **Poker tilt (#6).** After an equity-matched big loss, the transformer's VPIP and raise frequency rise and then decay over about 10–20 hands, with a smaller effect at 1000NL than at 25NL. LLM poker shows a smaller tilt than 2009 humans.
8. **Heterogeneity.** The between-agent SD of session length is ≥ 0.7× the human SD for (B) and < 0.5× for the LLM arms (Henning's homogeneity).
9. **Money-RL is degenerate.** PPO with money reward converges to minimum-bet/immediate-quit in slots and roulette. KL-to-BC with large β is indistinguishable from BC on teacher-forced NLL.
10. **Likelihood ordering.** On poker NLL: transformer > GRU > logistic. On slots: GRU within 1% of mixed-effects logistic.

## 8. Can this machine train it? (overnight budget)

| Job | Where | Time (est.) |
|---|---|---|
| Preprocess slots, Newall roulette, eCasino CSVs | CPU | < 10 min |
| Logistic + mixed-effects + GRU (+ embeddings), 3 seeds, 3 house datasets | CPU/GPU | 20–60 min |
| PHH parse of a 3–5M-hand stratified subset (no iPoker) → `data/processed/` | CPU, 4 procs | 2–5 h (once) |
| Poker transformer (5–20M params, fp16, batch ≤256) | 3050 Ti | 2–4 h |
| (C)/(D) evaluation runs | API | budget-bound, not GPU-bound |
| (E) 8B QLoRA | **cloud** 24–80 GB GPU | about 6–12 GPU-hours |

**Verdict:** A+B fit in one 6–8 h night. If the PHH parse runs long, split it into night 1 (parse plus house games) and night 2 (poker transformer). We do not need better GPUs until we do (E) or full-corpus poker over all 21.6M hands.

**Open questions (parked):** the card-blind vs showdown-subset choice for poker imitation; whether to pretrain one shared encoder across house games (a population-level ablation only).
