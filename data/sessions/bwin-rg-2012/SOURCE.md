# bwin "RG case vs control" (Gray, LaPlante & Shaffer 2012)

**Citation:** Gray, H. M., LaPlante, D. A., & Shaffer, H. J. (2012). Behavioral characteristics of Internet gamblers who trigger corporate responsible gambling interventions. *Psychology of Addictive Behaviors, 26*(3), 527-535. Data from the Division on Addiction, Cambridge Health Alliance, with bwin.party digital entertainment, shared by The Transparency Project.

**Source:** http://www.thetransparencyproject.org/download_index.php (section "Gray, LaPlante & Shaffer 2012"; plain links, no login, no form). Downloaded 2026-11-10.

**Terms:** All rights reserved by the source. Personal research use approved by the PI on 2026-11-10. Do not share, post or commit the data.

Only the data files are ignored by git (`data/**`); this file is the only tracked file in the folder.

## Files

| File | Size (bytes) | Rows | Content |
|---|---|---|---|
| `codebook_Gray_LaPlante_PAB_2012.pdf` | 726,553 | 21 pages | Codebook, product ids, RG event codes |
| `Raw_Datset_I.Demographics_Gray_LaPlante_PAB_2012.sav` | 298,033 | 4,134 | One row per player: group, country, language, gender, year of birth, registration date, first deposit date |
| `Raw_Datset_II.Daily_aggregates_Gray_LaPlante_PAB_2012.sav` | 29,989,806 | 981,782 | One row per player, day and product |
| `Raw_Datset_III.Responsible_gambling_details_Gray_LaPlante_PAB_2012.sav` | 64,767 | 2,068 | One row per RG case: number of events, first and last RG date, first event type, first intervention |
| `AnalyticDataset_Gray_LaPlante_PAB_2012.sav` | 2,379,237 | 4,132 | The authors' per-player indices over the whole history (not used by `analysis/addiction_score.py`) |

SPSS `.sav` files. Read them with `pyreadstat`.

## Columns

- Demographics: `USERID` (bwin number), `RG_case` (1 = case, 0 = control), `CountryName`, `LanguageName`, `Gender`, `YearofBirth`, `Registration_date`, `First_Deposit_Date`.
- Daily aggregates: `UserID`, `Date`, `ProductType`, `Turnover` (euros staked that day), `Hold` (euros lost; negative = won), `NumberofBets`. Turnover and hold are blank for third-party products.
- RG details: `UserID`, `RGsumevents`, `RGFirst_Date` (the alert date; missing for 3 cases), `RGLast_date`, `Event_type_first` (1-13), `Interventiontype_first` (1-18).

## What the codebook says

- 2,068 RG cases (first alert between Nov 2008 and Nov 2009) and 2,066 controls who made a first deposit on the same day as a case and had no RG event in that period.
- **Alert date: `RGFirst_Date` in raw set III. Case-control pairing: the files have no pair id.** The match was on first-deposit day. `analysis/addiction_score.py` pairs cases and controls in order of user id inside each first-deposit day (1,277 days; two days have one more case than controls). A control takes the alert date of its paired case.
- Product ids: 1 sportsbook fixed odds, 2 live action, 3 and 10 poker, 4 casino boss media 2, 8 casino chartwell, 17 mobile casino; the rest are third-party games. Gray et al. use products 1, 2, 4, 8, 17. Casino for our work = 4, 8, 17.
- RG event ids: 2 account closure or reopening, 4 manual deposit-limit change, 9 partial block, 10 problem reported, 11 request for a higher limit, and others (see Appendix 2 of the codebook).

## Caveats

- The label is a company alert, not a diagnosis.
- Daily totals only: no single bets and no sequence inside a day.
- Dates are 2000 to 2010. Euros.
- Keep player ids out of git and out of outputs.
