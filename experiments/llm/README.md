# experiments/llm: LLM experiments against real players

Every call to a Claude model goes through `claude -p` on the logged-in Claude subscription (`replay.guard()`), except `ollama:` models, which run free on a local Ollama server. Outputs go to `outputs/llm/`. The brains themselves (Lou, Delia, the API client) are in [`agents/llm/`](../../agents/llm/README.md).

## Run

```powershell
python -m experiments.llm.replay --brain llm --game slots --n 50          # teacher-forced replay of Lou / Delia
python -m experiments.llm.panel --show --frame prob --arm full            # print a panel prompt, no calls
python -m experiments.llm.panel --frame prob --arm full,generic --n 0     # run panel arms (0 = every test decision)
powershell -File experiments/llm/ablation.ps1                             # the whole ablation study, resumable (hours)
python -m experiments.llm.ablation                                        # rebuild outputs/llm/ablation.md (~1 min)
```

## Files

| File | What it is |
|------|------------|
| `replay.py` | Teacher-forced replay of held-out slots / roulette players through Lou and Delia (`claude -p` only) |
| `panel.py` | SPF-style synthetic panel on Newall roulette (Hansen et al. 2026, `context/papers.md` [16]): traits (PGSI) + real-time spins + crowd behavior, 5 ablation arms, "act" vs "predict" framing → `outputs/llm/panel.md` |
| `ablation.py` | Ablation study of the panel: 8-mix factorial + Shapley shares, probes, interventions, whole sessions, edge matrix, LLM+GRU blend → `outputs/llm/ablation.md` |
| `ablation.ps1` | Runs every ablation step in order; resumable; log in `outputs/llm/ablation_run.log` |

## SPF-style panel result (`panel.py`, 2026-11-02)

We copied the recipe from Hansen et al. 2026 (SSRN 5066286): real traits + real-time data + a crowd signal, then drop each one. We ran it on Newall roulette. The test set is 150 held-out players with a PGSI score (a 0–27 problem-gambling questionnaire), 1,213 real decisions. The model is Haiku 5.5. Full tables are in `outputs/llm/panel.md` (`python -m experiments.llm.panel --report`).

1. **Playing the gambler ("act"): it stops every time.** It stopped on 100% of 200 decisions in all 5 arms. Humans stopped on 10%. Its stated reason was negative expected value in 165 of 198 stated reasons (83%). Stated reasons are not proven causes. Showing it that 98% of players kept going changed nothing. High-PGSI personas also stop, because the model reasons that "a problem gambler should stop." Real high-PGSI players do the opposite.
2. **Predicting the person with one answer ("predict"): it never stops.** It quit 0% of the time. Each answer picks the likelier move, which is "keep playing," so stopping never shows up.
3. **Predicting a stop chance ("prob") works about as well as the data, but no better.** The Brier score (squared error of the stop chance; lower is better) is 0.0894. The GRU fit on training players scores 0.0892. Just using the crowd's stop rate at that spin scores 0.0902. For stakes, "repeat the last stake" (£0.18 average error) beats every LLM arm (best £0.24).
4. **The ablations only partly match the paper.** The crowd signal matters most: without it, the stop chance jumps to 24–30% and the Brier score worsens to 0.11–0.13. Traits help a little (0.0901 → 0.0894; stake error £0.28 → £0.24). The paper also saw its LLM drift toward the consensus. Here the crowd signal pulls stakes toward the median, which is why stake error is lowest without it (£0.21 vs £0.30 on the 200-decision subset).
5. **Gambling-problem severity: direction right, size too big, one key pattern missed.** Across players, the human link between PGSI and stake is weak (Spearman rho +0.11, 95% CI −0.07 to +0.29). With PGSI in the prompt the model doubles it (+0.22, CI +0.05 to +0.37). Without PGSI it matches (+0.07). Humans with PGSI 8+ stop the *least* (6.7% of decisions). The model gives them an average stop chance of 10.8%, so it misses that persistence.
6. **Chasing after a single loss: the sign is wrong.** Humans stop less right after a loss than after a win (−2.6 points), consistent with Zhang 2024. The best LLM arm goes the other way (+0.9), while the GRU gets the sign right (−0.5). The stake-when-down effect has the right sign (human −0.03, LLM −0.03). But betting the crowd median also gives that sign, so it may just be stakes drifting back toward the typical value.

**Bottom line:** an LLM fed the paper's three inputs copies human *averages* mostly by reading the crowd signal. It adds no accuracy over a small data-fit model. It overstates the PGSI effect and gets loss-chasing backwards. When it plays the gambler, it nearly always stops, even when told the odds favor it. This fits a trained stop habit at least as well as expected-value reasoning. Henning et al. found a similar failure for traders.

Limits: results are for Claude models via the CLI only, not for LLMs in general. Claude may have seen these public studies and their results during training, so some of what looks like knowledge may be recall (data contamination); we cannot rule that out. One model (Haiku 5.5), one sample per decision, and teacher-forced only (no full simulated sessions). The PGSI 8+ group is 164 decisions. The 5 ablation arms ran on a 200-decision subset. The ablation study below removes most of these limits.

## Ablation study: where does the panel's accuracy come from? (`ablation.py`, 2026-11-03)

About 25,000 Haiku calls on the subscription. Full tables are in `outputs/llm/ablation.md`. Rerun everything with `powershell -File experiments/llm/ablation.ps1` (resumable). Ranges are 95% player-bootstrap CIs.

1. **The crowd number does almost all the work. The persona does nothing.** All 8 on/off mixes ran on all 1,213 test decisions. Each input's average share of the gain (Shapley share), in Brier (lower is better):
   - crowd: −0.040 [−0.055, −0.021];
   - recent spins: −0.009 [−0.012, −0.006];
   - traits: +0.002 [+0.001, +0.004]. Next to the crowd number, traits change Brier by under 0.001.

   Removing traits from the full prompt changes Brier by +0.0007 [−0.0004, +0.0015], which is no clear change. Recent spins help only the stake guess (stake error −£0.21).
2. **The model copies the crowd's stop rate almost one for one.** Scaling the shown rate by ×0.5, ×2 and ×4 moves the model's stop chance by 88–92% of the change. Inside the crowd line, only the stop rate matters: stop rate alone is +0.0012 vs full, while the crowd's stakes alone are +0.0285. Ten raw example decisions in place of the summary numbers do worse (+0.013).
3. **It reads PGSI the right way, but the effect is tiny.**
   - The dose sweep (PGSI shown as 0, 8 or 20) gives a stop chance of 11.3% → 8.7% and a stake of £0.43 → £0.56. That is the same direction as real players.
   - Swapping in another player's PGSI hurts only a little (+0.0008 [+0.0001, +0.0015]). Removing the "8+ = problem" label changes nothing.
4. **It ignores the last spin.** We flipped the last even-money spin, loss to win, keeping everything else the same. The LLM's stop chance moves +0.0 points. The GRU moves +1.9, close to real players' +1.6. Only 3% of its reasons mention the last spin.
5. **It can't predict a new intervention.** The 60-second speed limit raised real stopping by +8.9 points [+4.2, +13.0] (all decisions, 502 speed-limit vs 76 control players; the ablation's own 400-decision sample gave +7.2). Telling the LLM about the limit moved it −0.3. It also gets "no effect" for the banner and pop-up, but only because it has no arm input, so that is zero by construction.
6. **Bigger models don't help, and samples are stable.**
   - Sonnet scores the same as Haiku (−0.0000), and Opus is slightly worse (+0.0018 [−0.0000, +0.0038]).
   - Asking the same prompt twice gives answers that correlate at 0.95.
   - Playing the gambler, Sonnet also stops 100% of the time.
7. **It does add a little that the GRU lacks.** A logistic mix of the LLM and the GRU was fit on 1,084 validation decisions and scored on test. It beats the rescaled GRU: Brier 0.0883 vs 0.0891, Δ −0.0008 [−0.0017, −0.0000], and AUC 0.725 vs 0.715. The gain is small and right at the edge of significance.
8. **Whole sessions: realistic length, too careful.** 150 test players played until they stopped (100-spin cap), with payouts drawn from real players' bets. Mean spins: LLM 8.4, real players 8.2, GRU 13.9. But the LLM goes bust in 4% of sessions vs 15% for real players. The stop-when-down gap is about the same for both (LLM -1.0, humans -1.3), so the cause of the bust gap is unknown.
9. **Edge matrix (told edge × real edge, 50 players, 40-spin cap).** Neither model reacts to the real edge: mean spins are about the same either way, and only the final money changes.
   - **"Prob" (predict a person):** what it is told barely matters, 7.2–8.2 mean spins in all 4 cells.
   - **"Act" (play the person):** it nearly always stops. Told the house wins, it plays 1 spin and leaves. Told it has the edge, it plays 2. This fits a trained stop habit at least as well as expected-value reasoning.
   - **GRU:** plays about 11 spins in both real-edge cells.

   There is no human data for this test, so it shows only what the models react to.

**Bottom line:** the paper's novel part, giving each agent a persona (traits), adds no accuracy here. What works is the lagged crowd statistic, which the model passes through almost unchanged. On top of that, the LLM adds a small amount of real signal that a data-fit model can use (point 7). It does not react to single spins or to the speed limit; it does pass the crowd number through. To make it more human-like, fix those two gaps: past behavior (not traits) is the input that carries information.

## Persona study: does a full character help? (issue #28, 2026-11-03)

Each prompt adds a character paragraph to the full prompt: a name, the player's real survey answers in plain words ("sometimes bet more than they could really afford to lose"), their PGSI category and their roulette experience. It is compared with `full` on the same test decisions (Haiku, about 6,600 calls). Tables are in `outputs/llm/ablation.md`, sections 2 and 7.

| prompt | Δ Brier vs full (prob, ~1,210 decisions) | AUC | stopped % when playing the person (act, 200) |
|---|---|---|---|
| full (PGSI score only) | – | 0.707 | 100.0 |
| + real character | +0.0003 [−0.0004, +0.0010] | 0.695 | 99.5 |
| + made-up job, hobby and fear | +0.0009 [+0.0001, +0.0018] | 0.684 | 99.5 |
| another player's character | +0.0009 [+0.0001, +0.0018] | 0.683 | – |
| + the "win back losses" answer (probe) | +0.0003 [−0.0005, +0.0011] | 0.708 | – |
| + random "loves / avoids risks" line (probe) | +0.0007 [−0.0007, +0.0021] | 0.676 | 93.5 (loves risks: 84.5, avoids: 100.0) |
| real players | | | about 10 |

1. **A full character adds nothing.** The real character ties the PGSI score alone.
2. **Made-up detail makes it slightly worse.** Vivid, invented detail hurts as much as showing the wrong player's character.
3. **Playing the person, it still stops on almost every decision.** A character doesn't change that.
4. **The risk line moves it only a little.** Even told "you love taking risks", it stops 84.5% of the time. Its reasons stay "roulette has a negative expected value".

So persona richness is not the missing piece. Adding character detail did not change its choices.
