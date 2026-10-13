# Assets: goals and spec

> What art the CasinoAgents visualizer needs, how to make it, and the context an image-generation agent needs.
> Project context: `../context/project-overview.md`. Training plans: `../context/future-plans.md`.

## What the visualizer is

A top-down **pixel-art casino**. Each AI agent is a little character who walks in, sits at a game, bets, reacts to wins and losses, and eventually leaves (or goes broke). It's modeled on **Pixel Agents** (`pablodelucca/pixel-agents`: React + Canvas 2D, 16 px tiles), which shows Claude Code agents as pixel workers in an office. We swap the office for a casino floor.

What viewers should see at a glance:
1. **Which agent design** a character is (baseline, GRU, transformer, LLM, deliberating LLM, recorded human).
2. **What it's doing**: walking, betting, waiting, thinking, winning, losing, leaving.
3. **How it's doing**: bankroll, streak, tilt.
4. **Human vs. agent**, side by side on the same game.

## Style rules (apply to every asset)

> **Superseded by `art-feedback.md` (art pass 2, Stardew-style).** Its style rules and pipeline win where they differ; the file contract below still holds.

- **Pixel art, top-down 3/4 view** (front-facing characters, tables seen from slightly above), same as Pixel Agents.
- **Tile = 16×16 px.** Every sprite is a multiple of 16 in width. Characters are 16×32.
- **Limited palette**: use **ENDESGA 32** (https://lospec.com/palette-list/endesga-32) for everything. Casino accents: felt green, deep red, gold, cream, and neon pink/cyan for signs.
- Hard pixel edges: no anti-aliasing, no gradients, no blur, 1 px dark outline on characters and props.
- **Transparent PNG** background. No drop shadows baked in except a 1 px floor shadow under characters.
- No real casino brands, logos, card-company art, or real people's likenesses.

## How to make them (pipeline)

Image models don't produce clean pixel art at 16 px directly, so:

1. **Generate big.** Ask for the sprite or sheet as pixel art on a flat magenta (`#FF00FF`) background, at an exact multiple of the target size (e.g. 512×1024 for a 16×32 frame = 32× scale).
2. **Downscale with nearest-neighbor** to the target size (Pillow `Image.NEAREST`).
3. **Snap to the palette**: quantize to ENDESGA 32, then turn magenta into transparent.
4. **Assemble sheets** in the exact grid below and check each frame lines up on the grid.
5. Save the source/large version in `Assets/_source/` and the final one in its folder.

Generate **one reference character first**, get it approved, then pass it as the style reference for everything else so they stay consistent.

## Folder layout

```
Assets/
  goals.md            ← this file
  cursor-prompt.md    ← prompt for the image agent
  _source/            ← large raw generations (not used at runtime)
  characters/         ← agent sprite sheets
  furniture/          ← tables, machines, props (one folder per item + manifest.json)
  tiles/              ← floor, walls, carpet
  ui/                 ← bubbles, icons, chips, cards, HUD
```

## 1. Characters (one per agent design)

**Sheet format (matches Pixel Agents' `char_*.png`): 112×96 px = 7 columns × 3 rows of 16×32 frames.**
- Rows: 1 = facing down (front), 2 = facing up (back), 3 = facing right (left is mirrored in code).
- Columns: 1–3 = walk cycle, 4–5 = **place bet** (pushing chips / pressing button; Pixel Agents' "typing" slot), 6–7 = **look at cards/screen** ("reading" slot).
- ⚠️ Check that column mapping against the Pixel Agents source before generating. The 112×96 / 16×32 grid is measured from its `char_0.png`. The column meanings are our assumption.

**Reaction sheet per character: 96×32 px = 6 front-facing 16×32 frames:** win ×2 (arms up, gold sparkle), loss ×2 (slump, sweat drop), leave ×1 (wave / turn away), broke ×1 (empty pockets).

| File | Name | Agent design | Look (keep silhouettes distinct) |
|------|------|--------------|-------------------------------|
| `char_baseline.png` | **Ledger** | Logistic / Markov baseline | Plain gray suit, clipboard, neutral face (the "accountant") |
| `char_gru.png` | **Gus** | Small GRU imitation model | Casual local regular: cap, hoodie, coffee cup |
| `char_transformer.png` | **Ace** | Transformer (poker) | Sunglasses, dark jacket, poker pro |
| `char_llm.png` | **Lou** | Single LLM agent | Tourist with a guidebook (textbook strategy), light shirt |
| `char_llm_deliberate.png` | **Delia** | Structured-deliberation LLM | Business suit plus a small **advisor drone** floating over the shoulder (see UI) |
| `char_human_replay.png` | **Echo** | Recorded human (replay) | Semi-transparent "ghost" style, pale blue tint, so it's obviously real data, not an agent |
| `char_player.png` | **Pit Boss** | **Playable character (you)** | Casino floor manager: black vest, bow tie, red armband, earpiece. Must not look like any agent. |

Names are display names for the UI (name tags, legends). File names stay as above.

### Playable character

- `char_player.png` uses the same 112×96 sheet. Walk frames matter most: it moves with **WASD** in 4 directions (left = mirrored right). The bet/look columns can be idle variants.
- No extra art is needed for movement itself. Collision, camera follow and WASD input are code.
- Nice to have: an 8×8 "!" or "E" prompt icon (in `ui/`) shown when the player stands next to an agent or table, for a later "inspect" feature.

Optional later: 3–4 recolors per design so several copies can sit at one table.

## 2. Furniture and games (`furniture/`)

Each item gets its own folder with PNGs + `manifest.json` in the Pixel Agents furniture format (`id`, `name`, `category`, `type`, `file`, `width`, `height`, `footprintW`, `footprintH`, …). Sizes are in px, footprint in tiles.

| Item | Size (px) | Footprint | States / frames |
|------|-----------|-----------|-----------------|
| Poker table, 6 seats, oval | 96×64 | 6×4 | static; plus 6 chair positions |
| Blackjack table, half-moon, dealer side | 80×48 | 5×3 | static |
| Roulette table with wheel | 96×48 | 6×3 | wheel animation 4 frames (spin), 1 frame (stopped) |
| Slot machine | 16×32 | 1×1 (+1 background tile) | idle, spinning ×3, **win**, **near-miss** (2 of 3 symbols match, the third just off the line), loss |
| Dealer stand / croupier | 16×32 | 1×1 | idle ×2 (same sheet format as characters is fine) |
| Bar stool, casino chair | 16×16 | 1×1 | front / back / side (3-way-mirror) |
| Cashier cage | 48×32 | 3×2 | static |
| Exit door | 16×32 | 1×1 | closed / open |
| Decor: plant, neon "CASINO" sign, rope barrier, carpet rug | various | — | neon sign 2-frame flicker |

## 3. Tiles (`tiles/`)

16×16 each: casino carpet (2–3 patterned variants that tile seamlessly), wood floor, wall top, wall front, wall corner.

## 4. UI / HUD (`ui/`)

| Item | Size | Notes |
|------|------|-------|
| Speech bubble: thinking ("…") | 16×16 | Shown while an LLM is deliberating |
| Speech bubble: bet amount | 32×16 | Empty bubble, text is drawn by code |
| Status icons | 8×8 each | win (sparkle), loss (sweat), **tilt** (small flame), near-miss (!), leaving (door arrow), broke (empty wallet) |
| Advisor drones for the deliberating LLM | 8×8 each | game analyst (dice), gut analyst (heart), memory (notebook), risk (shield). They orbit the character while it "thinks". |
| Chips | 8×8 | 5 denominations: white, red, green, black, purple; plus a stack-of-chips 16×16 |
| Mini playing cards | 8×12 | one back design + a blank face (rank/suit drawn by code) |
| Bankroll bar frame | 32×4 | Fill drawn by code |
| Title / logo "CasinoAgents" | 128×32 | Pixel font, gold on dark |

## Done when

- [ ] Every file in the tables above exists at the exact size and grid.
- [ ] All colors are inside the ENDESGA 32 palette (run the quantize step).
- [ ] All seven characters can be told apart at 1× zoom. Echo (the ghost) and the Pit Boss (player) are obviously different from the agents.
- [ ] Furniture folders have a valid `manifest.json`.
- [ ] Nothing contains real brands, logos or real people.

## Not assets (handled in code)

WASD movement, collision, camera follow, name tags, charts (scorecard grid, bet-after-streak curves, survival curves), text, numbers, bankroll fill, and card ranks/suits are drawn by the app.
