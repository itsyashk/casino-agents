# Data request: regulated casino bet logs (ticket #50)

**DRAFT — not sent. The project owner sends these.**

Written 2026-11-09. Background: `context/report-bet-trials-2026-11-09.md`, `context/prereg-bet-trials-2026-11-09.md`.

## Why we ask

Our method needs the win chance of every bet. In roulette that is set by what the player bets on (the numbers covered). We have shown the effect in a lab game and in real-money crypto dice. We want one test on regulated casino play.

## a. Who to ask, and what is verified

### (i) Banerjee / Noël / Chen group, ULB (Belgian operator Gaming1)

- **Corresponding author:** Nilosmita Banerjee, `nilosmita.banerjee@ulb.be`. Source: the author line of the 2026 paper in J. Behavioral Addictions, "Between-session chasing via time of return in online eCasino gambling" (Banerjee, Noël, Zhu, Chen), doi 10.1556/2006.2025.00454. Open copy: https://pmc.ncbi.nlm.nih.gov/articles/PMC13678391/
- **Other names:** Xavier Noël (ULB), Zhang Chen (Ghent; `zhang.chen@ugent.be` in the 2022 PLOS ONE paper, https://pmc.ncbi.nlm.nih.gov/articles/PMC9387854/).
- **Data limits (verified, from the paper):** the round-level data belong to the operator "and cannot be shared". Only session-level tables are on OSF. Players agreed to research use in the operator's terms. The operator did not shape the analysis.
- **Does roulette bet type exist? Not verified.** The paper lists these key fields for European Roulette: anonymous gambler id, gender, birth year, session id, round id, round stake, round wins, round start time. Bet type or numbers covered are not in that list. The full list is in Supplementary Table S2, which I could not open. Roulette covers 1,938 players, Jan 2020 to Aug 2022.
- **OSF pages:**
  - https://osf.io/nu4e6 (verified, public): the streaks study, on the dice game Mystery Arena (more than 4,000 players, about 71 million bets). It holds only an R project file and a read-me. No data.
  - https://osf.io/64q29: the "data and analysis" link of the 2026 paper. It is a view-only link. I could not open it, so I do not know what it holds. The paper says it holds session tables.
- **Streaks paper** (Int. Gambling Studies 2025): found through the OSF page above. I did not open the journal page.
- **Note:** Mystery Arena is not a game where the player picks the odds. It is not useful for us. Roulette is.

### (ii) Luke Clark's lab, UBC (BCLC PlayNow)

- **Contact:** Luke Clark, `luke.clark@psych.ubc.ca`, from the Centre for Gambling Research pages (https://cgr.psych.ubc.ca/contact-us/location/). First author of the paper: Ke Zhang.
- **Paper:** Zhang, Rights, Deng, Lesch, Clark (2024), Scientific Reports, doi 10.1038/s41598-024-70738-3, https://pmc.ncbi.nlm.nih.gov/articles/PMC11368930/
- **Data limits (verified):** the data came from BCLC under a Non-Disclosure Agreement "that prohibits further data sharing". The centre is funded in part by BCLC.
- **Bet-level?** Yes. The paper describes timestamped, bet-by-bet records, with sessions split at 30 minutes of inactivity. Roulette is one of five game types.
- **Does roulette bet type exist? Not verified.** The paper uses bet amount and quit only. It does not say whether the numbers covered are recorded.
- **Fit:** because of the NDA, Option B below (we send code, they run it) is the realistic route.

### (iii) Other sources

| Source | What it is | Status |
|---|---|---|
| Etheroll (Meng & Fu 2020) | Real-money crypto dice, per-bet chance | Already used |
| Massachusetts Gaming Commission | Casino licensees must give anonymized customer tracking data. The Commission must make it available to qualified researchers. Fields unknown. | Reported in https://arxiv.org/html/2511.21658v2 (Ghaharian et al.). I did not check the Commission's own page. Worth a question. |
| Wang & Pleimling 2019 (Sci Rep, arXiv 1909.02343) | Bet logs from online sites. Colour-roulette games with odds (2, 2, 14). | Odds are in the logs. Data access not stated on the abstract page. Corresponding author not confirmed. Ask. |
| The Transparency Project | Old bwin data, sports betting, not casino | Their website would not load for me. Per the review above, not casino roulette. |
| UNLV payments data (Ghaharian 2023) | Payments, not bets | Not useful. |

I did not find any public roulette dataset with per-bet numbers covered. A wider search of 2024 to 2026 papers found none.

## b. What we need

**Smallest ask, per round:**

1. pseudonymous player id
2. time
3. stake
4. the bet's win probability, or the numbers covered (or bet type)
5. amount returned

No names, no ages, no balances. Dates can be shifted.

**Alternative with no raw data sharing:** we send our open script `analysis/bet_trials.py`. They run it on their own machine. They return only the summary tables. We would add a small loader that reads their column names. That fits both NDAs.

## c. Email drafts

### To Nilosmita Banerjee (cc Xavier Noël, Zhang Chen)

Subject: Question about roulette bet type in the Gaming1 data

Dear Dr Banerjee,

I am a PhD researcher at [institution]. I read your work on chasing in the Gaming1 data with interest.

My question: does a random win or a random loss change a player's next stake? In roulette the win chance is known from the bet, so each bet is a small randomized trial. We weight each bet by its win chance.

Headline so far: after a random loss, players raise the next stake. We see this in a lab roulette game and in real-money crypto dice. We want to test it on regulated casino play.

Do your roulette records include the bet type or numbers covered? If yes, two options:

1. Per round: player id, time, stake, win chance (or numbers covered), amount returned.
2. No raw data leaves you. I send our open script; you run it and return only summary tables.

I would be glad to offer co-authorship or an acknowledgement, whichever you prefer.

Best regards,
Yash Kakade

### To Luke Clark (cc Ke Zhang)

Subject: Question about roulette bets in the PlayNow data

Dear Professor Clark,

I am a PhD researcher at [institution]. I read Zhang et al. (2024) on chasing in the PlayNow data with interest.

My question: does a random win or a random loss change a player's next stake? In roulette the win chance is known from the bet, so each bet is a small randomized trial. We weight each bet by its win chance.

Headline so far: after a random loss, players raise the next stake. We see this in a lab game and in real-money crypto dice. We want to test it on regulated casino play.

Do your roulette records include the numbers covered per bet? I know the data are under an NDA, so I suggest this: I send our open script; you or a student run it and return only summary tables. If sharing a minimal file is allowed, I need only: player id, time, stake, win chance, amount returned.

I would be glad to offer co-authorship or an acknowledgement, whichever you prefer.

Best regards,
Yash Kakade

## Could not verify

- Whether either operator's roulette data has bet type (Supplementary Table S2 and the OSF 64q29 page did not open).
- Whether Wang & Pleimling or the Massachusetts Commission will share data.
- The Transparency Project's current catalogue (site did not load).
- Placeholders to fill before sending: [institution].
