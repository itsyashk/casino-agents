## Depth check against the Ec104 rubric

### 1. Verdict: partly, close to yes

Three simulated graders scored the project. They stand in for the professor and the two TAs. They are not your real grades. Combined depth is **7.6 of 10**, and the combined weighted score is **73.15 of 100**. The care and honesty clear the bar: a real causal design, plans written before results, red teams, a full redraw of the LLM answers, and retractions stated in the paper. The project falls short on the rubric's first depth question: did you use AI to collect data at scale and leave no stone unturned? Four gaps:
- The LLM samples are tiny: 400 bets per data set and 100 for Sonnet, even though Haiku costs about 0.0007 USD per call. Six cells changed on redraw.
- "No agent reproduces who reacts" was tested only on agents that have no memory of the player.
- The randomized Newall policy arms were never used, even though `context/project-overview.md` calls that test "the strongest test".
- Nothing links the results to break-even or house-money theory.

The human conclusions are persuasive. The agent conclusions are suggestive, not firm.

| Grader (weight) | Presentation (15%) | Depth (55%) | Creativity and importance (30%) | Weighted (0 to 100) |
|---|---|---|---|---|
| Professor stand-in (40%) | 7 | 7 | 6.5 | 68.5 |
| TA, methods (30%) | 7 | 8 | 7.5 | 77 |
| TA, framing (30%) | 7 | 8 | 7 | 75.5 |
| **Combined** | **7.0** | **7.6** | **6.95** | **73.15** |

The professor stand-in said "Partly". Both TA stand-ins said "Yes, mostly".

### 2. Strengths all three agreed on
- **A causal design that works.** The player picks the win chance, so each bet is a small randomized trial. Both checks pass: the weighted win rate is 61.93% against a mean chance of 61.81%, and the placebo on the previous decision is -0.08. The +23.0 real-money loss effect survives dropping doublers (+18.8), dropping the top 1% of players (+20.8) and matching on odds (+22.9).
- **The flip test shows reaction and spread, not just fit.** The loss effect is +23.0 per bet but +6.0 per player. It is +45.0 in the strong-habit half and +3.2 in the weak half. Agent A1 (the fitted logistic model) matches the mean (+29.8) but gives everyone the same reaction: +27.5 per player against +5.1 for people.
- **Meta-cognition well above class level.** The plans in `context/prereg-*.md` score their own expectations in the open (3 of 5 stage-1 expectations were wrong). There are red teams and a redraw of all 3,574 LLM answers. Retractions are in the paper, and it admits the risk score is weak (AUC 0.609).
- **The fine-tuned copies have real controls.** The placebo pair P1 minus P2 gives +0.067, and the study-matched pair H minus M gives +0.420. The H copies take the top 3 of 7 places (1 in 35 by chance). The paper's conclusion is honest: the copies reproduce about the gap they were trained on (0.285, against 0.260 in their training sessions and 0.177 in held-out people).

### 3. Improvement plan (the skeptic's ranking, top 8)
The gain figures are the skeptic's rough guesses, in points out of 100.

**Paper and talk only (no new runs)**

| Priority | What | Why it moves the grade | Hours | Compute |
|---|---|---|---|---|
| 2 | Honesty pass on `paper/main.tex`: make every sentence and table match its report | Meta-cognition is graded directly. The Table 1 Fit column compares agents on different bets: on Sonnet's own 100 bets the GRU fits better (0.999 against 1.029). Add what was left out: the pooled placebo (-0.71, +0.64), the typical-player stop effect (+7.49 points) and the table-limit-1 cell (+0.225 [-0.041, +0.484]). Rewrite "they do not react more" as "rules out more than 5.4 points". Replace "20 of 20" with the number of distinct prompts. Fix the one-author line: the team is Stephen, Yash and Camilla. About +2.5. | 3.5 | None |
| 3 | Related work and theory section, every citation checked | All three graders flagged it. The paper has 10 references, and only 2 are about LLMs. Bring back the gap claim from `context/paper-draft-2026-11.md` section 8 (about 30 papers searched). Name the cash-out (-5.6, -4.5) as break-even seeking (Thaler and Johnson 1990). Say the lab rejects house money, which all 7 forecasters predicted. Cite Lee et al. 2025 and Binz et al. 2025 (Centaur). About +2.3. | 3.5 | None |
| 4 | One table: what we know, what we think, what we don't know, what we got wrong | It replaces Process and Limits, so the page cost stays small. It brings the retraction box from draft section 7 into the paper, plus the dropped "H chases more" (+4.4). About +1.8. | 3 | None |
| 5 | Gamma talk with a "you predict it" opener | Presentation is 15%. The room votes on one real history, sees 41.4% against 18.4%, then sees the 7 forecasters' +2 against the real +23. About +0.9. | 1.5 | Authorize Gamma through /mcp first. Build last, after items 1, 2, 6 and 7 settle the numbers. |

**New analysis or experiments**

| Priority | What | Why it moves the grade | Hours | Compute |
|---|---|---|---|---|
| 1 | Fitted baseline that remembers the player: a logistic model with a loss-times-own-habit term, or a 2-class mixture. Run it through the same flip test and habit split. | It tests whether "no agent finds who reacts" is about LLMs or about any model with no player memory. A1 gives +31.2 in both habit halves. Run it before item 2, because it may change the abstract. About +1.6. | 2 | Laptop CPU, training split only |
| 6 | Scale the LLM flip test about 5 times: about 2,000 bets per data set including long shots, and Sonnet on 1,000. Score all agents on the same bets. | All three graders flagged it, and it is the rubric's first depth question. The real-money sample has no long shots today (`agent_reactions.md` line 9). About +3.8, the largest gain. | 7 | `claude -p` on the laptop, overnight: about 11 USD Haiku plus about 24 USD Sonnet. At most 3 parallel calls, memory alarm on. |
| 7 | Rerun the rules-only and stand-in Claude agents with varied prompts. Then write one "three routes, three failures" paragraph. | 303 cached calls cover all Claude runs, so the session counts overstate how many answers are independent. The story: rules-only Claude refuses to play, the stand-in plays a caricature, and the copies come closest but miss the first-win cash-out (people +9.4, copies +1.7 and -1.4). About +2.3. | 5 | About 2,000 Haiku calls, about 1.4 USD |
| 8 | Re-score the saved copy outputs. Add the habit split, refit the risk score on held-out players only, and add a GRU control trained only on PGSI 8+ and only on PGSI 0. | It removes the circular yardstick and tests whether the LLM adds anything beyond simple behavior copying. It also joins the two halves of the paper. About +2.0. | 5 | Laptop CPU, plus `tools/remote_run.sh --fetch` from Babak. No new LoRA training. |

Items 1 to 7 take about 25.5 hours for an estimated +15 points.

Next in line if time is left:
- **Item 9:** sort raises after a loss into exact doubles, break-even sizes and likely scripts (5 h, laptop CPU, about +1.8).
- **Item 10:** a cut-down policy test against the Newall trials (7 h, under 10 USD, about +2.5).

### 4. What not to spend time on
- **GPU-heavy retraining:** a real-money LoRA copy, Centaur-8B, or retraining copies on split halves. It costs 18 or more hours plus about a day on Babak, which is shared. Item 8 gets most of the value without it.
- **Other games and the early-luck odds section.** The 18 GB of poker data was lost on 2026-11-10. Banerjee has no per-round odds, and stakes change in under 1% of rounds. The early-luck odds null (+0.009 [-0.010, +0.027]) has a selection problem.
- **New free-play studies** (tell/show/train, caricature grid, real-or-copy test, self-forecasts) and the spread-and-shrinkage refinements. They cost 6 to 17 hours each for little gain. The stand-in stops before a later spin in 81% of sessions, so few sessions are long enough to score.

Before item 6: skip its optional "PGSI score given" line unless you drop the "don't prompt for bias" rule, which your local CLAUDE.md still has.

Next step (about 2 min): run /mcp and authorize the Gamma connector, so the deck can be drafted once the numbers are settled.