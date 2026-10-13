# Future Plans

> Brainstorm for what happens **after** the data pipeline lands. Not decided yet.
> Read with `project-overview.md` (scorecard, rules) and `papers.md` (dataset caveats).

## 0. What TradingAgents actually did (and what we take from it)

Source: arXiv 2412.20138 (v7) + the `TauricResearch/TradingAgents` repo, read 2026-10-12.

**No ML training at all.** It is pure prompting: LLMs in fixed roles, wired together with LangGraph. The authors note it needs only API credits, no GPU.

Pipeline for one decision (one ticker, one day):
1. **Analyst team** (4 LLM agents in parallel): fundamentals, sentiment, news and technical. Each uses tools (price APIs, news feeds, indicator code) via ReAct and writes a **structured report**.
2. **Researcher debate**: a bull agent and a bear agent argue for *n* rounds, and a facilitator records the winning view.
3. **Trader**: reads the reports and the debate, then outputs buy/sell/hold plus a rationale.
4. **Risk team debate**: risk-seeking, neutral and conservative agents argue for *n* rounds.
5. **Fund/portfolio manager**: approves or edits the trade.

Design details worth copying:
- **Shared state of structured reports**, not one long chat. This avoids the "telephone effect".
- **Two model tiers**: a cheap "quick-think" model for retrieval and summaries, an expensive "deep-think" model for decisions.
- **Memory (repo, not paper)**: a decision log. Once a trade's holding period ends, it computes the realized return and writes a one-paragraph reflection, which the manager reads next time.
- Cost: ~11 LLM calls + 20+ tool calls per decision.

Caveats: a 3-month backtest on 3 tickers against rule-based baselines, and Sharpe ratios of 5–8 that the authors themselves doubt. It was built to **maximize returns**. Henning/Camerer [2] shows that this kind of setup acts *more* rational than humans, which is the opposite of what we want.

**What this means for us:** TradingAgents is a template for the *structured-deliberation* arm (design #4). Its debate and risk layers are exactly what we expect to pull agents toward expected-value play (secondary RQ1). We keep the shape and change the inputs. Our version still has to be calibrated from data.

## 0b. Proposals: using our data to train

Ranked cheapest first. All of them follow the project rules: inputs are only what was visible at the decision, and the split is by unseen player and later time.

1. **Imitation backbone per game** (see §1 below). Logistic → mixed-effects → GRU, with a transformer for poker only. This is the non-LLM bar every LLM design has to beat.
2. **TradingAgents-style casino agent with a data-fit "gut" analyst.** We swap the analysts:
   - *Game analyst*: odds and EV of each action
   - *Gut analyst*: the trained model from #1, reporting "humans in this state usually do X (p=0.6)"
   - *Memory analyst*: session summary (last outcome, streak, cumulative P/L)
   - *Risk analyst*: bankroll check

   Then measure how often deliberation **overrides the gut** and whether that moves it away from humans. This answers secondary RQ1 directly. It is calibration, not "chase losses" prompting.
3. **Retrieval of real human trajectories (few-shot).** Pull the k most similar *training-player* states and what those people did, and put them in the prompt. No training is needed, and it tests whether in-context data beats the LLM's textbook priors.
4. **Fine-tune a small open LLM on human decisions (Centaur-style).** Turn each decision state into text, use the human's choice as the target, and train with LoRA on a 7–8B model. This is the strongest "LLM that behaves like humans" option, but it needs a GPU and careful player-level splits.
5. **Parameters as persona.** Cluster training players by fitted parameters (chasing slope, quit hazard), then give the LLM the *numbers* instead of words like "gambler". This is the persona-vs-calibration ablation.

## 1. Train decision-strategy agents on the human data

Goal: learn each game's *human* policy (what people bet / do next given their history), then score it on the signature scorecard against held-out players.

### How much data each model actually gets

| Game | Unit of a sequence | Rough size | Implication |
|------|--------------------|------------|-------------|
| Poker (PHH) | actions within hands, hands within a player's session | 21.6M hands | Big enough for attention models |
| Roulette (Newall RCT) | spins within a participant | ~2.3k participants | Small: GRU or smaller |
| Slots (Palmer) | trials within a participant | ~13k trials / 219 people | Tiny: regularized GRU or logistic |
| Blackjack / Roulette (UBC) | sessions within a player | 38k / 60k sessions | Medium, but only session-level features |

"Limited data" is true for every game except poker, so architecture choice should be per game.

### Candidate architectures (simplest first)

1. **Statistical baselines** (already planned): logistic regression / Markov on last-k outcomes. Must beat these or the neural model isn't worth it.
2. **Mixed-effects logistic.** Same as 1 plus a per-player random intercept/slope. Interpretable, works on small data, and the slope *is* the "chasing" parameter.
3. **Small causal GRU.** 1 layer, small hidden size, dropout, early stopping. Strong default for short sequences on small data.
4. **Bidirectional GRU (with a caveat, see below).** Use it to *encode a finished past window* (e.g. the last N rounds, or a player's previous sessions) into a state/player embedding, then predict the next decision from that.
5. **Causal transformer (masked attention).** Mainly for poker, where 21.6M hands can support it. Also gives attention maps we can inspect ("which past hand did it look at after a bad beat?").

Possible add-on for any of 3–5: a **learned player embedding** (shared model + per-player vector) so the model captures individual differences without one model per person. Unseen test players get the population-average embedding, or one inferred from their first few rounds only.

### BiGRU leakage warning

A bidirectional GRU run over the whole session reads **future** rounds when it predicts round *t*. That breaks the project rule "each agent sees only info available at its decision" and will inflate test scores.

Safe uses:
- Run it only over rounds `< t` (a completed past window), re-encoded at each step.
- Use it offline to build player/session embeddings from **training** history only.

Unsafe: one bidirectional pass over the full session, then reading out every step.

### Training notes
- Split by **player** (unseen players) and by **time** (later observations). Never tune on either.
- Inputs = only what the player saw: bankroll, last outcomes, cumulative P/L, stake, near-miss flag, message arm, etc. No hole cards outside showdowns.
- Loss = imitation (negative log-likelihood of the human's action/bet). No monetary-reward RL until imitation works (see overview).
- Small-data tricks: weight decay, dropout, early stopping on a validation *player* split, ensembling a few seeds.
- Open question: pretrain one shared sequence encoder across games, then fine-tune per game? That's the "shared vs game-specific parameters" ablation. Any transfer result is population-level only.

### Evaluation hooks
- Teacher-forced: action log-likelihood on held-out players vs. the baselines.
- Free generation: roll the agent forward and compare bet/session-length distributions and Kaplan–Meier survival curves.
- Scorecard: sign + effect size for each of the six signatures.

## 2. Visualize the agents

Once several agents are trained, we want to *see* them play and compare them with humans.

Ideas:
1. **Session replay viewer.** Step through one session: outcome, bankroll, bet, and what the agent chose vs. what the human did.
2. **Side-by-side runs.** Same seed, same outcomes, different agent designs (logistic vs. GRU vs. transformer vs. LLM) on one screen.
3. **Scorecard dashboard.** The six signatures as a grid: human effect vs. each agent's, with sign-correct ticks.
4. **Behavior plots.** Bet size after win/loss streaks, survival curves, tilt decay after an equity-matched loss.
5. **Model internals.** Attention maps (transformer), hidden-state trajectories (GRU) around big wins/losses.

## 3. Assets for the agents

Give each agent design a visual identity so the casino feels like a place and demos are easy to follow.

- One character / avatar per agent design (and maybe per player cluster, e.g. "win chaser", "early quitter", derived from the data, not prompted).
- Table art for each game: poker, blackjack, roulette, slots.
- Simple state animations: betting, winning, losing, walking away.
- Open question: web front end (fast to build, easy to share) vs. a game engine like Unity (nicer, more work). Decide after the replay viewer exists.

## Next decisions
- [ ] Pick the first game to train on (probably slots or Newall roulette: small, round-level, fast to iterate)
- [ ] Agree on the per-decision feature set for that game
- [ ] Baseline → GRU → (BiGRU-on-past / attention) in that order, stop when gains flatten
- [ ] Choose a viz stack before making assets
