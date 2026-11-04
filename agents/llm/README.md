# agents/llm: LLM brains (Lou and Delia)

Two brains that play through the Claude API and follow the shared contract in `agents/brain.py`. **Lou** (`llm`) makes one call per decision: game rules + the visible observation in, a JSON action out. **Delia** (`llm_deliberate`) is a cut-down TradingAgents (arXiv 2412.20138). Analysts write short reports into a shared state: **game** (odds/EV), **risk** (bankroll), **gut** (what the data-fit `gru` imitation model would do) and **memory** (streak, P/L). A deep-tier decision maker reads the reports and picks the action, and Delia counts how often it **overrides the gut model**. That count is secondary RQ1: does deliberation pull play away from human-like play? Neither prompt uses persona words or tells the model how to behave. Any human-like bias has to come from the calibrated gut model.

## Run

```powershell
python -m agents.llm.smoke_test          # free: offline + stubbed-model checks
python -m agents.llm.smoke_test --live   # plus at most 5 real API calls
```

```python
from agents.llm.single import SingleLLMBrain        # Lou
from agents.llm.deliberate import DeliberateLLMBrain  # Delia
brain = DeliberateLLMBrain(every=3)   # deliberate every 3rd house-game round, repeat the stake in between
brain.reset("slots", 100); action = brain.act(obs)
brain.traces[-1]      # full reports + decision for logging
brain.override_rate   # share of decisions that went against the gut model
brain.llm.usage       # tokens and $ for this brain; agents.llm.client.SPEND is the process-wide total
```

API key: set `ANTHROPIC_API_KEY` in the environment or in a repo-root `.env` file (`ANTHROPIC_API_KEY=...`, gitignored). With no key, both brains run **offline**: they repeat the last stake (house games) or check/call (poker), quit when the bankroll can't cover the minimum bet, and use the thought `offline (...)`. A failed call, a refusal or the per-session call cap also falls back offline, so the simulation never crashes. `brain.trained` is `False` while offline.

No API key? Set `LLM_BACKEND=claude-cli` (environment or `.env`) to call `claude -p` on your logged-in Claude subscription instead. It strips any API key so it never bills one, runs from an empty temp folder with tools off, and is about 1 s per call. The `usd` counter then shows the API-equivalent cost, not a charge.

Open-weight models: a model name starting `ollama:` (e.g. `ollama:qwen3.5:35b-a3b`) goes to an Ollama server at `OLLAMA_URL` (default `http://localhost:11434`). It is free and uses no subscription.

## Files

| File | What it is |
|------|------------|
| `client.py` | API wrapper: model tiers, prices, call cap, response cache, prompt caching, cost counter |
| `common.py` | Rules prompt, observation rendering, action schema, legal-action validation, offline fallback, cadence |
| `single.py` | `SingleLLMBrain` (Lou) |
| `deliberate.py` | `DeliberateLLMBrain` (Delia), analysts + decision maker + gut-override counter |
| `smoke_test.py` | Offline/stubbed checks, optional 5-call live check |
| `estimate_cost.py` | Offline cost estimate: builds real prompts, counts tokens, prices the sample plan (`context/llm-budget.md`) |

Experiments that run these brains or the LLM panel against real players live in [`experiments/llm/`](../../experiments/llm/README.md).

## Models and cost controls

- Quick tier `claude-haiku-5-5` (Delia's analysts, effort `low`). Deep tier `claude-sonnet-5-5` (Lou and Delia's decision maker, effort `medium`). Both deciders use the same model, so the only difference between Lou and Delia is the deliberation.
- **Call cap**: 100 calls per session for Lou and 200 for Delia (constructor arg). Once the cap is hit, the brain plays offline.
- **Response cache**: identical prompts (same model and same rendered observation) are answered from memory and never billed twice. The cache lasts for the process.
- **Prompt caching**: the frozen rules prompt (~740 tokens, above the 512-token minimum) carries `cache_control`, so repeat calls read it at 0.1x price.
- **Cadence**: with `every=k`, house games call the model only every k-th round and repeat the last stake in between. This saves cost and keeps the sim watchable. Poker always calls.

## Cost estimate per 100 decisions

Assumptions: ~740 cached system tokens, ~250-500 user tokens, and 300-800 output tokens (thinking + JSON) per deep call. These are estimates, not yet measured on live calls.

| Brain | Calls / decision | ~$ per 100 decisions | ~latency / decision |
|-------|------------------|----------------------|---------------------|
| Lou (Sonnet 5.5) | 1 | $0.40 - $0.90 | 3-10 s |
| Delia (Haiku 5.5 + Sonnet 5.5) | 2 | $0.50 - $1.00 (analyst part ~$0.02) | 5-15 s |
| Either, `every=5` | 0.2 / 0.4 | divide by ~5 | mostly instant |

Poker prompts are longer (state JSON) but output dominates, so poker costs only ~8% more (see below). Run `--live` once and read `brain.llm.usage` to replace these with measured numbers.

Code-based estimate: `python -m agents.llm.estimate_cost` builds the real prompts offline. At mid thinking it gives $0.60 per 100 decisions for Lou and $0.66 for Delia, and poker adds only ~8% because output tokens dominate. The project budget and sample plan are in `context/llm-budget.md`.

## Known limits

- The rules text in `common.py` repeats the game spec. If `simulation/games/` changes payouts or bet limits, update `RULES`. Slots "pays 5x the stake" is passed through as written: check whether it is gross or net.
- `legal` formats handled: `{"bets": [...]}`, `{"min_bet", "max_bet"}`, and poker `{"actions": [...], "min_raise", "max_raise"}`.
- Off-cadence rounds never quit, so quitting can only happen on a deliberation round.
- The server-side refusal fallback (`fallbacks: "default"` beta) is not enabled. A refusal just falls back offline for that decision.
- If `agents.registry` or a trained `gru` checkpoint is missing, the gut report reads "unavailable" or "untrained default policy", and overrides are only counted when a gut action exists.
