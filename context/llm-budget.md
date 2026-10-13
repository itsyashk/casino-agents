# LLM budget and sampling plan (ticket #21)

**Proposed cap: $350** for all Lou + Delia API calls in the project. That is the expected spend of ~$292 plus a 20% buffer.

- Every number comes from `python -m agents.llm.estimate_cost`. It builds the real prompts through `single.py` and `deliberate.py` and makes no API calls.
- Output (thinking) tokens can't be measured offline, so they are assumptions. The pilot in step 4 replaces them with measured numbers.
- Prices are from the `claude-api` skill (model table cached 2026-10-06) and match `agents/llm/client.py` `PRICES`.

## 1. Prices (USD per 1M tokens)

| Tier | Model | Input | Output | Cache read | Cache write (5 min) |
|---|---|---|---|---|---|
| Quick (Delia's analysts) | `claude-haiku-5-5` | 0.10 | 0.50 | 0.01 | 0.125 |
| Deep (Lou, Delia's decider) | `claude-sonnet-5-5` | 2.00 | 10.00 | 0.20 | 2.50 |

- Haiku 5.5 is $0.10 / $0.50 only for prompts ≤100K tokens. Ours are ~1-2K.
- The skill lists Sonnet's $0.20 cache read directly. Haiku's cache read and both cache-write prices use the standard 0.1x / 1.25x multipliers.
- Haiku 5.5's tokenizer counts the same text as ~30% more tokens. The script applies that.

## 2. Calls and tokens per decision

These are from representative mid-session observations with ≥10 past rounds, so the full history window renders. Token counts are `chars / 3.5`, plus ~150 tokens per call for the JSON-schema output format.

| Brain | Game | Calls | System (cached) | User + schema | Output (mid) | $ / decision (low / mid / high) |
|---|---|---|---|---|---|---|
| Lou | slots | 1 Sonnet | 736 | 270 | 534 | 0.0030 / **0.0060** / 0.0110 |
| Lou | roulette | 1 Sonnet | 736 | 291 | 534 | 0.0031 / **0.0061** / 0.0111 |
| Lou | poker | 1 Sonnet | 736 | 519 | 534 | 0.0035 / **0.0065** / 0.0115 |
| Delia | slots | 1 Haiku + 1 Sonnet | 1,693 | 891 | 823 | 0.0035 / **0.0066** / 0.0117 |
| Delia | roulette | 1 Haiku + 1 Sonnet | 1,693 | 940 | 823 | 0.0036 / **0.0066** / 0.0117 |
| Delia | poker | 1 Haiku + 1 Sonnet | 1,693 | 1,466 | 823 | 0.0041 / **0.0071** / 0.0122 |

Thinking-token assumptions per call (Haiku at effort `low`, Sonnet at effort `medium`):

| Scenario | Haiku | Sonnet |
|---|---|---|
| low | 50 | 200 |
| mid | 150 | 500 |
| high | 300 | 1,000 |

What this shows:
1. **Output dominates.** Sonnet's thinking plus JSON is ~85-90% of Lou's cost. Prompt size barely matters: poker is only ~8% dearer than slots (`agents/llm/README.md` now says the same; it used to guess +30%).
2. **Delia costs about the same as Lou.** The Haiku analyst call adds under $0.001 per decision. The decider's longer prompt (reports plus situation) costs little at $2/M input.
3. **Prompt caching holds.** `RULES` is ~736 tokens (Sonnet) and ~960 tokens (Haiku), both above the 512-token minimum, so warm calls read it at 0.1x.

## 3. The stratified sample

LLMs run in **teacher-forced replay**. Each sampled decision is one prompt built from that player's real history up to that step, plus their real bankroll. Nothing after the step is visible. One call per decision, with no repeats: Sonnet 5.5 rejects non-default temperature, and the response cache would make a repeat free but identical. Distributions are estimated across decisions.

All draws use `numpy.random.default_rng(0)`, which matches the repo's `SEED = 0`. The sampled decision keys go to `outputs/llm/sample.json` (gitignored). That file holds hashed player keys only, never raw IDs, and is not committed.

### Poker: ~3,000 decisions from equity-matched post-shock hands

Coordinates with ticket #16. The poker-tilt team's `analysis/poker_tilt.py` writes one row per shock to `outputs/analysis/poker_tilt_rows/*.npz`, and `analysis/tilt_report.py` writes the summary to `outputs/analysis/poker_tilt.json`. This plan reads the event rows, and the summary JSON is the human target the LLM runs are scored against. Fields used per event: site/stake/file, hand, crc32 player hash, all-in equity, pot at stake S (bb), won/lost.

1. **Shocks.** Heads-up all-ins before the river with both hands shown and S ≥ 20 bb, exactly as `poker_tilt.py` defines them. The 5 money sites only, so IPN is excluded.
2. **Held out only.** Keep events whose player is in the poker **test** split from `agents/poker/README.md`: crc32 bucket 90-99, or day ≥ 20. Never train or val.
3. **Equity matching.** Within each stakes level × 10-point equity bin, pair each loser with a winner at random (seeded). Drop unmatched events.
4. **Fill to 3,000.** Shuffle the pairs (seeded), stratified so each stakes level gets an equal share. Add both events of each pair, meaning every decision by that player in the **next 10 hands** at the same table. That is the first half of #16's 20-hand window, cut at the same 30-min gap. Stop at ≥3,000 decisions. At ~1.3 decisions per player-hand (7.6 decisions per hand in preprocessing, 6 seats), that is ~115 pairs.
5. **Card-blind.** Hole cards are public only at showdown, and "cards shown" leaks "did not fold". So, like the poker transformer, the LLM gets no hole cards in replay. Winners and losers are equally blind, so the tilt contrast (VPIP, raise frequency, sizing) stays valid.

### Slots: 1,000 decisions from held-out players

- **Source.** Palmer Study 3 **test** players from `agents/data`: 70/15/15 player split, seed 0. That is 33 players × 60 spins = 1,980 decisions.
- **Strata.** Stratify on the previous outcome, 250 each of L / W / NMA / NMB. Available: L 957, W 330, NMA 330, NMB 330.
- **Why.** Signature #3 (near-miss → bet size) compares NMA/NMB against L. The first spin is excluded because it has no previous outcome.

### Roulette: 1,000 decisions from held-out players

- **Source.** Newall 2022 + 2023 **control-arm test** players from `agents/data`. That is 189 players and 1,402 decisions, quit included.
- **Strata.** Stratify on last outcome × cumulative position (signature #1, immediate vs. cumulative). Target 250 per cell. A cell with fewer takes all of them, and the remainder is split across the other cells.
- **Result.** Available: win/up 410, loss/down 442, loss/up 234, win/down 127. The draw is win/down 127 + loss/up 234 + ~320 each of win/up and loss/down = 1,000.
- First spins are excluded: no history, and most are identical prompts the response cache answers anyway.

### Ablations multiply the sample

The ablations are one factor at a time, not a full factorial. Each arm runs on **both** brains.

| Run | Arms | Decisions per brain | × base |
|---|---|---|---|
| Main (full session memory, no persona, no message) | 1 | 5,000 | 1.0 |
| Memory: last outcome only, last 3 rounds | 2 | 10,000 | 2.0 |
| Persona prompt vs. calibrated | 1 | 5,000 | 1.0 |
| "Take time to think" message, roulette only | 1 | 1,000 | 0.2 |
| **Total** | | **21,000** | **4.2** |

That is 42,000 decisions in total, or ~63,000 API calls (21,000 Lou + 42,000 Delia), plus the pilot.

- The persona text names only a neutral identity, never a bias ("chase losses" stays banned). It exists only as the ablation arm, never in the main design.
- The message arm runs on the same 1,000 roulette decisions with the message added, so the LLM's effect is a paired within-decision contrast. It is compared with the human banner/popup arms, which are held out and showed no credible effect.

## 4. Total cost and cap

| Run | Decisions (Lou + Delia) | low | **mid** | high |
|---|---|---|---|---|
| Main | 10,000 | $36 | **$66** | $117 |
| Memory ablation (2 arms) | 20,000 | $72 | **$133** | $233 |
| Persona ablation | 10,000 | $36 | **$66** | $117 |
| Message ablation (roulette) | 2,000 | $7 | **$13** | $23 |
| Pilot + retries (5%) | ~2,100 | $8 | **$14** | $24 |
| **Total** | **~44,100** | **$158** | **$292** | **$514** |
| Total × 1.2 | | $190 | **$350** | $617 |

**Recommended cap: $350 (proposed).** That is the mid scenario plus a 20% buffer.

**Pilot gate.** Before the main run:
1. Run `python -m agents.llm.smoke_test --live` (≤5 calls).
2. Run a 100-decision pilot per brain (~$1.30).
3. Read `brain.llm.usage` and rerun the script with the measured output tokens.

**If the pilot lands above mid,** cut in this order until the plan fits $350:
1. Run the persona arm on Lou only.
2. Run the memory arms on Lou only.
3. Halve the poker sample.

Never cut the main Lou-vs-Delia comparison.

**Unused lever.** The Message Batches API takes 50% off every token, but `client.py` has no batch path yet. Delia would need two dependent batches: analysts, then the decider. It is not assumed in the cap.

## 5. Assumptions

1. Approximate tokens are `chars / 3.5` (×1.3 for Haiku), plus 150 tokens per call for structured output. Exact counts need the `count_tokens` endpoint, which needs an API key.
2. Thinking tokens per call follow the low / mid / high table above. Visible JSON output is measured from the brains' word limits (analysts 40 + 30 words, thought 15 words).
3. The cache stays warm: runs are sequential, so the system prompt is read at 0.1x. A cold write costs ~$0.002 per 5-minute gap, which is negligible.
4. Memory-ablation prompts are priced at full-history size. Shorter histories make them cheaper, so this is an upper bound. Response-cache hits on identical prompts are also not subtracted.
5. Sim / free-generation sessions in the town are outside this budget. The per-session call caps (Lou 100, Delia 200) bound them at ~$0.70 per brain per session at mid.
6. Prices are first-party API rates. Bedrock and Vertex price separately.

## 6. Code still needed (not in this ticket)

- **Ablation hooks.** The memory window (`HISTORY_SHOWN` in `common.py`), the persona line and the message line need constructor knobs on both brains.
- **Card-blind `RULES`.** `RULES` says poker players see their hole cards. Replay mode is card-blind, so the poker replay prompt needs one line saying the cards are hidden.
- **Sampler.** A script that draws the sample above into `outputs/llm/sample.json`. It needs the #16 event rows (`outputs/analysis/poker_tilt_rows/`) first.
