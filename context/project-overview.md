# CasinoAgents: Project Overview

> Simulating human behavior across casino games.
> Team: Yash Kakade, Stephen Lo, Camilla Fezzi. Final project, 8-week timeline.
> Source: `Final Project Proposal - Stephen_Yash_Camilia.pdf` (proposal + Camilla's notes + Stephen's questions)

## TL;DR

- **What:** A modular artificial casino with four games: poker, blackjack, roulette and slots.
- **Who plays:** LLM agents (and simpler baselines), fit to **real human gambling data**.
- **Goal:** Reproduce *human* behavior after wins and losses. Optimal play is not the goal.
- **Inspiration:** TradingAgents (multi-agent LLM trading). It has analyst, memory and risk modules.
- **Warning sign:** Henning/Camerer et al. found that LLM traders *don't* act like humans, so validating against real data is the core of the project.
- **The big question:** *Can we actually make AI agents behave like humans?*

---

## Research questions

### Primary
**Which agent designs reproduce a pre-specified set of human gambling signatures, with the direction of each effect right, on held-out players?**

- Score each signature two ways: **(1) sign correct?** and **(2) how far off is the effect size?**
- This turns "behavioral fidelity" into a **scorecard**.

### Secondary
1. **Deliberation:** Does structured deliberation (analyst + risk modules) pull agents toward expected-value play and *away* from humans?
2. **Poker tilt:** Does an equity-matched loss shift later play? Do agents capture its size, decay and stakes gradient?
3. **Intervention prediction:** Can a simulator fit only on control data predict a randomized intervention it never saw? *(This is the strongest test.)*

---

## The six target signatures (the scorecard)

| # | Signature | Human result | Source | Where an LLM may fail |
|---|-----------|--------------|--------|-----------------------|
| 1 | Immediate vs. cumulative losses | After a single loss, people bet more and stay longer. When down cumulatively, they bet **less** and quit **sooner**. | Zhang et al. 2024, *Sci Rep* | A "loss-chasing gambler" prompt gets the cumulative half wrong |
| 2 | Between-session chasing | Limited support for loss chasing, **clear support for win chasing**. Roulette players returned quickest. | Zhang et al. 2024, *J Behav Addict* | The textbook story says losses drive returns, not wins |
| 3 | Near-miss → bet size | Bets rose after near-misses vs. equivalent full misses (Study 3, n=172) | Palmer et al. 2024 | May also overstate effects on persistence |
| 4 | Near-miss → persistence | **No** near-miss effect on how often people keep playing | Near-miss review, 2020 | Test bet size and persistence *separately* |
| 5 | Safer-gambling message | "Take time to think" had **no credible effect** (n≈2,300) | Newall et al., *Behav Public Policy* | LLMs read in-context text literally and will likely turn cautious |
| 6 | Poker after big losses | Online players play **looser** after big losses | Smith, Levere & Kurtzman 2009, *Mgmt Sci* | May play closer to textbook strategy than 2009 players |

---

## Data

| Game | Dataset | Size | Supports | Doesn't support |
|------|---------|------|----------|-----------------|
| **Poker** | PHH dataset (UofT CPRG) [3] | 21,605,687 NLHE hands, HandHQ, Jul 1–23 2009, 25NL–1000NL | Ordered actions, stacks, timestamps, player IDs; all-in showdowns with known cards | Hole cards outside showdowns |
| **Blackjack** | UBC eCasino session CSVs [4] | 37,784 sessions / 1,567 players | Wagering, payouts, duration, return times | Hit/stand decisions (proprietary) |
| **Roulette** | UBC eCasino session CSVs [4] | 60,455 sessions / 1,900 players | Session behavior, return times | Individual bets |
| **Roulette** | Newall "take time to think" RCT [5] | 2,278 analyzed participants | Round-level choices, spins made (so **voluntary stopping** is testable), randomized message arms | — |
| **Slots** | Palmer near-miss experiment [6] | 13,140 trials / 219 participants (pre-exclusion) | Bet-size response to outcomes, variable stakes | Voluntary stopping (fixed trial count) |

The underlying UBC research covers ~170M bets, but the individual card decisions and bets are proprietary.

---

## Agent designs to compare

1. **Statistical policies.** Markov models and logistic regression on recent outcomes.
2. **History-conditioned imitation models.**
3. **Single LLM agent.**
4. **Structured-deliberation LLM agent.** TradingAgents style: game analysis, risk assessment and memory.

**Rules:**
- Calibrate behavioral parameters **from training histories**. Never instruct agents to "chase losses".
- Use matched information and API budgets across designs.
- Each agent sees **only info available at decision time**.
- RL can only refine behavior *after* the imitation baselines work, because monetary reward alone can't train a human behavioral model.

### Key ablations
- **Memory:** last outcome only vs. k=3 rounds vs. full session. A last-outcome-only agent *can't* reproduce the cumulative-loss effect, which makes this a falsifiable target.
- **Persona vs. calibration:** does a "you are a gambler" prompt produce a caricature?
- **Shared vs. game-specific parameters.**
- **Textbook vs. data:** where folk wisdom and the data disagree, does the LLM side with the textbook?
- **Nudge over-sensitivity:** put "take time to think" in the prompt and see whether the LLM shuts down.
- **Cost:** fidelity per dollar of API spend.

---

## Architecture (planned)

- **Common interface:** funds, observable game state, available actions, outcome history.
- **Rule modules:** poker / blackjack / roulette / slots.
  - Poker: strategic interaction between players.
  - House games: fixed rules and payout schedules.
- **Gambler agents:** choose wagers and game-specific actions.
- **Session-level models:** generate wagering totals, session lengths and return times.
- **Poker eval mode:** **replay mode is the core** (the agent takes one seat in recorded hands). Free LLM self-play is a stretch goal.

---

## Validation

- Hold out **unseen players** and **later observations**.
- **Metrics:** action likelihood (where available), wager and duration distributions, return-time prediction, magnitude of post-outcome behavior shifts.
- **Two modes:**
  - *Teacher-forced:* predict actions at recorded decision states.
  - *Free generation:* full autonomous sessions. Do bankroll-exhaustion and session-length survival curves match the human Kaplan–Meier curves?
- **Held-out intervention:** fit on the roulette control arm only, then predict the message arms. A good simulator should predict roughly **zero effect**.
  - Bonus: if Newall's speed-of-play limit data (2022) is public, that gives a matched pair of one intervention that works and one that doesn't.

---

## Poker as a natural experiment

All-in showdowns with both hands exposed: once the chips are in, the board is random. Comparing players with **equal equity** who won vs. lost gives a near-causal estimate.

- **Tilt:** after an equity-matched loss, how do hand selection, raise frequency and bet sizing change over the next N (10–20) hands? How fast does it decay?
- **Surprise vs. size:** is losing as an 80% favorite worse than losing the same amount as a 20% underdog?
- **Stakes gradient:** is the effect smaller at 1000NL than at 25NL?
- **Quitting / break-even:** do players leave after big swings? Do players who are down play looser until they get back to even?
- **Opponents' response:** do others target a player after a visible big loss? *(multi-agent stretch)*

---

## Stephen's extra questions (worth keeping)

- **House money:** after moderate wins, do agents cash out like humans, or treat winnings like the starting bankroll?
- **Cross-game transfer:** do parameters calibrated on house games predict poker behavior better than random or rational policies?
- **Perceived agency:** do agents take more risk in games with strategic agency (poker, blackjack) vs. pure chance with identical EV (roulette, slots)?
- **Free-play loops:** do self-reinforcing loops cause premature bankruptcy or infinite play?

---

## What the data CAN'T answer

| Out of reach | Why |
|--------------|-----|
| Individual behavior across games | Anonymous IDs can't be linked across datasets |
| Gambling disorder / diagnosis | No clinical measures |
| Blackjack hit/stand imitation | Card-level decisions are proprietary |
| Slot stopping | Fixed trial count |
| Hole cards outside showdowns | Private unless revealed |
| Subjective beliefs, total wealth | Equity = objective surprise; table stacks ≠ wealth |

**Cross-game confound:** the game is confounded with population and incentives (2009 poker regulars vs. real-money eCasino players vs. Prolific participants). Cross-game differences are **population-level only**.

---

## Work plan (8 weeks)

| Weeks | Focus |
|-------|-------|
| 1–2 | Audit datasets, estimate human response curves |
| 3–4 | Shared interface, game modules, statistical/imitation baselines |
| 5–6 | Calibrate agents, test fidelity and transfer |
| 7–8 | Robustness checks, final report |

**Roles:** data analysis / environment and agent development / behavioral evaluation, with shared review.

**Scope:**
- **Minimum:** validate ≥2 games, including one house game.
- **Target:** all 4 games.
- **Stretch:** more games, moving between tables, multi-agent RL, synthetic interventions (near-miss frequency, deposit limits), and a shared chasing parameter across games.
- **If short on time:** cut game coverage, never the comparative question.

**LLM budget:** use the full 21.6M hands for the statistical and imitation models only. Run LLM agents on a **stratified sample** (a few thousand equity-matched post-shock hands) and state the API budget.

---

## Open to-dos from the proposal review

- [ ] Replace the broad primary question with the signature scorecard
- [ ] State the LLM API budget and sampling plan
- [ ] Make poker replay mode the core
- [ ] State explicitly that cross-game differences are population-level
- [ ] Get references to 9–10 (see `papers.md`)
- [x] ~~Confirm "Banerjee et al." vs. Zhang et al. as the source of the session CSVs~~ → **Banerjee is correct** (Zhang's data is under an NDA). See `papers.md` → Citation fixes
- [ ] Apply the other citation fixes in `papers.md` (PHH → Zenodo, Palmer n=172 after exclusions, Newall year)
- [ ] Proposal due: start of Week 3 (3 pages, 3–10 references)
