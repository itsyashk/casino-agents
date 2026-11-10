# Plan: split the first-bet effect into "money in the wallet" and "having won" (ticket #51)

Written 2026-11-09. No chain data was downloaded. Background: `context/report-bet-trials-2026-11-09.md`.

## Recommendation: GO, small and staged

Step 1 costs about 1 hour and nothing else. It tells us if the whole plan can work. Stop there if it fails.

**First concrete step (about 1 hour, free):** look up the Etheroll contract that was live on 2017-10-25 on Etherscan. Read its verified source and its first 25 "Player Roll Dice" transactions. Pick 20 bets from `c4.csv` around the same minute. See if stake, chance and win/loss line up one to one.

## 1. What the number after `#` is

- **Checked locally (counts only):** all 185,841 rows in c1 to c4 have the form `Label #dddd`: a label, a space, `#`, and exactly 4 digits. No row has a hex string or `0x`. Nothing has a different format.
- **Distinct numbers:** 2,652, ranging from 2612 to 5824.
- **They grow with time:** the correlation between the number and the date of the player's first bet is 0.99. The first numbers appear on 2017-04-17 and the last on 2017-12-12.
- **Meaning:** this is a site-assigned counter, handed out in order of arrival. It is not a prefix of the wallet address. A wallet address is hex with letters, and 4 digits cannot hold it.
- **What the sources say:** Meng & Fu (https://pmc.ncbi.nlm.nih.gov/articles/PMC7657926/) scraped the site cryptocurrencychart.com/etheroll-live-stats with a Python screen scraper. They say the label comes from the site (Newbie, Legend and so on). They do not define the number. The GitHub repo (github.com/Orangead/Understanding-Risk-Attitudes) has a one-line README and a notebook I did not open. Zenodo 4044242 is one 2.5 MB zip with no description of the player id. So the paper does not say what the number is. My reading comes from the data pattern above.
- **Also from the paper:** the authors note a second way to get the data: run an Ethereum node and read the contract's log events.

**Consequence:** we cannot join by id. We must match bets by time, stake and chance.

## 2. Are the bets on the public chain?

Yes in principle. Etheroll was a smart contract, so every bet was a transaction from the player's wallet.

- **What a bet looks like:** the player calls `playerRollDice(rollUnder)` and sends ETH. The tx gives wallet (`from`), time (block timestamp), stake (`value`) and roll-under (the call data). A second transaction (the random-number callback) gives the dice result and payout. The final contract emits `LogResult(BetID, PlayerAddress, PlayerNumber, DiceResult, Value, Status, Proof)`. The Status codes are 0 lose, 1 win, 2 to 4 refunds. Source: the 2018 audit by Piper Merriam, https://gist.github.com/pipermerriam/7c580b9f07eb7ae2d49038a795279ee5. The audit does not show `LogBet`. The 2017 contracts may use other event names. I could not check them.
- **Contract addresses, from Etherscan's label page** (https://etherscan.io/accounts/label/etheroll):
  - `0xEce701C76bD00D1C3f96410a0C69eA8Dfcf5f34E`, "Old Contract 3", 269,053 transactions, Solidity 0.4.10. The page says it was created "9 yrs 170 days ago". That is about late May 2017, which fits the start of c3 (2017-05-23).
  - `0xA52e014B3f5Cc48287c2D483A3E026C32cc76E6d`, the current contract, created about Aug 2018. Too late for our data.
  - `0x805129C7144688224c122c924E3855D5b4FA01D8`, "Old Contract 2", is a crowdfund contract (615 transactions). Not a dice contract.
  - `0xE709C6C933BDA30963274D5bdD1e556C655C59FE`, "Old Contract 1", is a Crowdsale contract (102 transactions). Not a dice contract.
  - `0x048717Ea892F23Fb0126F00640e2b18072efd9D2`: an Etheroll dice contract (Solidity 0.4.18, "Player Roll Dice" calls). It is not on the label list. Its creation date looks like early 2018 on the page, which does not fit Oct 2017 well. Unclear.
- **What I could not settle:**
  - Which contract(s) served 2017-04-17 to 2017-05-23 (c1 and c2), and 2017-10-25 to 2017-12-12 (c4). Meng & Fu mention four contract versions. Only one is clearly identified.
  - Whether Etherscan's "created X ago" text can be trusted. Those ages were read from page snapshots and some look off. Confirm with the creation transaction.

## 3. Free ways to pull the bets

| Route | Cost | Fit |
|---|---|---|
| Google BigQuery public data `bigquery-public-data.crypto_ethereum` (tables `transactions`, `logs`) | First 1 TB of queries each month is free. A filter on one contract address and a date range should scan little. I could not confirm which column the tables are split on, so check in the console and use a dry run to see bytes first. | Best. One query per contract. |
| Etherscan API key | Free: 5 calls per second, 100,000 per day. From 2026-11-03 calls stop at the daily cap. Page size for event logs is capped (I could not confirm the number). | Fine as a backup. About 150k to 250k bets means many pages. |
| Public archive node (e.g. Alchemy free tier) | Free tier lists archive access. `eth_getBalance` costs 20 compute units per call. The monthly free amount is unclear (30M or 300M depending on source). | Only for balances (section 4). |

## 4. Matching our file to the chain, and the wallet balance

**Match rule:** same stake (ETH), same chance (roll-under minus 1 is the win percent, to be checked), same win/loss, time within a short window. Our `Date` has second resolution, and the scraper's clock and time zone are not documented. Learn the offset from the first 20 bets (step 1).

**Only the first bets matter.** We need the wallet of each of 2,652 players, and then the balance just before their first bet. We do not need to match all 185,841 bets.

**Balance:** wallet balance at the block before the first bet. That is `eth_getBalance` at one block per player: about 2,650 calls. Free.

**Extra gain:** with the wallet we can see if the first bet in our file is really the wallet's first Etheroll bet. That also checks a worry in the report.

**Effort:** step 1, 1 hour. If it works: BigQuery pull and matching code, about 1 to 2 days. Balance lookups and the split analysis, about 1 day. **Cost: 0 dollars** if we keep inside the free limits.

## 5. Main risk

**Ambiguous matches.** Many bets share the same stake and chance, for example 0.1 ETH at 50%, and many land within the same minute. A wrong wallet means a wrong balance. Protection: use only players whose first bet has a unique match, report how many that is, and compare them with the rest on stake and chance so we know if the subset is biased.

Other risks:

- The player's balance may sit in another wallet, on an exchange, or in several wallets. The wallet balance is a proxy for "money left".
- The file has about 186k bets and the paper says about 250k. Some bets are missing from our file but present on chain. That does not hurt matching, but it hurts "first bet in file".
- Contract versions for c1, c2 and c4 are unknown (section 2).

## 6. Decision

- **Go** if the 20-bet check in step 1 shows one-to-one matches.
- **No-go** if the clock offset drifts, or most bets have several candidates with no tie-break.
