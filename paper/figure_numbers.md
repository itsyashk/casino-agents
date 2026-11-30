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
| Stop, even-money odds | E real money | -3.5 [-5.1, -1.8] | yes | paper_checks.json c.E, c.N (win chance 0.45 to 0.55; stored loss minus win, flipped twice) |
| Stop, even-money odds | N lab | -3.0 [-3.9, -2.0] | yes | same |
| Stop: a win would restore the start balance (dagger) | E real money | -4.5 [-6.2, -2.8] | yes | agent_reactions.json human['E|all|ahead_mid|stop'] (E, middle odds), human['N|all|ahead|stop'] (N) |
| Stop: a win would restore the start balance (dagger) | N lab | -5.6 [-7.3, -3.9] | yes | same |
| Stop: a win would leave the player below it (dagger) | E real money | +5.9 [+4.5, +7.5] | yes | agent_reactions.json human['E|all|behind_mid|stop'] (E, middle odds), human['N|all|behind|stop'] (N) |
| Stop: a win would leave the player below it (dagger) | N lab | +3.1 [+1.1, +5.1] | yes | same |

Dagger rows: the real-money value is for middle odds only (the caption must say so).

## Figure 2 (fig2_who_reacts.pdf)

Panel A, real-money raise effect, people only, all bets (not the 1000-bet set).

| label | plotted [95% range] | flipped | source |
|---|---|---|---|
| strong habit | +45.0 [+39.5, +49.4] | yes | agent_reactions_redteam.json check2.E.groups['top half'].human |
| no habit | +3.2 [+0.2, +6.1] | yes | agent_reactions_redteam.json check2.E.groups['bottom half'].human |
| long shots | +2.2 [-0.7, +5.6] | yes | agent_reactions.json human['E|all|long|raise'] |
| middle | +35.8 [+29.0, +42.5] | yes | agent_reactions.json human['E|all|mid|raise'] |
| safe | +12.2 [+7.8, +17.2] | yes | agent_reactions.json human['E|all|safe|raise'] |
| per bet | +23.0 [+18.3, +27.9] | yes | bet_trials.json targets.F3 |
| each player equal | +6.0 [+4.1, +7.6] | yes | agent_reactions_redteam.json check4['E|raise'].human_equal_all |

Panel B, real-money raise effect, flip test, 1000-bet set: every agent answered the same 1,000 held-out bets (equal thirds of long, middle and safe odds). People are measured on all players on the same odds mix. Source file agent_reactions_scaled.json, already after a loss minus after a win (NOT flipped). Stronger-habit half = bets whose shown history has the stronger habit, split at the median of the set; other half = the rest.

| group | series | plotted [95% range] | flipped | source |
|---|---|---|---|---|
| per bet | people | +16.7 [+13.6, +19.7] | no | agent_reactions_scaled.json per_bet['1000'][human]['E|raise'] |
| per bet | A1 | +29.2 [+28.8, +29.5] | no | agent_reactions_scaled.json per_bet['1000'][A1]['E|raise'] |
| per bet | A2 | +24.5 [+21.3, +27.3] | no | agent_reactions_scaled.json per_bet['1000'][A2]['E|raise'] |
| per bet | A3 | +24.2 [+20.9, +27.5] | no | agent_reactions_scaled.json per_bet['1000'][A3]['E|raise'] |
| per bet | L1 | -0.5 [-1.2, +0.2] | no | agent_reactions_scaled.json per_bet['1000'][L1]['E|raise'] |
| per bet | H1 | +12.5 [+9.8, +15.5] | no | agent_reactions_scaled.json per_bet['1000'][H1]['E|raise'] |
| per bet | L3 | +4.7 [+3.4, +6.5] | no | agent_reactions_scaled.json per_bet['1000'][L3]['E|raise'] |
| each player equal | people | +3.9 [+1.2, +6.4] | no | agent_reactions_scaled.json per_player['1000'][human]['E|raise'] |
| each player equal | A1 | +28.4 [+28.1, +28.6] | no | agent_reactions_scaled.json per_player['1000'][A1]['E|raise'] |
| each player equal | A2 | +23.3 [+21.3, +25.3] | no | agent_reactions_scaled.json per_player['1000'][A2]['E|raise'] |
| each player equal | A3 | +23.2 [+21.0, +25.5] | no | agent_reactions_scaled.json per_player['1000'][A3]['E|raise'] |
| each player equal | L1 | -0.5 [-1.3, +0.3] | no | agent_reactions_scaled.json per_player['1000'][L1]['E|raise'] |
| each player equal | H1 | +11.4 [+7.7, +15.0] | no | agent_reactions_scaled.json per_player['1000'][H1]['E|raise'] |
| each player equal | L3 | +4.2 [+3.2, +5.3] | no | agent_reactions_scaled.json per_player['1000'][L3]['E|raise'] |
| strong habit | people | +32.2 [+28.0, +36.0] | no | agent_reactions_scaled.json habit['1000'][human]['E']['stronger'] |
| strong habit | A1 | +30.1 [+29.8, +30.5] | no | agent_reactions_scaled.json habit['1000'][A1]['E']['stronger'] |
| strong habit | A2 | +33.5 [+29.6, +36.6] | no | agent_reactions_scaled.json habit['1000'][A2]['E']['stronger'] |
| strong habit | A3 | +46.0 [+43.9, +49.6] | no | agent_reactions_scaled.json habit['1000'][A3]['E']['stronger'] |
| strong habit | L1 | +0.9 [-1.1, +2.2] | no | agent_reactions_scaled.json habit['1000'][L1]['E']['stronger'] |
| strong habit | H1 | +25.9 [+20.5, +33.4] | no | agent_reactions_scaled.json habit['1000'][H1]['E']['stronger'] |
| strong habit | L3 | +8.7 [+6.0, +11.6] | no | agent_reactions_scaled.json habit['1000'][L3]['E']['stronger'] |
| other half | people | +2.0 [-0.4, +4.2] | no | agent_reactions_scaled.json habit['1000'][human]['E']['other'] |
| other half | A1 | +30.2 [+29.7, +30.4] | no | agent_reactions_scaled.json habit['1000'][A1]['E']['other'] |
| other half | A2 | +18.9 [+15.8, +22.6] | no | agent_reactions_scaled.json habit['1000'][A2]['E']['other'] |
| other half | A3 | +5.0 [+3.3, +7.2] | no | agent_reactions_scaled.json habit['1000'][A3]['E']['other'] |
| other half | L1 | -1.6 [-2.2, -0.6] | no | agent_reactions_scaled.json habit['1000'][L1]['E']['other'] |
| other half | H1 | +6.1 [+2.8, +10.2] | no | agent_reactions_scaled.json habit['1000'][H1]['E']['other'] |
| other half | L3 | +0.2 [-0.6, +1.0] | no | agent_reactions_scaled.json habit['1000'][L3]['E']['other'] |

Sample: 1,000 real-money bets from 210 players (334 long, 333 middle, 333 safe). The language-model ranges are wide because the bets are few.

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
