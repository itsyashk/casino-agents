# Art pass 2: feedback + Stardew-style target

> For the Cursor art agent. Read `goals.md` for the file contract (sizes, sheet grid, names); **keep that contract** so the sim keeps loading the files. This doc replaces its *style rules* and *pipeline*.
> Reference screenshot of the current state: `outputs/sim/last_frame.png` (run `python -m simulation`, the game draws at 3x).

## What's wrong now (from a real frame)

1. **The floor is the loudest thing on screen.** The red/yellow dithered carpet is a 1 px checker that buzzes at 3x, and three different carpets plus striped wood fight each other. Characters and tables disappear into it.
2. **Characters are thin, dark and tiny.** They use ~8 of the 16 px of width, have small heads, navy-on-navy clothes and no readable silhouette. At 3x you can't tell Gus from Ledger without the name tag. The ghost (Echo) is the only one that reads.
3. **Furniture is flat.** Tables are single flat colour blobs with no front face, rim highlight, legs or shadow. The roulette wheel sits *beside* the table, seen from straight above, while the table is 3/4. Slot machines are 16×32 rectangles with no cabinet shape.
4. **No depth or light.** Nothing casts a shadow, nothing has a lit side and a dark side, and there's no warm lamp light, so the room looks like a diagram.
5. **The pipeline caused most of it.** "Generate at 32x, then nearest-neighbor down" keeps noise and drops intent: you get random speckles instead of deliberate pixels. Script-drawn furniture (`_source/draw_furniture.py`) is flat by construction.

## Target: cozy Stardew Valley-*style* casino (original art, not copied)

Use Stardew as a **style reference only**: no ripped sprites, tiles or characters from it or from any game.

- **Proportions.** Characters stay **16×32**, but chibi: the **head is ~12-14 px wide and ~40% of the height**, with a big readable hair shape and a 2-3 px wide body. Each design gets a **unique silhouette + one signature colour** (Ledger: green visor and sleeve garters; Gus: orange hoodie; Ace: red jacket and slicked hair; Lou: purple robe; Delia: teal blazer and glasses; Echo: pale-blue translucent ghost; Pit Boss: black suit, gold tie, a little taller).
- **Outlines.** 1 px outline in a **dark hue of the local colour** (dark brown or dark purple), never pure black. Selective outlining: lighter on the lit top edge.
- **Shading.** 3-4 tones per material, **hue-shifted**: shadows go toward purple/blue, highlights toward warm yellow. Light from the **top-left**. No dithering on large areas; use flat clusters.
- **Palette.** Warm and saturated but soft. Keep ENDESGA 32 or switch to a warm 32-48 colour palette; pick one and lock it. Felt green should be a rich mid green, wood a warm orange-brown, gold bright.
- **Furniture in 3/4.** Every table shows its **top surface + a front face 3-4 px tall** with a darker edge, a **light rim highlight**, visible legs or a pedestal, and a **soft 1-2 px darker shadow on the floor** below. The roulette wheel is **part of the table**, at the same angle. Slots get a proper cabinet: rounded top, screen, coin tray, lit side panel.
- **Floor.** **One calm tile** with low contrast (two close tones, a subtle pattern every 16 px at most), e.g. a deep wine carpet with a faint gold diamond every tile, plus warm wood planks for the walkways. **The floor must be the quietest layer**; characters must be the loudest.
- **Characters on top.** A soft oval shadow under every character (2 tones darker than the floor, 10×3 px).
- **Ambient props** for life: wall lamps with a warm glow, a bar counter, potted plants, framed pictures, a velvet rope, a neon sign that actually reads "CASINO" in 3/4.
- **Animation.** 4-frame walk with a 1 px head bob, 2-frame idle breathing, and a reaction pop (jump 2 px) on wins.

## Pipeline (replaces goals.md "How to make them")

1. **Native resolution.** Generate or draw **at the target size** (16×32 per character frame, 16×16 tiles), or at most 4x and then **hand-clean every pixel**. No 32x downscales.
2. **Do one hero set first:** 1 character sheet (Pit Boss), 1 floor tile, 1 table (blackjack). Put them in a mock frame at 3x and compare against the bullets above before making anything else.
3. **Build a contact sheet at 3x** for every batch (`_source/contact_*.png`) on the real floor tile, not on black, so readability is judged in context.
4. **Readability test:** at 3x on the floor, can you name every character from silhouette + colour alone? Is the floor quieter than every table?
5. Keep file names, sizes, sheet grid and manifests exactly as in `goals.md`.

## Paste this to the Cursor agent

> Redo the casino art as a cozy **Stardew Valley-style** pixel casino (style reference only; all art original). Read `assets/art-feedback.md` first: it lists what's wrong with the current set (noisy floor, thin dark characters, flat furniture, no shadows) and the target rules. Keep every file name, size, sheet grid and manifest from `assets/goals.md` so the sim still loads them. Work at **native resolution** (16×32 characters, 16×16 tiles); no big-image downscaling. Characters: chibi proportions (big head ~40% of height), a unique silhouette and signature colour per agent, a 1 px dark-hue outline (not black), hue-shifted 3-4 tone shading lit from the top-left, and a soft oval floor shadow. Furniture: true 3/4 with top + front face, rim highlight, legs and floor shadow; the roulette wheel is part of the table. Floor: one calm, low-contrast carpet plus wood walkways, and it must be the quietest layer. Start with a **hero set** (Pit Boss sheet, floor tile, blackjack table), render a 3x mock-up on the floor into `assets/_source/contact_hero.png`, and stop for review before doing the rest.
