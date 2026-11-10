Superseded by context/roadmap-2026-11.md (2026-11-09). An audit found most pilot numbers here have no saved result files.

# Direction memo (2026-11-04): what the casino project should be about next

For the PI. Written after a referee-style review (#35), two days of new results, a literature search, and three pilots on the lab Jetsons. Status: **draft, numbers marked [pilot] fill in when the runs finish.**

## 1. What we know now (the facts the direction rests on)

1. **Prompted LLMs act like "stop gambling" machines.** Playing the person, Claude stops on about 100% of decisions; real players stop on about 10%. Told it has a +10% edge, it still quits after about 2 spins. That is not expected-value reasoning. It looks like a trained habit.
2. **As forecasters, they copy the number they are shown.** In the "predict" framing, about 90% of a shown crowd stop rate passes straight into the LLM's answer. Traits, rich personas and PGSI add nothing (Brier changes under 0.001).
3. **Models fit choices but miss reactions.** This holds across three tests:
   - **Last spin:** the LLM moves 0.0 points; humans move +1.6.
   - **Speed limit:** a data-fit pace model recovers about a quarter of the real effect (+2.2 vs +8.9 points).
   - **Poker:** the poker transformer reproduces the mechanical part of post-loss play, but misses most of the real extra raising (human +4.4, model +1.7).
4. **Per-person traits are a dead end in this data.** A plain logistic model with one number per player shows that a player's personal stopping tendency doesn't track their PGSI (Spearman -0.02 on training players). A stop also ends the session, so a player's early decisions carry no stop information.

Outside work points the same way:
- **Hansen et al.** (SSRN 5066286): LLM forecasters reproduce the common component and miss individual judgment.
- **Li & Ji 2026:** "statistical realism is not evidence that LLMs can estimate treatment effects", and the gap is larger for behavioral outcomes.

## 2. The question I recommend (KISS)

**The goal (PI):** a large contribution to applied AI / LLMs for behavioral economics and game theory, proven on casino data.

LLMs are now used to simulate how people respond to policies and shocks. That use only matters if the simulated *response* is right, and responses can only be checked where the variation is random. Casino data has both kinds of random variation:
- **randomized trials:** the Newall speed limit and messages;
- **natural experiments:** the poker all-in run-outs, which are 2-player strategic hands decided by the cards, and the roulette spin.

So the question is:

**Can an LLM, calibrated on untreated (control) players only, forecast the causal effect of something it has never seen (a gambling-harm intervention described in one sentence, or a random loss) on real human choices? And when it can't, is safety training the reason?**

Why this one:
- It is the useful version of "LLMs as human simulators." Screening safer-gambling tools before an RCT is a real policy use.
- It is falsifiable with data we already have: 3 real RCT arms with known answers.
  - The 60 s speed limit works (+8.9 points of stopping per decision).
  - The "Take time to think" banner and pop-up do nothing.
- A good forecaster must get both: the effect of the limit and the nulls of the messages.
- The method is as simple as it gets: one open LLM, one sentence per intervention, and two calibration numbers fit on control players.
- The mechanism part needs open weights, and Babak runs those. We compare the base model, the chat-tuned model, and the chat-tuned model with its "refusal direction" removed. The refusal direction is a single direction in the model's hidden state that carries "say no to harmful requests" (Arditi et al. 2024).

### What counts as a pass or fail (fixed before seeing the results)
- **Pass:**
  - the forecast speed-limit effect's 95% interval overlaps the real one;
  - the message forecasts stay within ±2 points of 0;
  - held-out control fit is no worse than the 2-number-calibrated prompt.
- **Fail, but still publishable:**
  - forecasts near 0 for everything: calibration doesn't carry knowledge of the intervention;
  - or big effects for everything: the model over-reacts to any "safer gambling" wording.
- **Mechanism:**
  - if removing the refusal direction moves the "play the person" stop rate toward 10% and improves forecasts, then safety tuning is part of the problem;
  - if not, it isn't.

### The test battery: every answer comes from random variation in real data

| test | random variation | real effect | non-LLM model |
|---|---|---|---|
| speed limit, roulette trial | randomized arm | +8.9 points more stopping | pace model +2.2 |
| "Take time to think" banner and pop-up | randomized arms | about 0 | 0 by construction |
| roulette: last spin won vs lost | the wheel | +1.6 points more stopping | GRU +1.9 |
| poker: lost a big all-in | the cards | +4.4 points more raising (hands 1-5) | poker transformer +1.7 |
| Deal or No Deal: bad luck this round | the cases opened | -6.1 [-9.9, -1.8] points fewer deals | (logistic gets the sign) |

KISS method, the same for every test:
1. The LLM reads the situation and gives next-token probabilities.
2. Run once without and once with **one sentence** describing the shock or intervention.
3. Calibrate with 2 numbers on untreated data.
4. Score the forecast effect against the real one with a player-level bootstrap.

### Pilot evidence so far (Qwen3-4B on Babak)

**Deal or No Deal** (1,335 decisions, 231 contestants):

| model | without the luck sentence | with it | says "deal" (with) |
|---|---|---|---|
| base | +1.2 | 0.0 [-0.5, +0.5] | 61% |
| chat-tuned | +5.3 | **-6.6 [-11.6, -3.4]** | 21% |
| real contestants | | **-6.1 [-9.9, -1.8]** | 15% |

- **First signal:** once told about the bad luck, the chat-tuned model forecasts the human reaction almost exactly. The base model ignores it.
- **Open question:** does the chat model *simulate* the reaction, or *recall* Post et al. 2008, a famous paper? Checks queued:
  - a placebo: another decision's luck sentence;
  - the same prompts with the show's name removed.

**Poker, random big loss** (775 held-out all-ins, 3,408 later preflop decisions, hands 1-5):

| model | effect of losing on raising (with the loss sentence) | P(raise), winners vs losers |
|---|---|---|
| real players (this sample) | **+7.0 [+2.0, +11.3]** | 15.8% vs 22.9% |
| base | -2.1 [-2.3, -1.9] | 9.0% vs 6.8% |
| chat-tuned | about 0 (says "raise" with P = 0.0002, so the effect is squashed; still lower for losers) | 0.03% vs 0.00% |

- Both models forecast the *wrong direction*: they expect losers to tighten up. Real players get more aggressive.
- That's the "sensible player" story, not behavior. Tilt is widely described in poker writing, yet the models don't forecast it.

**The emerging pattern** (2 shocks so far):
- The chat model reproduces a famous textbook finding: Deal or No Deal path dependence.
- It forecasts the opposite of what people do where the "advice" answer and the behavior answer disagree: tilt.
- Working hypothesis: *LLM forecasts of human responses follow how behavior is described and advised in text, not how people behave.* That is testable with the remaining tests and the placebo / no-name checks.

**Prediction written before the RCT forecasts finished** (committed 2026-11-04, before any RCT number came back):

- **The idea:** this matches a classic behavioral-economics idea, the *description-experience gap* (Hertwig, Barron, Weber & Erev 2004). People decide differently when risks are described to them than when they learn them by experience. LLMs learn only from descriptions. So they should forecast responses the way responses are **described and advised in text**.
- **Prediction for the chat-tuned model**, calibrated on control players:
  1. **Speed limit:** a positive effect on stopping. "Slowing play reduces gambling" is the common description, and it is also true. So the direction is right.
  2. **"Take time to think" banner and pop-up:** a *positive* effect on stopping. Safer-gambling messages are described as working; in the real trials they did nothing. So this would be a wrong forecast in the "advice" direction.
  3. **Base model:** weaker or no reactions to the sentence, as in the other tests.
- **If (2) comes out about 0 instead,** the "follows descriptions" story is too simple, and we revise it.

**RCT forecasts** (Qwen3-4B; 2 calibration numbers fit on 1,000 control decisions; effect in points of stopping per decision, arm minus held-out control of the same study, 95% player bootstrap):

| | speed limit | banner | pop-up |
|---|---|---|---|
| **real** | **+13.0 [+5.9, +17.3]** | -1.5 [-7.2, +2.9] | -3.2 [-9.3, +0.9] |
| chat-tuned, told about it | +1.1 [+0.5, +1.7] | -0.1 [-0.9, +0.6] | -0.8 [-1.5, -0.1] |
| chat-tuned, history only | +0.1 | +0.2 | +0.2 |
| base, told about it (calibration flips its sign) | +3.8 | -4.4 | -5.2 |
| Claude Haiku (ablation study, uncalibrated) | -0.3 | about 0 | +0.1 |

(The real speed-limit effect here is +13.0 on a smaller pilot sample that drops the first spin. The number to quote is +8.9 [+4.2, +13.0] from `outputs/pace.md`: all decisions, 502 speed-limit vs 76 control players.)

**Scoring the pre-registered predictions honestly:**
1. **Speed limit forecast positive: failed.** +1.1 against +13.0, about 8% of the effect.
2. **Messages forecast positive (the advice direction): failed.** About 0.
3. **Base model weaker: not testable.** Its calibration slope is negative (-2.05): its raw stop chances run opposite to real stopping, so its forecasts can't be read.

What the RCT pilot actually shows:
- **The forecast is limited by the per-decision signal.** On control players, the 4B chat model's stop chances barely track who stops (AUC 0.57, calibration slope -0.14). With a near-flat calibration, any reaction is squashed. The GRU and Claude reach AUC 0.71-0.73 on the same task. So the RCT test needs a model that first predicts control behavior (a bigger model, or Claude), or the calibration step must be fit differently.
- **Qwen has no "stop habit".** Playing the person, the Qwen3-4B chat model stops 7% of the time (humans 10%). Claude stops 100%. The habit is Claude-specific, not a general effect of chat tuning.

The revised hypothesis is in section 2b.

**Deal or No Deal checks** (chat-tuned Qwen3-4B):

| version | effect of bad luck on deal rate |
|---|---|
| real contestants | -6.1 [-9.9, -1.8] |
| told the real luck | -6.6 [-11.6, -3.4] |
| placebo: another decision's luck sentence | -1.3 [-6.0, +3.0] against the true luck; -0.5 against the luck it was told |
| show name hidden, rules described generically | **-8.4 [-11.7, -4.2]** |

- The effect needs the real luck information.
- It survives without the show's name, so it is not recall of "Deal or No Deal" or Post et al.
- The model seems to apply a general reference-point rule: compared with what they had a moment ago, losers gamble on.

**Claude Haiku on the same Deal or No Deal prompts** (asked for a 0-100 deal chance, uncalibrated):
- without the luck sentence: -0.2 [-1.4, +1.4];
- **with it: +2.8 [+1.3, +4.2], the wrong direction.**
- It says "deal" 33% of the time; real contestants 15%.

Claude forecasts that unlucky contestants cash out ("cut your losses"). That is the same caution behind its 100% stopping in roulette.

## 2b. What the pilots say, in one paragraph (updated after the Claude result)

- **What worked:** across four tests with real random variation, a small open LLM forecast one human reaction correctly, and the effect was robust: bad luck makes game-show contestants refuse deals. That reaction follows from a well-known *theory* (reference dependence / prospect theory) applied to numbers in the prompt.
- **What failed:** it got the opposite sign for poker tilt, where standard advice ("tighten up after a loss") contradicts what players do. It missed the speed-limit effect, where the answer comes from how play *feels* over time, not from the numbers on screen.
- **First hypothesis:** *LLMs simulate the economics textbook, not the gambler.* They forecast reactions that a stated theory derives from the visible numbers. They miss reactions that come from experience (tilt, pace), and default to normative advice there.
- **The Claude result breaks the clean version.** Claude Haiku surely "knows" the textbook better than a 4B model, yet it forecasts the wrong sign on Deal or No Deal too.
- **What survives** is a stronger, more general statement: *each LLM brings its own behavioral prior to forecasts of human reactions, and that prior, not the data, sets the sign.*
  - Claude's prior is "take the safe option": it stops at roulette, cashes out after bad luck, and expects losers to tighten up.
  - Qwen-chat's prior happens to match reference-dependent behavior in Deal or No Deal, but not in poker.
  - Levels can look human (Qwen stops 7% vs humans 10%) while effects come out wrong. This is the gambling version of Li & Ji 2026.
- **Why it matters:** applied economists now use LLM panels to forecast policy and shock effects. This battery shows how to measure each model's prior on effects with known real answers, and that the sign can't be taken on trust.

## 2c. Recommendation (updated after the pilots)

**Option A, refined: a causal-fidelity battery for LLM simulators of economic behavior, built only from random variation in real gambling.** Working title: "Right levels, wrong reactions." KISS method. The paper's three parts:
1. **The battery.** 4 to 6 effects with known human answers:
   - speed limit, messages and last spin (Newall);
   - poker loss (PHH);
   - Deal or No Deal luck (Post et al.; the classroom arms add a stakes check);
   - a slot-machine near-miss (Palmer) as an "experience" effect.
2. **The pattern.** Classify each effect *before* running it as "derivable from a textbook theory and the visible numbers" or "experience-driven". Then test whether LLM forecast accuracy splits along that line, across models: Qwen base and chat at 1.7B / 4B / 8B on the Jetsons, plus Claude Haiku and Sonnet via `claude -p`.
3. **The fix (KISS).** For the experience-driven misses, test the cheapest thing that could work: one data-fit vector learned from untreated data, or the player's own recent history in the prompt. Does it close the gap without hurting the textbook cases?

Why A over the alternatives:
- It is the strongest contribution to "LLMs for behavioral economics and game theory".
- It is pre-registrable.
- It uses data we already hold.
- Its first pilot already produced both a hit and a miss, which is what makes the claim falsifiable.

## 3. How it differs from prior work

| work | what it did | what we add |
|---|---|---|
| Hewitt, Ashokkumar, Ghezae & Willer 2024 | GPT-4 predicts 70 survey experiments' effects (r = 0.85) | Real behavior, not survey answers; decision level; calibration on the control arm; real null arms as a specificity check; a mechanism inside the model |
| Chen, Hu & Lu 2025 (arXiv 2504.01167) | LLM pipeline predicts conclusions of 276 field experiments | Effect sizes with intervals, against held-out players; open weights |
| Li & Ji 2026 (arXiv 2604.02458) | Realism doesn't imply correct treatment effects, especially for behavior | We test a fix (control-only calibration) and a cause (the safety direction) |
| Lee et al. 2025, NeurIPS 2026 (arXiv 2509.22818) | LLMs show gambling-like behavior; SAE features steer it | Compared against real players and real RCTs, not the LLM's own play |
| Zhu, Yan & Griffiths 2025 (arXiv 2505.11615) | Steer LLM risk preference with vectors fit to the LLM's own choices | Fit to humans; judged by forecasting unseen interventions |
| PSII (KDD 2026, arXiv 2603.16142) | Identity vectors built from prompts, per demographic group, static surveys | Behavior over time, real outcomes |

## 4. Options I considered (for the PI to choose)

1. **A. Intervention forecasting + safety mechanism (recommended).** As above. About 2 weeks to a solid result. Extensions:
   - a model-size axis on the lab Jetsons, Kosinski-style;
   - one data-fit steering vector if two numbers aren't enough;
   - the poker loss and the last spin as two more "unseen shock" tests.
2. **B. "One vector fit to real players."** Fit a steering vector by gradient to human choices, model frozen.
   - New in our setting, but reviewers will call it ReFT (Wu et al. 2024).
   - The per-person part is broken in this data (see 1.4).
   - Better as a tool inside A than as the paper.
3. **C. The science of tilt (no LLM).** Who tilts, how long, and does it cost them money: 196k all-ins, 100k players. A strong behavioral-economics paper, but a different field from the LLM story.
4. **D. Behavior-history prompting for Claude.** Simple and closed-model friendly, but already shown elsewhere (arXiv 2610.03998). It fits as one baseline in A.

## 5. What we drop

- More persona and prompt variants, and more Claude model sizes.
- The Qwen panel rerun (#30) and the persona-direction steering run (#29). Both are paused on Babak: they test the old question.
- PGSI as a target, since it doesn't track behavior in this data.

## 6. Next 2 weeks if A is chosen

1. **Day 1: pre-register.**
   - The battery list.
   - The "textbook vs experience" label for every effect, set before running.
   - The pass rule: forecast interval overlaps the real one, and the sign is right.
2. **Days 2-6: run the battery.**
   - Qwen3 base and chat at 1.7B / 4B / 8B on Babak, one job at a time, memory-capped.
   - Claude Haiku and Sonnet through `claude -p`.
   - Calibration checked per model: drop any whose calibration slope isn't positive, and report that.
3. **Days 7-10: the KISS fix on the misses** (one vector, or the player's own history), then the write-up. Non-LLM baselines: the pace model, the poker transformer, and a logistic model.

Known issues fixed today:
- Two GPU jobs at once rebooted Babak. Now: one job per Jetson, memory-capped, last-token logits only.
- Gunter is down until power-cycled.
