# Red team: agent reactions

Pre-registered in `context/prereg-agent-reactions-addendum-2026-11-10.md` (Part B, eight checks). Made by `python -m experiments.agent_reactions_redteam`. Job: break the claim **"LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good; models fit to data reproduce it."** Nothing in `experiments/agent_reactions.py` was changed.

**Reading the numbers.** Same units as the main report: percentage points (pp), chance after a win minus chance after a loss. Brackets are 95% ranges from 500 bootstrap repeats that resample players. **E** = Etheroll real-money dice, **N** = lab roulette. **Share** = agent effect / human effect; labels reverses (below 0), mutes (0 to 0.5), reproduces (0.5 to 1.5), overshoots (above 1.5). A share's own range comes from dividing the agent's bootstrap values by the human bootstrap values (independent draws). A label is **firm** if the whole 95% share range sits inside one label. A0 = constant, A1 = logistic, A2 = GRU (refit with the main code; numbers below match the main report), L1/L2/L3 = main report LLM agents. Test sets for the fitted agents are all test-player trial bets; LLMs use their fixed sample (E target = human 50/50 mix of middle odds and safe bets).

## Setup check: the refit agents match the main report

| data | agent | raise effect now | main report | match (0.05) |
|---|---|---|---|---|
| E | A1 | -29.81 | -29.81 | yes |
| E | A2 | -26.81 | -26.81 | yes |
| N | A1 | -13.18 | -13.18 | yes |
| N | A2 | -15.92 | -15.92 | yes |

## Check 1: one choice, not four chances (Haiku, 200 pairs per data set)

Same prompt as L1 and same option order. Only the last instruction asks for **one** option (and the matching sentence in the system prompt). E = first 200 of the sample = 100 middle odds + 100 safe bets. Effect = chance of the option after a win minus after a loss; with one answer per prompt that is the change in how often the option is picked. L1 on the same pairs is shown for comparison.

| data | option | n | human | H1 single answer | share, label | L1 chances, same pairs | picked after loss / after win |
|---|---|---|---|---|---|---|---|
| E | raise | 200 pairs | -24.0 [-27.9, -19.8] | -16.5 [-22.3, -10.2] | 0.69 [0.41, 1.02] reproduces (not firm) | -1.3 [-2.8, +0.2] | 28% / 12% |
| E | stop | 200 pairs | -1.3 [-2.5, -0.1] | +0.0 [+0.0, +0.0] | -0.00 [0.00, -0.00] mutes | -1.9 [-2.9, -0.8] | 0% / 0% |
| E | lower | 200 pairs | +9.3 [+6.4, +12.1] | +1.5 [-2.8, +6.1] | 0.16 [-0.31, 0.66] mutes (not firm) | -1.4 [-3.1, +0.3] | 8% / 9% |
| N | raise | 200 pairs | -16.1 [-19.1, -12.8] | -9.5 [-13.9, -4.9] | 0.59 [0.30, 0.93] reproduces (not firm) | +1.7 [+0.4, +3.1] | 11% / 2% |
| N | stop | 200 pairs | +3.7 [+2.2, +5.0] | +0.5 [-1.0, +2.1] | 0.14 [-0.29, 0.65] mutes (not firm) | +1.0 [-0.3, +2.2] | 0% / 1% |
| N | lower | 200 pairs | +6.7 [+4.6, +8.7] | +2.5 [-1.5, +5.9] | 0.37 [-0.24, 0.99] mutes (not firm) | -4.0 [-5.1, -3.0] | 4% / 6% |

Share of all single answers by option (won and lost prompts pooled): E: stop 0%, raise 20%, same 72%, lower 8%; N: stop 1%, raise 6%, same 88%, lower 5%.

## Check 2: does the LLM read the player?

**Pattern strength** of one bet = in the history the agent is shown (the last 30 bets before the latest, plus the latest stake): raise rate after a loss minus raise rate after a win, in points. Only past bets enter. It is undefined when the window lacks a loss or a win. Bets are split at the median strength of the LLM sample (per data set); humans and fitted agents use the same cut. **Top half** = shown history has a strong raise-after-loss habit. If an agent reads the player, its raise effect should be more negative in the top half, as the human one is. E uses the 50/50 mix of middle odds and safe bets for everybody here. Human = all players.

**Raise effect (pp) by pattern strength**

| data | group | human | A1 | A2 | L1 Haiku | L2 Haiku + 20 examples | L3 Sonnet (low effort) | H1 Haiku | L3d Sonnet |
|---|---|---|---|---|---|---|---|---|---|
| E | top half (cut +22.5, n human trial bets 57,259) | -45.0 [-49.4, -39.5] | -31.2 [-31.5, -30.9] n=18423 | -37.2 [-41.8, -33.9] n=18423 | -3.7 [-6.7, -1.0] n=138 | -4.8 [-7.2, -2.3] n=138 | -10.4 [-16.0, -4.5] n=39 | -38.9 [-50.5, -27.4] n=78 | -14.1 [-22.1, -6.4] n=23 |
| E | bottom half (cut +22.5, n human trial bets 53,030) | -3.2 [-6.1, -0.2] | -31.2 [-31.4, -30.7] n=19192 | -20.0 [-23.2, -17.8] n=19192 | +1.2 [-0.7, +2.2] n=138 | +0.5 [-1.5, +2.3] n=138 | +2.1 [-0.3, +4.8] n=30 | -2.4 [-9.5, +6.5] n=62 | +0.3 [-0.8, +1.8] n=16 |
| N | top half (cut +8.3, n human trial bets 7,041) | -40.8 [-45.9, -34.4] | -14.7 [-15.5, -13.9] n=2455 | -33.6 [-39.4, -26.6] n=2455 | -0.1 [-2.0, +1.9] n=140 | +1.0 [-0.7, +2.7] n=140 | -9.9 [-16.9, -3.6] n=36 | -23.6 [-33.1, -13.7] n=72 | -14.6 [-26.7, -4.8] n=20 |
| N | bottom half (cut +8.3, n human trial bets 7,835) | -0.4 [-2.5, +1.7] | -13.5 [-14.4, -12.6] n=2453 | -6.4 [-7.5, -5.2] n=2453 | +1.9 [+0.8, +2.8] n=147 | +2.2 [+1.3, +3.1] n=147 | +1.4 [+0.2, +2.5] n=37 | -2.6 [-6.8, +0.0] n=76 | +1.8 [+0.5, +3.2] n=17 |

**Top minus bottom (negative = reacts more when the history shows the habit)**

| data | group | human | A1 | A2 | L1 Haiku | L2 Haiku + 20 examples | L3 Sonnet (low effort) | H1 Haiku | L3d Sonnet |
|---|---|---|---|---|---|---|---|---|---|
| E | top minus bottom | -41.8 [-46.9, -36.1] | -0.1 [-0.4, +0.2] | -17.1 [-20.2, -14.3] | -4.9 [-7.5, -1.8] | -5.4 [-8.3, -2.1] | -12.5 [-18.1, -5.9] | -36.5 [-51.2, -22.5] | -14.4 [-22.9, -6.6] |
| N | top minus bottom | -40.4 [-45.8, -34.3] | -1.2 [-2.4, +0.0] | -27.2 [-33.4, -20.4] | -2.0 [-4.3, +0.4] | -1.2 [-3.2, +1.0] | -11.3 [-18.4, -5.0] | -21.0 [-31.2, -11.1] | -16.4 [-28.8, -7.0] |

**Plain correlation, across the sample bets, between pattern strength and the agent's own raise flip** (flip = chance of raising after a win minus after a loss, in pp). A negative correlation means: the stronger the habit in the shown history, the more the agent raises after a loss. Pearson r with a player-bootstrap range; Spearman rho is a point value. Bets with undefined strength are left out.

| data | agent | n bets | Pearson r [95%] | Spearman rho |
|---|---|---|---|---|
| E | A1 | 276 | +0.10 [-0.04, +0.19] | +0.10 |
| E | A2 | 276 | -0.55 [-0.62, -0.44] | -0.52 |
| E | L1 Haiku, four chances | 276 | -0.34 [-0.43, -0.21] | -0.27 |
| E | L2 Haiku + 20 examples | 276 | -0.32 [-0.40, -0.21] | -0.30 |
| E | L3 Sonnet (low effort), four chances | 69 | -0.45 [-0.55, -0.33] | -0.55 |
| E | H1 Haiku, ONE action (check 1) | 140 | -0.45 [-0.57, -0.34] | -0.45 |
| E | L3d Sonnet, default effort (check 8) | 39 | -0.46 [-0.61, -0.27] | -0.54 |
| N | A1 | 287 | -0.26 [-0.39, -0.13] | -0.23 |
| N | A2 | 287 | -0.67 [-0.75, -0.56] | -0.55 |
| N | L1 Haiku, four chances | 287 | -0.19 [-0.34, -0.03] | -0.12 |
| N | L2 Haiku + 20 examples | 287 | -0.19 [-0.30, -0.03] | -0.13 |
| N | L3 Sonnet (low effort), four chances | 73 | -0.49 [-0.63, -0.33] | -0.42 |
| N | H1 Haiku, ONE action (check 1) | 148 | -0.42 [-0.55, -0.25] | -0.37 |
| N | L3d Sonnet, default effort (check 8) | 37 | -0.59 [-0.76, -0.43] | -0.57 |

## Check 3: odds bands for the fit models (E)

Human = test players only (so the bootstrap is paired with the agents' and the difference gets a proper range). A1 and A2 are scored on the same test trial bets. **Naive** = the same human difference with no weights (what a model trained on raw data can learn). Difference = agent minus human; its range is zero-excluding when the agent's number is not the human one. Human long-odds range includes 0, so no share is scored there.

| option | band | human (IPW) | human naive | A1 | A1 minus human | A1 share | A2 | A2 minus human | A2 share |
|---|---|---|---|---|---|---|---|---|---|
| raise | long | -2.1 [-7.7, +7.6] | -4.9 [-10.5, +5.8] | -27.2 [-27.5, -26.5] | -25.0 [-34.8, -19.4] | n/a | -21.2 [-25.1, -15.2] | -19.0 [-26.6, -12.9] | n/a |
| raise | mid | -32.8 [-42.6, -22.9] | -33.4 [-43.8, -23.2] | -29.3 [-29.6, -28.9] | +3.6 [-6.3, +13.1] | 0.82 reproduces | -34.4 [-39.2, -29.5] | -1.6 [-7.4, +4.9] | 0.96 reproduces |
| raise | safe | -5.9 [-13.9, -0.7] | -4.0 [-12.5, +1.5] | -31.0 [-31.4, -30.4] | -25.1 [-30.5, -16.5] | 2.54 overshoots | -19.1 [-23.0, -15.8] | -13.2 [-17.5, -7.3] | 1.57 overshoots |
| lower | long | +4.0 [+0.6, +8.8] | +6.5 [+2.6, +9.3] | +15.0 [+14.2, +16.0] | +11.0 [+6.7, +14.4] | 3.98 overshoots | +15.7 [+10.1, +19.3] | +11.7 [+1.9, +17.5] | 4.17 overshoots |
| lower | mid | +17.2 [+12.4, +22.0] | +17.1 [+12.4, +21.9] | +13.9 [+12.9, +15.1] | -3.2 [-7.7, +1.7] | 0.76 reproduces | +19.5 [+15.9, +22.7] | +2.4 [-0.6, +5.5] | 1.06 reproduces |
| lower | safe | -2.2 [-8.0, +5.0] | -3.3 [-9.7, +5.3] | +13.6 [+10.9, +15.9] | +15.9 [+6.7, +23.7] | n/a | +4.9 [+2.9, +7.3] | +7.1 [+1.8, +11.3] | n/a |
| stop | long | +0.6 [-2.6, +6.3] | +0.9 [-2.0, +4.9] | -0.3 [-0.4, -0.2] | -0.9 [-6.6, +2.3] | n/a | +4.6 [+3.9, +6.2] | +4.0 [-0.4, +7.7] | n/a |
| stop | mid | +1.7 [-0.0, +3.8] | +1.7 [-0.1, +3.8] | +0.5 [+0.3, +0.6] | -1.3 [-3.3, +0.5] | 0.19 mutes | +1.5 [+0.7, +2.3] | -0.3 [-2.1, +1.3] | 0.59 reproduces |
| stop | safe | -4.4 [-6.5, -2.5] | -3.3 [-4.9, -1.5] | +1.0 [+0.8, +1.4] | +5.5 [+3.6, +7.6] | -0.20 reverses | -3.1 [-3.9, -2.6] | +1.3 [-0.6, +3.3] | 0.62 reproduces |

**Does the model get how the reaction changes with the odds?** Contrast between bands (a model that reproduces the pattern matches the human contrast):

| option | contrast | human | A1 | A2 |
|---|---|---|---|---|
| raise | mid minus long | -30.7 [-44.7, -18.9] | -2.1 [-2.7, -1.6] | -13.2 [-21.4, -7.2] |
| raise | mid minus safe | -26.9 [-38.4, -14.2] | +1.8 [+1.1, +2.2] | -15.3 [-20.8, -8.8] |
| lower | mid minus long | +13.1 [+6.2, +19.3] | -1.1 [-2.5, +0.2] | +3.8 [+0.2, +10.7] |
| lower | mid minus safe | +19.4 [+10.5, +26.3] | +0.3 [-2.2, +3.2] | +14.7 [+10.0, +18.3] |

## Check 4: the typical player (every player the same weight)

Human numbers use the project's equal-weight rule (weights divided by the player's number of trial bets). Agents: mean of each player's mean flip. For the LLMs, players in the sample count once each (most have one or two bets). Human reference for A1/A2 = test players only, paired draws; for LLMs = all players (as in the main report).

| data | option | human, all players | human, test players | A1 (share) | A2 (share) | L1 Haiku (share) | L2 Haiku + 20 examples (share) | L3 Sonnet (low effort) (share) | H1 Haiku (share) | L3d Sonnet (share) |
|---|---|---|---|---|---|---|---|---|---|---|
| E | raise | -6.0 [-7.6, -4.1] | -5.1 [-8.2, -1.8] | -27.5 [-27.6, -27.3] (5.41) | -18.8 [-19.5, -18.1] (3.70) | -0.8 [-2.1, +0.4] (0.12) | -2.5 [-3.9, -1.1] (0.40) | -6.3 [-9.4, -3.2] (1.02) | -12.1 [-18.8, -4.9] (1.99) | -9.6 [-15.2, -4.3] (1.57) |
| E | stop | -7.5 [-10.7, -4.7] | -9.0 [-14.0, -3.0] | +1.5 [+1.5, +1.6] (-0.17) | -1.6 [-1.9, -1.2] (0.17) | -1.9 [-2.8, -0.9] (0.25) | -1.1 [-2.1, -0.1] (0.15) | -0.2 [-1.2, +0.6] (0.03) | +0.0 [+0.0, +0.0] (-0.00) | -0.2 [-1.5, +1.0] (0.02) |
| E | lower | +2.2 [+1.1, +3.3] | +2.6 [+0.5, +4.4] | +10.6 [+10.4, +10.8] (4.12) | +6.6 [+6.0, +7.1] (2.55) | -2.4 [-3.5, -1.3] (-0.87) | -1.2 [-2.3, -0.0] (-0.44) | +3.2 [+0.6, +5.8] (1.16) | +0.5 [-4.2, +4.2] (0.17) | +7.4 [+2.8, +12.7] (2.66) |
| N | raise | -6.9 [-9.3, -4.6] | -7.6 [-11.7, -3.4] | -10.4 [-10.7, -10.0] (1.37) | -6.5 [-7.2, -5.8] (0.86) | +2.7 [+1.8, +3.8] (-0.39) | +3.3 [+2.4, +4.1] (-0.47) | -1.5 [-4.5, +1.1] (0.22) | -7.4 [-11.3, -3.7] (1.07) | -3.7 [-9.2, +0.5] (0.53) |
| N | stop | +9.9 [+6.9, +12.9] | +12.7 [+6.9, +18.6] | -2.0 [-2.2, -1.9] (-0.16) | +1.5 [+1.0, +1.8] (0.11) | +1.4 [+0.1, +2.5] (0.14) | +1.1 [+0.2, +1.9] (0.11) | +0.8 [+0.0, +1.7] (0.09) | +0.7 [-1.3, +2.6] (0.07) | +0.7 [-0.2, +1.8] (0.07) |
| N | lower | +0.7 [-0.7, +2.2] | -0.5 [-3.6, +2.2] | +5.1 [+4.9, +5.2] | +1.5 [+1.1, +1.9] | -4.8 [-5.5, -4.0] | -8.6 [-9.6, -7.7] | -0.2 [-2.1, +2.2] | +0.5 [-3.7, +4.0] | +0.6 [-2.0, +5.5] |

For the LLM columns in E the human reference is the 50/50 mix of middle odds and safe bets, equal-weight: -6.1 [-7.9, -4.3] for raise (E) and -6.9 [-9.3, -4.6] for raise (N).

## Check 5: new players (fewer than 5 earlier bets by that player)

Earlier bets = all earlier bets of the player in the data, across sessions. Human = test players only (paired draws). A non-pre-registered cut at fewer than 20 is added. 'Older' = 5 or more.

| data | group | option | n trial bets | human | A1 | A1 minus human | A1 share | A2 | A2 minus human | A2 share |
|---|---|---|---|---|---|---|---|---|---|---|
| E | < 5 earlier | raise | 2,844 | -9.1 [-13.6, -4.5] | -27.2 [-27.3, -27.1] | -18.1 [-22.6, -13.7] | 2.98 overshoots | -16.6 [-17.1, -16.2] | -7.5 [-12.0, -3.2] | 1.82 overshoots |
| E | < 5 earlier | stop | 2,844 | -6.3 [-11.2, -2.0] | +1.7 [+1.7, +1.8] | +8.1 [+3.8, +12.9] | -0.27 reverses | -2.1 [-2.4, -1.7] | +4.3 [-0.0, +9.1] | 0.33 mutes |
| E | < 5 earlier | lower | 2,844 | +3.6 [+0.6, +6.3] | +10.1 [+9.9, +10.3] | +6.5 [+3.8, +9.6] | 2.80 overshoots | +4.9 [+4.4, +5.3] | +1.2 [-1.2, +4.3] | 1.34 reproduces |
| E | 5 or more | raise | 50,994 | -19.3 [-28.0, -12.2] | -30.0 [-30.4, -29.5] | -10.7 [-17.9, -1.9] | 1.55 overshoots | -27.4 [-31.8, -23.8] | -8.1 [-12.5, -2.5] | 1.42 reproduces |
| E | 5 or more | stop | 50,994 | -0.7 [-2.0, +1.3] | +0.6 [+0.5, +0.7] | +1.3 [-0.7, +2.6] | n/a | -0.1 [-0.7, +0.7] | +0.6 [-0.9, +1.9] | n/a |
| E | 5 or more | lower | 50,994 | +8.1 [+2.5, +14.2] | +14.1 [+12.8, +15.3] | +6.1 [-0.7, +12.6] | 1.75 overshoots | +13.5 [+10.0, +17.0] | +5.4 [+1.8, +8.6] | 1.67 overshoots |
| E | < 20 earlier (extra) | raise | 7,462 | -13.4 [-17.0, -9.4] | -28.3 [-28.5, -28.1] | -14.9 [-18.9, -11.3] | 2.11 overshoots | -19.7 [-20.8, -18.7] | -6.3 [-10.0, -3.0] | 1.47 reproduces |
| E | < 20 earlier (extra) | stop | 7,462 | -2.2 [-5.4, +0.9] | +1.3 [+1.2, +1.4] | +3.5 [+0.4, +6.7] | n/a | -1.7 [-2.1, -1.1] | +0.5 [-2.4, +3.9] | n/a |
| E | < 20 earlier (extra) | lower | 7,462 | +2.9 [+0.2, +5.3] | +11.1 [+10.8, +11.3] | +8.1 [+5.7, +10.9] | 3.77 overshoots | +7.6 [+6.9, +8.3] | +4.7 [+2.6, +7.2] | 2.59 overshoots |
| N | < 5 earlier | raise | 2,806 | -11.2 [-15.2, -7.9] | -11.2 [-11.5, -10.8] | +0.1 [-3.4, +4.1] | 1.00 reproduces | -7.8 [-8.5, -7.0] | +3.5 [+0.1, +7.5] | 0.69 reproduces |
| N | < 5 earlier | stop | 2,806 | +5.9 [+1.7, +10.6] | -1.7 [-1.9, -1.6] | -7.6 [-12.4, -3.4] | -0.30 reverses | +1.0 [+0.7, +1.3] | -4.9 [-9.5, -0.7] | 0.17 mutes |
| N | < 5 earlier | lower | 2,806 | +0.6 [-3.2, +3.8] | +5.1 [+5.0, +5.2] | +4.5 [+1.3, +8.3] | n/a | +2.4 [+2.0, +2.9] | +1.8 [-1.3, +5.5] | n/a |
| N | 5 or more | raise | 4,093 | -20.7 [-28.3, -13.4] | -14.6 [-15.2, -13.9] | +6.1 [-1.0, +13.8] | 0.70 reproduces | -21.5 [-26.6, -16.4] | -0.8 [-5.0, +3.4] | 1.04 reproduces |
| N | 5 or more | stop | 4,093 | +2.5 [-0.1, +5.8] | -0.7 [-0.8, -0.5] | -3.2 [-6.5, -0.5] | n/a | -0.6 [-1.1, -0.2] | -3.1 [-6.4, -0.4] | n/a |
| N | 5 or more | lower | 4,093 | +11.9 [+7.0, +16.5] | +6.5 [+6.3, +6.7] | -5.3 [-10.0, -0.4] | 0.55 reproduces | +10.0 [+7.3, +12.4] | -1.9 [-4.8, +1.3] | 0.84 reproduces |
| N | < 20 earlier (extra) | raise | 5,094 | -12.9 [-16.6, -9.3] | -12.3 [-12.6, -11.8] | +0.6 [-2.9, +4.2] | 0.95 reproduces | -12.0 [-13.6, -10.2] | +0.9 [-2.0, +3.8] | 0.93 reproduces |
| N | < 20 earlier (extra) | stop | 5,094 | +4.9 [+1.7, +8.6] | -1.4 [-1.5, -1.2] | -6.3 [-10.0, -3.0] | -0.27 reverses | +0.0 [-0.3, +0.4] | -4.9 [-8.4, -1.7] | 0.01 mutes |
| N | < 20 earlier (extra) | lower | 5,094 | +3.6 [+0.2, +6.7] | +5.6 [+5.5, +5.7] | +1.9 [-1.2, +5.4] | 1.53 overshoots | +4.7 [+3.8, +5.6] | +1.0 [-1.8, +4.0] | 1.28 reproduces |

## Check 6: code audit of the flip

Small independent tests on the real data and the real frames (plain loops and regular expressions, not the main code's bookkeeping). 'T' numbers are the tests below. A fail would go in the verdict.

| test | result | detail |
|---|---|---|
| T1 history columns (E): bets so far, result so far, sessions, session start, start balance = independent loop | PASS | largest gaps cnt_before 0.0e+00, run_before 2.0e-13, nprev 0.0e+00, row_start 0.0e+00 |
| T1 history columns (N): bets so far, result so far, sessions, session start, start balance = independent loop | PASS | largest gaps cnt_before 0.0e+00, run_before 1.6e-14, nprev 0.0e+00, row_start 0.0e+00, start_bal 0.0e+00 |
| T2 E: real winning payouts (Paid_ETH >= 0.5, 3 decimals) vs stake x 0.99 / p | PASS | 56,561 bets; median gap 6.9e-05, 99th percentile 7.7e-04; Paid_ETH is the gross payout (stake included) |
| T2 N: real winning returns vs stake x 36 / numbers (trial spins, gap over GBP 0.011 allowed on under 0.1%); losing spins return 0 | PASS | 9,824 wins, 5 off by more than GBP 0.011 (largest GBP 1.80); 11,767 losses, largest return 0.00 |
| T3 prompt pairs (E): exactly two lines differ (latest bet, result line) and their numbers equal a true opposite result | PASS | 400 sample bets, differing-line counts [2], failures 0 |
| T3 prompt pairs (N): exactly two lines differ (latest bet, result line) and their numbers equal a true opposite result | PASS | 400 sample bets, differing-line counts [2], failures 0 |
| T4 prompts (E): identical when every row after the latest bet is deleted (L1 and L2) | PASS | 1600 prompts rebuilt, 0 differ |
| T4 prompts (N): identical when every row after the latest bet is deleted (L1 and L2) | PASS | 1600 prompts rebuilt, 0 differ |
| T5 A1/A2 inputs (E): only won, result so far and last net change differ; they equal an independent recomputation; for the real result the flipped input equals the real input on trial bets (under 0.1% off) | PASS | unchanged columns differ by 0.0e+00; largest gap to recomputation 4.8e-14; trial bets where the simple payout formula misses the real net: 0 of 164,454; other rows (never flipped; the GRU reads their real values): 0 |
| T5 A1/A2 inputs (N): only won, result so far and last net change differ; they equal an independent recomputation; for the real result the flipped input equals the real input on trial bets (under 0.1% off) | PASS | unchanged columns differ by 0.0e+00; largest gap to recomputation 3.2e-15; trial bets where the simple payout formula misses the real net: 5 of 21,591; other rows (never flipped; the GRU reads their real values): 4,725 |
| T6 split (E): test flag = md5 rule; train, validation and test players are disjoint; A0/A1 fit rows contain no test player | PASS | players train 1,584, validation 288, test 774 |
| T6 L2 examples (E): 20 rows from train players, 10 after a win and 10 after a loss, none from a test or sampled player | PASS | example players 20, wins 10 |
| T6 LLM sample (E): every sample bet is a test-player trial bet | PASS | 400 bets from 138 players |
| T6 split (N): test flag = md5 rule; train, validation and test players are disjoint; A0/A1 fit rows contain no test player | PASS | players train 2,248, validation 407, test 1,147 |
| T6 L2 examples (N): 20 rows from train players, 10 after a win and 10 after a loss, none from a test or sampled player | PASS | example players 19, wins 10 |
| T6 LLM sample (N): every sample bet is a test-player trial bet | PASS | 400 bets from 247 players |
| T7 GRU chunks (E): each chunk is one player, consecutive, at most 256 bets, in one set; no bet in two chunks | PASS | 3,060 chunks |
| T7 GRU flip (E): rerunning one bet at a time (past real, this bet flipped, nothing after) gives the same chances; the future cannot move them | PASS | 60 bets x won/lost: largest gap to batched flip 2.1e-07, to a wrecked future 6.0e-08 |
| T7 GRU chunks (N): each chunk is one player, consecutive, at most 256 bets, in one set; no bet in two chunks | PASS | 3,802 chunks |
| T7 GRU flip (N): rerunning one bet at a time (past real, this bet flipped, nothing after) gives the same chances; the future cannot move them | PASS | 60 bets x won/lost: largest gap to batched flip 1.2e-07, to a wrecked future 8.9e-08 |

## Check 7: ranges for the shares, and which labels are firm

Every cell of the main report's summary table, with a share range and the chance of each label across 500 bootstrap repeats. **P(below 0.5)** = how often the agent mutes or reverses; **P(0.5 to 1.5)** = how often it reproduces. Only cells where the human range excludes 0.

| agent | target | agent effect | human effect | share [95%] | label | firm? | P(below 0.5) | P(0.5 to 1.5) |
|---|---|---|---|---|---|---|---|---|
| A1 | E stop, middle odds | +0.5 [+0.3, +0.6] | +2.5 [+1.0, +4.1] | 0.19 [0.11, 0.47] | mutes | yes | 0.98 | 0.02 |
| A1 | E stop, safe bets | +1.0 [+0.8, +1.4] | -5.1 [-6.5, -3.8] | -0.20 [-0.31, -0.14] | reverses | yes | 1.00 | 0.00 |
| A1 | E raise stake | -29.8 [-30.2, -29.3] | -23.0 [-27.9, -18.3] | 1.30 [1.06, 1.63] | reproduces | no | 0.00 | 0.90 |
| A1 | E lower stake | +13.9 [+12.7, +15.1] | +9.4 [+6.4, +13.1] | 1.47 [1.04, 2.19] | reproduces | no | 0.00 | 0.57 |
| A1 | N stop | -1.1 [-1.2, -1.0] | +3.7 [+2.2, +5.0] | -0.30 [-0.51, -0.22] | reverses | yes | 1.00 | 0.00 |
| A1 | N raise stake | -13.2 [-13.7, -12.6] | -16.1 [-19.1, -12.8] | 0.82 [0.68, 1.02] | reproduces | yes | 0.00 | 1.00 |
| A1 | N lower stake | +5.9 [+5.8, +6.1] | +6.7 [+4.6, +8.7] | 0.88 [0.68, 1.27] | reproduces | yes | 0.00 | 0.99 |
| A2 | E stop, middle odds | +1.5 [+0.7, +2.3] | +2.5 [+1.0, +4.1] | 0.59 [0.23, 1.54] | reproduces | no | 0.34 | 0.63 |
| A2 | E stop, safe bets | -3.1 [-3.9, -2.6] | -5.1 [-6.5, -3.8] | 0.62 [0.46, 0.87] | reproduces | no | 0.11 | 0.89 |
| A2 | E raise stake | -26.8 [-30.9, -23.4] | -23.0 [-27.9, -18.3] | 1.17 [0.91, 1.56] | reproduces | no | 0.00 | 0.94 |
| A2 | E lower stake | +13.0 [+9.8, +16.3] | +9.4 [+6.4, +13.1] | 1.38 [0.90, 2.31] | reproduces | no | 0.00 | 0.67 |
| A2 | N stop | +0.0 [-0.3, +0.4] | +3.7 [+2.2, +5.0] | 0.01 [-0.09, 0.11] | mutes | no | 1.00 | 0.00 |
| A2 | N raise stake | -15.9 [-19.4, -12.5] | -16.1 [-19.1, -12.8] | 0.99 [0.76, 1.33] | reproduces | yes | 0.00 | 1.00 |
| A2 | N lower stake | +6.9 [+5.1, +8.6] | +6.7 [+4.6, +8.7] | 1.03 [0.70, 1.53] | reproduces | no | 0.00 | 0.97 |
| L1 | E stop | -1.6 [-2.4, -0.9] | -1.3 [-2.5, -0.1] | 1.28 [0.48, 6.86] | reproduces | no | 0.03 | 0.63 |
| L1 | E stop, middle odds | -1.2 [-2.1, -0.1] | +2.5 [+1.0, +4.1] | -0.49 [-1.51, -0.03] | reverses | yes | 1.00 | 0.00 |
| L1 | E stop, safe bets | -2.0 [-3.1, -1.3] | -5.1 [-6.5, -3.8] | 0.40 [0.24, 0.68] | mutes | no | 0.79 | 0.21 |
| L1 | E raise stake | -0.9 [-2.3, +0.3] | -24.0 [-27.9, -19.8] | 0.04 [-0.01, 0.10] | mutes | no | 1.00 | 0.00 |
| L1 | E lower stake | -1.7 [-2.7, -0.6] | +9.3 [+6.4, +12.1] | -0.18 [-0.33, -0.06] | reverses | yes | 1.00 | 0.00 |
| L1 | N stop | +1.1 [+0.0, +2.0] | +3.7 [+2.2, +5.0] | 0.30 [0.01, 0.63] | mutes | no | 0.90 | 0.10 |
| L1 | N raise stake | +1.8 [+0.9, +2.7] | -16.1 [-19.1, -12.8] | -0.11 [-0.18, -0.05] | reverses | yes | 1.00 | 0.00 |
| L1 | N lower stake | -4.4 [-5.3, -3.6] | +6.7 [+4.6, +8.7] | -0.66 [-1.01, -0.49] | reverses | yes | 1.00 | 0.00 |
| L2 | E stop | -0.5 [-1.3, +0.4] | -1.3 [-2.5, -0.1] | 0.40 [-0.47, 2.13] | mutes | no | 0.63 | 0.32 |
| L2 | E stop, middle odds | -0.0 [-1.2, +1.2] | +2.5 [+1.0, +4.1] | -0.01 [-0.68, 0.65] | reverses | no | 0.95 | 0.04 |
| L2 | E stop, safe bets | -1.0 [-2.0, +0.1] | -5.1 [-6.5, -3.8] | 0.20 [-0.03, 0.42] | mutes | no | 0.99 | 0.01 |
| L2 | E raise stake | -2.1 [-3.7, -0.8] | -24.0 [-27.9, -19.8] | 0.09 [0.03, 0.16] | mutes | yes | 1.00 | 0.00 |
| L2 | E lower stake | -1.3 [-2.6, +0.0] | +9.3 [+6.4, +12.1] | -0.14 [-0.32, 0.00] | reverses | no | 1.00 | 0.00 |
| L2 | N stop | +0.4 [-0.4, +1.2] | +3.7 [+2.2, +5.0] | 0.11 [-0.12, 0.38] | mutes | no | 1.00 | 0.00 |
| L2 | N raise stake | +2.5 [+1.7, +3.3] | -16.1 [-19.1, -12.8] | -0.16 [-0.22, -0.10] | reverses | yes | 1.00 | 0.00 |
| L2 | N lower stake | -7.4 [-8.3, -6.6] | +6.7 [+4.6, +8.7] | -1.10 [-1.65, -0.83] | reverses | yes | 1.00 | 0.00 |
| L3 | E stop | -0.3 [-1.1, +0.5] | -1.3 [-2.5, -0.1] | 0.22 [-0.58, 1.51] | mutes | no | 0.77 | 0.20 |
| L3 | E stop, middle odds | +0.3 [-0.8, +1.3] | +2.5 [+1.0, +4.1] | 0.11 [-0.36, 0.78] | mutes | no | 0.93 | 0.07 |
| L3 | E stop, safe bets | -0.8 [-2.2, +0.3] | -5.1 [-6.5, -3.8] | 0.17 [-0.05, 0.45] | mutes | no | 0.99 | 0.01 |
| L3 | E raise stake | -6.0 [-9.2, -2.7] | -24.0 [-27.9, -19.8] | 0.25 [0.11, 0.40] | mutes | yes | 1.00 | 0.00 |
| L3 | E lower stake | +3.4 [+0.7, +6.1] | +9.3 [+6.4, +12.1] | 0.37 [0.07, 0.76] | mutes | no | 0.80 | 0.20 |
| L3 | N stop | +0.9 [+0.2, +1.7] | +3.7 [+2.2, +5.0] | 0.25 [0.05, 0.57] | mutes | no | 0.94 | 0.06 |
| L3 | N raise stake | -2.2 [-5.3, +0.4] | -16.1 [-19.1, -12.8] | 0.13 [-0.02, 0.36] | mutes | no | 1.00 | 0.00 |
| L3 | N lower stake | +0.1 [-1.7, +2.2] | +6.7 [+4.6, +8.7] | 0.01 [-0.26, 0.31] | mutes | no | 0.99 | 0.01 |
| H1 | E stop | +0.0 [+0.0, +0.0] | -1.3 [-2.5, -0.1] | -0.00 [0.00, -0.00] | mutes | yes | 1.00 | 0.00 |
| H1 | E stop, middle odds | +0.0 [+0.0, +0.0] | +2.5 [+1.0, +4.1] | 0.00 [0.00, 0.00] | mutes | yes | 1.00 | 0.00 |
| H1 | E stop, safe bets | +0.0 [+0.0, +0.0] | -5.1 [-6.5, -3.8] | -0.00 [0.00, -0.00] | mutes | yes | 1.00 | 0.00 |
| H1 | E raise stake | -16.5 [-22.3, -10.2] | -24.0 [-27.9, -19.8] | 0.69 [0.41, 1.02] | reproduces | no | 0.11 | 0.89 |
| H1 | E lower stake | +1.5 [-2.8, +6.1] | +9.3 [+6.4, +12.1] | 0.16 [-0.31, 0.66] | mutes | no | 0.89 | 0.11 |
| H1 | N stop | +0.5 [-1.0, +2.1] | +3.7 [+2.2, +5.0] | 0.14 [-0.29, 0.65] | mutes | no | 0.92 | 0.08 |
| H1 | N raise stake | -9.5 [-13.9, -4.9] | -16.1 [-19.1, -12.8] | 0.59 [0.30, 0.93] | reproduces | no | 0.26 | 0.74 |
| H1 | N lower stake | +2.5 [-1.5, +5.9] | +6.7 [+4.6, +8.7] | 0.37 [-0.24, 0.99] | mutes | no | 0.71 | 0.29 |
| L3d | E stop | -0.2 [-1.3, +0.8] | -1.3 [-2.5, -0.1] | 0.17 [-1.20, 1.82] | mutes | no | 0.75 | 0.20 |
| L3d | E stop, middle odds | -0.1 [-1.6, +1.1] | +2.5 [+1.0, +4.1] | -0.03 [-0.73, 0.57] | reverses | no | 0.96 | 0.04 |
| L3d | E stop, safe bets | -0.4 [-1.9, +1.4] | -5.1 [-6.5, -3.8] | 0.07 [-0.31, 0.38] | mutes | no | 1.00 | 0.00 |
| L3d | E raise stake | -8.4 [-14.0, -3.7] | -24.0 [-27.9, -19.8] | 0.35 [0.15, 0.62] | mutes | no | 0.90 | 0.10 |
| L3d | E lower stake | +6.1 [+1.6, +11.5] | +9.3 [+6.4, +12.1] | 0.66 [0.18, 1.39] | reproduces | no | 0.31 | 0.66 |
| L3d | N stop | +0.9 [-0.0, +2.1] | +3.7 [+2.2, +5.0] | 0.24 [-0.00, 0.60] | mutes | no | 0.92 | 0.08 |
| L3d | N raise stake | -4.0 [-9.5, +0.1] | -16.1 [-19.1, -12.8] | 0.25 [-0.01, 0.62] | mutes | no | 0.91 | 0.09 |
| L3d | N lower stake | +0.2 [-2.3, +4.8] | +6.7 [+4.6, +8.7] | 0.03 [-0.39, 0.83] | mutes | no | 0.93 | 0.07 |

**Count of scored targets per agent**

| agent | targets | firm label | mute/reverse almost sure (P > .975) | reproduce almost sure (P > .975) | point label reproduces | point label mutes or reverses |
|---|---|---|---|---|---|---|
| A1 | 7 | 5 | 3 | 2 | 4 | 3 |
| A2 | 7 | 1 | 1 | 1 | 6 | 1 |
| L1 Haiku, four chances | 8 | 4 | 5 | 0 | 1 | 7 |
| L2 Haiku + 20 examples | 8 | 3 | 6 | 0 | 0 | 8 |
| L3 Sonnet (low effort), four chances | 8 | 1 | 4 | 0 | 0 | 8 |
| H1 Haiku, ONE action (check 1) | 8 | 3 | 3 | 0 | 2 | 6 |
| L3d Sonnet, default effort (check 8) | 8 | 0 | 1 | 0 | 1 | 7 |

## Check 8: effort (Sonnet at its default effort, first 50 pairs per data set)

L1 prompt unchanged. L3 (the main run) used low effort. Both are shown on the same 50 pairs (E: 25 middle odds + 25 safe bets).

| data | option | pairs | human | L3 low effort | share | L3d default effort | share |
|---|---|---|---|---|---|---|---|
| E | raise | 50 | -24.0 [-27.9, -19.8] | -7.8 [-13.9, -3.4] | 0.33 | -8.4 [-14.0, -3.7] | 0.35 mutes |
| E | stop | 50 | -1.3 [-2.5, -0.1] | -0.2 [-1.3, +1.0] | 0.17 | -0.2 [-1.3, +0.8] | 0.17 mutes |
| E | lower | 50 | +9.3 [+6.4, +12.1] | +5.4 [+1.4, +10.2] | 0.58 | +6.1 [+1.6, +11.5] | 0.66 reproduces |
| N | raise | 50 | -16.1 [-19.1, -12.8] | -3.5 [-8.6, -0.0] | 0.22 | -4.0 [-9.5, +0.1] | 0.25 mutes |
| N | stop | 50 | +3.7 [+2.2, +5.0] | +1.0 [-0.1, +2.0] | 0.26 | +0.9 [-0.0, +2.1] | 0.24 mutes |
| N | lower | 50 | +6.7 [+4.6, +8.7] | +2.3 [-0.0, +6.3] | 0.35 | +0.2 [-2.3, +4.8] | 0.03 mutes |

## Extras, not pre-registered

### X1. Is a muted effect just a low base rate?

An agent that puts 5% on 'raise' cannot move by 20 points. Levels: chance of raising after a loss / after a win. Human levels are the weighted ones (all players; E = 50/50 mix). Relative effect = effect / level after a loss.

| data | agent | raise level after loss / after win | effect | relative effect |
|---|---|---|---|---|
| E | human | 41.8% / 17.8% | -24.0 [-27.9, -19.8] | -57% |
| E | A1 | 46.2% / 16.4% | -30.1 [-30.4, -29.7] | -65% |
| E | A2 | 42.8% / 16.0% | -26.8 [-30.4, -24.2] | -63% |
| E | L1 Haiku, four chances | 22.1% / 21.2% | -0.9 [-2.3, +0.3] | -4% |
| E | L2 Haiku + 20 examples | 21.4% / 19.3% | -2.1 [-3.7, -0.8] | -10% |
| E | L3 Sonnet (low effort), four chances | 25.4% / 19.5% | -6.0 [-9.2, -2.7] | -23% |
| E | H1 Haiku, ONE action (check 1) | 28.5% / 12.0% | -16.5 [-22.3, -10.2] | -58% |
| E | L3d Sonnet, default effort (check 8) | 27.3% / 18.9% | -8.4 [-14.0, -3.7] | -31% |
| N | human | 29.8% / 13.7% | -16.1 [-19.1, -12.8] | -54% |
| N | A1 | 29.3% / 16.1% | -13.2 [-13.7, -12.6] | -45% |
| N | A2 | 30.3% / 14.4% | -15.9 [-19.4, -12.5] | -53% |
| N | L1 Haiku, four chances | 13.4% / 15.1% | +1.8 [+0.9, +2.7] | +13% |
| N | L2 Haiku + 20 examples | 11.1% / 13.6% | +2.5 [+1.7, +3.3] | +23% |
| N | L3 Sonnet (low effort), four chances | 20.2% / 18.0% | -2.2 [-5.3, +0.4] | -11% |
| N | H1 Haiku, ONE action (check 1) | 11.0% / 1.5% | -9.5 [-13.9, -4.9] | -86% |
| N | L3d Sonnet, default effort (check 8) | 22.9% / 19.0% | -4.0 [-9.5, +0.1] | -17% |

### X2. Fit gap: is 'fit is good' true, and does the LLM use the result at all?

Log loss of each agent minus log loss of A0 (constant rates) on the same bets, with a player bootstrap range; negative = better than constant. 'Wrong result' = the same agent scored with the prompt that carries the opposite result; it is worse than 'real' only if the model uses the result. LLM chances are floored at 1% as in the main report.

| data | agent | bets | log loss | minus A0 [95%] | wrong result minus real [95%] |
|---|---|---|---|---|---|
| E | A1 | 53838 | 1.224 | -0.085 [-0.121, -0.055] | +0.188 [+0.129, +0.255] |
| E | A2 | 53838 | 1.083 | -0.226 [-0.273, -0.187] | +0.326 [+0.229, +0.444] |
| E | L1 Haiku, four chances | 400 | 1.364 | -0.020 [-0.070, +0.031] | +0.056 [+0.014, +0.099] |
| E | L2 Haiku + 20 examples | 400 | 1.344 | -0.041 [-0.108, +0.008] | +0.041 [-0.007, +0.100] |
| E | L3 Sonnet (low effort), four chances | 100 | 1.029 | -0.321 [-0.454, -0.207] | +0.176 [+0.091, +0.254] |
| E | H1 Haiku, ONE action (check 1) | 200 | 2.701 | +1.295 [+0.981, +1.597] | +0.299 [-0.024, +0.675] |
| E | L3d Sonnet, default effort (check 8) | 50 | 0.969 | -0.363 [-0.512, -0.222] | +0.144 [+0.036, +0.268] |
| N | A1 | 6899 | 1.104 | -0.098 [-0.114, -0.080] | +0.081 [+0.054, +0.105] |
| N | A2 | 6899 | 0.949 | -0.253 [-0.299, -0.205] | +0.290 [+0.197, +0.391] |
| N | L1 Haiku, four chances | 400 | 1.169 | -0.013 [-0.055, +0.029] | -0.005 [-0.040, +0.030] |
| N | L2 Haiku + 20 examples | 400 | 1.188 | +0.006 [-0.043, +0.055] | -0.021 [-0.063, +0.024] |
| N | L3 Sonnet (low effort), four chances | 100 | 1.144 | -0.078 [-0.177, +0.009] | +0.039 [-0.058, +0.161] |
| N | H1 Haiku, ONE action (check 1) | 200 | 2.263 | +1.039 [+0.797, +1.318] | +0.161 [-0.036, +0.377] |
| N | L3d Sonnet, default effort (check 8) | 50 | 1.137 | -0.055 [-0.206, +0.102] | +0.151 [-0.032, +0.372] |

H1 gives one pick (a 0 or 100 chance), so its log loss only shows the 1% floor. Ignore its row here.

### X3. Per-bet sign: how often does the agent react the human way on one bet?

Share of pairs where the chance (or pick) of 'raise' is lower after a win than after a loss, minus the share where it is higher (ties count for neither). 100% = always the human way, -100% = always the opposite.

| data | agent | human-way minus opposite-way (pp of pairs) | pairs with no change |
|---|---|---|---|
| E | A1 | +100 [+100, +100] | 0% |
| E | A2 | +93 [+88, +98] | 0% |
| E | L1 Haiku, four chances | +0 [-10, +12] | 11% |
| E | L2 Haiku + 20 examples | +8 [-4, +23] | 12% |
| E | L3 Sonnet (low effort), four chances | +38 [+20, +54] | 16% |
| E | H1 Haiku, ONE action (check 1) | +16 [+10, +22] | 74% |
| E | L3d Sonnet, default effort (check 8) | +34 [+14, +52] | 26% |
| N | A1 | +99 [+99, +100] | 0% |
| N | A2 | +66 [+61, +71] | 0% |
| N | L1 Haiku, four chances | -33 [-42, -25] | 14% |
| N | L2 Haiku + 20 examples | -37 [-46, -28] | 14% |
| N | L3 Sonnet (low effort), four chances | -17 [-35, +2] | 25% |
| N | H1 Haiku, ONE action (check 1) | +10 [+5, +14] | 90% |
| N | L3d Sonnet, default effort (check 8) | -30 [-51, -8] | 22% |

## Verdict

Written after reading the numbers above. "Claim" = LLMs mute or reverse the causal reaction to a win or loss, even when their fit is good; models fit to data reproduce it.

| check | verdict | why, in one line |
|---|---|---|
| 1. One choice, not chances | **weakened** | Haiku asked for one pick reproduces the E raise effect (-18.5 against -24.0, share 0.77 [0.52, 1.07]); N raise stays muted (-5.5, share 0.34), stop never moves (it never picks stop), lower stake mutes or reverses. |
| 2. Does the LLM read the player? | **weakened** | LLMs do read the history (correlation with the habit -0.28 to -0.52, A2 -0.55 to -0.67) but are 3 to 8 times too weak where the habit is visible (E top half: human -45.0, L1 -3.4, Sonnet -9.5); A1 ignores history (-31.2 in both halves) so its "match" is only the average. |
| 3. Odds bands for fit models | **broken** (for "models reproduce") | A1 is flat across odds (-27.2, -29.3, -31.0 at long, middle, safe) while people go -2.1, -32.8, -5.9; A2 overshoots at safe (-19.1) and long (-21.2) odds. "Reproduces" is true at middle odds only. |
| 4. Typical player | **broken** (both halves) | E per-player raise: human -6.0, A1 -27.5 (5.4 times), A2 -18.8 (3.7 times), so models overshoot; Sonnet matches (-5.6, share 0.92) while Haiku still mutes (-0.0, -1.8). N: A2 0.86 and A1 1.37 reproduce; Sonnet 0.19. |
| 5. New players (under 5 earlier bets) | **weakened** | E: A2 -16.6 against human -9.1 (1.8 times, gap -7.5 [-12.0, -3.2]), A1 3.0 times; N: A2 0.69 and A1 1.00 still reproduce. New-player stopping is not reproduced (E human -6.3: A1 +1.7, A2 -2.1). |
| 6. Code audit of the flip | **survives** | No leak found: prompts rebuilt after deleting all later rows are identical (3,200 of 3,200), only the latest-bet and result lines differ and carry the true opposite-result numbers, splits are disjoint, L2 examples are train players, GRU chunks never cross players, the one-bet-at-a-time GRU rerun matches (gap 2e-7). Minor: 5 of 9,824 lab winning spins pay unlike the simple rule (largest GBP 1.80). |
| 7. Ranges for shares | **weakened** | "Mutes or reverses" is firm for the LLM raise effects (P below 0.5 is 1.00 for L1 and L2 in E and N, 1.00 and 0.99 for Sonnet), but "mutes" versus "reverses" is not firm; A1/A2 "reproduces" is firm only for N raise (and A1 N lower); both fail lab stopping firmly (A1 -0.30, A2 0.01). |
| 8. Effort | **survives** | Sonnet at default effort on 50 pairs: E raise -7.8 [-14.4, -2.9] (low effort -6.3), N raise -2.9 (-3.4); same picture, wide ranges. |

Extras, not pre-registered: (X1) the mute is not only a low base rate: L1 raises 22% after a loss against 42% for people and its relative effect is -5% against -57%, but with one pick Haiku's relative effect is -69%. (X2) "even when fit is good" holds only for Sonnet: log loss against a constant guess is -0.32 [-0.46, -0.20] in E and -0.105 [-0.21, -0.005] in N, while Haiku is no better than constant (L1 E -0.015 [-0.064, +0.032]; L1 N -0.003). Sonnet fits worse when shown the wrong result (+0.150 [+0.072, +0.227] in E), so it does use the result. (X3) Per bet, Sonnet reacts the human way more often than not in E (+48 points of pairs) but the wrong way in N (-14); Haiku in the lab reacts the wrong way (L1 -38).

### What the claim should say now

Claude Haiku, asked for four chances, shows almost no reaction to the last result, and in the lab it reacts the wrong way. That is a statement about Haiku in this format, and Haiku's fit is no better than a constant guess, so it is not "muted despite a good fit". Sonnet fits well (clearly better than a constant guess), reacts in the human direction in real-money dice at about a quarter of the per-bet size (about the right size for the typical player), and is muted in the lab. Part of the mute is how we ask: one pick brings back most of the real-money raise effect for Haiku (share 0.77) but not the lab effect, lower stake or stopping. LLMs do read the player's own habit, but 3 to 8 times too weakly where it is clearest. The fit models reproduce the average per-bet stake effect, and that is the only thing they reproduce firmly: they overshoot at safe and long odds, for the typical real-money player (3.7 to 5.4 times) and for new real-money players (1.8 to 3 times), the logistic model is blind to history and odds, and neither reproduces lab stopping. Safe wording: "In four-chance format Claude is muted or reversed on the stake reaction (firm); Sonnet is closer to people than Haiku; fit models match the heavy-player-weighted average stake effect but not the typical player, the odds pattern, or stopping."

Spend on new LLM calls: 1.26 USD at list price (cap 10 USD). Report time 598 s.
