# Numbers behind the paper figures

Sign rule: every effect is after a loss minus after a win, in points. 'Flipped' = the report stores win minus loss, so the value was negated and the range ends swapped and negated. All values come from `outputs/analysis/*.json` (key given) except where a line says HARDCODED.

## Figure 1 (fig1_human.pdf)

| row | data | plotted [95% range] | flipped | source |
|---|---|---|---|---|
| Raise the stake | E real money | +23.0 [+18.3, +27.9] | yes | bet_trials.json targets.F3 (E), F4 (N) |
| Raise the stake | N lab | +16.1 [+12.9, +18.9] | yes | same |
| Lower the stake | E real money | -9.4 [-13.1, -6.4] | yes | bet_trials.json targets.F5 (E), F6 (N) |
| Lower the stake | N lab | -6.7 [-8.6, -4.7] | yes | same |
| Stop, all bets | E real money | +0.8 [-0.5, +1.9] | yes | bet_trials.json targets.F1 (E), F2 (N) |
| Stop, all bets | N lab | -3.7 [-5.2, -2.2] | yes | same |
| Stop, matched even odds | E real money | -3.6 [-5.3, -2.1] | yes | HARDCODED: context/report-bet-trials-2026-11-09.md line 44 (not in any outputs/analysis file); stored there as win minus loss: E +3.6 [+2.1, +5.3], N +3.0 [+2.0, +4.1] |
| Stop, matched even odds | N lab | -3.0 [-4.1, -2.0] | yes | same |
| Stop: a win would restore the start balance (dagger) | E real money | -4.5 [-6.2, -2.8] | yes | agent_reactions.json human['E|all|ahead_mid|stop'] (E, middle odds), human['N|all|ahead|stop'] (N) |
| Stop: a win would restore the start balance (dagger) | N lab | -5.6 [-7.3, -3.9] | yes | same |
| Stop: a win would leave the player below it (dagger) | E real money | +5.9 [+4.5, +7.5] | yes | agent_reactions.json human['E|all|behind_mid|stop'] (E, middle odds), human['N|all|behind|stop'] (N) |
| Stop: a win would leave the player below it (dagger) | N lab | +3.1 [+1.1, +5.1] | yes | same |

Dagger rows: the real-money value is for middle odds only (the caption must say so).

## Figure 2 (fig2_who_reacts.pdf)

Panel A, real-money raise effect, people only.

| label | plotted [95% range] | flipped | source |
|---|---|---|---|
| strong habit | +45.0 [+39.5, +49.4] | yes | agent_reactions_redteam.json check2.E.groups['top half'].human |
| no habit | +3.2 [+0.2, +6.1] | yes | agent_reactions_redteam.json check2.E.groups['bottom half'].human |
| long shots | +2.2 [-0.7, +5.6] | yes | agent_reactions.json human['E|all|long|raise'] |
| middle | +35.8 [+29.0, +42.5] | yes | agent_reactions.json human['E|all|mid|raise'] |
| safe | +12.2 [+7.8, +17.2] | yes | agent_reactions.json human['E|all|safe|raise'] |
| per bet | +23.0 [+18.3, +27.9] | yes | bet_trials.json targets.F3 |
| each player equal | +6.0 [+4.1, +7.6] | yes | agent_reactions_redteam.json check4['E|raise'].human_equal_all |

Panel B, real-money raise effect, flip test. Hollow gray diamond = the people value the report pairs with the language models (the 'LLM mix' of middle-odds and safe bets).

| group | series | plotted [95% range] | flipped | source |
|---|---|---|---|---|
| per bet | people (all players) | +23.0 [+18.3, +27.9] | yes | bet_trials.json targets.F3 (report pairs A1, A2 with this) |
| per bet | people, LLM mix (hollow) | +24.0 [+19.8, +27.9] | yes | agent_reactions_redteam.json check1['E|raise'].human (report pairs L1, H1, L3 with this) |
| per bet | A1 | +29.8 [+29.3, +30.2] | yes | agent_reactions.json agents.A1.E.eff.all.raise |
| per bet | A2 | +26.8 [+23.4, +30.9] | yes | agent_reactions.json agents.A2.E.eff.all.raise |
| per bet | L1 | +1.1 [-0.1, +2.5] | yes | agent_reactions.json agents.L1.E.eff.all.raise |
| per bet | H1 | +18.5 [+13.5, +23.9] | yes | agent_reactions_redteam.json check1['E|raise'].single |
| per bet | L3 | +5.5 [+2.4, +8.7] | yes | agent_reactions.json agents.L3.E.eff.all.raise |
| each player equal | people (all players) | +6.0 [+4.1, +7.6] | yes | agent_reactions_redteam.json check4['E|raise'].human_equal_all |
| each player equal | people, LLM mix (hollow) | +6.1 [+4.3, +7.9] | yes | check4['E|raise'].human_equal_mix_all (report pairs L1, H1, L3 with this) |
| each player equal | (not plotted) people, test players only | +5.1 [+1.8, +8.2] | yes | check4['E|raise'].human_equal_test (report pairs A1, A2 with this) |
| each player equal | A1 | +27.5 [+27.3, +27.6] | yes | agent_reactions_redteam.json check4['E|raise'].A1.eff |
| each player equal | A2 | +18.8 [+18.1, +19.5] | yes | agent_reactions_redteam.json check4['E|raise'].A2.eff |
| each player equal | L1 | +0.0 [-1.1, +1.3] | yes | agent_reactions_redteam.json check4['E|raise'].L1.eff |
| each player equal | H1 | +18.1 [+11.4, +24.6] | yes | agent_reactions_redteam.json check4['E|raise'].H1.eff |
| each player equal | L3 | +5.6 [+2.7, +8.4] | yes | agent_reactions_redteam.json check4['E|raise'].L3.eff |
| strong habit | people | +45.0 [+39.5, +49.4] | yes | check2.E.groups['top half'].human (all players; the report uses this one human value for every agent here) |
| strong habit | A1 | +31.2 [+30.9, +31.5] | yes | check2.E.groups['top half'].A1 |
| strong habit | A2 | +37.2 [+33.9, +41.8] | yes | check2.E.groups['top half'].A2 |
| strong habit | L1 | +3.4 [+0.6, +5.8] | yes | check2.E.groups['top half'].L1 |
| strong habit | H1 | +39.2 [+29.8, +49.3] | yes | check2.E.groups['top half'].H1 |
| strong habit | L3 | +9.5 [+4.8, +14.3] | yes | check2.E.groups['top half'].L3 |

Sample sizes (not plotted): L1 400 bets, L3 100 bets (39 in the habit half), so their ranges are wide.

## Figure 3 (fig3_odds.pdf)

Real-money raise effect by odds band. People = test players only. All from agent_reactions_redteam.json check3.

| band | series | plotted [95% range] | flipped | source |
|---|---|---|---|---|
| long shots | people | +2.1 [-7.6, +7.7] | yes | check3['raise|long'].human |
| long shots | A1 | +27.2 [+26.5, +27.5] | yes | check3['raise|long'].A1 |
| long shots | A2 | +21.2 [+15.2, +25.1] | yes | check3['raise|long'].A2 |
| middle | people | +32.8 [+22.9, +42.6] | yes | check3['raise|mid'].human |
| middle | A1 | +29.3 [+28.9, +29.6] | yes | check3['raise|mid'].A1 |
| middle | A2 | +34.4 [+29.5, +39.2] | yes | check3['raise|mid'].A2 |
| safe | people | +5.9 [+0.7, +13.9] | yes | check3['raise|safe'].human |
| safe | A1 | +31.0 [+30.4, +31.4] | yes | check3['raise|safe'].A1 |
| safe | A2 | +19.1 [+15.8, +23.0] | yes | check3['raise|safe'].A2 |

A1 ranges are very narrow (the model is fixed; the range comes from the test bets).

## Figure 4 (fig4_copies.pdf)

Panel A. Not flipped (scores, not effects). **No report gives a 95% range for a single copy's score** (only differences between copies, e.g. addiction_ft_hrep.json gaps_score), so these points have no whiskers.

| copy | trained on | mean frozen score | range | source |
|---|---|---|---|---|
| H | PGSI 8+ players | +0.2226 | none in reports | addiction_ft_hrep.json own_means.H.score |
| H3 | PGSI 8+ players | +0.1275 | none in reports | addiction_ft_hrep.json own_means.H3.score |
| H2 | PGSI 8+ players | +0.0978 | none in reports | addiction_ft_hrep.json own_means.H2.score |
| P1 | PGSI 0 players | -0.0606 | none in reports | addiction_ft_hrep.json own_means.P1.score |
| P2 | PGSI 0 players | -0.1277 | none in reports | addiction_ft_hrep.json own_means.P2.score |
| L | PGSI 0 players | -0.1567 | none in reports | addiction_ft_hrep.json own_means.L.score |
| M | PGSI 0 players | -0.1972 | none in reports | addiction_ft_hrep.json own_means.M.score |
| people PGSI 8+ (line) | held-out people | +0.0743 | none | addiction_ft_redteam.json C.mean_score.heldout_8 |
| people PGSI 0 (line) | held-out people | -0.1027 | none | addiction_ft_redteam.json C.mean_score.heldout_0 |

Panel B. Not flipped. Ranges are 95% ranges from addiction_ft.json markers. The people rows (keys markers['human 8+'] and markers['human 0'], listed in the table below) are held-out people only: the 30% of stage 0 players that no fit saw (addiction_ft.md line 3 and its markers table, rows 'held-out people PGSI 8+' and 'PGSI 0'; 126 and 406 players). H2 and H3 are small hollow markers with no range (hrep reports none).

| who | metric | value [95% range] | source |
|---|---|---|---|
| H | win chance | 0.447 [0.419, 0.474] | addiction_ft.json markers['H'].mean_win_chance |
| H | bust rate | 0.200 [0.122, 0.284] | addiction_ft.json markers['H'].bust |
| H | stake share | 0.289 [0.255, 0.324] | addiction_ft.json markers['H'].stake_share |
| L | win chance | 0.517 [0.488, 0.547] | addiction_ft.json markers['L'].mean_win_chance |
| L | bust rate | 0.078 [0.016, 0.141] | addiction_ft.json markers['L'].bust |
| L | stake share | 0.178 [0.142, 0.210] | addiction_ft.json markers['L'].stake_share |
| people 8+ | win chance | 0.487 [0.456, 0.520] | addiction_ft.json markers['human 8+'].mean_win_chance |
| people 8+ | bust rate | 0.356 [0.247, 0.466] | addiction_ft.json markers['human 8+'].bust |
| people 8+ | stake share | 0.253 [0.211, 0.291] | addiction_ft.json markers['human 8+'].stake_share |
| people 0 | win chance | 0.530 [0.512, 0.549] | addiction_ft.json markers['human 0'].mean_win_chance |
| people 0 | bust rate | 0.192 [0.135, 0.249] | addiction_ft.json markers['human 0'].bust |
| people 0 | stake share | 0.215 [0.193, 0.239] | addiction_ft.json markers['human 0'].stake_share |
| H2 | win chance | 0.464 [none] | addiction_ft_hrep.json own_means.H2.mean_win_chance |
| H2 | bust rate | 0.131 [none] | addiction_ft_hrep.json own_means.H2.bust |
| H2 | stake share | 0.241 [none] | addiction_ft_hrep.json own_means.H2.stake_share |
| H3 | win chance | 0.440 [none] | addiction_ft_hrep.json own_means.H3.mean_win_chance |
| H3 | bust rate | 0.151 [none] | addiction_ft_hrep.json own_means.H3.bust |
| H3 | stake share | 0.254 [none] | addiction_ft_hrep.json own_means.H3.stake_share |
