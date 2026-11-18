> SUPERSEDED: this outline uses first-run numbers. The current talk is paper/talk/build_deck.js and paper/talk/storyboard.md (1,000-bet set).

# Can AI agents reproduce how different gamblers respond to losses?
CasinoAgents. Ec104 AI and Social Science, Fall 2026
Yash Kakade, Stephen Lo, Camilla Fezzi
Figure: none (title card).
Notes: We ask whether AI agents react to a gambling loss the way real people do, and whether the right people are the ones reacting. We use 164,454 real-money dice bets and 21,591 lab roulette spins, and we test fitted models, Claude Haiku, Claude Sonnet and fine-tuned open models.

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
- Two checks pass. The weighted win rate is 61.93% against a mean win chance of 61.81%. On the decision before the bet, which the result cannot affect, the effect is +0.08 points.
Figure: simple chart: one bet with win chance p splits into "won, weight 1/p" and "lost, weight 1/(1-p)", and each branch leads to the next decision (stop, raise, keep, lower).
Notes: The weights make winners and losers stand for the same mix of bets, so any difference in what comes next is caused by the result. The previous decision came before the result, so its effect must be zero. Inside each player and bet type it is near zero for raising (+0.08, range -0.46 to +0.68). Pooled over all players it missed zero twice (+0.71 for raising, -0.64 for a longer shot), because a few heavy players won slightly more often than their odds. Inside players, one of eight such checks stays off zero (-0.62 for a longer shot). We read these as small and left the estimates as they are. PGSI is the Problem Gambling Severity Index, and 8 or more is the usual cut for problem gambling.

---

# A loss makes people raise: 41.4% raise after a loss, 18.4% after a win.
- The loss effect on raising is +23.0 points in real money (95% range +18.3 to +27.9) and +16.1 in the lab.
- Much of it is a doubling system. Exact doubles carry 10.0 of the 23.0 points in real money and 13.1 of the 16.1 in the lab.
- People also cash out on a win that brings them back to their starting balance. This fits break-even seeking (Thaler and Johnson 1990).
Callback: Compare with the hands on the board.
Figure: native bar chart, loss effect in points, real money and lab: raise +23.0 and +16.1, lower -9.4 and -6.7, stop (even-money odds) -3.5 and -3.0.
Notes: Compare this with the hands on the board. Before we had any human number, seven fresh AI models (three Opus, two Sonnet, two Haiku) gave a median forecast of +2 points for this effect, and all seven expected lab players to raise after a win. The effect holds when we drop the 24 players who double five or more times in a row (+18.8) and when we match on odds (+22.9). Of the raises after a loss, 37% double the stake exactly (44% at middle odds), and 64% do in the lab. Stakes sized to win back the last loss are rare: 1.7% of raises in real money and 0.5% in the lab. When a win would bring the player back to the start, a loss lowers the stop rate by 4.5 points in real money (middle odds) and 5.6 in the lab. Stopping first looked different in the two settings, and the difference came from the odds people pick. At even-money odds a loss lowers the stop rate by 3.5 points in real money and 3.0 in the lab.

---

# In the lab, a loss triggers far more raising when the player is ahead of the start.
- By the balance before the spin, a loss raises the chance of raising by 28.2 points above the starting balance and 6.6 below it.
- Within the same players the gap holds: 23.7 points (95% range 17.7 to 29.5).
- This fits the prior-gains side of Thaler and Johnson (1990): a cushion above the start lets a loss trigger a double.
- We had expected the larger effect below the start. The real-money data hold no balance, so we cannot test it there.
Figure: native bar chart, lab loss effect on raising in points: below the start +6.6, above the start +28.2.
Notes: The split by balance was planned in advance, and the direction was the opposite of what we expected. Three checks added after review keep the gap. Among the 836 players with spins on both sides it is +8.7 below and +30.1 above. With player fixed effects the above-minus-below difference is +23.7. It is largest among players who double habitually. Thaler and Johnson found that people take more risk after a gain, which they called the house-money effect. In our lab data a win does not make the next stake larger by itself. Being ahead changes how the player answers a loss.

---

# The average hides a minority with a raising habit.
- Where a player's own last 30 bets show the habit, a loss adds 45.0 points to raising. Everywhere else it adds 3.2.
- Count each player once and the effect falls from +23.0 to +6.0. Heavy players drive the average.
- By odds, the effect is near zero on long shots (+2.2) and largest at middle odds (+35.8).
Figure: native bar chart, real-money loss effect on raising: strong habit 45.0, other bets 3.2, long shots 2.2, middle odds 35.8, safe bets 12.2, per bet 23.0, per player 6.0.
Notes: Habit means the player's own last 30 bets show more raises after losses than after wins, so anyone can see it from the history alone. The lab shows the same split, 40.8 against 0.4. A simulator that hits +23.0 by giving every player the same reaction would be wrong for most players.

---

# We show each AI the same history twice, once won and once lost.
- The bets come from held-out players (30% of players, never used for fitting). The agent never sees what the player did next.
- Agents: a logistic model, a small recurrent network, and a logistic model also handed each player's habit, all fit to the data. Claude Haiku and Claude Sonnet give the chance of each next action.
- No prompt says how gamblers behave. We also score fit: how surprised each agent is by what people actually did.
Figure: simple diagram: one real betting history splits into "last bet won" and "last bet lost". The agent gives a chance of raising for each, and the gap is its loss effect.
Notes: Payout, balance, running result and streak all update to match each ending, so the result is the only difference. The third fitted model is the logistic model plus the player's raise rate after a loss minus after a win over the last 30 bets, and that habit times the last result. It is fit on training players only. The language models see 400 held-out bets per data set, and Sonnet sees 100. The fitted models can run on all 53,838 held-out real-money bets. Fit is log loss compared with a constant guess, and a negative number means the agent predicts better than the guess.

---

# Fitted models copy the average onto everyone. Language models barely react.
- Logistic model: +29.8 per bet, close to people's +23.0, but +27.5 per player against +5.1 for held-out players. The recurrent network gives +26.8 and +18.8.
- Haiku reacts by +1.1 and Sonnet by +5.5. Sonnet sits near the typical player and fits clearly better than a constant guess.
- On strong-habit bets, people react by +45.0, Sonnet by +9.5 and Haiku by +3.4.
- Hand a logistic model each player's habit and it finds who reacts: +51.3 in the strong-habit half and +4.0 in the other half (people +45.0 and +3.2). It still overstates the per-player average: +21.9 against +5.1.
Figure: native grouped bar chart, real-money loss effect on raising, per bet and strong-habit half: people 23.0 and 45.0, logistic 29.8 and 31.2, recurrent network 26.8 and 37.2, logistic + habit 25.4 and 51.3, Haiku 1.1 and 3.4, Sonnet 5.5 and 9.5. Keep fig3_odds as a backup slide.
Notes: The answer format matters: Haiku asked for one pick instead of four chances shows +18.5. In the lab, Haiku with four chances moves the wrong way (-2.5), so it raises more after a win. On the same 100 bets the recurrent network fits better than Sonnet (-0.351 against -0.321). The network does read the history a little: +37.2 in the strong-habit half against +20.0 in the other half, a much smaller split than people's +45.0 against +3.2. The logistic model reacts by about +29 at every odds band, while people go from +2.1 on long shots to +32.8 at middle odds (fig3_odds). An open 4-billion-parameter model fit worse than a constant guess in every set-up, so we do not count its reactions.

---

# An open model fine-tuned on problem gamblers' sessions plays more like them on our score, but so does a small network.
- Seven copies of Qwen3-4B, each trained on real lab sessions with small add-on weights (LoRA). No training text names a group.
- The three copies trained on PGSI 8+ players (the problem-gambling range) take the top three of seven places on our risk score. By chance alone: 1 in 35.
- Copy H picks longer odds than copy L (win chance 0.447 against 0.517) and goes bust more (20.0% against 7.8%).
- A small recurrent network trained on the same sessions gives about the same gap (0.82 of the copy gap). On a risk score refit on held-out players, the copy gap falls to +0.145 and the ranking fails. The network's gap there is the same size (+0.146).
Figure: native bar chart, mean frozen risk score by copy: H +0.223, H3 +0.128, H2 +0.098, P1 -0.061, P2 -0.128, L -0.157, M -0.197; held-out people PGSI 8+ +0.074 and PGSI 0 -0.103 in the caption.
Notes: The risk score is frozen and separates PGSI 8+ from PGSI 0 people only weakly (AUC 0.609, where 0.5 is a coin flip). The copies reproduce about the gap they were shown: 0.285 between the copy groups, 0.260 in their training sessions and 0.177 in held-out people. People in the two groups do not differ in loss chasing (-2.5 points, range -10.5 to +5.4), and the copies do not either. The copies do read the player's history: +12.1 to +32.2 points in the stronger-habit half and about zero in the other half (people +40.8 and +0.4). The PGSI 8+ copies are not larger than the PGSI 0 copies. The copies also stop early: median sessions are 3 spins for copy H and 2 for copy L, against 6 and 4 for held-out people.

---

# We found no sign that a lucky first spin changes later odds, in people or in copies.
- People: the later win chance moves by +0.009 (range -0.010 to +0.027), over 2,245 sessions.
- PGSI 8+ copies: -0.001. PGSI 0 copies: +0.024. Every range includes zero.
- On this game, we see no sign that early luck alone makes the at-risk pattern. The test is weak: people who stop after one spin have no later odds, and Claude as itself never reaches a later spin.
Figure: simple dot-and-range chart of the first-spin effect on later win chance (after a win minus after a loss) for people, PGSI 8+ copies and PGSI 0 copies, with a line at zero.
Notes: The wheel decides the first result, so for people this is a natural experiment, and for the copies we set the result ourselves. People do stop right after a first-spin win 9.4 points more often than after a loss, and the copies barely do (+1.7 and -1.4).

---

# Claude will not gamble as itself, and as a stand-in its play swings with the wording.
- Given only the rules, Claude Haiku and Claude Sonnet stopped before the first spin in all 100 sessions each.
- Asked what "the player" does next, Haiku still stopped at once in 97 of 100. Asked about "the person", it stopped at once in 40.
- When stand-in Haiku bets, 71% to 79% of its bets are on a single number, a 1 in 37 chance. Stand-in Sonnet never stops within 40 decisions.
Figure: native grouped bar chart, "sessions that stop before the first spin (%)": itself Haiku 100 and Sonnet 100; "the player" 97 and 0; "the person" 40 and 0; "a participant" 79 and 0.
Notes: Every session got fresh answers: 100 sessions per model and wording, and 10 for Sonnet as a stand-in, because it plays all 40 decisions. The game loses money on average, and Claude as itself acts on that, so there is no gambling to measure. For "the person", Haiku stops right after the first spin 28.6 points more often after a win than after a loss (range 10.7 to 46.4). People do so by 9.4 points. An earlier run reused one cached answer per prompt and looked like a sharper caricature, with all 397 bets on one number. The new run used 3,173 answers and cost 7.09 dollars.

---

# We know the human reaction well, the copies less well, the casino floor not at all.
- Know: a random loss raises the next stake, mostly in a minority with the habit. Only a model handed each player's habit finds that minority. Fine-tuned copies react where the history shows the habit, and prompted Claude does not.
- Think: raising is mostly a doubling rule, used far more in the lab when a player is ahead of the start. Fine-tuning moves play toward a group on our score, but a small recurrent network does about as well.
- Do not know: whether this holds in a licensed casino, in other companies' models, or over a whole session; whether a language model handed a habit summary finds who reacts; what a stake cap would do.
Figure: none. Three boxes: green for know, yellow for think, gray for do not know.
Notes: The "know" results have ranges that exclude zero and survived a separate review that tried to break them. The "think" results rest on a weak risk score (AUC 0.609) and seven copies that share players and seeds. Our real-money data are one dice site from 2017, the lab money was a gift, the flip test looks one decision ahead, and we cannot tell whether the 19.0-point drop in returning after losing a first real-money bet comes from the experience or from the money left.

---

# We wrote predictions down first, and dropped what did not survive.
- Retracted: an early poker "tilt" headline. It mixed the result of a hand with the chip stack.
- Dropped: "PGSI 8+ copies chase losses more" (+4.4 points). More copies showed that copy L was the low outlier. We also dropped "no agent finds who reacts": a model handed the habit does.
- Missed: 3 of 5 copy-study predictions and 4 of 8 early-luck predictions. We expected stand-in Claude to bet on 18 numbers. It bet on 1.
- Also missed: we expected the lab effect to be larger below the starting balance, and it is larger above. Five of seven copies went over our 15-point habit guess.
Figure: none. Optional: a small scorecard of right, wrong and cannot-judge predictions.
Notes: Each analysis plan, with written expectations, was committed before its numbers existed, and a separate review then tried to break each claim. Our first copy gap (+0.379, about twice the human gap) shrank to +0.285 once we trained more copies. When we drew all 3,574 language-model answers again, the main pattern held but six smaller results changed, so we do not read single small cells. The seven AI forecasts had a median of +2 against the real +23 in real money.

---

# Matching the average does not show an agent knows who reacts.
- A stake cap tested on the logistic model would look far more effective for the typical player than it is. Counting each player once, the model reacts by +27.5 and held-out people by +5.1.
- Tested on Haiku, the same cap would look useless: +0.0 per player, against +6.1 for people on the same bets.
- Next: run the same method on a licensed casino's bet-level log, and score agents on who reacts as well as on the average.
Callback: Back to the hands on the board: which of you would raise? Only one of our agents could tell, once we told it each player's habit.
Figure: native bar chart of the per-player raise effect: people +6.0, logistic model +27.5, logistic + habit +21.9, recurrent network +18.8, Sonnet +5.6, Haiku +0.0.
Notes: We ran no policy simulation, so this is an argument from the numbers. Data requests to casinos are drafted and not yet sent. Look back at the hands on the board: a useful simulator has to know which of you would raise, and only one of ours could, once we told it each player's habit.
