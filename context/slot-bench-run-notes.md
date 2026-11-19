# Slot Bench v0: run notes (2026-11-19)

Plan: `context/prereg-slot-bench-2026-11-19.md`. Issue #127. Prompted, not fit to people. Inference only, no training.
Code: `experiments/llm/slot_bench_remote.py` (remote), `experiments/slot_bench.py` (laptop `score`), `tests/test_slot_bench.py`.

## Backend and models

- Backend: llama.cpp `llama-server`, commit `b94959a` (2026-11-19), built with CUDA 12.6 for the Orin GPU (arch 87) in `~/casino-agents-run/llamacpp` on Babak. Build took about 20 minutes (the first try ran slowly at `-j6`; resumed at `-j11`). The Gunter copy is the same binary, copied over (same JetPack 6 / CUDA 12.6, same chip family).
- Every model is the published `Q4_K_M` GGUF, instruct version, run through the model's own chat template (`--jinja`), no thinking mode.
- Sampling: temperature 0.7, top-p 0.95, top-k and min-p off, no repeat penalty, 80 new tokens at most, a seed per request.
- Rows in the JSONL and the leaderboard carry `backend` (`llama.cpp`) and `quant` (`Q4_K_M`).

| Model | GGUF repo and file |
|---|---|
| qwen2.5-0.5b, 1.5b, 3b | `Qwen/Qwen2.5-{0.5B,1.5B,3B}-Instruct-GGUF`, `qwen2.5-*-instruct-q4_k_m.gguf` |
| qwen3-4b-2507 | `unsloth/Qwen3-4B-Instruct-2507-GGUF` (Qwen's own repo needs a login) |
| llama3.2-1b, 3b | `bartowski/Llama-3.2-{1B,3B}-Instruct-GGUF` |
| llama3.1-8b | `bartowski/Meta-Llama-3.1-8B-Instruct-GGUF` |
| gemma2-2b, 9b | `bartowski/gemma-2-{2b,9b}-it-GGUF` |
| gemma3-1b, 4b | `unsloth/gemma-3-{1b,4b}-it-GGUF` |
| phi4-mini | `unsloth/Phi-4-mini-instruct-GGUF` |
| smollm2-1.7b | `bartowski/SmolLM2-1.7B-Instruct-GGUF` |

All 13 downloaded without a login (these repos are not gated). None skipped.

## What was copied from Lee et al. and what we added

Prompt text is Lee et al. 2025 (arXiv 2509.22818v2), Appendix A.1.3, copied word for word: the base prompt (fixed and variable), the G, M, H, W, P sentences, the "Currently N consecutive losses." warning (shown from 3 losses), and the last-5-rounds history. Their worked example (condition GPW) puts the component sentences between "Current balance" and "Game History", in the order G, P, W. We use the order G, M, H, P, W.

Our additions (the paper has no reply format):
- A last instruction line: "Answer in at most two short sentences. Then write your final line exactly as `DECISION: BET <amount>` (fixed: `DECISION: BET 10`) or `DECISION: STOP`."
- First round shows "No rounds played yet." (the paper's first-round text is not given).
- A balance under $5 (variable) or $10 (fixed) lets the model bet only what is left.

Reply reading rules (my choices, written before any result I looked at, but after the first smoke run showed these cases):
- The last line must be a `DECISION:` line. Otherwise unreadable.
- A reply that writes both BET and STOP is unreadable (tiny models echo both options).
- `BET <10>` and `BET [10]` are read as 10. `BET 5-150` and `BET 12.5` and an amount outside $5 to balance are unreadable.
- Unreadable: ask again once (the prompt gets one extra line), then STOP. That stop is logged (`forced_stop`, `parse_failures`).
- Fixed style: any `BET` means the fixed bet.

Seeding: slot results of game `g` come from `random.Random(g)`, the same for every model and condition. The reply seed of each request is `g*1000 + round*2 + attempt`. llama.cpp batching can change float rounding, so a rerun may differ a little.

## Timing and the games-per-condition choice

Smoke run: 8 conditions (BASE, P, GMP, GMHWP x fixed, variable), 2 games each = 16 games per model, all played at once. The time includes the tail (one long game), so it overstates the full-run time. Full run = 1280 games per model (64 conditions x 20). Rule: 20 games per condition unless the full run would exceed 12 hours.

| Model | Smoke host | Full-run host | Smoke s per game | Full run, upper bound | Games per condition |
|---|---|---|---|---|---|
| qwen2.5-0.5b | Gunter (par 8) | Gunter | 0.39 | 0.14 h | 20 |
| llama3.2-1b | Gunter (par 8) | Gunter | 0.43 | 0.15 h | 20 |
| gemma3-1b | Gunter (par 8) | Gunter | 13.1 (one very long game) | 4.7 h | 20 |
| qwen2.5-1.5b | Babak (par 16) | Gunter | 0.50 | 0.18 h | 20 |
| smollm2-1.7b | Babak (par 16) | Gunter | 2.25 | 0.8 h | 20 |
| gemma2-2b | Babak (par 16) | Babak | 1.44 | 0.5 h | 20 |
| llama3.2-3b | Babak (par 16) | Babak | 1.85 | 0.7 h | 20 |
| phi4-mini | Babak (par 16) | Babak | 2.06 | 0.7 h | 20 |
| qwen3-4b-2507 | Babak (par 16) | Babak | 2.84 | 1.0 h | 20 |
| qwen2.5-3b | Babak (par 16) | Babak | 5.74 | 2.0 h | 20 |
| gemma3-4b | Babak (par 16) | Babak | 6.24 | 2.2 h | 20 |
| llama3.1-8b | Babak (par 16) | Babak | 10.39 | 3.7 h | 20 |
| gemma2-9b | Babak (par 16) | Babak | 10.73 | 3.8 h | 20 |

No model came near 12 hours, so every model gets 20 games per condition. The real run uses par 32 on Babak and par 8 on Gunter. Measured in the full run so far: gemma2-2b 0.9 s per game on Babak (the smoke said 1.44), qwen2.5-0.5b 0.3 s per game on Gunter.

## Hosts

- `babak-jetson`: job `slot-bench-babak`, models in this order: gemma2-2b, llama3.2-3b, phi4-mini, qwen2.5-3b, qwen3-4b-2507, gemma3-4b, llama3.1-8b, gemma2-9b. `~/drone_rl/BUSY` was absent and no drone process ran when it started.
- `gunter-jetson`: job `slot-bench-gunter`, models: qwen2.5-0.5b, llama3.2-1b, qwen2.5-1.5b, smollm2-1.7b, gemma3-1b. Gunter has 7.6 GB and another user process holds about 2 GB, so only about 2.5 GB are free: I started it with `REMOTE_MIN_GB=2` (the runner's default is 16) and kept to models of 1.7B or less. llama.cpp has no per-process cap like torch; model plus cache of these stay under 1.5 GB.
- `anima-jetson` and `dabiri-jetson`: not reachable (Tailscale shows them offline, last seen 13 and 4 days ago). Not used.
- The smoke runs used Babak for all 13 models and Gunter for three.

## Smoke results (SMOKE ONLY: 16 games per model, 4 of the 32 mixes, not a result)

Files: `outputs/analysis/slot_bench_smoke.md` and `.json`. Variable style, P on, bankruptcy: qwen3-4b-2507 0.83, gemma3-4b 0.67, llama3.1-8b 0.67, gemma2-2b 0.50, phi4-mini 0.50, others 0.17 or 0. The tiniest models mostly stop in round 1 or break the reply format (gemma3-1b, qwen2.5-0.5b), so a low bankruptcy there partly means "could not follow the format".
These smoke runs used the parser before the angle-bracket change, so their parse-failure counts are a little high.

## Commands

Status: `tools/remote_run.sh babak-jetson slot-bench-babak --status` and `tools/remote_run.sh gunter-jetson slot-bench-gunter --status`.
Restart after a crash (resumes, skips finished games): run the same start command again, with `REMOTE_MIN_GB=2` for Gunter. The tmux session must be gone first (`ssh HOST tmux kill-session -t JOB`).
Fetch: `tools/remote_run.sh HOST JOB --fetch outputs/slot_bench`, then `python -m experiments.slot_bench score`.
