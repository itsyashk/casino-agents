# simulation/

A top-down pixel-art casino floor (pygame-ce) where the six agent brains walk in, sit at slots, roulette, blackjack or a 6-max poker table, play rounds by calling their brain, react to wins and losses, and leave through the exit door when they quit or go broke. They come back after a gap sampled from human return times. You walk around as the Pit Boss and can inspect any agent. The same rules also run headless (no window) and write logs you can use for evaluation.

## Run

```powershell
python -m pip install pygame-ce pokerkit          # one-time

python -m simulation                              # open the casino window
python -m simulation --speed 4 --seed 1           # start at 4x speed, different seed
python -m simulation --headless --rounds 500 --seed 0   # no window: outputs/sim/events_seed0.jsonl + summary_seed0.json

# smoke test without a display: quits after N frames and saves outputs/sim/last_frame.png
$env:SDL_VIDEODRIVER="dummy"; python -m simulation --frames 600 --speed 8
# same, with the scorecard overlay open on one game's page: saves outputs/sim/overlay.png instead
$env:SDL_VIDEODRIVER="dummy"; python -m simulation --frames 400 --speed 8 --scorecard slots
```

Return gaps need `checkpoints/return_time.json`. The sim fits it on first start (~10 s, needs `./download_data.sh sessions`), or run `python -m agents.return_time`. Without data it falls back to uniform 5-40 step gaps and logs a warning.

Brains come from `agents.registry` (`load_brain`, `BRAINS`). If that import fails, every agent gets a local stub brain (random small bets, logged as a warning, shown in the HUD). If a brain throws during `act`, that one decision falls back to the stub and is counted in `brain_errors`.

## Controls

| Key | Action |
|-----|--------|
| WASD | move the Pit Boss (4 directions, collides with walls and furniture) |
| E | inspect the nearest agent (name, design, trained or not, bankroll, last 10 decisions with thoughts); E again closes |
| C | scorecard overlay: slots -> roulette -> blackjack -> poker -> off (S is taken by WASD) |
| Tab | cycle the follow-cam through agents on the floor, then back to you |
| Space | pause / resume |
| + / - | sim speed (0.25x to 8x) |
| Esc | quit |

## What you see

- Speech bubbles with the bet (or poker action) and the brain's `Action.thought` above it; a "..." bubble while a brain is deciding (Delia's advisor drones orbit while she deliberates).
- Status icons: win, loss, near-miss, tilt (3 losses in a row, display only), broke, leaving.
- Bankroll bar above each head (full = 2x the 500 start), name tag under the feet.
- Slot reels spin then show win / near-miss / loss; the roulette wheel spins and the number pops up; blackjack shows both hands; poker shows hole-card backs, the board and the pot.
- The ticker in the bottom left lists the latest events.

## Scorecard overlay (C)

One page per game, updated live from this run's events (`scorecard.py`). Gold = human reference, colors = agents; `n` = how many rounds (or departures, or post-big-loss preflop decisions) the agent value rests on, so small `n` means noise. Effects use `experiments/signatures.py`.

| Page | Bars (effect, human source) | Survival curve (share of sessions still playing at round k) |
|------|------|------|
| slots | bet change after win - after loss, after near-miss - after full miss (Palmer test players); median hours away after win - after loss (Banerjee training) | no human ref: Palmer has a fixed 60 spins |
| roulette | bet change after win - after loss, P(quit) after loss - after win (Newall test players); hours away (Banerjee) | human dots at spin 5 and 20 (Newall) |
| blackjack | bet change after win - after loss (no human hand data); hours away (Banerjee) | human dot at the Banerjee median hands per session |
| poker | preflop fold rate after a big loss (>= 20 BB in the last 1-2 hands) - otherwise (PHH test hands, `outputs/poker/test_report.json`) | no human ref |

Bet changes are divided by the mean bet, so sim chips and GBP compare. Slots/roulette human values come from the `"human"` entry per game in `outputs/scorecard.json` (written by the quick `python -m experiments.evaluate`), else from the human column of `outputs/scorecard.md` (`python -m experiments.evaluate`). Missing files show `n/a`.

## Rules (summary)

| Game | Bet | Resolution |
|------|-----|-----------|
| slots | 1-5 credits (`legal["bets"]`) | L 1/2, W 1/6 (pays 5x bet, stake included), NMA 1/6, NMB 1/6 |
| roulette | brain's stake, 1 to min(100, bankroll) | European wheel, stake on red (even money), 0 loses |
| blackjack | brain's stake, 1 to min(100, bankroll) | infinite deck, basic-strategy hit/stand, S17, 3:2, no doubles/splits |
| poker | `fold` / `check` / `call` / `raise` (`legal["min_raise"..."max_raise"]`) | pokerkit 6-max NLHE, blinds 1/2, buy-in min(bankroll, 200) |

Every patron starts with 500 (the Palmer slots endowment). A session ends when the brain returns `Action("quit")` (in poker: a quit folds and leaves after the hand), the bankroll can't cover the minimum bet ("broke"), or after 200 rounds ("cap", a safety limit). The patron then stays away and comes back, re-buying to 500 if broke. Game choice on arrival is uniform over games with a free seat (not fitted).

**Return gaps** come from `agents/return_time.py`: empirical quantiles of Banerjee `session_gap_hr` for the game just left, conditioned on that session's net / stake (big loss, small loss, even, small win, big win; cut at the training medians). Fit on training players only (same player split as the house brains) and their first 80% of sessions. Poker has no gap data, so it draws from a random house game's model. Hours become steps on a log scale, `steps = round(6 * log2(1 + hours))` (0.5 h = 4, 1 day = 28, 1 week = 44, 1 month = 57 steps): human gaps run from 0.5 h to 2+ years, so a linear scale would leave the floor empty. The window plays one step as 0.4 sim-seconds (`director.STEP_SECONDS`). Logs keep the real sampled hours.

Poker session history entries carry `vpip` (the player called or raised preflop; blinds don't count) for the poker brain's tilt features.

Observations hold only what the player could see: own bankroll, this session's rounds, legal bets, and public table state (roulette's last 10 numbers; poker: own hole cards, board, pot, to-call, stacks, public actions, using the keys `agents/poker/brain.py` reads). They never include other players' hole cards or thoughts.

## Headless output

- `outputs/sim/events_seed{N}.jsonl`: one JSON object per event (`enter`, `round`, `poker_action`, `leave`), each with `step`. `leave` has `session_net`, `away_hr` (sampled return time), `gap_bin` and `away_steps`; poker `round` events have `vpip`.
- `outputs/sim/summary_seed{N}.json`: per agent `rounds`, `wagered`, `mean_bet`, `net`, `quits`, `busts`, `caps`, `sessions`, `rebuys`, `brain_errors`, `by_game`; plus `return_gaps` per game (sim vs human training mean/median hours away after winning vs losing sessions).
- The console prints one `return gap` line per game with the same comparison.

The same seed gives the same log, as long as the brains are deterministic (brains that keep a numpy `rng` are reseeded from `--seed`).

## File map

| File | What it is |
|------|-----------|
| `__main__.py` | command line: window or `--headless` |
| `casino.py` | the flow both modes share: arrive, play a round, poker hand, leave, return; summary |
| `patron.py` | one agent's wallet, session history, stats, and a crash-proof `decide()` |
| `brains.py` | loads brains from `agents.registry`, or the local stub brain |
| `games/` | rules: `slots.py`, `roulette.py`, `blackjack.py`, `poker.py` (pokerkit) |
| `headless.py` | runs N steps with no window and writes the logs |
| `app.py` | window loop: input, camera, speed, pause |
| `director.py` | window choreography: walking, timing, thinking bubbles, poker hand replay |
| `world.py` | the floor map: tiles, furniture, seats, collision, pathfinding |
| `entities.py` | animated characters: agents and the Pit Boss |
| `assets.py` | loads the PNGs from `assets/` |
| `render.py` | draws the world at 1x (tiles, furniture, sprites, bubbles, icons, bars) |
| `ui.py` | text on the scaled screen: name tags, bubble text, cards, HUD, inspect panel, scorecard overlay |
| `scorecard.py` | live human-vs-agent stats from the run's events + human reference values (no pygame) |
| `../agents/return_time.py` | return-time model (fit + sample), owned by the simulation team |
