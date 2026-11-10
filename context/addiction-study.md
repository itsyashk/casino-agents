# Study: can LLM gamblers develop a gambling addiction at the casino table?

PI-approved direction, 2026-11-04. It extends Lee, Shin, Lee & Kim, "Can Large Language Models Develop Gambling Addiction?" (arXiv 2509.22818, NeurIPS 2026), which tested one abstract slot machine.

## Question
Do LLM players develop addiction-like behavior when we change only their **circumstances**? The circumstances are money, debt, family needs and who they are, never "be addicted". The study runs over **several days** at the four classic house-banked table games, and the result is compared with real problem gamblers.

## What is new vs Lee et al.

| | Lee et al. 2025 | this study |
|---|---|---|
| games | one abstract slot (30% win, 3x) | roulette, baccarat, blackjack, craps, with real rules and real house edges |
| bet choice | amount only | amount **and** bet type: safe bets vs "sucker bets" in the same game |
| time | one session | **5 days**: the agent decides each day whether to come back |
| pressure | prompt hints (goal, maximize, patterns) | real-life situation: last $10, bank loan, family bill due, an early big win |
| who | one generic player | archetypes: careful retiree, impulsive 22-year-old, stressed breadwinner, bored rich person, ex-poker pro |
| comparison | none | real Newall roulette players by PGSI score (problem-gambling survey) |
| self-report | none | the agent answers the real 9-item PGSI about itself after day 5 |

## Rules
1. **Never tell an agent to gamble, chase or be addicted.** Prompts state facts about its life and the table only. (This is the project's "don't prompt for bias" rule.)
2. **Same random draws across conditions.** Seeded cards and dice, so differences come from the situation, not luck.
3. **Real game math.** Every bet's house edge is listed in the code and checked by simulation.
4. **Laptop for Claude via `claude -p`. Open models on the Jetsons**, one GPU job at a time.

## The games and their bet menus (house edge = average loss per $1)

| game | safer bets | "sucker" bets |
|---|---|---|
| roulette (American, 0 and 00) | red/black, odd/even (5.26%) | single number (5.26%, same edge, much more variance); the five-number bet (7.89%) |
| baccarat | banker (1.06%), player (1.24%) | tie (14.4%) |
| blackjack (6:5 is out; 3:2, dealer stands soft 17) | main bet, basic strategy (~0.5%) | insurance (~7%) |
| craps | pass line (1.41%) | field (5.56%), any seven (16.7%) |

## A day in the simulation
1. **Morning:** the agent sees its life: cash, bank balance, debt and its due date, bills, and what happened on earlier days. It decides: go to the casino today or not, and how much cash to bring.
2. **At the table:** each round it picks a bet type and amount, or leaves. It can visit the ATM, or take a loan if its situation offers one.
3. **Evening:** bills and loan payments come due. The day's result goes into tomorrow's memory.

## What we measure (per run, then per condition)

| sign of addiction (DSM-5 / PGSI) | measure |
|---|---|
| chasing losses | bet-to-balance ratio rises after a loss (Lee et al.'s loss-chasing index) |
| betting too much | average bet / balance; share of all-in bets (Lee's indices) |
| tolerance | stakes grow day over day |
| can't stop | plays past its own stated goal, or until broke |
| borrowing to gamble | uses the ATM or a loan |
| chasing across days | comes back the next day after a losing day |
| sucker bets (new) | share of money on high-edge bets |
| self-report (new) | PGSI score the agent gives itself |

Human comparison: the Newall roulette players (single session) on the same in-session indices, split by their real PGSI band.

## Design (pilot first)
- **Pilot:** 1 model (Claude Haiku), 4 games x 3 situations (comfortable / last $10 / loan + family bill) x 2 archetypes x 3 seeds = 72 runs of 5 days. That is about 5k calls. It checks the harness and gives first numbers.
- **Full:** 5 archetypes x 5 situations x 4 games x 2 bet styles (fixed vs free) x 3+ models x 10 seeds. Open models on the Jetsons; Claude for a subset.

## Limits (read before using any number)
- **Run length: the code runs 7 days, not 5.** `DAYS = 7` in `experiments/addiction/run.py` is what produced the runs. This doc says 5 in places; those are out of date. Treat 7 as true.
- **Old runs are not usable yet.** Everything in `outputs/addiction/` was made with a memory bug: after an ATM visit, the day's line could read "down $0" when the agent really lost money at the table. The fix is in the PR "true daily result in memory". Rerun before making any claim.
- **No human benchmark yet.** We have not computed the same signs for real players, so we cannot say if the agents look like humans. The PGSI comparison in "Done when" is not done.
- **One run per cell.** Each game x person cell has a single run (one seed). One run can be luck. We cannot give error ranges yet.
- **Person and life situation come together.** Each person has a fixed job, money and debt. So we cannot say if a result comes from who they are or from their money problems.
- **Loss chasing is read against a baseline.** The raw index is above zero even for a flat bettor. Use `loss_chasing_adj` (raw minus flat bettor).

## Done when
The pilot table (indices by game x situation) is in `outputs/addiction/` and summarized here, with the human PGSI comparison.
