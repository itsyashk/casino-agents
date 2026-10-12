# Future Plans

> Brainstorm for what happens **after** the data pipeline lands. Not decided yet.
> Read with `project-overview.md` (scorecard, rules) and `papers.md` (dataset caveats).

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
