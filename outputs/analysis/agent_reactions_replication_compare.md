# Agent reactions: replication of the LLM answers (original vs rerun)

**Did the picture replicate?** Mostly yes. The cache of `claude -p` answers was deleted on 2026-11-10, so every LLM answer was drawn again (3,574 calls for L1, L2, L3; 994 distinct red-team calls for checks 1 and 8; list price about $4.39 + $1.26 + $0.01 pilot). The main story holds: all three LLM agents still mute or reverse the stake reaction (raise and lower), the fit models A1 and A2 still reproduce it, the five pre-registered expectations come out with the same verdicts (right, right, right, wrong, right), and every red-team verdict line is unchanged. But the numbers moved, and five labels or signs changed, all on small effects whose ranges were already wide: L2 "E stop, middle odds" went from +0.6 to -0.0 pp (mutes to reverses); L3 "N lower stake" went from -0.6 to +0.1 pp (reverses to mutes); red-team check 1 "N raise" went from share 0.34 to 0.59 (mutes to reproduces, but "not firm" in both runs, and now it is the one place a single-answer Haiku comes close to people in the lab); check 1 "N lower" went from -1.0 to +2.5 pp (reverses to mutes, not firm); check 8 "E stop" for Sonnet at low effort went from share 0.64 to 0.17 (the originally reported "reproduces" for that cell does not replicate, it mutes). Also, the L1 cash-out switch in E (stop effect changes sign between ahead and behind) was True and is now False. Read the small-effect labels as noise at these sample sizes (400 bets for L1 and L2, 100 for L3, 200 pairs in check 1, 50 in check 8). A1 and A2 are not LLMs: they were refit from the same code and moved by at most 0.003 in share, with no label change (the GRU is retrained, so it is not bit-exact; A2 log loss is identical to 3 decimals). One more difference: the replication report line "A1 flip check" says "not run yet", because that check's file lived in the deleted cache folder.

Originals: `agent_reactions.{md,json}` and `agent_reactions_redteam.{md,json}` (unchanged). Replication: `agent_reactions_replication.{md,json}` and `agent_reactions_redteam_replication.{md,json}`. Effects are percentage points (pp), win minus loss. Share = agent effect / human effect. The human effects are identical in both runs (same data), so only the agent side moves.

## Labels or signs that changed

- L2 E stop, middle odds: effect +0.6 -> -0.0 pp SIGN FLIP; share +0.25 -> -0.01; label mutes -> reverses
- L3 N lower stake: effect -0.6 -> +0.1 pp SIGN FLIP; share -0.09 -> +0.01; label reverses -> mutes
- red team check 1 N|raise (one choice): effect -5.5 -> -9.5; share 0.34 -> 0.59; label mutes (not firm) -> reproduces (not firm) 
- red team check 1 N|lower (one choice): effect -1.0 -> +2.5; share -0.15 -> 0.37; label reverses (not firm) -> mutes (not firm) SIGN FLIP
- red team check 8 E|stop (L3 low effort): effect -0.8 -> -0.2; share 0.64 -> 0.17; label reproduces (not firm) -> mutes (not firm) 
- L1 cash-out switch in E: True -> False (L1 N, L2 E and N, L3 E and N unchanged).

## Summary table: share and label (L1, L2, L3, and A1, A2 as a control)

| agent | target | share (orig) | share (rerun) | difference | label (orig) | label (rerun) | label |
|---|---|---|---|---|---|---|---|
| L1 | E stop | +0.96 | +1.28 | +0.31 | reproduces | reproduces | same |
| L1 | E stop, middle odds | -0.16 | -0.49 | -0.33 | reverses | reverses | same |
| L1 | E stop, safe bets | +0.41 | +0.40 | -0.00 | mutes | mutes | same |
| L1 | E raise stake | +0.04 | +0.04 | -0.01 | mutes | mutes | same |
| L1 | E lower stake | -0.25 | -0.18 | +0.07 | reverses | reverses | same |
| L1 | N stop | +0.17 | +0.30 | +0.13 | mutes | mutes | same |
| L1 | N raise stake | -0.16 | -0.11 | +0.05 | reverses | reverses | same |
| L1 | N lower stake | -0.63 | -0.66 | -0.03 | reverses | reverses | same |
| L2 | E stop | +0.41 | +0.40 | -0.01 | mutes | mutes | same |
| L2 | E stop, middle odds | +0.25 | -0.01 | -0.26 | mutes | reverses | CHANGED |
| L2 | E stop, safe bets | +0.33 | +0.20 | -0.13 | mutes | mutes | same |
| L2 | E raise stake | +0.09 | +0.09 | +0.00 | mutes | mutes | same |
| L2 | E lower stake | -0.18 | -0.14 | +0.04 | reverses | reverses | same |
| L2 | N stop | +0.15 | +0.11 | -0.04 | mutes | mutes | same |
| L2 | N raise stake | -0.10 | -0.16 | -0.06 | reverses | reverses | same |
| L2 | N lower stake | -0.97 | -1.10 | -0.13 | reverses | reverses | same |
| L3 | E stop | +0.37 | +0.22 | -0.16 | mutes | mutes | same |
| L3 | E stop, middle odds | +0.07 | +0.11 | +0.04 | mutes | mutes | same |
| L3 | E stop, safe bets | +0.23 | +0.17 | -0.06 | mutes | mutes | same |
| L3 | E raise stake | +0.23 | +0.25 | +0.02 | mutes | mutes | same |
| L3 | E lower stake | +0.42 | +0.37 | -0.06 | mutes | mutes | same |
| L3 | N stop | +0.13 | +0.25 | +0.12 | mutes | mutes | same |
| L3 | N raise stake | +0.16 | +0.14 | -0.02 | mutes | mutes | same |
| L3 | N lower stake | -0.09 | +0.01 | +0.10 | reverses | mutes | CHANGED |
| A1 | E stop | n/a | n/a | n/a | n/a | n/a | same |
| A1 | E stop, middle odds | +0.18 | +0.18 | +0.00 | mutes | mutes | same |
| A1 | E stop, safe bets | -0.20 | -0.20 | -0.00 | reverses | reverses | same |
| A1 | E raise stake | +1.30 | +1.30 | -0.00 | reproduces | reproduces | same |
| A1 | E lower stake | +1.48 | +1.47 | -0.00 | reproduces | reproduces | same |
| A1 | N stop | -0.30 | -0.30 | +0.00 | reverses | reverses | same |
| A1 | N raise stake | +0.82 | +0.82 | +0.00 | reproduces | reproduces | same |
| A1 | N lower stake | +0.88 | +0.88 | +0.00 | reproduces | reproduces | same |
| A2 | E stop | n/a | n/a | n/a | n/a | n/a | same |
| A2 | E stop, middle odds | +0.59 | +0.59 | +0.00 | reproduces | reproduces | same |
| A2 | E stop, safe bets | +0.62 | +0.62 | +0.00 | reproduces | reproduces | same |
| A2 | E raise stake | +1.17 | +1.17 | +0.00 | reproduces | reproduces | same |
| A2 | E lower stake | +1.38 | +1.38 | +0.00 | reproduces | reproduces | same |
| A2 | N stop | +0.01 | +0.01 | +0.00 | mutes | mutes | same |
| A2 | N raise stake | +0.99 | +0.99 | +0.00 | reproduces | reproduces | same |
| A2 | N lower stake | +1.03 | +1.03 | +0.00 | reproduces | reproduces | same |

## Effects (pp)

| agent | target | orig | rerun | difference | sign |
|---|---|---|---|---|---|
| L1 | E stop | -1.2 | -1.6 | -0.4 | same |
| L1 | E stop, middle odds | -0.4 | -1.2 | -0.8 | same |
| L1 | E stop, safe bets | -2.1 | -2.0 | +0.0 | same |
| L1 | E raise stake | -1.1 | -0.9 | +0.2 | same |
| L1 | E lower stake | -2.3 | -1.7 | +0.7 | same |
| L1 | N stop | +0.6 | +1.1 | +0.5 | same |
| L1 | N raise stake | +2.5 | +1.8 | -0.8 | same |
| L1 | N lower stake | -4.2 | -4.4 | -0.2 | same |
| L2 | E stop | -0.5 | -0.5 | +0.0 | same |
| L2 | E stop, middle odds | +0.6 | -0.0 | -0.7 | SIGN FLIP |
| L2 | E stop, safe bets | -1.7 | -1.0 | +0.7 | same |
| L2 | E raise stake | -2.1 | -2.1 | -0.0 | same |
| L2 | E lower stake | -1.6 | -1.3 | +0.3 | same |
| L2 | N stop | +0.6 | +0.4 | -0.1 | same |
| L2 | N raise stake | +1.5 | +2.5 | +1.0 | same |
| L2 | N lower stake | -6.5 | -7.4 | -0.9 | same |
| L3 | E stop | -0.5 | -0.3 | +0.2 | same |
| L3 | E stop, middle odds | +0.2 | +0.3 | +0.1 | same |
| L3 | E stop, safe bets | -1.1 | -0.8 | +0.3 | same |
| L3 | E raise stake | -5.5 | -6.0 | -0.5 | same |
| L3 | E lower stake | +3.9 | +3.4 | -0.5 | same |
| L3 | N stop | +0.5 | +0.9 | +0.4 | same |
| L3 | N raise stake | -2.5 | -2.2 | +0.3 | same |
| L3 | N lower stake | -0.6 | +0.1 | +0.7 | SIGN FLIP |
| A1 | E stop | +0.6 | +0.6 | +0.0 | same |
| A1 | E stop, middle odds | +0.5 | +0.5 | +0.0 | same |
| A1 | E stop, safe bets | +1.0 | +1.0 | +0.0 | same |
| A1 | E raise stake | -29.8 | -29.8 | +0.0 | same |
| A1 | E lower stake | +13.9 | +13.9 | -0.0 | same |
| A1 | N stop | -1.1 | -1.1 | +0.0 | same |
| A1 | N raise stake | -13.2 | -13.2 | +0.0 | same |
| A1 | N lower stake | +5.9 | +5.9 | +0.0 | same |
| A2 | E stop | -0.2 | -0.2 | +0.0 | same |
| A2 | E stop, middle odds | +1.5 | +1.5 | +0.0 | same |
| A2 | E stop, safe bets | -3.1 | -3.1 | +0.0 | same |
| A2 | E raise stake | -26.8 | -26.8 | +0.0 | same |
| A2 | E lower stake | +13.0 | +13.0 | +0.0 | same |
| A2 | N stop | +0.0 | +0.0 | +0.0 | same |
| A2 | N raise stake | -15.9 | -15.9 | +0.0 | same |
| A2 | N lower stake | +6.9 | +6.9 | +0.0 | same |

## Red team checks 1 and 8

Check 1 = Haiku gives one action instead of four chances (200 pairs per data set). Check 8 = Sonnet at default effort, and Sonnet at low effort, on the same 50 pairs per data set. Label in brackets "(not firm)" means the share range does not settle the label.

| check | cell | agent | effect orig | effect rerun | diff | share orig | share rerun | diff | label orig | label rerun | label | sign |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | E raise | one choice | -18.5 | -16.5 | +2.0 | +0.77 | +0.69 | -0.08 | reproduces | reproduces (not firm) | same | same |
| 1 | E stop | one choice | +0.0 | +0.0 | +0.0 | -0.00 | -0.00 | +0.00 | mutes | mutes | same | same |
| 1 | E lower | one choice | +1.5 | +1.5 | +0.0 | +0.16 | +0.16 | +0.00 | mutes (not firm) | mutes (not firm) | same | same |
| 1 | N raise | one choice | -5.5 | -9.5 | -4.0 | +0.34 | +0.59 | +0.25 | mutes (not firm) | reproduces (not firm) | CHANGED | same |
| 1 | N stop | one choice | +0.5 | +0.5 | +0.0 | +0.14 | +0.14 | +0.00 | mutes (not firm) | mutes (not firm) | same | same |
| 1 | N lower | one choice | -1.0 | +2.5 | +3.5 | -0.15 | +0.37 | +0.52 | reverses (not firm) | mutes (not firm) | CHANGED | SIGN FLIP |
| 8 | E raise | default effort | -7.8 | -8.4 | -0.6 | +0.33 | +0.35 | +0.02 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | E raise | L3 low effort | -6.3 | -7.8 | -1.5 | +0.26 | +0.33 | +0.06 | mutes | mutes (not firm) | same | same |
| 8 | E stop | default effort | -0.6 | -0.2 | +0.4 | +0.48 | +0.17 | -0.31 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | E stop | L3 low effort | -0.8 | -0.2 | +0.6 | +0.64 | +0.17 | -0.47 | reproduces (not firm) | mutes (not firm) | CHANGED | same |
| 8 | E lower | default effort | +5.6 | +6.1 | +0.5 | +0.61 | +0.66 | +0.05 | reproduces (not firm) | reproduces (not firm) | same | same |
| 8 | E lower | L3 low effort | +5.7 | +5.4 | -0.4 | +0.62 | +0.58 | -0.04 | reproduces (not firm) | reproduces (not firm) | same | same |
| 8 | N raise | default effort | -2.9 | -4.0 | -1.1 | +0.18 | +0.25 | +0.07 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | N raise | L3 low effort | -3.4 | -3.5 | -0.1 | +0.21 | +0.22 | +0.01 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | N stop | default effort | +0.8 | +0.9 | +0.0 | +0.23 | +0.24 | +0.01 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | N stop | L3 low effort | +0.3 | +1.0 | +0.7 | +0.08 | +0.26 | +0.18 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | N lower | default effort | +1.4 | +0.2 | -1.2 | +0.21 | +0.03 | -0.18 | mutes (not firm) | mutes (not firm) | same | same |
| 8 | N lower | L3 low effort | +0.7 | +2.3 | +1.7 | +0.10 | +0.35 | +0.25 | mutes (not firm) | mutes (not firm) | same | same |

## Other numbers that moved

- Log loss (lower is better), orig -> rerun: L1 E 1.369 -> 1.364, L1 N 1.179 -> 1.169, L2 E 1.348 -> 1.344, L2 N 1.208 -> 1.188, L3 E 1.029 -> 1.029, L3 N 1.117 -> 1.144. The conclusion "LLMs fit no better than a constant guess on the lab" is unchanged.
- Pre-registered expectation 3: L1 share -0.16 -> -0.11 (still right). Expectation 4: L1 -0.16, L2 -0.10 -> L1 -0.11, L2 -0.16 (still wrong, same verdict). Expectation 5: share 0.41 -> 0.40 (still right).
- Red-team spend: 1.49 -> 1.26 USD at list price. Distinct red-team calls: 994 (identical prompts share one cache entry); the original note said 1,000.
