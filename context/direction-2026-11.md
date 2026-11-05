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

RCT forecasts: [running].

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

1. **Week 1:**
   - full runs: Qwen3 base vs chat at 1.7B / 4B / 8B, plus the refusal-removed version;
   - all 3 RCTs, plus fun-stops yellow and white (2 more null arms);
   - pre-registered pass/fail in an issue before scoring.
2. **Week 2:**
   - if forecasts fail, add one data-fit vector (still only control data) and test again;
   - write up with the pace model and a logistic model as non-LLM baselines.
