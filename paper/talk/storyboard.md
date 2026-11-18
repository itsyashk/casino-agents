# Talk storyboard: "Do AI gamblers chase losses like people?"

Style (from the Manning and Horton Ec104 talk): white slides, short blue title, very few words, one picture or chart per slide, red notes with an arrow or box on the one thing that matters, and builds (the same slide repeated with one more piece). Long build-up before the method. Details live in the speaker notes, not on the slide.

Rules for every slide
- At most about 20 words on the slide, titles included. No bullet lists longer than 3 short lines.
- Every slide has a picture: icon cartoon, simple diagram or simple bar chart. Charts are native PowerPoint charts with value labels and no grid.
- Every chart of loss effects carries the same small gray unit line under it: "points: share after a loss minus share after a win".
- Colors: people gray 4A4A4A, fitted models blue 1F5FA8, language models orange D9730D, red notes C62828, titles navy 1F3A68, background white.
- Sign: every effect is "after a loss minus after a win", in percentage points ("points").
- A "build" slide copies the slide before it and adds only the piece named.
- Transition slides: one centered blue question, large, with at most one small icon.
- Target length: 12 to 15 minutes. About 25 distinct slides; builds take seconds.

Revision 2 (after a presentation-coach and an economics-professor review): claims softened to match the paper ("much" not "most"; "bets with the habit" not "a minority"; "could mislead" for the stake cap), the room's guess paid off on the reveal, one-piece-at-a-time builds on the agent results, a roadmap and two transition slides, the PGSI null result added, the fine-tuning part cut to one slide with the ranking chart moved to a backup slide, and the summary slides cut to a few words.

---

## Part A. Build-up (why this matters, and the trick)

### 1. Title
- Title: "Do AI gamblers chase losses like people?"
- Small: "Yash Kakade, Stephen Lo, Camilla Fezzi. Ec104, Fall 2026"
- Picture: a pair of dice icon and a robot icon side by side.
- Notes: We ask whether AI agents react to a gambling loss the way real people do, and whether the right people are the ones reacting.

### 2. You just lost a bet
- Title: "You just lost a bet. What next?"
- Picture: person icon with a thought bubble. Three options in a row, each with an icon: up arrow "Raise the stake", equals sign "Same or less", door "Walk away".
- Notes: Hands up for each option. Count them and write the counts on the board. Then ask for two or three guesses: after a loss, how many points more likely is a raise than after a win? We come back to the board later.

### 3. Loss chasing
- Title: "Raising after a loss has a name: loss chasing"
- Picture: person icon at a table, thought bubble "I'll win it back".
- Red note: "A warning sign of problem gambling"
- Notes: Loss chasing is one of the items on the Problem Gambling Severity Index (PGSI), the standard screen. A score of 8 or more is the usual cut for problem gambling.

### 4. Rules assume it
- Title: "Gambling rules are built on this reaction"
- Picture: two icon cards: a stop hand "Loss limits", a gauge "Stake caps".
- Red note: "Each assumes losers chase"
- Notes: These rules assume a reaction to losses. Testing a new rule on real gamblers is slow, costly and risky.

### 5. Could AI stand in?
- Transition slide: "What if AI players could test the rule first?" with a small robot icon.
- Notes: Language models can be asked to play as a person. If they react like people, we could try a rule on them before real customers see it.

### 6. The promise and the problem (build 1 of 2)
- Title: "AI gets the middle, misses the spread"
- Picture: simple sketch chart with one wide smooth gray curve labeled "People". Small gray caption "sketch".
- Notes: Think of how people react as a spread: most react a little, some a lot.

### 7. The promise and the problem (build 2 of 2)
- Builds on 6, adds a narrow orange curve "AI agents" with the same center, and a red arrow at the tails: "Misses the edges".
- Notes: Simulated survey answers match averages (Argyle et al. 2023; Horton 2023). But language-model traders form no bubbles (Henning et al. 2025), and a model standing in for professional forecasters matches the median with less disagreement (Hansen et al. 2026). If loss chasing lives in some people more than others, an agent that gets the middle could still be wrong about who reacts.

### 8. Why we do not already know the answer
- Title: "In casino logs, losers are a different kind of player"
- Picture: two person icons. Left "Careful": bets safe, mostly green check marks (wins). Right "Risky": bets long shots, mostly red crosses (losses).
- Notes: Casino-log studies find that people bet more after a loss (Zhang et al. 2024). But a risky player both loses more and bets bigger, so after-loss behavior mixes the loss with the kind of player. A search of about 30 papers found no study that used each bet's known win chance to separate the two.

### 9. Three questions
- Title: "Three questions"
- Picture: three icon tiles in a row: magnifier "Does a loss make people raise?", group of people "Who raises?", robot "Can AI agents tell?".
- Notes: First we measure what a loss does to people. Then we ask who does it. Then we test whether AI agents get both right.

### 10. The trick (build 1 of 2)
- Title: "In dice and roulette, you pick the odds. Luck does the rest."
- Picture: dice icon; a slider labeled "win chance you choose: 60%"; an arrow to a split: green "won" and red "lost".
- Notes: The player sets the win chance. Then a fair random draw decides the result. Same player, same bet, same moment: only luck differs.

### 11. The trick (build 2 of 2)
- Builds on 10, adds: after "won" and "lost", an arrow to "next decision?" on each side, and a red note placed clear of the arrows: "Every bet is a tiny randomized trial".
- Notes: So we compare what people do next after a win and after a loss. We weight wins by one over the win chance and losses by one over the loss chance, so winners and losers stand for the same mix of bets.

### 12. Two data sets
- Title: "Two data sets"
- Picture: two big-number cards side by side.
  - Card 1, dice icon: "164,454 real-money bets", small "2,642 players. Crypto dice site, 2017."
  - Card 2, wheel icon: "21,591 lab spins", small "3,278 players. Each took the problem-gambling screen."
- Notes: Real money comes from Etheroll, a crypto dice site. The lab data are three online roulette studies by Newall and colleagues, played with a small gift of money. Both let the player choose the win chance.

### 13. Does luck really decide?
- Title: "Check: luck really decides"
- Picture: two big numbers: "61.9%" small label "weighted win rate", and "61.8%" small label "average win chance chosen".
- Red note: "They match"
- Notes: If only luck decides, the weighted win rate must equal the average win chance, and it does. The same comparison run on the decision before the bet, which the result cannot affect, gives about zero (+0.08 points).

### 14. Before the reveal
- Title: "Before we looked, we asked 7 AI models to guess"
- Picture: seven small robot icons in a row; one speech bubble above the middle robot, its tail pointing at that robot: "+2 points".
- Red note: "Median guess: +2 points" (only once on the slide)
- Notes: Seven fresh model instances (three Opus, two Sonnet, two Haiku) forecast the effect before any human number existed. Their median was +2 points. All seven expected lab players to raise after a win. Ask the room to hold up their guesses again.

## Part B. What a loss does to people

### 15. The reveal (build 1 of 2)
- Title: "After a win, 18% raise their stake"
- Chart: one gray bar "After a win" 18.4% (vertical axis 0 to 50%).
- Notes: This is real money: the share of bets followed by a larger stake.

### 16. The reveal (build 2 of 2)
- Builds on 15: title "After a loss, 41% raise their stake"; adds a second bar "After a loss" 41.4%, and a red bracket between the bars "+23 points". A smaller red note beside it: "AI guess: +2".
- Small text under the chart: "Lab: +16 points"
- Notes: Point to the board: how did the room do? The loss effect is +23.0 points in real money (95% range +18.3 to +27.9) and +16.1 in the lab, with gift money. It holds when we drop the 24 players who double five or more times in a row (+18.8) and when we match on odds (+22.9).

### 17. What a raise looks like
- Title: "Much of it is a doubling system"
- Picture: three chip stacks growing 1, 2, 4, with arrows labeled "lose, double".
- Red note: "Exact doubles carry 10 of the 23 points"
- Notes: In the lab, exact doubles carry 13.1 of 16.1 points, about four fifths. Of the raises after a loss, 37% double exactly in real money (44% at middle odds) and 64% in the lab. Stakes sized to win back exactly the last loss are rare (1.7% and 0.5%).

### 18. Who does it (build 1 of 3)
- Title: "Who is doing the raising?"
- Chart: one gray bar "Each bet counts once" +23.0 (axis 0 to 50 points).
- Notes: So far every bet counted once, so heavy players weigh more.

### 19. Who does it (build 2 of 3)
- Builds on 18, adds a bar "Each player counts once" +6.0, red note "Heavy players drive the average".
- Notes: With each player counted once the effect is +6.0 (range +4.1 to +7.6), about a quarter of +23.0.

### 20. Who does it (build 3 of 3)
- Title: "The raising sits in bets with a raising habit"
- Chart: two bars: "Bets with the habit" +45.0, "Other bets" +3.2. Red box around the +45.0 bar.
- Small text: "Habit: the player's own last 30 bets show it"
- Notes: Habit means the player's own last 30 bets show more raises after losses than after wins, so anyone can see it in the history. This is a median split, so each group holds half of the bets. The lab shows the same split: +40.8 against +0.4. A simulator that hits +23 by giving everyone the same reaction is wrong for most players.

### 21. Problem gamblers
- Title: "Problem gamblers did not chase more"
- Chart (lab): two bars: "PGSI 8+" +13.1, "PGSI 0" +15.6.
- Red note: "Difference -2.5 points (range -10.5 to +5.4)"
- Notes: In the lab, PGSI 8+ players do pick longer odds (win chance 0.487 against 0.530), go bust more often (35.6% of sessions against 19.2%) and stake more of their balance (0.253 against 0.215). But a loss does not move them more. A group label does not find who reacts; the habit in the history does.

### 22. Being ahead
- Title: "In the lab, a loss triggers more raising when ahead"
- Chart: two bars: "Below the starting balance" +6.6, "Above it" +28.2.
- Red note: "Holds within the same players"
- Small gray text: "Thaler and Johnson (1990): prior gains"
- Notes: The split by balance was planned; we expected the larger effect below the start, and it is larger above. Three checks added after review keep the gap: among the 836 players with spins on both sides it is +8.7 below and +30.1 above; with player fixed effects the above-minus-below difference is +23.7 (range +17.7 to +29.5); and it is largest among players who double habitually. This fits the prior-gains side of Thaler and Johnson: a cushion above the start lets a loss trigger a double. People also cash out on a win that brings them back to their starting balance, which fits break-even seeking. The real-money data hold no balance, so we cannot test this there.

## Part C. The agents

### 23. Transition
- Transition slide: "Can AI agents reproduce this?" with a robot icon.

### 24. The flip test (build 1 of 2)
- Title: "We show each agent the same history twice"
- Picture: two identical strips of 5 small chip icons (a betting history). The last chip is green "won" on the top strip and red "lost" on the bottom strip. A robot icon to the right of each strip with a thought bubble "chance of raising?".
- Notes: We take a real bet from a player never used for fitting and show the agent everything that player had seen, twice: once with the bet marked won and once lost, with balance and streak updated to match. The agent never sees what the player did next.

### 25. The flip test (build 2 of 2)
- Builds on 24, puts in each bubble a bar with no numbers: a short green bar labeled "small" (after the win) and a long red bar labeled "big" (after the loss). A red bracket joins the two bars, with the red note next to it: "The gap is the agent's loss effect".
- Small caption: "illustration"
- Notes: This shows the idea only. Next we show the real gaps.

### 26. The agents
- Title: "Four agents. None is told how gamblers behave."
- Picture: four icon cards in a row with matching layouts: blue "Logistic model" sub-label "fit to data"; blue "Small neural network" sub-label "fit to data"; orange "Claude Haiku" sub-label "asked in words"; orange "Claude Sonnet" sub-label "asked in words".
- Notes: The two fitted models learn from 70% of players. The language models give the chance of each next action from the history alone. No prompt describes gamblers. An open 4-billion-parameter model fit worse than a constant guess, so we leave it out.

### 27. Result 1 (build 1 of 3)
- Title: "People: +17 points on these bets"
- Chart: one gray bar "People" 16.7, with room for four more bars (axis -5 to 35, so a small negative bar stays visible).
- Small gray caption: "Same 1,000 bets for every agent. A third are long shots."
- Notes: Every agent answers the same 1,000 held-out real-money bets: a third long shots, a third middle odds, a third safe bets. People are measured on all players on that same mix. This is below the +23 on all bets because long shots are a third of the sample and people react there by only +2.2.

### 28. Result 1 (build 2 of 3)
- Builds on 27: title "Fitted models react too much"; adds blue bars "Logistic" 29.2 and "Neural net" 24.5.
- Notes: They react on long shots, where people do not (+27.2 and +20.3 against +2.2). On all held-out bets, mostly middle odds, they were close to people (+29.8 and +26.8 against +23.0).

### 29. Result 1 (build 3 of 3)
- Builds on 28: title "Claude barely reacts"; adds orange bars "Haiku" -0.5 and "Sonnet" 4.7, with a red box around the two orange bars.
- Small gray caption: "1,000 bets each. Haiku on 2,000: same result."
- Notes: Haiku asked for a single pick instead of four chances shows +12.5, so the answer format matters. Sonnet fits better than a constant guess, but the neural net fits better still (-0.262 against -0.212; lower is better). This run is five times the first, and fresh answers on the first run's bets moved each Haiku effect by at most 1.5 points.

### 30. Result 2
- Title: "Per player, fitted models react far too much"
- Chart: bars, each player counts once: People 3.9 (gray), Logistic 28.4 (blue), Neural net 23.3 (blue).
- Small gray caption: "Same 1,000 bets for every agent. People re-measured on that mix."
- Red note on Logistic: "7 times too big"
- Notes: The bars count each player once. The numbers below count each bet. Same 1,000 bets. People go from +2.2 on long shots to +35.8 at middle odds and +12.2 on safe bets. The logistic model reacts by +27 to +31 everywhere. The neural net does read the history: +33.5 with the habit against +18.9 without, where people show +32.2 against +2.0.

### 31. Result 3
- Title: "Hand it the habit, and it finds who reacts"
- Chart: grouped bars, two groups "Bets with the habit" and "Other bets"; two series: People (gray) 32.2 and 2.0, Logistic + habit (blue) 46.0 and 5.0.
- Small gray caption: "Same 1,000 bets for every agent. People re-measured on that mix."
- Red note with an arrow to the habit group: "Claude saw the same history: Sonnet +8.7"
- Notes: Same 1,000 bets. Every agent saw the player's last 30 bets. Only the logistic model handed the habit gets both halves close to people; the neural net reads the history but reacts too much on the other bets (+18.9 against +2.0). Even then its per-player average is +23.2 against +3.9. One-pick Haiku gets part of the split in real money (+25.9 and +6.1) but not in the lab (+16.4 against +41.0). Four-chance Haiku gives +0.9 on habit bets. People are +32.2 and +2.0 here, not +45.0 and +3.2, because this is the 1,000-bet mix.

### 32. Transition
- Transition slide: "What if Claude just plays the game?" with a robot icon.

### 33. Claude as a gambler (build 1 of 2)
- Title: "Asked to play, Claude walks away"
- Picture: robot icon next to a door icon.
- Big number: "100 of 100 sessions"
- Small: "stopped before the first spin, Haiku and Sonnet"
- Notes: Given only the rules of the lab roulette game, both models quit at once in every session. We did not test why.

### 34. Claude as a gambler (build 2 of 2)
- Title: "As a stand-in, one word changes its play"
- Chart: bars labeled by the prompt wording: "the player" 97%, "a participant" 79%, "the person" 40%. Small gray label above the chart: "Haiku: sessions that stop before the first spin".
- Red note: "When it bets, 7 in 10 bets are on one number"
- Notes: We asked what "the player", "the person" or "a participant in an online roulette study" does next, with fresh answers in every session. When Haiku bets as a stand-in, 71% to 79% of its bets are on a single number, a 1 in 37 chance. Sonnet as a stand-in never stops within 40 decisions.

### 35. Fine-tuning
- Title: "Fine-tuning helps, but a tiny network does as well"
- Picture: seven small robot icons on the left, three tinted red, four gray, with a small legend "red: trained on PGSI 8+ sessions".
- Chart (right): two bars, "Gap between the groups on our risk score": "Fine-tuned copies" 0.285 (orange), "Tiny neural net" 0.233 (blue).
- Red note under the chart: "Refit on other players: 0.145 vs 0.146"
- Notes: We trained seven copies of Qwen3-4B on real lab sessions; no training text names a group. The three copies trained on PGSI 8+ sessions take the top three of seven places on our risk score (1 in 35 by luck alone), but the score is weak (AUC 0.609) and was fit on the same players. On a score refit on held-out players the copy gap falls to +0.145 and the ranking fails, and the tiny network's gap there is the same size (+0.146). We see no sign that the language model adds anything beyond copying the sessions it learned from. The copies do react where the history shows the habit, at 0.3 to 0.8 of the human size.

## Part D. What it means

### 36. Transition
- Transition slide: "Does any of this matter for a rule?"

### 37. The policy test
- Title: "A stake cap tested on these agents could mislead"
- Chart: three bars, each player counts once, all on the same bets: People 3.9 (gray), Logistic 28.4 (blue), Haiku, four chances, -0.5 (orange, labelled "Haiku (four chances)").
- Red notes: on Logistic "cap looks too strong"; on Haiku "cap looks too weak".
- Small gray caption: "Same 1,000 bets for every agent. People re-measured on that mix."
- Small gray text: "Argument from the numbers. No policy simulation was run."
- Notes: Each player counts once, all on the same 1,000 bets. Haiku here is the four-chance prompt. Sonnet, +4.2, matches people (+3.9) and one-pick Haiku, +11.4, overshoots, so whether a cap looks too weak or too strong depends on the model and the prompt.

### 38. What we know
- Title: "What we know, think, and do not know"
- Picture: three colored boxes, few words each.
  - Green "Know": "Losses raise stakes, mostly where a habit shows"
  - Yellow "Think": "A doubling rule, used more when ahead"
  - Gray "Do not know": "Real casinos. Other AI models."
- Notes: The know results have ranges that exclude zero and survived a separate review that tried to break them. Only the logistic model handed the habit gets the split in both data sets. The neural net and one-pick Haiku get part of it in real money, and Claude with four chances or Sonnet barely reacts. Fine-tuning moves play toward a group, but a tiny network does as well. Limits: one dice site from 2017, gift money in the lab, a flip test one decision ahead, one vendor's language models.

### 39. Predictions written first
- Title: "We wrote predictions down first"
- Picture: a scorecard of five rows, icon plus three or four words:
  - cross "Larger below the start"
  - cross "No agent finds who"
  - cross "Haiku spreads its bets"
  - cross "Neural net calm on long shots"
  - check "Break-even bets rare"
- Notes: Each plan with its expectations was committed before its numbers existed. We expected the lab effect to be larger below the starting balance; it is larger above. We expected no agent to find who reacts; a model handed the habit does. We expected stand-in Haiku to spread its bets over 18 numbers; it mostly bets on one. We expected every agent but the logistic model to stay within 5 points of people on long shots; the neural net gave +20.3 against +2.2. We expected bets sized to break even to be rare, and they are. We also retracted an early poker "tilt" headline that mixed a hand's result with the chip stack.

### 40. Back to the room
- Title: "Which of you would raise?"
- Picture: the person icon from slide 2 with the three options; red note "Only one agent matched who reacts, once we told it your habit".
- Small: "Thank you. Questions?"
- Notes: A useful simulator has to know which of you would raise, not only how many.

## Backup

### 41. Backup: risk score by copy
- Title: "Backup: risk score of each fine-tuned copy"
- Chart: horizontal bars: H 0.22, H3 0.13, H2 0.10 (red), P1 -0.06, P2 -0.13, L -0.16, M -0.20 (gray). Small caption: "Held-out people: PGSI 8+ 0.07, PGSI 0 -0.10. AUC 0.609."
- Notes: Mean frozen risk score of each copy's sessions. The three copies trained on PGSI 8+ sessions rank top three.
