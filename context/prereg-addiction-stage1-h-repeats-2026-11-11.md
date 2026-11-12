# Repeat copies of H for stage 1 (2026-11-11)

Adds to `prereg-addiction-stage1-matched-2026-11-11.md`. Written after the placebo, temperature and study-matched reports, and before the copies below were trained or any of their numbers existed.

## Why

Stage 1 now has **four** copies trained on players with no gambling problems (L, P1, P2, M) but only **one** copy trained on problem gamblers (H).

- H scores above all four: +0.28 to +0.42 on the frozen human score.
- But every one of those gaps uses the same single H. If that one training run was lucky, all four gaps are lucky together.
- The flip test showed how much one copy can mislead. L looked like it chased losses less than H. Three more copies showed L was the odd one out.

So the open question is: **does H's high score come back when H is trained again?**

## The repeat copies

**H2 and H3.** Same training text as H (all PGSI 8+ train players). Same recipe. Only the training seed changes: 1 for H2, 2 for H3. H used 0. The seed sets the starting adapter weights and the order of the training samples.

- Same 300 free-play session numbers, temperature 1.0. Same flip pairs.
- Held-out players are not used anywhere.

H uses every PGSI 8+ train player, so the players cannot be redrawn without changing the amount of data. That is why only the seed changes.

## What is reported

1. Free-play table for all seven copies: H, H2, H3, L, P1, P2, M.
2. **Mean score of each H copy minus each PGSI 0 copy** (3 by 4 gaps), each with a range.
3. **Copy-level test.** Rank the seven copies by mean score. If risk group did not matter, any 3 of the 7 could be the top three: 35 ways. If the three H copies are exactly the top three, the chance of that by luck is 1 in 35 (about 0.03). The report gives the rank of every copy and this chance.
4. Spread (highest minus lowest mean score) among the three H copies, next to the spread among the four PGSI 0 copies (0.136).
5. The same ranking for mean win chance, bust rate, stake share and the flip raise effect, for reading only.

## How it will be read

Fixed now, on mean score:

- **Holds at the copy level:** all three H copies score above all four PGSI 0 copies.
- **Fragile:** any PGSI 0 copy scores above any H copy. The paper then says the stage 1 result depends on the training run.

The flip raise effect is already dropped as a claim. It is not brought back by this check, whatever comes out.

## What I expect

1. H2 and H3 both have a mean score above +0.05.
2. All three H copies score above all four PGSI 0 copies.
3. The spread among the three H copies is under 0.20.
4. The flip raise effects of H2 and H3 both fall between +2 and +13 points, inside the range of the PGSI 0 copies. So no group difference in loss chasing.
5. H2 and H3 both pick a mean win chance below 0.475, lower than every PGSI 0 copy.

## Known limits

- The two groups of copies vary in different ways. The H copies share players and differ in seed. The PGSI 0 copies differ in players and share a seed. So the two spreads do not measure the same noise.
- Seven copies is a small number. The best the copy-level test can show is 1 in 35.
- The stage 0 score is a weak marker in people, and its weights were fit on the train players. That is the same for every copy.

## Compute

Babak only. One GPU job at a time. GPU memory cap 25%. A guard that kills our job when free memory is low. The usual checks first: no drone work running, enough free memory. Other people's jobs on Babak are not touched.
