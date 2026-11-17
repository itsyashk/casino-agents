# Re-score the fine-tuned copies, with simple-model controls (2026-11-16)

Team T4, tracking issue #103. Written before any new number for this task was computed. I have read the earlier copy reports (`outputs/analysis/addiction_ft*.md`) and the code; I have not yet re-scored anything.

## Why

Three weak spots in the copy study (item 8 of `context/rubric-review-2026-11-16.md`):

1. **Circular yardstick.** The frozen risk score was fit on the train players. The copies learned from the same train players. So the score may reward "looks like the training sessions" more than "looks like risky play".
2. **No simple-model control.** Nobody checked whether a small model that only copies the behavior (a GRU, a small recurrent network) gets the same gap as the 4B-parameter copies.
3. **The copies were never checked against the habit result.** In the lab, people react to a loss by raising their stake only where their own history shows the habit (+40.8 points in the stronger half, +0.4 in the other half).

Sign convention everywhere: after a loss minus after a win.

## Analysis 1. Risk score refit on held-out players only

- Same features (`LAB_M`, 8 markers), same model (`ad.fit`, logistic on standardized markers), same groups (PGSI 8+ against PGSI 0), same minimum of 5 spins.
- Fit set = the held-out 30% of players (md5 split of `ad.is_test`), the only change. The standardizing means and the filling of missing markers also come from this set.
- Re-score every copy's free-play sessions (H, H2, H3, L, P1, P2, M; same inclusion rule as the earlier reports: 5 or more spins, broken sessions left out) and the people.
- Report: the copy ranking, and the 12 gaps (each PGSI 8+ copy minus each PGSI 0 copy) with session bootstrap ranges (500 repeats). Score units change with the weights, so gaps are also given in people-SDs (the SD of the refit score over held-out people).
- The held-out people are now the fit set. Their gap is **in-sample** and is labelled so. As a cleaner human reference I also report the train people (70% of players, never used by the refit), which is out of sample for the refit and in sample for the frozen score.
- The original frozen score is re-run next to it as a check: the 12 gaps must reproduce the earlier reports (average gap +0.285).

## Analysis 2. Simple-model controls

- Model: the repository's small GRU (`agents/models/gru.py`, hidden 32, dropout 0.2), used as a session generator. After each state (0 spins so far, 1 spin, ...) it outputs three things: stop or not, the next stake (0.10 steps up to 2.00), and the number of covered numbers (1 to 36). Inputs are the last stake, covered numbers, win or loss, balance relative to the start, the table limit, and how many spins have passed.
- Two sets of training sessions, de-identified (start balance, table limit, the spins, whether the player stopped; no ids, no PGSI, no group label in the file): the **same train players** as copy H (PGSI 8+, 281 players, 1,867 spins) and as copy L (PGSI 0, random pick, 245 players, 1,867 spins). I rebuild the L pick with the same seed as the earlier export and check the counts.
- Training: Adam, a fixed recipe. The number of epochs (from 10, 20, 40, 80, 160) is chosen by loss on 20% of the train sessions held back, one rule for both sets, then the model is retrained on all the sessions. Three training seeds per set (0, 1, 2), so six GRUs.
- Play: each GRU plays 300 sessions with the same engine (`experiments/llm/addiction_ft_remote.py`: `draw_start`, `new_session`, `step`) and the same session numbers 0 to 299 as the copies, so start balances and the spin outcome draws match. Temperature 1. The GRU cannot break the format, so it has no broken sessions. A stop at 0 spins is not allowed (it never occurs in the training data and would not be scored anyway).
- Score with both the original frozen score and the held-out refit, same rules as Analysis 1.
- **Primary number:** mean score of the three GRU-8+ models (pooled sessions) minus the three GRU-0 models, on the frozen score. Also the 9 pairwise gaps, and the same on the refit score. Compare with the average copy gap (+0.285 frozen).
- The question: does the LLM copy add anything beyond copying behavior? If the GRU gap is as large as the copy gap, I say so plainly.
- Where it runs: `babak-jetson`, CPU, through `tools/remote_run.sh`, in tmux with a memory guard (kills only my job under 5 GB available). No GPU.

## Analysis 3. Habit split for the copies

- Data: the saved flip results of each of the 7 copies (400 pairs each: the same 400 held-out lab trial spins shown once won, once lost).
- Pattern strength of a pair = the red team's definition (`strength` in `experiments/agent_reactions_redteam.py`): in the history the agent is shown (last 30 bets before the latest, plus the latest stake), the raise rate after a loss minus the raise rate after a win, in points. Past bets only. Undefined when the window lacks a loss or a win; those pairs are left out.
- Split at the median strength of the 400-pair sample (the red team's cut, about +8.3). **Stronger half** = above the cut, **other half** = at or below it.
- For each copy: raise effect (chance of raising after the loss minus after the win, points) in each half and stronger minus other, with player bootstrap ranges (500 repeats, as in the stage 1 flip code). People in the lab (red team report, quoted, not rerun): +40.8 and +0.4 (their sign was win minus loss; flipped here).

## Outputs

- `experiments/copies_rescore.py` (laptop scoring), `experiments/llm/copies_gru_remote.py` (Babak: GRU training and play).
- `outputs/analysis/copies_rescore.md` and `.json` (aggregates only, no ids).
- No raw data, sessions or caches committed.

## My expectations (stated before computing)

1. With the held-out refit score, all three PGSI 8+ copies (H, H2, H3) still rank above all four PGSI 0 copies (L, P1, P2, M).
2. The GRU controls show a gap between their two groups of the same sign (8+ above 0), and its size is within plus or minus 50% of the average copy gap (+0.285 on the original score), that is, between +0.143 and +0.428.
3. No copy shows the human concentration: every copy's stronger-half minus other-half difference is under +15 points.

## How I will score them

- Expectation 1 is right only if the lowest H-copy mean score is above the highest PGSI 0 copy mean score on the refit score.
- Expectation 2 is right only if the pooled GRU gap on the frozen score is positive and inside [+0.143, +0.428]. I also say if any single seed pair falls outside.
- Expectation 3 is right only if all 7 copies have a point estimate under +15 points.
- Whatever the numbers, the report says which expectations were wrong.

## Limits I already know about

- Seven copies is a small number. The 7 copies share one base model and some players.
- The refit score has a small fit set (about 530 held-out people), so its weights are noisy; the stage 0 score was already weak (held-out AUC 0.61).
- The GRU sees only the markers' raw ingredients (stake, numbers, result, balance); it does not see words. Any gap it shows is behavior copying by construction.
- One run per cell; the 300 session numbers are the same for every model, which helps comparison but means the draws are not independent across models.
