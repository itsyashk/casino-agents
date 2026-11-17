# CasinoAgents: Can AI Agents Gamble Like Humans?

**Team:** Yash Kakade, Stephen Lo, Camilla Fezzi · **Draft** for review (ticket #24). Target: 3 pages, 10 references.
Items marked **[TBD]** need a team decision before submission.

## 1. Motivation

LLM agents are increasingly used as stand-ins for people, as simulated customers, survey respondents and traders. Multi-agent systems such as TradingAgents [1] give LLMs analyst, debate and risk-management roles and report strong returns. But being profitable is not the same as being human. When Henning et al. [2] put six LLMs into classic experimental asset markets, the models priced assets near fundamental value and produced none of the bubbles humans create. Their strategies were also far less varied than humans'.

Gambling is a sharp test of this gap. Every casino game has negative expected value, so a "rational" agent should not play at all. The behavior that matters (chasing, near-miss responses, tilt, quitting) is exactly where people depart from textbook play. We build a modular artificial casino with poker, blackjack, roulette and slots, fit agents to real human gambling data, and ask whether they reproduce **human** behavior, not optimal behavior.

## 2. Research questions

**Primary.** Which agent designs reproduce a pre-specified set of human gambling signatures on **held-out players**, with each effect's direction correct and its size close to the human estimate?

We turn behavioral fidelity into a **scorecard**: for each signature, (1) is the sign right, and (2) how far is the effect size from the human estimate (with a confidence interval)?

| # | Signature | Human result | Source |
|---|---|---|---|
| 1 | Immediate vs. cumulative losses | Bet more and play longer after a single loss. Bet less and quit sooner when down cumulatively | [8] |
| 2 | Between-session chasing | Return sooner after winning sessions. Weak evidence for loss chasing | [4] |
| 3 | Near-miss → bet size | Larger bets after near-misses than after full misses | [7] |
| 4 | Near-miss → persistence | No effect on persistence | [10] |
| 5 | Safer-gambling message | "Take time to think" has no credible effect | [5] |
| 6 | Poker after big losses | Looser play after big losses | [9] |

**Secondary.**
1. **Deliberation.** Does TradingAgents-style deliberation (analysts, debate, risk review) pull LLM agents toward expected-value play and *away* from humans?
2. **Poker tilt.** After an equity-matched loss, does play change, and do agents capture the size, decay and stakes gradient of that change?
3. **Intervention prediction.** Can a simulator fit only on control-arm data predict randomized interventions it never saw? It should predict **no** effect for the "take time to think" message [5] and a **real** effect for the speed-of-play limit [6].

## 3. Data

| Game | Dataset | Size | Resolution |
|---|---|---|---|
| Poker | PHH dataset [3] (HandHQ, July 2009, 25NL–1000NL) | 21.6M hands | Ordered actions, stacks, player IDs. Hole cards only at showdown |
| Blackjack, roulette | Banerjee et al. eCasino sessions [4] | 37,784 / 60,455 sessions | Session totals, duration, return time |
| Roulette | Newall et al. RCTs [5, 6] | 2,278 + 1,002 people | Every spin, including voluntary stopping, with randomized arms |
| Slots | Palmer et al. Study 3 [7] | 13,140 trials / 219 people | Bet size after each outcome (fixed 60 spins) |

**Resolution rule.** Each signature is validated only at the resolution its dataset supports. Session totals are never used to judge card decisions. Blackjack hit/stand decisions are proprietary, so for blackjack we model only stakes and sessions.

**Cross-game caveat.** Datasets come from different populations: 2009 poker regulars, real-money eCasino players and Prolific participants. Anonymous IDs can't be linked across datasets, so every cross-game difference we report is **population-level only**.

## 4. Agent designs

All agents share one interface. Each one sees only what a human player could see at that decision: bankroll, past outcomes, legal actions, and its own cards. It never sees future outcomes or hidden cards. Behavioral parameters are **calibrated from training histories**. We never prompt an agent to "chase losses".

1. **Statistical baselines.** Markov and logistic models of the next bet given recent outcomes.
2. **Imitation sequence models.** A small causal GRU, plus a small causal transformer for poker, trained by behavioral cloning on human decision sequences. In a first test on slots, the GRU beat the Markov baseline on held-out players (test negative log-likelihood 0.401 vs. 0.447).
3. **Single LLM agent.** One call per decision, given the rules and the visible state.
4. **Structured-deliberation LLM agent (TradingAgents-style).** Game, memory and risk analysts write structured reports, and a decision-maker chooses. One analyst is a **"gut" analyst** that reports what the calibrated imitation model predicts. We log how often deliberation overrides it, which answers secondary question 1 directly.

**Reinforcement learning** is used only as a refinement *after* the imitation baselines work. Monetary reward alone pushes agents toward expected-value play, which is the opposite of our goal.

**Ablations.**
- Memory: last outcome only vs. the last 3 rounds vs. the full session. A last-outcome-only agent *cannot* reproduce signature #1's cumulative effect, which makes this a falsifiable target.
- A persona prompt vs. calibrated parameters.
- Parameters shared across games vs. game-specific.
- The "take time to think" message in the prompt (do LLMs over-react to it?).
- Fidelity per dollar of API spend.

## 5. Evaluation

- **Hold-outs.** Unseen players and later observations are held out and never used for tuning. For poker, later days in the July 2009 window are held out as well.
- **Teacher-forced.** Likelihood of the recorded human action at each recorded decision state.
- **Free generation.** Agents play full sessions, and we compare distributions of bets, session lengths and return times, plus bankroll-exhaustion and session-length survival curves against the human Kaplan–Meier curves.
- **Poker natural experiment.** In all-in showdowns with both hands exposed, the board is random once the chips are in. Comparing players with **equal equity** who won vs. lost gives a near-causal tilt estimate (looseness, aggression and bet sizing over the next 10–20 hands). Agents are evaluated in **replay mode**: they take one seat in recorded hands. Free LLM self-play is a stretch goal.
- **Interventions.** Fit on the control arms of [5] and [6], then predict the treatment arms.

## 6. LLM budget and sampling plan

The statistical and imitation models train on the full data: all 21.6M poker hands minus the iPoker money fields, which are unusable. LLM agents run on a **stratified sample**:
- ~3,000 poker decisions from equity-matched post-shock hands
- ~1,000 slots and ~1,000 roulette decisions from held-out players

The ablations (memory ×2, persona, message on roulette) bring this to 21,000 decisions per design, or ~63,000 calls in total. Estimated from the prompts in code, each decision costs about $0.006 for the single agent (one Sonnet 5.5 call) and $0.0066 for the deliberating agent (one Haiku 5.5 plus one Sonnet 5.5 call). Thinking tokens dominate that cost, and output is assumed at ~500 thinking tokens per Sonnet call. Expected spend is ~$292 (range $158–$514). Total API budget: **$350 (proposed)**, which is the expected spend plus a 20% buffer. A 100-decision pilot gates the main run. Details are in `context/llm-budget.md`. Cost controls: response caching, per-session call caps, and a cheap model tier for summaries with a stronger tier for decisions.

## 7. Timeline (8 weeks)

| Weeks | Work |
|---|---|
| 1–2 | Audit datasets, estimate the human response curves (the scorecard targets) |
| 3–4 | Shared interface, game modules, statistical and imitation baselines, pixel-casino simulator |
| 5–6 | LLM agents, calibration, fidelity and transfer tests, intervention hold-outs |
| 7–8 | Ablations, robustness checks, final report |

**Scope.**
- **Minimum:** validate ≥2 games, including one house game.
- **Target:** all four games.
- **Stretch:** multi-agent poker self-play, synthetic interventions, and a shared chasing parameter across games.
- **If time runs short:** we cut games, never the comparison between agent designs.

## References

1. Xiao, Y., Sun, E., Luo, D., & Wang, W. (2024). TradingAgents: Multi-agents LLM financial trading framework. arXiv:2412.20138.
2. Henning, T., Ojha, S. M., Spoon, R., Han, J., & Camerer, C. F. (2025). LLM agents do not replicate human market traders: Evidence from experimental finance. arXiv:2502.15800.
3. Kim, J. (2024). PHH dataset: A dataset of poker hand histories (v3). Zenodo. https://doi.org/10.5281/zenodo.10796885
4. Banerjee, N., Noël, X., Zhu, J., & Chen, Z. (2026). Between-session chasing via time of return in online eCasino gambling. *Journal of Behavioral Addictions*. https://doi.org/10.1556/2006.2025.00454
5. Newall, P. W. S., Hayes, T., Singmann, H., Weiss-Cohen, L., Ludvig, E. A., & Walasek, L. (2025). Evaluation of the "take time to think" safer gambling message. *Behavioural Public Policy, 9*(4), 762–779. https://doi.org/10.1017/bpp.2023.2
6. Newall, P. W. S., Weiss-Cohen, L., Singmann, H., Boyce, W. P., Walasek, L., & Rockloff, M. J. (2022). A speed-of-play limit reduces gambling expenditure in an online roulette game. *Addictive Behaviors, 127*, 107229. https://doi.org/10.1016/j.addbeh.2021.107229
7. Palmer, L., Ferrari, M. A., & Clark, L. (2024). The near-miss effect in online slot machine gambling: A series of conceptual replications. *Psychology of Addictive Behaviors, 38*(6), 716–727. https://doi.org/10.1037/adb0000999. We use the posted file (219 participants). The paper's n = 172 exclusion can't be reproduced from it.
8. Zhang, K., Rights, J. D., Deng, X., Lesch, T., & Clark, L. (2024). Within-session chasing of losses and wins in an online eCasino. *Scientific Reports, 14*, 20353. https://doi.org/10.1038/s41598-024-70738-3
9. Smith, G., Levere, M., & Kurtzman, R. (2009). Poker player behavior after big wins and big losses. *Management Science, 55*(9), 1547–1555. https://doi.org/10.1287/mnsc.1090.1044
10. Pisklak, J. M., Yong, J. J. H., & Spetch, M. L. (2020). The near-miss effect in slot machines: A review and experimental analysis over half a century later. *Journal of Gambling Studies, 36*(2), 611–632. https://doi.org/10.1007/s10899-019-09891-8
