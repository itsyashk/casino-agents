# PHH dataset: HandHQ NLHE poker hands (human)

## Citation
- Kim, Juho (2024; Zenodo v3, 2025-09-16). *A Dataset of Poker Hand Histories*. Zenodo.
  Concept DOI: https://doi.org/10.5281/zenodo.10796885 (latest version: 10.5281/zenodo.17136841).
  Cite the Zenodo record. The PHH format paper (Kim 2024, arXiv 2312.11753) does not describe these hands.
- GitHub mirror (what we cloned): https://github.com/uoftcprg/phh-dataset, commit `e47fbd58` ("Update README.md"), cloned 2026-10-12 with `--depth 1`.

## License
- GitHub repo: **MIT** (`repo/LICENSE`). Zenodo record: **CC BY 4.0**. Attribute either way.
- Underlying hands are HandHQ's anonymized scrape (July 2009). Player names are obfuscated as 22-character base64 hashes (a few short tokens such as `'7464'` show up on iPoker).
- There are no Prolific or other participant-ID files. I scanned the clone for `*prolific*` and found nothing, so nothing was deleted.

## Download
- No git-lfs is needed. The repo has no `.gitattributes`, and `git lfs ls-files` is empty.
- On disk: `.git` is about 1.8 GB (packed) and the checked-out `data/` is about **16 GB** (31,875 files).
  Make sure there is roughly 18 GB free.
- The Zenodo ACPC bot hands (about 620M) were **not** downloaded. They are not in the GitHub repo, and they are not human play.
- `data/` is already git-ignored in casino-agents. `repo/` is a nested git clone, so do not `git add` it.

## Layout
```
data/poker/phh-dataset/
  SOURCE.md
  repo/                                   # shallow clone of uoftcprg/phh-dataset
    data/
      handhq/<SITE>-2009-07-01_2009-07-23_<STAKE>NLH_OBFU/<BB>/<site> NLH handhq_<k>-OBFUSCATED.phhs
      pluribus/<session>/<i>.phh          # 10,000 Pluribus-vs-pros hands (AI + humans)
      wsop/2023/...                       # 83 televised WSOP 2023 Event #43 final-table hands
      *.phh                               # 5 historical/demo hands (Dwan-Ivey etc., 1 badugi)
    scripts/print_stats.py                # upstream variant counter (uses pokerkit)
    requirements.txt                      # pokerkit~=0.4.11
```
- `<SITE>`: ABS = Absolute Poker, FTP = Full Tilt, IPN = iPoker Network, ONG = Ongame, PS = PokerStars, PTY = PartyPoker.
- `<STAKE>` is in NL units (buy-in = 100 BB). The `<BB>` subfolder is the big blind in dollars (25NL -> `0.25`, 1000NL -> `10`). There is exactly one subfolder per stake.
- Each `.phhs` holds about 1,000 hands as TOML-like sections `[1]`, `[2]`, and so on, in time order within a file.

## Verified counts (my own count of `[n]` hand headers)
| Folder (stake) | files | hands |
|---|---:|---:|
| ABS 50NL / 100NL / 200NL / 400NL / 600NL / 1000NL | 391 / 325 / 310 / 143 / 40 / 67 | 389,834 / 323,464 / 309,176 / 142,072 / 39,282 / 66,830 |
| FTP 50NL / 600NL / 1000NL | 525 / 406 / 382 | 520,255 / 399,053 / 380,195 |
| IPN 100NL / 200NL / 400NL / 600NL / 1000NL | 2081 / 1820 / 1149 / 391 / 682 | 2,032,655 / 1,785,828 / 1,129,964 / 380,880 / 667,418 |
| ONG 400NL / 600NL / 1000NL | 986 / 341 / 324 | 984,256 / 340,289 / 323,220 |
| PS 25NL / 50NL / 200NL / 400NL / 600NL / 1000NL | 4379 / 1231 / 1198 / 852 / 334 / 322 | 4,364,476 / 1,230,390 / 1,197,459 / 851,459 / 333,367 / 321,567 |
| PTY 25NL / 400NL / 600NL / 1000NL | 1610 / 750 / 301 / 442 | 1,603,516 / 747,890 / 300,565 / 440,727 |

| Site | hands (headers) | unique hand IDs | unique players | hands with shown hole cards |
|---|---:|---:|---:|---:|
| Absolute (ABS) | 1,270,658 | 1,270,658 | 21,800 | 241,048 |
| Full Tilt (FTP) | 1,299,503 | 1,299,370 (133 hands have no `hand` field) | 36,812 | 202,881 |
| iPoker (IPN) | 5,996,745 | 5,996,345 (400 repeated IDs) | 30,604 | 0 (see caveats) |
| Ongame (ONG) | 1,647,765 | 1,647,765 | 9,196 | 289,315 |
| PokerStars (PS) | 8,298,718 | 8,298,718 | 145,343 | 1,630,571 |
| PartyPoker (PTY) | 3,092,698 | 3,092,698 | 36,634 | 485,098 |
| **Total HandHQ** | **21,606,087** | **21,605,687 IDs**, matching the expected 21,605,687 | ~280k (summed per site; IDs are not linked across sites) | |

Other folders: pluribus has 10,000 files (10,000 hands, 5.5 MB). wsop has 83 hands. There are 5 loose `.phh` files.

**Comparison with expected numbers:** the HandHQ total matches 21,605,687 exactly once 400 duplicate iPoker hand IDs are dropped. The duplicates all sit in `IPN ... 1000NL/10/ipn NLH handhq_11` (for example, `hand = 3406959394` appears 28 times on different tables/players). They look like ID collisions or re-logged hands. Dedupe on (`hand`, `players`) or drop them.
**The upstream README (and `context/papers.md`) swap PokerStars and PartyPoker.** The `venue` field shows PokerStars = 8,298,718 and PartyPoker = 3,092,698. Every other site matches the README.

## Fields (PHH spec: https://phh.readthedocs.io)
- `variant = 'NT'`: no-limit Texas hold'em. `antes`, `blinds_or_straddles` and `min_bet` are in dollars. `starting_stacks` are per player in seat order p1..pn.
- `actions`: ordered list. `d dh pK XXXX` = hole cards dealt (`????` = unknown). `d db ...` = board. `pK f` = fold, `pK cc` = check/call, `pK cbr X` = bet/raise **to** X, `pK sm XXXX` = show/muck (`????` = mucked or not shown).
- `players`: obfuscated player IDs, aligned with p1..pn. They are stable within a site, so you can follow a player across hands, tables and days.
- `seats` (physical seat numbers), `seat_count` (sometimes), `table` (obfuscated, or `'HandHQ'` on IPN), `hand` (site hand ID), `venue`, `day`/`month`/`year`, `time` (HH:MM:SS), `time_zone_abbreviation` (ET, where present).
- `winnings` (amount collected) is present on most hands but missing on some (in the first 1000NL file it covers 84-100% of hands depending on site: PS 836/1000, ABS 853/999). It is all 0 on IPN. Derive P&L from replay (`state.stacks` minus `starting_stacks`) instead.
- `time_zone_abbreviation` is missing on IPN. Table size reaches 10 on IPN, 9 on FTP/PS, 6 on ABS/PTY, and 5 on ONG (from first-file samples).

## Sample hand (ABS 1000NL, `repo/data/handhq/ABS-2009-07-01_2009-07-23_1000NLH_OBFU/10/abs NLH handhq_1-OBFUSCATED.phhs`)
```
[1]
variant = 'NT'
ante_trimming_status = false
antes = [2.50, 2.50, 2.50, 2.50, 2.50, 2.50]
blinds_or_straddles = [5, 10, 0, 0, 0, 0]
min_bet = 10
starting_stacks = [2067.40, 1987.50, 1171, 1710.50, 2000, 1515]
actions = ['d dh p1 ????', 'd dh p2 ????', 'd dh p3 ????', 'd dh p4 ????', 'd dh p5 ????', 'd dh p6 ????', 'p3 cbr 47.50', 'p4 f', 'p5 f', 'p6 f', 'p1 f', 'p2 f']
venue = 'Absolute Poker'
time = 00:00:26
day = 1
month = 7
year = 2009
hand = 3017243630
seats = [3, 4, 5, 6, 1, 2]
table = 'CLEO AVE'
players = ['X+u4T/E5ANkyZLKm1YjqwQ', 'wyXD1O26Buq3VWHAij37Jg', '3wT3m+GDGtVWU1KR2MWJ1Q', '/P+7Z0P/b7YiK60FW9dRAQ', 'eXXdS46B0E4apgZgp7gHFw', 'XrM1XlN29RxmLx3oZHhG0w']
winnings = [0, 0, 37.50, 0, 0, 0]
currency_symbol = '$'
time_zone_abbreviation = 'ET'
```
Showdown example (PS 200NL, all-in preflop): `... 'p9 cbr 47.60', 'p1 cc', ..., 'd db 2cQc3c', ..., 'd db 5c', ..., 'd db 8s', 'p1 sm KdAh', 'p9 sm KcAc'`.

## Parsing with PokerKit (not installed in the repo env; documented only)
```bash
python -m venv .venv && .venv/Scripts/pip install pokerkit   # latest 0.7.7 needs Python >= 3.11; upstream pins pokerkit~=0.4.11
```
```python
from pokerkit import HandHistory
with open(path, "rb") as f:
    hands = list(HandHistory.load_all(f))      # .phhs = many hands; load_all is a generator, so read before closing
for hh in hands:
    print(hh.venue, hh.hand, hh.players, hh.starting_stacks, hh.actions)
    for state in hh:                            # replays the hand action by action (pokerkit.State)
        pass
    print(state.stacks)                         # final stacks, which give per-player net result
# single .phh: HandHistory.load(f)
```
I tested this with pokerkit 0.7.7 in a throwaway scratch venv. I replayed the first file of every 1000NL folder (about 6k hands) with 0 failures. The only output was harmless `UserWarning`s ("unexpected field 'time_zone_abbreviation'", "no reason for this player to fold"). For speed on 21.6M hands, a plain text or regex parse of the `actions` and `players` lines is far faster than a full replay.

## Cleaning caveats
- **iPoker (IPN, 6.0M hands) has no stacks:** `starting_stacks = [inf, ...]`, `winnings` is all 0, opponents' showdown cards are always `????`, and table = `'HandHQ'`. One seat's hole cards are often visible (`d dh p1 AcQc`, the logger's own hand). IPN is fine for action-frequency and timing features but not for bankroll, P&L or tilt-after-loss analyses. Use ABS/FTP/ONG/PS/PTY for those.
- Hole cards are only known when shown at showdown, which is about 15-20% of hands on non-IPN sites.
- 400 duplicate IPN hand IDs and 133 FTP hands without a `hand` field (see above).
- Only 23 days (July 1-23, 2009), 25NL-1000NL cash games, 2-10 handed. It is a scrape (observer logs), so a player's coverage is partial and sessions may have gaps.
- `time` has 1-second resolution, with only the date plus time-of-day (ET where given). It records hand start, not per-action timing.
- Player IDs are per-site hashes, so the same person on two sites cannot be linked.
- The Pluribus folder is AI plus 5 pros, and WSOP is televised high-stakes play. Keep them separate from the HandHQ human baseline.
