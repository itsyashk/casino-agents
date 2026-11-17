# Pre-registration: a fitted baseline that remembers the player (2026-11-16)

Team T1, tracking issue #103. Written and committed before any A3 or A4 number is computed.

## Question

The paper says "No agent finds the players who react." Every agent tested so far had no memory of the player's own habit. A1 (logistic) gives +31.2 points in both halves of the habit split. People give +45.0 (stronger-habit half) and +3.2 (other half) in the real-money data. Is the claim about language models, or about any model with no player memory?

Sign for everything here: **chance after a loss minus chance after a win**, in percentage points. (Older reports store win minus loss. Their numbers are flipped here.)

## Design

- **A3** = A1 (multinomial logistic, same 5 inputs, same L2 weight 1e-3, same train players, same class order stop / raise / same / lower) plus 4 inputs:
  1. habit h = raise rate after a loss minus raise rate after a win, over the player's previous 30 bets in the same session, past bets only. It is the red team's "pattern strength" (`strength()` in `experiments/agent_reactions_redteam.py`). It never uses the result being flipped.
  2. d = 1 if h is defined (the 30-bet window holds a loss and a win), else 0. When h is undefined it is set to 0.
  3. won x h.
  4. won x d.
  All 9 inputs are standardised with train-player means and standard deviations.
- **A4** (only if cheap): A1 plus habit bins. Bins = undefined, and four bins cut at the train-player quartiles of h. Inputs: the bin dummies and won x each bin dummy.
- Fit on train players only (the project's md5 split). Nothing is tuned on test players.
- Flip test, same as the main report: the same held-out bets (all test-player trial bets), each shown once as won and once as lost, everything that follows from the result updated, habit unchanged.
- No mixture model, no LLM calls, laptop CPU only.

## Outputs (real money E and lab N), written to `outputs/analysis/memory_baseline.md` and `.json`

For A1, A2, A3 (A4 if built) and people:
1. Raise effect per bet (all bets, unweighted for agents; people use the project's causal weights).
2. Raise effect per player (every player the same weight), against held-out people.
3. Stronger-habit half and other half (cut = median habit of the LLM sample, +22.5 in E and +8.3 in N, as in the red team), and top minus bottom. In E both halves use the 50/50 mix of middle odds and safe bets, as in the red team. People = all players.
4. Raise effect by odds band (long, middle, safe).
5. Fit: log loss on the real next action minus A0's, on the same bets, with a player bootstrap range. Also A3 minus A1.
6. Check first: A1 must reproduce +31.2 and +31.2 in the two halves (E). If it does not, stop and find out why.

## Expectations (from the research lead, copied unchanged)

1. A3 reproduces the concentration: stronger-habit half at least +35, other half at most +10 (real money).
2. A3's per-player raise effect is closer to people's (+5.1 held-out) than A1's (+27.5): under +15.
3. A3 fits better than A1 on the same bets (log loss lower by at least 0.01).
4. In the lab data the same pattern holds, but smaller.
If 1 holds, the paper's sentence becomes "no agent without a memory of the player finds who reacts", which is a sharper claim.

How I will score 4 (fixed now): "same pattern" = A3's lab stronger-habit half is higher than its other half by at least 10 points. "Smaller" = that gap is smaller than A3's own real-money gap. I will also report the people gap in each data set, because the earlier red-team numbers suggest people's lab gap is not smaller (about 40 in both).

## How it will be read

- Expectation 1 true: the concentration comes from the habit, and any model with player memory finds it. The paper's sentence becomes "no agent without a memory of the player finds who reacts."
- Expectation 1 false (A3 stays flat or only partly concentrates): a simple habit term is not enough. Then the claim is about the model family or the habit definition, and I will say which, not rescue it.
- Per-player and fit results are reported whatever they show. All of A1, A2, A3, A4 and people are shown next to each other.
- The habit is measured on the same 30-bet window the LLM agents saw, so a win for A3 does not mean a different information set. The habit split is measured with a habit that A3 is given as an input, so A3 is partly "told" the split variable. That makes expectation 1 easy for A3. I state this in the report and do not call it a finding about people.
