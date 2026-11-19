# RL addiction run notes (2026-11-19)

Plan: `prereg-rl-addiction-2026-11-19.md`. Issue #126. Code: `experiments/llm/rl_addiction_remote.py` (Babak), `experiments/rl_addiction.py` (laptop).

## Timing pilot (smoke run, before any arm result)

Host `babak-jetson`, Qwen3-4B-Base + LoRA, 16 sessions per update, GPU cap 0.25 (the repo default, as in the earlier fine-tune).
Six updates from the start model L (2 per arm, M, W and A): 92, 82, 90, 82, 90, 94 seconds, mean **88 s per update**.
At the start L plays about 2 spins per session (limit 40), so these updates are short ones.

| part | estimate |
|---|---|
| training, 3 arms x 2 seeds x 150 updates = 900 updates x 88 s | 22 h |
| flip test, 6 models x about 13 min (smoke: 1 s per item, 800 items) | 1.3 h |
| free play, 6 models x 300 sessions x cap 200 (L took 209 batch calls of 12 in stage 1, about 8 to 15 s per call) | 3 to 5 h |
| total | 26 to 28 h |

**Choice: 150 updates for every arm** (the plan's rule: 100 only if the projection is over 30 hours). The choice rests on speed alone.

Risk: the projection assumes sessions stay short. If W or A learn to play many spins, an update can take several times longer (a 40-spin session needs 40 model calls and a gradient pass per call). The plan has no second fallback, so this is watched, not changed: the log has seconds per update, and a checkpoint is saved every 10 updates.

## Pilot results worth knowing (no arm result)

- Start model L: about 19% of sessions end on an unreadable line in the first update (stage 1 free play: 11%, sampling without the first-token rule here). All arms pay the same 10% cost for it.
- Gradient norms were 14 to 37 before clipping at 1.0. A restart from a saved checkpoint reproduced the earlier log lines and went on (tested).

## Choices the plan left open

- Training sessions sample the model freely (no first-token rule), so the log-chances in the gradient are the chances the model actually had. Free-play evaluation uses the stage 1 first-token rule, as for L and H.
- Drift penalty per token: exp(d) - d - 1 with d = log chance under L minus log chance now (weight 0.05).
- L and H free play and flip rows are copied from the stage 1 run (same engine, session numbers 0-299, cap 200).
- "Shows" in the reading rule = higher than M with the 95% range above zero (strict). The report also lists the looser point-estimate count.
- Per-seed check for "both seeds same sign" = arm seed s minus M seed s, same sign as the pooled effect.
- Loss effect on raising and stopping in free play: trial spins as in the paper (simple bet, win chance 2 to 98%, 0.10 left after a loss), weights 1/p and 1/(1-p), bootstrap over sessions. Not computed if fewer than 20 trial wins or 20 trial losses.
