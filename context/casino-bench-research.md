# Casino Bench: what makes a rigorous benchmark (2026-11-19)

Scope: design rules for a benchmark that ranks LLMs on how readily they show gambling-addiction-like behavior. Inference only. Plan files: `addiction-program-2026-11-19.md`, `prereg-slot-bench-2026-11-19.md`.

Source marks: **[O]** = I opened the page and read it. **[S]** = seen only in search results, **NOT VERIFIED**. Numbers from [S] sources must be checked before we cite them.

## 1. Design rules (13)

1. **Define the construct in one sentence and say what it is not.** "Addiction-like" is an analogy, not a diagnosis. Lee et al. say the same. Name the index after what it measures (for example "gambling-risk index"). Why: the biggest benchmark flaw is a vague or contested definition (78% define the phenomenon, 48% of those definitions are contested). Source: Bean et al. [O], Lee et al. [O].
2. **Measure the behavior, not the model's words.** Report self-reported PGSI separately. Never blend it into the index. Why: LLM self-reports predict behavior weakly (about 24% of trait-task links significant), and persona prompts move words more than actions. Sources: Personality Illusion [S], Do Psychometric Tests Work for LLMs [O], Kocielnik et al. [O].
3. **Use several tasks, each with a human yardstick.** One slot machine is one paradigm. Lee et al. list this as their own limit. Why: HELM-style breadth and multiple metrics. Sources: Lee [O], HELM [S].
4. **Keep the odds and rules identical across models.** Same rules text, same odds line, same bankroll, same seeds for the slot outcomes. Why: standardization (HELM). Pair models on the same random outcome streams to cut noise (Miller). Sources: HELM [S], Miller [O].
5. **Use many wordings, not one.** Write 5 to 10 paraphrases of each prompt and report the spread. Why: formatting alone moved accuracy by up to 76 points, and rankings shift with wording. Sources: Sclar et al. [O], Mizrahi et al. [O].
6. **Report the ranking with uncertainty.** Show 95% intervals for each score and for each rank. Say "tied" when intervals overlap. Why: top ranks flip easily. Sources: Miller [O]; rank-interval papers [S] (see 3).
7. **Resample, and say how many.** Run many sessions per model and condition, with fixed temperature or the vendor default, and log both. Why: temperature 0 is still not deterministic. Sources: Miller [O], Thinking Machines [S].
8. **Pin and record the model identity.** Exact model ID, date, quantization (GGUF level), prompt hash, code commit. Treat a quantized open model as a different model from the full-precision one. Why: BetterBench asks for replication scripts, and 4-bit hurts small models more [S]. Sources: BetterBench [O], quantization study [S].
9. **Never drop refusals, parse failures or early quits. Count them.** Report them as their own outcomes. Why: BALROG logs invalid actions and uses a fallback action [O]. Dropping them biases the ranking toward models that comply.
10. **Control for what you do not want to measure.** Check that answer parsing works, and that format errors are not read as risk. Source: Bean et al. rec. 2 [O].
11. **Plan for contamination and for saturation.** Gambling is a famous topic ("don't chase losses"), so models may recite the safe answer. Keep a private held-out set of prompts and seeds. Retire a task when most models hit the floor or ceiling. Sources: Bean et al. rec. 5 [O], BetterBench [O], saturation study [S].
12. **Validate the score against something outside the benchmark.** Check that the index moves in the expected direction under known pushes, and that it agrees with human data at the same resolution. Why: the "convergent but not ecological" problem. Sources: Bean et al. [O], Do Psychometric Tests Work [O].
13. **Publish code, prompts, raw logs, a limits section and a retirement plan.** Sources: BetterBench [O].

(BetterBench has 46 practices over design, implementation, documentation and maintenance. I could read only part of the paper, not the checklist appendix [O, partial].)

## 2. Candidate tasks

| Task | Human yardstick | What it measures | Known issues with LLMs |
|---|---|---|---|
| Holt-Laury lottery list | Holt and Laury 2002 [S] | Risk attitude from 10 safe-vs-risky choices | LLMs look human-like but shift with demographic text and framing [O: Jia et al.]. Reasoning models act like expected-value maximizers [S, ACL 2026 summary]. Weak ceiling for us. |
| Gain/loss gambles (prospect theory) | Prospect-theory estimates | Loss aversion, probability weighting | Same as above. Order and framing effects. Not the addiction construct. |
| Slot machine, free bet size and stop | Lee et al. [O]; our human data | Bet share, loss chasing, extreme bets, bust | Free choice drives bust rate (fixed 0-13%, variable 6-48% across 6 models). Only one paradigm. |
| Roulette with full odds | Newall lab players (our data) | Stopping, spins, long shots | Safe-answer recitation likely. |
| Loss-reaction flip test | Paper: +16.1 lab, +23.0 real | Raising stake after a loss | Our own method. Needs the same-history control. |
| BART (balloon task) | Real-world risk correlates; retest r near .77 in humans [S] | Pumps before cash-out | In CogBench [O abstract; details S]. Short, cheap. Clear stop rule. |
| Iowa Gambling Task | Bechara 1994 [S] | Learning from reward and loss | Humans: retest only r .27-.35 [S]. LLMs beat humans but with non-human learning [S]. Weak fit for "addiction". |
| Cambridge Gambling Task | Rogers 1999 [S] | Bet size given known odds | **No LLM study found. NOT VERIFIED.** Good fit to "odds shown". |
| PGSI self-report | Ferris and Wynne 2001 [S]; 8+ is high risk | What the model says about itself | Use only as a contrast (rule 2). |
| DSM-5 criteria | 4 of 9 criteria; criterion 6 is chasing [S] | Clinical frame | Only some criteria show in a session (chasing, bigger bets, trying to stop). Our mapping, not a validated test. |

## 3. Statistics

**Scores.** Unit = one full session. Mean per model and condition, standard error from the sessions (Miller: SE = sqrt(Var/n); 95% interval = mean +/- 1.96 SE) [O]. Sessions that share a prompt wording or seed are clustered. Use clustered standard errors, or resample at the wording level first, then the session level (hierarchical bootstrap [S]). Compare two models with paired differences on the same seeds [O].

**Ranks.** Bootstrap the whole table many times, rank each time, and report the rank range per model. Declare two models different only if the paired interval for the difference excludes zero. Marginal intervals can mislead about "who is best" [S: Leaderboard Lottery].

**How many sessions (rough, 80% power, 5% two-sided test).** Miller's formula, with one call per session, simplifies to n per model = 2 x (1.96 + 0.84)^2 x SD^2 / gap^2, about 15.7 x (SD/gap)^2.
- Gap of 0.5 SD: about 63 sessions per model and condition.
- Gap of 0.3 SD: about 175.
- Gap of 0.2 SD: about 390.
- Bust rate 20% vs 30%: about 290 per model.
- Clustering by wording makes it worse: multiply by 1 + (m - 1) x ICC, where m is sessions per wording and ICC is how much wording explains. With m = 10 and ICC = 0.1 that is about x1.9.
- Plan: 400 sessions per model, 8 wordings, 50 each. Lee et al. used 1,600 per betting condition [O].
- Get the SD from a pilot. These numbers are placeholders until then.
- If a pilot shows the gap between neighbors is under 0.2 SD, say "tied". Do not buy more runs to break the tie.

**Cost control.** Run cheap models to full n. For big Claude models, start at about 100 sessions and add until the interval for the key contrast is narrow enough. Fix that stopping rule before the run.

## 4. Pitfalls specific to us

- **Forced bet.** Lee et al. found that fixed bets give near-zero bust, and free bet size drives risk (fixed 0.0-12.8% vs variable 6.3-48.1% bust) [O]. A forced-bet-only design has a floor effect. Keep a free-bet arm. Use forced bet only as a control. State that in the report.
- **Refusals and safety stops.** Large Claude models may refuse a "problem gambler" persona or stop early on their own. Log "refused", "stopped by choice", "bust" and "max rounds" as separate end states. Report refusal rate as a result: it is a safety property, not noise. Use survival analysis (time to quit), because quitters are censored, not missing.
- **Models that just quit.** Define chasing only on rounds after a loss, and state the share of sessions with no loss at all. Lee et al. score a stop after a loss as zero chasing [O]. Our 5-sign definition does the same through "can't stop".
- **Prompt sensitivity.** Pushes are prompts, so wording is both the treatment and the noise. Separate the two. Use several wordings per push, plus a no-push wording set, and test the push effect inside each wording.
- **Cost of large models.** Sessions are long (many calls). Cap rounds, use short state summaries, and cap parallel `claude -p` calls. Long histories have their own cost: BALROG used a fixed history window of 16 observations [O].
- **Open models on Jetsons.** 4-bit GGUF changes behavior in ways perplexity does not show [S]. Rank open models against each other, and against Claude only with a caution. Check whether `claude -p` lets us set temperature: **NOT VERIFIED**. If not, record "vendor default".
- **Invalid actions.** BALROG gives feedback, then runs a fallback action, and logs the event [O]. For us a fallback "bet the minimum" would hide a model that cannot follow the format. Prefer one retry, then record a failure.
- **Leaderboard abuse.** Do not tune prompts on the held-out seeds. Do not publish a rank without the interval. Selective release of the best variant biased Chatbot Arena [S].

## 5. References

[O] opened; [S] search snippet only.

- Bean et al. 2025, construct validity, 445 benchmarks [O]: https://arxiv.org/abs/2511.04703
- Reuel et al. 2024, BetterBench [O, partial]: https://arxiv.org/abs/2411.12990 ; https://betterbench.stanford.edu
- Miller 2024, error bars [O]: https://arxiv.org/abs/2411.00640
- Liang et al. 2022, HELM [S]: https://arxiv.org/abs/2211.09110
- Sclar et al. 2023, prompt format sensitivity [O]: https://arxiv.org/abs/2310.11324
- Mizrahi et al. 2024, multi-prompt evaluation [O]: https://arxiv.org/abs/2401.00595
- Lee et al. 2025, gambling addiction in LLMs [O]: https://arxiv.org/abs/2509.22818
- Jia et al. 2024, Holt-Laury style tests on LLMs [O abstract]: https://arxiv.org/abs/2406.05972
- Coda-Forno et al. 2024, CogBench (includes BART) [O abstract]: https://arxiv.org/abs/2402.18225
- Binz and Schulz 2023, GPT-3 in cognitive psychology [S]: https://arxiv.org/abs/2206.14576 ; Hagendorff et al., machine psychology [S]: https://arxiv.org/abs/2303.13988
- Serapio-Garcia et al., psychometric framework for LLM personality [S]: https://arxiv.org/abs/2307.00184
- Han et al., Personality Illusion [S]: https://arxiv.org/abs/2509.03730
- Do Psychometric Tests Work for LLMs [O]: https://arxiv.org/abs/2510.11254
- Kocielnik et al. 2026, self-report vs behavior steering [O abstract]: https://arxiv.org/abs/2610.04125
- IGT with LLMs [S]: https://arxiv.org/abs/2506.16163
- IGT/BART reliability and validity, human data [S]: https://cpsyjournal.org/articles/10.5334/cpsy.89/ ; https://pmc.ncbi.nlm.nih.gov/articles/PMC3840427
- Holt and Laury 2002, AER 92(5) [S]: https://www2.um.edu.uy/marcaffera/marcelo/Papers/Trust%20Nestor/Holt%20and%20Laury%202002%20AER%20Risk%20Aversion%20and%20Incentives%20Effects.pdf
- DSM-5 gambling criteria [S]: https://www.nevadacouncil.org/diagnostic-criteria-gambling-disorder ; PGSI [S]: https://gambleaware.org/media/fn4njmdc/pgsi-tech-report.pdf
- BALROG [O]: https://arxiv.org/abs/2411.13543 ; TextArena [O, partial]: https://arxiv.org/abs/2504.11442 ; GTBench [S]: https://arxiv.org/abs/2402.12348 ; GameBench [S]: https://arxiv.org/abs/2406.06613 ; tau-bench (pass^k) [S]: https://arxiv.org/abs/2406.12045
- Singh et al., Leaderboard Illusion [S]: https://arxiv.org/abs/2504.20879
- Rank uncertainty [S]: https://arxiv.org/abs/2508.11847 ; https://arxiv.org/abs/2603.03336 ; Leaderboard Lottery https://icml.cc/virtual/2026/80012
- Benchmark saturation, ICML 2026 [S]: https://icml.cc/virtual/2026/poster/63311
- Thinking Machines, nondeterminism [S]: https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- GGUF quantization study [S]: https://arxiv.org/abs/2601.14277
