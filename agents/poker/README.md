# agents/poker: the poker brain

A small transformer trained by **imitation** on ~15.6M real NLHE hands (PHH HandHQ, 2009) to predict
what a *human* does next: fold, check, call, or raise (6 size buckets + all-in). It sees only what the
acting player could see: position, stacks, pot, amount to call, street, board, earlier actions in the
hand, and the player's own results in their previous hands of the session (tilt). House brains call
`PokerPolicy().act(obs)` for `game == "poker"`. With no checkpoint it falls back to a simple rule policy.

## How to run (from the repo root)

```bash
# Overnight, one command: preprocess all non-IPN hands (~15-25 min), train 6 h, then write the test report
python -m agents.poker.overnight --hours 6

# Quick sample (~20 s preprocessing, 4 min training)
python -m agents.poker.preprocess --files-per-folder 16 --block 4 --out data/processed/poker/sample
python -m agents.poker.train --minutes 4 --fresh --data data/processed/poker/sample --ckpt checkpoints/poker/sample

# Final held-out report (unseen players + later days). Run once at the end; never tune on it.
python -m agents.poker.train --eval-test
```

Everything can be resumed. Preprocessing skips shards that already exist. Training resumes from
`checkpoints/poker/last.pt` unless you pass `--fresh`. Dependencies: numpy and torch only (pokerkit is not needed).

## File map

| File | What it does |
|---|---|
| `preprocess.py` | Streams `.phhs` files, replays each hand, writes one row per human decision to `data/processed/poker/full/*.npz` |
| `model.py` | `PokerNet`: 4-layer causal transformer (d=128, 0.82M params); tokens are earlier actions plus a "now" token |
| `train.py` | Imitation training (AMP, resumable), player/date splits, val early-selection, `--eval-test` report |
| `overnight.py` | Runs preprocess, then train, then test, logging to `outputs/poker/overnight.log` |
| `brain.py` | `PokerPolicy.act(obs) -> Action`: model probabilities, plus own-hand strength, then a sampled action |
| `fit_strength.py` | Fits `brain.STRENGTH_BETA` on Pluribus human decisions (CPU, ~30 s) -> `outputs/poker/strength_fit.json` |

Outputs: `checkpoints/poker/{best,last}.pt` and `outputs/poker/{train_log.jsonl,test_report.json,preprocess_stats.json}`.

## Splits (no leakage)
- Players are hashed with crc32 into 100 buckets (raw IDs are never written to disk).
- **test** = buckets 90-99 (unseen players) **or** day >= 20 (later days).
- **val** = buckets 80-89 or days 18-19. It is used for best-checkpoint selection.
- **train** = the rest.
- On the sample this works out to 61% / 15% / 24%.

## Benchmark (this laptop, 2026-10-12)
The GPU was shared during these runs with another team's training job, an Unreal renderer and
Fusion360, so treat the numbers as a floor.

| Step | Measured |
|---|---|
| Preprocess, 352 files / 341k hands (7 workers) | 15.5 s, i.e. **22k hands/s**, 2.59M examples (7.6 per hand), ~180 B/example |
| Preprocess, cold files, block 16 | ~2.8k hands/s per worker |
| Train, batch 1024, AMP, RTX 3050 Ti 4 GB | **17-21 steps/s = 17-21k examples/s**, ~0.9 GB VRAM. Batch 4096 spills out of VRAM (0.3 steps/s): keep 1024 |
| 4-min run (9.0k steps, GPU not shared, 2026-10-13) | test NLL **0.917** vs 1.213 for the action-frequency baseline, accuracy 68.8% |
| Signature 6 (looser after big loss), preflop fold rate | human 59.5% after a big loss (n=1122) vs 66.6% otherwise; model 56.9% vs 65.7% |

**Overnight estimate.**
- Preprocessing all 15.6M non-IPN hands takes about 12-20 min and makes about 118M examples (~21 GB in `data/processed`).
- The train split is about 72M examples.
- At ~18k examples/s, 6 h is about 390M examples, or **~5 epochs** (8 h is ~7 epochs).
- So one night on this machine covers the whole dataset several times, and no bigger GPU is needed for this model.
- Cloud or a 24 GB+ GPU becomes necessary only for much bigger models, for example a ~5M-param transformer (~1 epoch per night) or LoRA on a 7B LLM.

## Overnight result (2026-10-13)
`python -m agents.poker.overnight --hours 6`. Logs and the full report are in `outputs/poker/` (gitignored).

| | Value |
|---|---|
| Preprocess | 15.6M hands -> 130.7M examples, 988 shards, 16.8 min |
| Train | 342k steps x 1024 (~350M examples, ~4.4 epochs), 6.0 h, ~26-32 steps/s |
| Val NLL | best **0.8554** at step 178k (4.3 h); flat after that, so more hours on this model won't help |
| Test NLL (unseen players + later days, 2M examples) | **0.8625** vs 1.1485 baseline, accuracy **70.6%** |
| Action mix, human vs model | fold 51.8 / 50.8%, check 15.5 / 15.3%, call 13.6 / 13.4%, raises 21.2 / 22.5%, all-in 0.9 / 1.0% |
| Signature 6, preflop fold rate | after a big loss: human **61.0%** vs model 59.1% (n=16.4k); otherwise human **67.9%** vs model 66.8%. Right sign, similar size (6.9 vs 7.7 pts looser) |

## Known issues
1. **Showdown cards leak the future.** Hole cards appear only for hands that reached showdown, so "cards visible" means "did not fold". To avoid that, the model is trained card-blind (`--use-cards` turns them on, at your own risk). `brain.py` then shifts fold toward raise using own-hand strength with `STRENGTH_BETA = 2.5`. That value is fit by `python -m agents.poker.fit_strength` on the 76k human decisions in the PHH Pluribus hands, where every hole card is logged (held-out NLL 1.079 at beta 0, 0.976 at 2.5; see `outputs/poker/strength_fit.json`). Caveat: those humans are 2019 elite pros facing a bot, not the 2009 HandHQ population, and the fit is tied to the checkpoint it ran on; re-run it after retraining.
2. **Player history spans one shard only.** A shard is 16 consecutive files of one site and stake (about 6-8 hours of play). History does not carry across stakes or shards, and a session resets after a 60-min gap.
3. **Some results are unknown.** A multiway showdown with missing or zero `winnings` gets no net result, because there is no hand evaluator. Those hands are left out of the tilt sums. Rake is ignored on uncontested pots.
4. **IPN is excluded** because its stacks are inf. Pluribus and WSOP are not used for training (AI and pro play); Pluribus is used only to fit `STRENGTH_BETA`.
5. **The `obs.state` poker keys are not fixed by the shared contract yet.** `brain.py` documents the keys it reads and defaults any that are missing. The simulation should provide `actions` (earlier actions this hand), `my_bet`, `bb` and `position`.
