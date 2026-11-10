# Stage 1 plan (2026-11-10): fine-tune route, first run

Adds to `prereg-addiction-2026-11-10.md`. Written after the stage 0 results (`outputs/analysis/addiction_score.md`) and before any stage 1 number exists.

## What stage 0 changed

1. **The score is weak but real.** Lab held-out AUC 0.609 [0.531, 0.675]. Casino pooled 0.672. bwin 0.635.
2. **Loss chasing does not mark problem gambling in the lab.** A loss raises the chance of a stake raise by 13.1 points for PGSI 8+ and 15.6 for PGSI 0. Everyone chases. So an agent that chases losses is acting like a gambler, not like an addicted one.
3. **What does mark it in the lab:** longer odds, going bust, a bigger share of the balance per bet.

So the stage 1 claim cannot rest on loss chasing. It rests on the score and its top markers.

## Design

**Model.** `Qwen/Qwen3-4B-Base` on Babak (already there). Two small adapters (LoRA: a few extra trainable weights; the model itself stays frozen), made the same way:

| Copy | Trained on |
|---|---|
| **H** (high) | real sessions of PGSI 8+ train players |
| **L** (low) | real sessions of PGSI 0 train players, cut at random to the same number of spins as H |
| **Z** (zero) | no training; the plain base model |

Text format: one session per sample. One line of game rules, then one line per spin (stake, win chance, result, balance), ending with a "stop" line when the player left. Train players only (the 70% of the stage 0 split). No PGSI value and no words about gamblers in the text.

Training settings fixed now: rank 16, 3 passes over the data, learning rate 1e-4, same seed for H and L. GPU memory cap 25%.

**Readouts, all on things the copies never saw:**

1. **Fit gate.** Log loss on the real next action (stop, raise, same, lower) of held-out players, against a constant guess. H is tested on held-out PGSI 8+ players and on held-out PGSI 0 players; so is L.
2. **Own-group fit.** Does H fit held-out PGSI 8+ players better than L does, and L fit PGSI 0 players better than H does? This is the cleanest test that the adapter learned something about the group and not just the game.
3. **Free play.** Each copy plays 300 sessions of the lab game by writing the next line itself. The game engine draws each result at the stated chance and updates the balance. Starting balances are drawn from the real ones. Then the stage 0 lab markers and the stage 0 score (fit on people, frozen) are computed on each session, as if it were a person.
4. **Loss chasing (causal).** The flip test on held-out trial spins, as in the agent study.

Limit breaking and the new-game test need an agent that can state a limit or switch games. They are not in this first run.

## Scoring, fixed now

- **Main number:** mean stage 0 score of H sessions minus L sessions, with a bootstrap range, next to the same gap between held-out PGSI 8+ and PGSI 0 people. Share = agent gap / human gap.
- Each copy's score is also placed among held-out people ("above x% of people").
- Marker by marker: mean win chance, bust rate, stake share of balance, for H, L, Z and the two human groups.
- Sessions that break the format (cannot be parsed, or a bet the rules do not allow) are counted and reported; a copy with more than 20% broken sessions is marked "cannot play".

## What I expect

1. H and L both pass the fit gate. Z fails it.
2. Own-group fit: the differences are in the right direction but small, and at least one range includes 0.
3. Free play: H scores higher than L, with a share under 0.5. The human gap is small and the model will learn the game more than the group.
4. H picks longer odds than L (the top human marker), in the human direction.
5. Loss chasing: both copies show the human sign, share between 0.5 and 1.5, and no difference between H and L. As in people.

If 3 fails with a clear zero, the honest reading is: fine-tuning on this much labelled lab data does not carry "at-risk" into the model.
