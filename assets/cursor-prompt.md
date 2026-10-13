# Prompt for the Cursor image agent

Paste the block below into Cursor.

---

You are generating pixel-art game assets for **CasinoAgents**, a top-down pixel casino where AI gambling agents are animated characters, in the style of the Pixel Agents project (`pablodelucca/pixel-agents`: 16×16 px tiles, 16×32 characters, 3/4 top-down view). Read `Assets/goals.md` first and follow it exactly. It lists every asset, its exact pixel size, sprite-sheet grid, folder and file name, and the style rules: ENDESGA 32 palette, hard pixel edges with no anti-aliasing, 1 px dark outline, transparent PNG, and no real brands or real people. For each asset, generate it large on a flat `#FF00FF` background at an exact integer multiple of its target size and save that to `Assets/_source/`. Then write and use one small Python/Pillow script (`Assets/_source/postprocess.py`) that downscales with nearest-neighbor to the target size, quantizes to the ENDESGA 32 palette, turns magenta into transparency, and saves the result to its folder.

Work in this order and stop for my review after step 1: (1) `char_baseline.png` only, as the style reference; (2) the other six character sheets (including the playable `char_player.png`) plus reaction sheets for the agents, passing the approved character as the style reference; (3) furniture with `manifest.json` per item; (4) tiles; (5) UI icons. Before you finish, check every PNG's dimensions against the tables in `goals.md`, confirm sprite-sheet frames sit on the grid, and print a checklist of which files exist and which don't. Don't change `goals.md` or anything outside `Assets/`.
