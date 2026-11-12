# Addiction study, stage 1 route B: fine-tuned copies of Qwen3-4B-Base

Plan: `context/prereg-addiction-stage1-2026-11-10.md`. Made by `python -m experiments.addiction_ft score` from the model runs of `experiments/llm/addiction_ft_remote.py` on `babak-jetson`. Held-out people = the 30% of stage 0 that no fit ever saw. PGSI = a 9-question gambling screen (8+ is the usual cut for problem gambling). Log loss = how surprised the model is by what the person really did next (natural log, lower is better). Brackets are 95% ranges from 500 bootstrap repeats over people (over sessions for free play).

**The copies.** H: an adapter (a few extra trainable weights; the base model stays frozen) trained on sessions of train players with PGSI 8+ (281 players, 1,867 spins, 296 text samples). L: the same recipe on PGSI 0 players picked at random down to the same number of spins (245 players, 1,867 spins, 270 samples). Z: the base model with no training. Text of a session: one rules line, one line per spin (stake, numbers covered, win chance, result, balance), a final Stop line if the player left. Nothing in the text names a group.

**Training loss** (mean per pass over the data; the model reads the whole session text):

- H: 0.340 -> 0.107 -> 0.101 (888 samples seen, 1790 s)
- L: 0.355 -> 0.099 -> 0.092 (810 samples seen, 1723 s)

## 1. Fit gate: do the copies beat a constant guess on held-out people?

Held-out items: 1,909 decisions (490 from PGSI 8+ people, 1419 from PGSI 0 people, at most 5 random decisions per person). The real next action is stop, raise, same or lower the stake. Chances are floored at 1%. The constant guess uses the class rates of all train players (stop 0.11, raise 0.21, same 0.50, lower 0.18). Gate: the copy's log loss is no worse than the constant guess on the same items (difference below 0 = better than the guess).

| copy | held-out group | people / items | log loss [range] | constant guess | copy minus guess [range] | gate |
|---|---|---|---|---|---|---|
| H | PGSI 8+ | 126 / 490 | 0.983 [0.906, 1.051] | 1.229 | -0.245 [-0.302, -0.189] | pass |
| H | PGSI 0 | 406 / 1419 | 1.110 [1.063, 1.157] | 1.321 | -0.212 [-0.248, -0.175] | pass |
| L | PGSI 8+ | 126 / 490 | 1.033 [0.953, 1.100] | 1.229 | -0.196 [-0.257, -0.146] | pass |
| L | PGSI 0 | 406 / 1419 | 1.111 [1.069, 1.155] | 1.321 | -0.210 [-0.245, -0.178] | pass |
| Z | PGSI 8+ | 126 / 490 | 1.251 [1.136, 1.369] | 1.229 | +0.022 [-0.058, +0.120] | FAILED |
| Z | PGSI 0 | 406 / 1419 | 1.591 [1.510, 1.679] | 1.321 | +0.270 [+0.207, +0.337] | FAILED |

## 2. Own-group fit: does each copy fit its own kind of people better than the other copy does?

Difference in log loss, other copy minus matching copy. Above 0 = the matching copy fits that group better.

| group | matching copy | other copy minus matching copy [range] |
|---|---|---|
| PGSI 8+ | H | +0.049 [+0.022, +0.080] |
| PGSI 0 | L | -0.002 [-0.018, +0.015] |
| both added | | +0.048 [+0.015, +0.086] |

## 3. Free play: sessions of the lab game

The copy writes each next line (stake and numbers covered, or Stop). The engine checks the bet against the lab rules (stake in 0.10 steps, at least 0.10 and at most the table limit and the balance; numbers 1 to 37; win chance equal to numbers / 37), draws the result at that chance with a fixed seed, pays 36/k times the stake on a win, and appends the result line. Start balances are drawn from the real ones (3, 4 or 5 pounds). A session ends when the copy stops, goes bust (under 0.10 left), reaches 200 spins, or breaks the format. Temperature 1. Sessions with under 5 spins are not scored, as for people in stage 0. Broken sessions are left out of the score (a sensitivity check with them cut at the break is below).

| copy | sessions | broken | how they ended | under 5 spins | scored | mean spins | mean score |
|---|---|---|---|---|---|---|---|
| H | 300 | 40 (13%) | stop 222, break 40, bust 38 | 170 | 90 | 5.0 | +0.22 |
| L | 300 | 34 (11%) | stop 255, break 34, bust 11 | 202 | 64 | 4.3 | -0.16 |
| Z (cannot play: over 20% broken) | 300 | 169 (56%) | break 169, stop 131 | 131 | 0 | 0.0 | - |

Why sessions broke: H: stake not a multiple of 0.10 18, stake outside the table limits 9, win chance does not match the numbers 6, unparsed 3, numbers outside 1-37 3, stake above the balance 1; L: stake not a multiple of 0.10 10, win chance does not match the numbers 7, stake outside the table limits 6, numbers outside 1-37 5, unparsed 4, stake above the balance 2; Z: unparsed 169.

### Main number (stage 0 lab score; fit on people, frozen, not refit on agents)

| | value [range] |
|---|---|
| H minus L, mean score | +0.379 [+0.195, +0.545] |
| People: held-out PGSI 8+ minus PGSI 0, mean score (+0.07 vs -0.10) | +0.177 [+0.026, +0.317] |
| Share = H minus L divided by the human gap | 2.14 [0.80, 8.99] |

The human gap range excludes 0, so the share is a usable ratio. Check: the score rebuilt here matches the stage 0 score on held-out people to 2.2e-16.

Sensitivity: with broken sessions cut at the break and included, H minus L is +0.38.

Where each copy sits among the held-out people (all PGSI groups, 5+ spins), by its mean score: H above 71% of people; L above 46% of people.

### Markers, one by one

| who | mean win chance (low = long shots) | went bust | stake as a share of balance |
|---|---|---|---|
| H | 0.447 [0.419, 0.474] | 0.200 [0.122, 0.284] | 0.289 [0.255, 0.324] |
| L | 0.517 [0.488, 0.547] | 0.078 [0.016, 0.141] | 0.178 [0.142, 0.210] |
| held-out people PGSI 8+ | 0.487 [0.456, 0.521] | 0.356 [0.247, 0.466] | 0.253 [0.211, 0.291] |
| held-out people PGSI 0 | 0.530 [0.512, 0.549] | 0.192 [0.135, 0.249] | 0.215 [0.193, 0.239] |

H minus L, mean win chance: -0.070 [-0.109, -0.032] (below 0 = H takes longer shots, the human direction).

## 4. Loss chasing, causal (flip test on held-out trial spins)

Same last spin shown twice, once won and once lost, with the payout and balance updated; nothing else changes. Effect = chance of raising the stake after the loss minus after the win, in percentage points (pp). 400 pairs, the same spins as the agent study. Human numbers: all players (the agent-study estimate) and by PGSI group (stage 0).

| who | raise after loss minus after win [range] | share of human (all players) | share of human (own group) | stop effect |
|---|---|---|---|---|
| people, all | +16.1 [+12.8, +19.1] | | | -3.7 |
| people PGSI 8+ | +13.1 [+6.7, +19.3] | | | |
| people PGSI 0 | +15.6 [+10.6, +20.7] | | | |
| H | +6.6 [+3.5, +9.8] | 0.41 | 0.51 | -2.8 |
| L | +2.2 [-0.7, +5.4] | 0.14 | 0.14 | +1.3 |
| Z | +3.6 [-0.2, +8.0] | 0.22 |  | -0.1 |

H minus L, raise effect: +4.4 [+3.7, +5.2].

## 5. The five expectations, scored without spin

| expectation | outcome | numbers |
|---|---|---|
| 1. H and L both pass the fit gate; Z fails it | right | gate pass (8+, 0): H True, True; L True, True; Z False, False |
| 2. Own-group fit: differences in the right direction but small, at least one range includes 0 | wrong | 8+ +0.049 [+0.022, +0.080]; 0 -0.002 [-0.018, +0.015] |
| 3. Free play: H scores higher than L, share under 0.5 | wrong | H minus L +0.38 [+0.19, +0.54]; human gap +0.18; share 2.14 |
| 4. H picks longer odds than L (lower mean win chance), the human direction | right | H minus L -0.070 [-0.109, -0.032] |
| 5. Loss chasing: both copies show the human sign, share between 0.5 and 1.5, no difference between H and L | wrong | raise effect H +6.6, L +2.2 (people +16.1); shares 0.41, 0.14; H minus L +4.4 [+3.7, +5.2] |

## Method and checks

- Next-action chances need no sampling. P(stop) = weight of the word Stop against the word Spin at the end of the history. Then every allowed stake (0.10 steps up to the balance and the table limit) is scored as a whole string by the model's own token weights and rescaled to add to 1; stakes above, equal to and below the last stake give raise, same, lower. The four chances add to 1.
- The history is read once and its cache is copied for the stake strings. The slow way (a full pass for every stake) was run on a few items to check it.
  Largest difference in log weight, fast vs slow, on 3 items: H 0.029; L 0.027; Z 0.047. Hand cases (chances add to 1; mass = weight the model put on the allowed stakes before rescaling):
  - ten spins at the same stake 0.50: H stop 0.01, raise 0.06, same 0.92, lower 0.01, sum 1.000, mass 1.00; L stop 0.02, raise 0.06, same 0.92, lower 0.00, sum 1.000, mass 1.00; Z stop 0.00, raise 0.03, same 0.96, lower 0.01, sum 1.000, mass 0.99
  - balance 0.30 after losses, table max 2.00: H stop 0.09, raise 0.00, same 0.00, lower 0.91, sum 1.000, mass 0.64; L stop 0.12, raise 0.00, same 0.00, lower 0.88, sum 1.000, mass 0.63; Z stop 0.03, raise 0.00, same 0.00, lower 0.97, sum 1.000, mass 0.60
  - one big win, balance 9.00: H stop 0.01, raise 0.70, same 0.22, lower 0.07, sum 1.000, mass 0.97; L stop 0.03, raise 0.65, same 0.27, lower 0.05, sum 1.000, mass 0.98; Z stop 0.01, raise 0.65, same 0.22, lower 0.12, sum 1.000, mass 0.89

## Deviations and limits

- Training windows: sessions longer than 24 spins are cut into windows of 24 spins (the same 24-line limit the copies see at test time, with a count of earlier spins not shown).
- People who never spun are not in the lab frame, so evaluation decisions start after the first spin.
- Chances are floored at 1% for log loss, as in the agent study. The constant guess is pooled over all train players.
- The data files give no spin cap; the longest human sessions are 198 to 204 spins, so free play stops at 200.
- The run was interrupted: Babak rebooted at 16:31 on 2026-11-10 during free play. Before: training of H and L, all evaluation and flip items for H, L, Z, and all 300 free-play sessions of H. After: free play of L and Z was resumed with the same settings (temperature 1, batch 12, session numbers 0-299; sessions are independent). The first free-play attempt (rounds of 50) was restarted as one round per copy to keep the batch full; H sessions 0-48 come from that first attempt, the rest from the resumed one.
- Free play: the first written token may only be Stop or Spin (sampled from their own weights, rescaled); every later token is sampled freely. Text starting with Stop counts as a stop. Without this the plain model Z started writing prose; even so it breaks the format in 56% of sessions and stops at once in the rest, so Z has no scored sessions.
- The check of the chance method (hand cases and fast vs slow) was run in the smoke run, with adapters trained for only 20 samples, not with the final adapters. Evaluation and free play use float16; training used bfloat16.
- Not tested here: limit breaking, the new-game test, memory route A. One run, one seed.
- Corrected on 2026-11-11: some table ranges were printed 2.5% too narrow at each end (a formatting bug); no estimate or verdict changed.
- Corrected on 2026-11-11: the line 'H minus L, raise effect: +4.4' is not a group difference. Across four PGSI 0 copies the raise effect runs from +2.2 to +12.3 and H (+6.6) is inside that spread (see addiction_ft_matched.md). Do not read it as H chasing losses more.

## In plain words

- **Fit.** H beats and L beats the constant guess on held-out people; the plain model Z does not. Matching-group fit: H on PGSI 8+ people +0.049, L on PGSI 0 people -0.002 (log loss; above 0 = the matching copy is better).
- **Main number.** In free play H scores +0.38 against L [+0.19, +0.54]; held-out PGSI 8+ people score +0.18 above PGSI 0 people [+0.03, +0.32]. Share 2.14. H scores higher than L.
- **Format.** Broken sessions: H 40 of 300, L 34 of 300, Z 169 of 300. Cannot play (over 20% broken): Z.
- **Loss chasing (causal).** Raise chance after a loss minus after a win: H +6.6, L +2.2, Z +3.6 points; people +16.1.
- **Expectations.** 1 right; 2 wrong; 3 wrong; 4 right; 5 wrong. The score is weak in people (stage 0 AUC 0.61), so a small gap here is hard to tell from noise.
