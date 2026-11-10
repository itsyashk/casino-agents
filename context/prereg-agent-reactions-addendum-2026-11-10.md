# Addendum (2026-11-10): an open model, and a red team

Adds to `prereg-agent-reactions-2026-11-09.md`. Written after the Claude results (`outputs/analysis/agent_reactions.md`) and before any number below was computed.

## Why

The first run had two gaps.

1. **One vendor.** All three LLM agents were Claude.
2. **Stated chances.** We asked the LLM to write four chances. A model may hedge when it writes numbers. Then "mutes" could be a result of how we asked, not of what the model expects.

An open model fixes both. We can read its chances straight from the model (the weight it puts on each answer token) with no writing step.

## Part A: Qwen on the lab Jetson

Model: `Qwen/Qwen3-4B-Instruct-2507` and `Qwen/Qwen3-4B-Base`, both already on Babak. Same 400 + 400 sample bets as L1, same histories, won and lost.

| Agent | What it is |
|---|---|
| Q1 | chat model, the L1 prompt word for word, written chances |
| Q2 | chat model, same prompt but asked for one letter (A to D); chances read from the model's weight on each letter at the first answer token |
| Q3 | base model (no chat training), the history as plain text ending in "Next, the player chose to:", chances read from the weight on each option's first token |

Scoring is the same as before: sign, share, label, cash-out switch, log loss against A0, A1 and A2 on the same bets.

**Fit gate.** A model's reaction is read as evidence only if its log loss is no worse than A0 on the same bets in that data set. If it is worse, report the reaction but mark it "fit gate failed".

**What I expect:**
1. Q1 mutes or reverses the raise effect in both data sets (share under 0.5).
2. Q2 moves more than Q1, but its raise share stays under 0.5 in both data sets. If Q2 reaches 0.5, the "stated chances" worry was right and the report says so.
3. Q3 fails the fit gate in at least one data set.
4. No Qwen agent has the human sign for raise in the lab.

## Part B: red team on the Claude results

The red team's job is to break this claim: **"LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good; models fit to data reproduce it."**

Checks fixed now:
1. **One choice, not chances.** Ask Haiku for a single action, on 200 pairs per data set. Effect = share choosing "raise" after a win minus after a loss. Does the mute survive?
2. **Does the LLM read the player?** Split the sample by how strongly the shown history itself has the pattern (raise rate after a loss minus after a win, in the shown bets). Compare the LLM effect and the human effect in the top and bottom half.
3. **Odds bands for the fit models.** At long odds people barely react (raise −2.2) but A1 and A2 react strongly (−27, −21). Score the fit models by band. Is "reproduces" only true on average?
4. **Typical player.** Give every test player the same weight. Human raise effect is then about −6. What are A2's and the LLMs' numbers on the same weighting?
5. **New players.** Score A2 on bets with fewer than 5 earlier bets by that player. Does it still reproduce?
6. **Code audit of the flip.** Are streak, balance and running result all updated in the flipped input? Can any input carry the real next action? Are the L2 examples and all fit data from train players only?
7. **Ranges for shares.** Bootstrap the share itself. Which labels are firm?
8. **Effort.** Rerun Sonnet at default effort on 50 pairs per data set.

Spend cap for part B: $10.

Whatever breaks goes in the report, as with the human study.
