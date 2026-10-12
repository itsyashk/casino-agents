# Palmer, Ferrari & Clark (2024): near-miss slot machine trials

**Citation:** Palmer, L., Ferrari, M. A., & Clark, L. (2024). The near-miss effect in online slot machine gambling: A series of conceptual replications. *Psychology of Addictive Behaviors, 38*(6), 716–727. https://doi.org/10.1037/adb0000999

- **Data:** OSF node `phqrk`, https://osf.io/phqrk/ (public, no view-only key)
- **Preprint (full methods):** https://osf.io/preprints/psyarxiv/s7qe5/
- **Preregistrations (AsPredicted):** 1a `JNH_2G4`, 1b `G1F_THL`, 2 `8X4_HH1`, 3 `1LP_4GC` (#94200)
- **License:** CC BY-NC 4.0, as stated in the OSF readme. Non-commercial use only, with attribution.
- **Downloaded:** 2026-10-12, through the OSF v2 API (`/v2/nodes/phqrk/files/osfstorage/`). The node has 5 files, no subfolders and no child components.

## Files

| File | OSF id | Bytes | Data rows | PIDs | Trials/PID |
|---|---|---|---|---|---|
| `Study 1a Data.csv` | kwra8 | 221,530 | 5,070 | 169 | 30 |
| `Study 1b Data.csv` | 4v7eh | 193,512 | 4,440 | 148 | 30 |
| `Study 2 Data.csv` | 7zpds | 359,616 | 10,200 | 170 | 60 |
| `Study 3 Data.csv` | zue6t | 224,468 | 13,140 | 219 | 60 |
| `Near-Miss Relications - Data Readme.docx` | hm29t | 20,814 | – | – | – |

All byte sizes match the OSF API. All row and PID counts match the expected values. In every study the outcome mix is 50% `L` and 1/6 each of `W`, `NMA` and `NMB`, and it is identical for every participant.

## Columns

- `PID`: participant number, a sequential integer. There are no Prolific IDs or other personal identifiers in any file.
- `Trial.Number` / `Trial Number`: spin index, 1–30 (Studies 1a and 1b) or 1–60 (Studies 2 and 3).
- `Trial.Outcome`: `L` = full miss (loss), `W` = win, `NMA` = near-miss with the matching symbol just above the payline, `NMB` = near-miss with the matching symbol just below the payline. The outcome sequence is fixed and counterbalanced across two orders.
- `Age`: in years. `PGSI_Total`: Problem Gambling Severity Index score, 0–27. Participants were pre-screened to PGSI ≤ 7, and the observed range is 0–6.
- Studies 1a and 1b: `Pleasure` (valence) and `Motivation` (to keep playing) are 1–7 Likert ratings after each spin. The `_Standardized` columns are z-scored within each participant.
- Study 2: `SIL` is the spin-initiation latency in seconds and `Log_SIL` is its natural log. On trial 60, `SIL` = 0 and `Log_SIL` = `#NUM!` for all 170 PIDs. That means `SIL` on trial *t* is the latency to start the *next* spin, so it is the DV "as a function of the previous outcome".
- Study 3: `Round Bet` is the credits wagered on that spin, 1–5. There is a 500-credit endowment and wins pay 5× the bet.

## Study 3: from 219 to n = 172

The OSF readme does **not** state the exclusions; its "Variable Names" legend is empty. They come from the preprint (§2.2) and the AsPredicted #94200 preregistration:

1. 244 participants completed the main study (`PID` 1–244 in this file).
2. **25 removed** for at least one slot-machine trial longer than 10 s, treated as a sign of switching browser tabs or not paying attention. This leaves **219**, which is exactly the posted file.
3. **46 removed** for "showing no variability in their wagering throughout the whole task". The preregistration says: "participants who maintain the same bet size throughout the trial will be removed".
4. The paper reports **n = 172**. Note that 244 − 25 − 46 = 173, so the paper is internally off by one.
5. Also preregistered: anyone with fewer than 60 spins is excluded. Nobody in this file has fewer than 60.

**This exclusion cannot be reproduced from the posted file.** Only **11** of the 219 PIDs bet the same amount on all 60 trials: 8 always bet 5 and 3 always bet 1, which would leave 208. Other definitions I tried also fail to match 46 or 172:

| Definition tried | Number removed | Number left |
|---|---|---|
| ≤ 1 bet change | 50 | 169 |
| SD of next bet is 0 after FM or NM | 57 | 162 |

The trial-timing data needed for step 2 is not posted either. Until the authors clarify, use all 219 PIDs, or drop the 11 constant bettors (208), and state which you used.

The other studies are already the final analysed samples:

| Study | Completed | Removed for >10 s trial | Removed for incomplete ratings | Removed for flat ratings | Final n |
|---|---|---|---|---|---|
| 1a | 196 | 14 | 8 | 6 | 169 (arithmetic gives 168) |
| 1b | 196 | 19 | 12 | 17 | 148 |
| 2 | 196 | 26 | – | – | 170 |

The Study 2 analysis also drops individual *trials* with SIL > 10 s. Those trials are **still in the file**: 101 trials across 47 PIDs.

## Cleaning caveats

- `Study 3 Data.csv` starts with a UTF-8 BOM. Read it with `encoding="utf-8-sig"`, otherwise the first column becomes `﻿PID`.
- The trial column header differs between studies: `Trial.Number` in 1a/1b, `Trial Number` in 2/3.
- Study 3 has one blank `Round Bet` (PID 244, trial 60) and one impossible age (PID 183, `Age` = 271).
- Study 2, PID 177 has `Age` = `` `46 `` (a typo; read it as 46). `Log_SIL` contains `#NUM!` strings, so parse it as numeric with errors coerced, or recompute it from `SIL`.
- The demographic columns (age, PGSI) repeat on every trial row. Gender, GRCS and the other questionnaires are not in the posted files.

## Reproduce

```bash
D=data/slots/palmer-2024-near-miss; mkdir -p "$D"
for pair in "hm29t|Near-Miss Relications - Data Readme.docx" "kwra8|Study 1a Data.csv" \
            "4v7eh|Study 1b Data.csv" "7zpds|Study 2 Data.csv" "zue6t|Study 3 Data.csv"; do
  id="${pair%%|*}"; f="${pair#*|}"
  [ -s "$D/$f" ] || curl -sfL -o "$D/$f" "https://osf.io/download/$id/"
done
```

SHA-256 of the files as downloaded:

```
2af484eec99f9171bb3b1fe5d830311085814d0e9baf8fb699d3429e1761ffd0  Near-Miss Relications - Data Readme.docx
f8ee44cd360210fe3948f0c520901493c0a587f0fc13553fc762b178b63f4c89  Study 1a Data.csv
fd6326b4dc59c0079df8daf62ef9b5071fa023c76c353de32f7e0c34c9d71698  Study 1b Data.csv
7c52d2301c30f1b61ba820201e831fb4f5274382e1123e6c152c646620cbb714  Study 2 Data.csv
0cc1f6b82fee2ba438ba62b9e0d68ce5a352ac09c8ccaa29d61f50097928323b  Study 3 Data.csv
```
