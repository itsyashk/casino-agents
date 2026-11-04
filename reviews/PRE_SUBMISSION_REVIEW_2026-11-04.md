# Pre-Submission Referee Report

**Paper**: CasinoAgents: Can AI Agents Gamble Like Humans? (project write-up, not yet a paper)
**Authors**: Stephen, Yash, Camilla
**Date**: 2026-11-04
**Review Standard**: Leading Field Journal (computational behavioral science / ML)

Made with the `review-paper` skill from [claesbackman/AI-research-feedback](https://github.com/claesbackman/AI-research-feedback), adapted to a markdown project. Ran 4 of its 8 reviewers: referee (6), advocate (7), skeptic (8) and overclaim check (3). The copy-editing, cross-reference, math and table reviewers (1, 2, 4, 5) were skipped: there is no LaTeX paper yet, and the question was "where is the project lacking", not polish.

Files reviewed: `context/proposal.md`, `context/project-overview.md`, `context/papers.md`, `context/future-plans.md`, `experiments/README.md`, `experiments/llm/README.md`, `outputs/scorecard.md`, `outputs/interventions.md`, `outputs/llm/ablation.md`, `outputs/analysis/poker_tilt.md`, `outputs/integrate/scorecard_cv.md`.

---

## Overall Assessment

The project builds a four-game casino, fits small models and LLMs to real gambling data, and scores them on held-out players. Both contribution reviewers rate it below a top venue as it stands. They agree the interesting part is a gap: models that fit human choices well still miss how humans *react* to a shock (the last spin, a speed limit, a big poker loss). The single most critical issue is that the one causally clean human result, the poker tilt natural experiment, has no agent scored against it. Meanwhile, most recent effort went into prompt ablations on a small, low-signal roulette task, and those can only produce near-zero differences.

**Contribution Rating**: Incremental (advocate) / Insufficient for target journal (skeptic). Crux: whether the act-vs-predict split plus crowd pass-through is new, or a replay of Henning et al. [2] and Hansen et al. [16].

**Preliminary Recommendation**: Desk reject (in current form).

---

## 1. Central Contribution

### Advocate's case (Agent 7)

- **Claim:** a pre-set, held-out scorecard for behavioral fidelity across four games. Data-fit models reproduce human signatures, and LLMs don't. Playing the gambler, the LLM quits; predicting a gambler, it copies the crowd number.
- **Delta over Henning [2]:** the same failure in a second domain, plus a "predict" framing Henning lacks. The same model with the same inputs ties a GRU when it predicts, and stops 100% of the time when it plays. That separates *knowing* how gamblers act from *acting* like one.
- **Delta over Hansen [16]:** a full 2×2×2 factorial with Shapley shares. "Drift to consensus" becomes a measured pass-through (88–92%). There are two tests Hansen-style panels never face: flipping the last spin (LLM +0.0, GRU +1.9, human +1.6) and a held-out trial (real +7.2, LLM −0.3).
- **Delta over Smith et al. [12]:** equity-matched tilt on 195,794 all-ins, plus a site check that finds outcome-filtered records (ONG short-stack loss rate 0.028 vs 0.336 expected).
- **Undersold results:**
  1. The edge matrix shows a *stopping habit*, not expected-value play. It quits after about 2 spins even when told it has a +10% edge.
  2. One cause, three symptoms: it ignores the last spin, so it gets loss-chasing backwards and misses the speed limit.
  3. The PHH outcome-selection warning.
  4. Fit scores (NLL) are blind to a real intervention.
  5. Roulette spins look nearly memoryless, while the gap until the next session needs full history.
- **Rating:** Incremental (upper end). To reach Significant: run the probe battery on a second game, and reframe around the stopping habit.

### Skeptic's case (Agent 8)

- The LLM results restate Henning [2] (too rational) and Hansen [16] (crowd dominates, traits don't). The README admits both.
- The best-NLL model (GRU) gets the slots signatures wrong (0/3 seeds). Memory-1 models beat full memory on roulette, so "GRU fits best in all four games" is false.
- Many human targets are null or flip sign between splits, so "sign ok" measures noise.
- The intervention test passes only where passing is free (no message input → zero by construction). Every model misses the one real effect.
- **Promised but not delivered:**
  - no LLM on the six-signature scorecard;
  - no deliberation result (and act mode is at a 100% floor);
  - no agent scored on tilt;
  - the speed-limit prediction fails;
  - the cumulative-loss target doesn't exist in these data.
- **Reread of the tilt tables:** winners tighten (VPIP 31.6 → 29.0), while losers barely move (32.1 → 32.9). "Tilt after losses" may be winners pulling back.
- **Drop:**
  - more persona and panel arms;
  - the deliberation arm;
  - the edge matrix and model-size sweeps;
  - sign-only scoring against null targets;
  - art and visualization work for the paper.
- **Do:**
  1. poker tilt as a held-out causal test for models;
  2. predict the speed-limit trial from control players' natural pace;
  3. act vs predict as a mechanism study (base vs chat-tuned open model, a fine-tuned model).
- **Rating:** Insufficient for target journal.

### Synthesis

Both agree on three points. The act-vs-predict split and the crowd pass-through are the strongest LLM results. The poker tilt design is the only clean causal asset. The project's own numbers contradict "the LLM is a textbook expected-value maximizer". They disagree on whether the LLM results add enough over [2] and [16]: the advocate says the mechanism is new, while the skeptic calls it a replication. Rating: Incremental (advocate) / Insufficient (skeptic). The change that would most strengthen the contribution: **reframe as "predicting is not responding", and score every agent (data-fit and LLM) on the poker tilt effect and on the speed-limit trial.** Novelty relative to literature not cited in the project has not been verified.

---

## 2. Referee Assessment (Agent 6)

**Part 1: Identification.** Only two parts rest on random variation: poker all-in run-outs and the Newall trial arms.

- **Tilt confounds not addressed:**
  - After a win, the busted seat sits empty, so the table is short-handed and looser play is correct. The +4.2 → +0.8 decay over hands 1–5 matches seat-refill time.
  - Losers have 141 big blinds less afterward.
  - The opponent differs: a doubled-up player vs a newcomer.
  - There are small pre-shock gaps (PFR +0.6).
  - Site and stakes are tangled (25NL is PokerStars only, 100NL is Absolute only).
- **Scorecard:**
  - Targets are often null or flip sign.
  - The "expected" column disagrees with the held-out humans.
  - Model ranges are too narrow, because they reflect simulation noise only.
  - Session signatures are near-automatic when the previous session is an input.
- **LLM panel:**
  - The always-say-10.5% baseline scores Brier about 0.094. The LLM is about 5% better than that, the GRU about 5%, and the crowd rate alone about 4%, so every ablation difference is tiny.
  - The act framing is confounded by the `claude -p` wrapper and by safety training.
  - It covers one vendor and one game.

**Part 2: Required analyses**
1. [CRITICAL] De-confound tilt:
   - match on the number of players dealt in, and drop hands while the busted seat is empty;
   - reweight to the same post-shock stack;
   - placebos: chopped all-ins, and players at the same table who weren't in the hand;
   - a 20-hand pre-trend.
2. [CRITICAL] Score agents (GRU/transformer replay, about 3k LLM decisions) on tilt size, decay, and pattern by equity and stakes.
3. [CRITICAL] Rebuild the scorecard:
   - use held-out human estimates as the target;
   - report distance in standard-error units or an equivalence test;
   - refit models inside the bootstrap;
   - mark "not testable" when the human range includes 0.
4. [CRITICAL] De-confound act vs predict:
   - call raw APIs at a fixed temperature;
   - add 2 more vendors, plus an open model in base and chat-tuned versions;
   - run a non-gambling framing with the same payoffs;
   - sweep the told edge in act mode.
5. [CRITICAL] Make the intervention test real:
   - give the models time features (`play_ms`, `bet_time`), fit quitting vs pace on control players, and predict the 60-second arm;
   - for LLMs, add a same-length placebo sentence and a positive-control sentence.

**Part 2: Suggested analyses**
1. [MAJOR] Report "completeness" (the share of the possible gain, from the constant baseline up to the best model; Fudenberg et al. 2022).
2. [MAJOR] Fine-tune an open LLM on human decisions (Centaur-style), and test off-the-shelf Centaur.
3. [MAJOR] A within-player poker design (players with both a won and a lost all-in), plus a test of "looser until back to even".
4. [MAJOR] Report the deliberation arm and how often it overrides the gut analyst.
5. [MAJOR] Transfer tests (train on Newall 2023 control, test on 2022 control). Explain why free generation inflates the near-miss effect.

**Part 3: Literature gaps** (all unverified; authors must confirm):
- Centaur (Binz et al. 2025) and Binz & Schulz 2023;
- Aher et al. 2023; Argyle et al. 2023; Horton 2023; Park et al. 2024; Dillion et al. 2023; Wang et al. 2025 (LLMs flatten identity groups); Tjuatja et al. 2024;
- recent arXiv work on LLMs and gambling (possibly the closest prior work);
- Peterson et al. 2021 (choices13k); Fudenberg et al. 2022;
- Maia chess (McIlroy-Young et al. 2020);
- Thaler & Johnson 1990; Post et al. 2008; Coval & Shumway 2005; Imas 2016; Palomäki on poker tilt; Croson & Sundali 2005.

**Part 4: Fit.**
- **Targets if refocused:**
  - *Nature Human Behaviour* or *PNAS* for "predicting ≠ responding";
  - *Management Science* for a clean tilt paper;
  - NeurIPS Datasets & Benchmarks for the casino.
- **Now:** a NeurIPS or CogSci workshop for act/predict, or *J. Behav. Addict.* / *Int. Gambling Studies* for tilt.
- **Why it feels off track:** effort moved from high-signal poker data to prompt ablations on a 1,213-decision roulette task that can only give nulls.

**Part 5: Questions to the authors**
1. What is the main claim in one sentence?
2. How much of the +3.9 VPIP effect survives at a fixed table size and stack, and what do chopped all-ins show?
3. What system prompt, tools and temperature does `claude -p` use? Does act mode replicate through a raw API, another vendor, or an open base model?
4. Why does the model stop after about 2 spins when told it has a +10% edge?
5. Is the scorecard target the literature's direction or the held-out humans'?
6. Memory-1 fits roulette better. Doesn't that weaken "GRU fits best"?
7. Where are the deliberation and poker agents? Which research questions are dropped?

---

## 3. Unsupported Claims (Agent 3)

**Overclaiming**
1. [CRITICAL] "textbook expected-value maximizer" / "reads the screen like an accountant": contradicted by the edge matrix (told +10% edge, it still stops after about 2 spins). Say "nearly always stops, even when told the odds favor it; fits a trained stop habit at least as well as expected-value reasoning".
2. [MAJOR] "traits make it slightly worse": the Shapley share comes from one unrealistic mix (traits vs a bare prompt). Next to the crowd, traits change Brier by under 0.001.
3. [MAJOR] "Its reason is always 'negative expected value'": stated reasons are not causes, and "always" has no count behind it.
4. [MAJOR] "knows how a gambler is described but doesn't act on it": claims inner knowledge without a probe. Say "adding character detail did not change its choices".
5. [MAJOR] "never reacts to anything": false. It passes the crowd through, and it moves 2.5 points with the PGSI dose and with framing.
6. [MAJOR] "quits when losing, where real players ride losses down": the stop-when-down gap is −1.0 for the LLM vs −1.3 for humans, about the same. The cause of the bust gap (4% vs 15%) is unknown.
7. [MAJOR] "past behavior carries information": the crowd number is *other players'* behavior, not the player's own.
8. [MAJOR] The blend's "real signal" has no GRU + crowd-rate control. It may just add the base rate.
9. [MAJOR] Poker "no differential leaving": the table shows gone_20 +2.9 [+1.3, +4.7], so the behavior rows are mildly survivor-selected.
10. [MAJOR] "Tilt": the loser-minus-winner gap is mostly winners tightening. The design doesn't separate emotion from changes in stacks and table makeup.
11. [MAJOR] "Models predict no effect for messages, which is right": they predict zero by construction. That is not a test.

**Generalization**
1. [MAJOR] Say "Claude models via the CLI", not "LLMs".
2. [MAJOR] The human sample is 150 Prolific players, one short session, endowed stakes.
3. [MAJOR] The PGSI 8+ pattern rests on 15 players.
4. [MAJOR] "The ablations match the paper": only partly, since traits don't help here.
5. [MINOR] "Every casino game has negative EV": say "house games", "pure money-maximizer".

**Missing caveats**
1. [CRITICAL] Data contamination: Claude may have seen these public studies and their results.
2. [MAJOR] The crowd rate is observer information no player saw. *Checked:* it is computed from training players only (`experiments/llm/panel.py:197`), so there is no test leakage. It still makes "prob" a forecaster, not an agent.
3. [MAJOR] Test-set reuse: about 30 prompt arms were chosen after seeing test results. Confirm the final claims on fresh held-out players.
4. [MAJOR] No multiple-comparison correction across about 30 arms. Results just past zero (persona fluff +0.0009, shuffled PGSI +0.0008) should read as "no clear change".
5. [MAJOR] Score the sign only where the human range excludes zero.
6. [MAJOR] The "size" half of the scorecard is missing (e.g. transformer near-miss +0.135 vs human +0.014).
7. [MAJOR] Signature #1 is reversed in Newall roulette (humans quit *less* when down: −0.034 [−0.057, −0.012]).
8. [MAJOR] Prompt sensitivity: reworded prompts were never tested, and the CLI wrapper adds its own system prompt.
9. [MAJOR] Model ranges reflect simulation noise only.
10. [MAJOR] "GRU fits best" ignores the memory-1 rows.
11. [MAJOR] The last-spin effect is reported three ways (+0.9, +0.0, +1.2). Report all three and explain the difference.

**Statistical vs practical size**
1. [MAJOR] PGSI "doubles it": the ranges overlap.
2. [MAJOR] "Opus slightly worse" / "Sonnet the same": both are no clear difference on 300 decisions.
3. [MAJOR] Gaps of 0.0003–0.0009 on a base of 0.089 are under 1%. State that size.

**Minor**
1. Stale NLL in the proposal (0.401 vs 0.447).
2. Zhang → Banerjee attribution for between-session chasing.
3. "Always stops" → "nearly always".
4. Report headers say `agents.evaluate` instead of `experiments.evaluate`.
5. GRU spins are 13.9 in the closed loop vs about 6.3 in the scorecard simulation.

---

## 4–7. Consistency, math, tables, style

Not run (no LaTeX paper yet). Rerun the full skill once a draft exists.

---

## Priority Action Items

**CRITICAL**
1. **Contribution gap.** Reframe as "predicting is not responding". Score every agent on the poker tilt effect and the speed-limit trial, not on more prompt arms.
2. Reword "textbook expected-value maximizer" everywhere. The edge matrix shows a stop habit. (Agent 3)
3. Add the data-contamination caveat. The speed-limit miss is the only result clean of it. (Agent 3)
4. De-confound tilt: players dealt in, the empty seat, post-shock stack, chop placebo, pre-trend. (Agent 6)
5. Score GRU, transformer and LLM agents on tilt size, decay, and pattern by equity and stakes. (Agent 6)
6. Rebuild the scorecard against held-out human estimates, with distance, "not testable" for nulls, and refit noise. (Agent 6)
7. De-confound act vs predict: raw API, other vendors, open base vs chat-tuned model, non-gambling framing, told-edge sweep. (Agent 6)
8. Make the intervention test real: time features, plus placebo and positive-control sentences. (Agent 6)

**MAJOR**
9. Fresh held-out confirmation set, and a multiple-comparison note for the about 30 arms.
10. Fix the traits, "never reacts", "quits when losing", "knows how a gambler is described" and "real signal" wording. Run the GRU + crowd-rate blend control.
11. Poker: report survivor selection and the winners-tighten reading. Run the within-player design.
12. Signature #1 is reversed in Newall. Score against these humans, not the published sign.
13. Literature: Centaur, LLM-gambling arXiv work, Fudenberg completeness, Coval & Shumway, Maia.
14. Report completeness, the deliberation arm, a fine-tuned open LLM, and transfer tests.

**MINOR**
15. Stale NLL, Zhang/Banerjee attribution, "always stops", `agents.*` paths in report headers, simulator spin-count mismatch.
