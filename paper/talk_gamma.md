# Can AI agents reproduce how different gamblers respond to losses?
CasinoAgents. Ec104 AI and Social Science, Fall 2026
Yash Kakade, Stephen Lo, Camilla Fezzi
Figure: none (title card).
Notes: We ask whether AI agents react to a gambling loss the way real people do, and whether the right people are the ones reacting. We use 185,841 real-money dice bets and 29,875 lab roulette spins, and we test fitted models, Claude Haiku, Claude Sonnet and fine-tuned open models.

---

# You just lost an even-money bet. Do you raise your next stake?
- Hands up if you raise it.
- Hands up if you keep it the same or bet less.
- Hands up if you walk away.
Figure: none. Write the three hand counts on the board and leave them up.
Notes: Count the hands for each option. Then take two or three guesses: after a loss, how many percentage points more likely is a raise than after a win? We come back to the board on slide 5.

---

# Gambling rules assume a reaction to losses that past data could not measure cleanly.
- Loss limits and stake caps assume that losers chase. AI players could test such rules before real customers see them.
- Casino-log studies cannot use each bet's win chance, so they mix luck with the kind of player and bet.
- In other settings, AI agents match the middle and miss the spread. LLM traders form no bubbles (Henning et al. 2025).
Figure: simple flow chart: rule idea, then AI players, then predicted effect, then real players, with a question mark on the AI players step.
Notes: Studies of online casino logs find that people bet more after a loss (Zhang et al. 2024), but in most casino games the win chance of a bet is fixed or unknown. A search of about 30 papers found no earlier use of the known win chance to weight the next decision. So two questions are open at once: what does a loss do to people, and do AI players react the same way?

---

# The player picks the odds, so every bet is a small randomized trial.
- 164,454 real-money dice bets (Etheroll, 2017) and 21,591 lab roulette spins whose players took a problem-gambling screen (PGSI).
- Luck decides each result at a known chance p. We count a win 1/p times and a loss 1/(1-p) times, then compare the next decision.
- Two checks pass. The weighted win rate is 61.93% against a mean win chance of 61.81%. On the previous decision the "effect" is -0.08 points.
Figure: simple chart: one bet with win chance p splits into "won, weight 1/p" and "lost, weight 1/(1-p)", and each branch leads to the next decision (stop, raise, keep, lower).
Notes: The weights make winners and losers stand for the same mix of bets, so any difference in what comes next is caused by the result. The previous decision came before the result, so its effect must be zero, and it is. PGSI is the Problem Gambling Severity Index, and 8 or more is the usual cut for problem gambling.

---

# A loss makes people raise: 41.4% raise after a loss, 18.4% after a win.
- The loss effect on raising is +23.0 points in real money (95% range +18.3 to +27.9) and +16.1 in the lab.
- Much of it is a doubling system. 37% of raises after a loss double the stake exactly (44% at middle odds), and 64% do in the lab.
- People also cash out on a win that brings them back to their starting balance.
Callback: Compare with the hands on the board.
Figure: fig1_human
Notes: Compare this with the hands on the board. Before we had any human number, seven fresh AI models (three Opus, two Sonnet, two Haiku) gave a median forecast of +2 points for this effect, and all seven expected lab players to raise after a win. The effect holds when we drop the 24 players who double five or more times in a row (+18.8) and when we match on odds (+22.9).

---

# The average hides a minority with a raising habit.
- Where a player's own last 30 bets show the habit, a loss adds 45.0 points to raising. Everywhere else it adds 3.2.
- Count each player once and the effect falls from +23.0 to +6.0. Heavy players drive the average.
- By odds, the effect is near zero on long shots (+2.2) and largest at middle odds (+35.8).
Figure: fig2_who_reacts, panel A
Notes: Habit means the player's own last 30 bets show more raises after losses than after wins, so anyone can see it from the history alone. The lab shows the same split, 40.8 against 0.4. A simulator that hits +23.0 by giving every player the same reaction would be wrong for most players.

---

# We show each AI the same history twice, once won and once lost.
- The bets come from held-out players (30% of players, never used for fitting). The agent never sees what the player did next.
- Agents: a logistic model and a small recurrent network fit to the data. Claude Haiku and Claude Sonnet give the chance of each next action.
- No prompt says how gamblers behave. We also score fit: how surprised each agent is by what people actually did.
Figure: simple diagram: one real betting history splits into "last bet won" and "last bet lost". The agent gives a chance of raising for each, and the gap is its loss effect.
Notes: Payout, balance, running result and streak all update to match each ending, so the result is the only difference. The language models see 400 held-out bets per data set, and Sonnet sees 100. Fit is log loss compared with a constant guess, and a negative number means the agent predicts better than the guess.

---

# Fitted models copy the average onto everyone. Language models barely react.
- Logistic model: +29.8 per bet, close to people's +23.0. Per player it gives +27.5, against +5.1 for held-out players.
- Haiku reacts by +1.1 and Sonnet by +5.5. Sonnet sits near the typical player and fits clearly better than a constant guess.
- On strong-habit bets, people react by +45.0, Sonnet by +9.5 and Haiku by +3.4.
- Only when we hand a logistic model each player's habit (A3) does it find who reacts: +51.3 and +4.0 in the two halves (people +45.0 and +3.2). It still overstates the per-player average: +21.9 against +5.1.
Figure: fig2_who_reacts, panel B. Keep fig3_odds as a backup slide.
Notes: The answer format matters: Haiku asked for one pick instead of four chances shows +18.5. The logistic model reacts by about +29 at every odds band, while people go from +2.1 on long shots to +32.8 at middle odds (fig3_odds). An open 4-billion-parameter model fit worse than a constant guess in every set-up, so we do not count its reactions.

---

# An open model fine-tuned on problem gamblers' sessions plays more like them, but so does a small network.
- Seven copies of Qwen3-4B, each trained on real lab sessions with small add-on weights (LoRA). No training text names a group.
- The three copies trained on PGSI 8+ players take the top three of seven places on our risk score. By chance alone: 1 in 35.
- Copy H picks longer odds than copy L (win chance 0.447 against 0.517) and goes bust more (20.0% against 7.8%).
- A small recurrent network trained on the same sessions gives about the same gap (0.82 of the copy gap). On a risk score refit on held-out players, the gap falls to +0.145 and the ranking fails.
Figure: fig4_copies
Notes: The risk score is frozen and separates PGSI 8+ from PGSI 0 people only weakly (AUC 0.609, where 0.5 is a coin flip). The copies reproduce about the gap they were shown: 0.285 between the copy groups, 0.260 in their training sessions and 0.177 in held-out people. People in the two groups do not differ in loss chasing (-2.5 points, range -10.5 to +5.4), and the copies do not either. The copies do read the player's history: +12.1 to +32.2 points in the stronger-habit half and about zero in the other half (people +40.8 and +0.4). The PGSI 8+ copies are not larger than the PGSI 0 copies.

---

# A lucky first spin does not change later odds, in people or in copies.
- People: the later win chance moves by +0.009 (range -0.010 to +0.027), over 2,245 sessions.
- PGSI 8+ copies: -0.001. PGSI 0 copies: +0.024. Every range includes zero.
- On this game, early luck alone did not make the at-risk pattern. Training on labelled sessions did (copy gap -0.046).
Figure: simple dot-and-range chart of the first-spin effect on later win chance (after a win minus after a loss) for people, PGSI 8+ copies and PGSI 0 copies, with a dashed line at -0.046, the gap between the copy groups.
Notes: The wheel decides the first result, so for people this is a natural experiment, and for the copies we set the result ourselves. People do stop right after a first-spin win 9.4 points more often than after a loss, and the copies barely do (+1.7 and -1.4). This result is new since the paper.

---

# Claude will not gamble as itself, and plays a cartoon gambler as a stand-in.
- Given only the rules, Claude Haiku stopped at once in every test session. Forced to bet once, it stopped right after, every time.
- Asked "what does that player do next?", it stopped after every first-spin win and played on after every loss.
- All 397 of its bets were on a single number, a 1 in 37 chance.
Figure: simple bar chart, "extra stopping right after a first-spin win (points)": people +9.4, PGSI 8+ copies +1.7, PGSI 0 copies -1.4, stand-in Claude +100.
Notes: The game loses money on average, and Claude as itself acts on that, so there is no gambling to measure. As a stand-in, it turns a small real tendency (people stop 9.4 points more after a win) into a fixed rule, and in about 6 of 10 sessions it stopped before the first spin. Sessions that started in the same situation reused one saved answer, so the 20 and 400 sessions hold fewer independent answers than the counts suggest; all Claude runs together used 303 distinct calls and cost 0.11 dollars.

---

# We know the human reaction well, the copies less well, the casino floor not at all.
- Know: a random loss raises the next stake, mostly in a minority with the habit. Only a model handed each player's habit finds that minority.
- Think: fine-tuning on labelled sessions moves play toward a group, but a small recurrent network trained on the same sessions does about as well.
- Do not know: whether this holds in a licensed casino, in other companies' models, or over a whole session.
Figure: none. Three boxes: green for know, yellow for think, gray for do not know.
Notes: The "know" results have ranges that exclude zero and survived a separate review that tried to break them. The "think" results rest on a weak risk score (AUC 0.609) and seven copies that share players and seeds. Our real-money data are one dice site from 2017, the lab money was a gift, the flip test looks one decision ahead, and we cannot tell whether the 19.0-point drop in returning after losing a first real-money bet comes from the experience or from the money left.

---

# We wrote predictions down first, and dropped what did not survive.
- Retracted: an early poker "tilt" headline. It mixed the result of a hand with the chip stack.
- Dropped: "PGSI 8+ copies chase losses more" (+4.4 points). More copies showed that copy L was the low outlier. We also dropped "no agent finds who reacts": a model handed the habit does.
- Missed: 3 of 5 copy-study predictions and 4 of 8 early-luck predictions. We expected stand-in Claude to bet on 18 numbers. It bet on 1.
Figure: none. Optional: a small scorecard of right, wrong and cannot-judge predictions.
Notes: Each analysis plan, with written expectations, was committed before its numbers existed, and a separate review then tried to break each claim. Our first copy gap (+0.379, about twice the human gap) shrank to +0.285 once we trained more copies. When we drew all 3,574 language-model answers again, the main pattern held but six smaller results changed, so we do not read single small cells.

---

# Matching the average does not show an agent knows who reacts.
- A stake cap tested on the logistic model would look far more effective for the typical player than it is (+27.5 against +5.1).
- Tested on Haiku, the same cap would look useless (+1.1).
- Next: run the same method on a licensed casino's bet-level log, and score agents on who reacts as well as on the average.
Callback: Back to the hands on the board: which of you would raise? Only one of our agents could tell, once we told it each player's habit.
Figure: simple bar chart of the per-player raise effect: people +6.0, logistic model +27.5, logistic + habit (A3) +21.9, recurrent network +18.8, Sonnet +5.6, Haiku +0.0.
Notes: We ran no policy simulation, so this is an argument from the numbers. Data requests to casinos are drafted and not yet sent. Look back at the hands on the board: a useful simulator has to know which of you would raise, and only one of ours could, once we told it each player's habit.
