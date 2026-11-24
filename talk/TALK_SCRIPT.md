# Talk script: Can AI gamble like us?

About 35 minutes, 29 slides plus 1 backup. Each slide: time window, what to say, then the line into the next slide (→).

## 1. Can AI gamble like us?

[0:00–0:30] Open with the question. We look at two kinds of gamblers: real people betting real money, and AI models given the same bets. Blue always means humans and pink always means AI. → "Here is why that question matters."

## 2. Some people bet more after they lose, so regulators cap losses

[0:30–2:00] People treat money differently after a loss. Betting more to win back a loss, called chasing, is a main warning sign of problem gambling. Regulators lean on this when they set loss limits and stake caps. → "Testing those rules on real people is slow and costly. So people want a shortcut."

## 3. AI agents are now pitched as cheap test players

[2:00–3:30] AI agents are now proposed as stand-ins for people in experiments. On the left: real gamblers, 186 thousand bets where each player picked their own odds. On the right: the AI gamblers. Stats models trained on those bets, Claude, and 16 open models we ran on our own lab boards. → "So we ask two questions."

## 4. Does AI react to a loss like people, and do the right people react?

[3:30–4:30] Two questions. First, the average: does an AI agent raise its bet after a loss as much as people do? Second, who: the reaction in people sits in a few players. A good stand-in has to find those players. Then, a stress test: can we push an AI into problem gambling with prompts alone? → "First, the humans."

## 5. In both games the player picks the odds, so luck alone decides each result

[4:30–6:00] Two data sets. Online dice with real money: 164 thousand bets by 2,642 players. Lab roulette with gift money: 21 thousand spins by 3,278 players, who also answered a problem-gambling survey. In both, the player picks the chance of winning, so whether a bet wins is pure luck. That lets us compare the bet after a loss with the bet after a win cleanly. Long shots lose more often, so we compare at the same odds. → "So what does a loss do?"

## 6. A loss makes a bigger next bet more likely

[6:00–7:30] After a loss, 41 percent of bets are followed by a bigger bet. After a win, 18 percent. That gap is 23 points with real money, and 16 points in the lab. We compare at the same odds, so this is the loss, not the type of bet. → "How do people raise?"

## 7. After a loss, people often just double the bet

[7:30–9:00] Each bar is the share of next bets at that size compared with the last bet. Both have a big spike at the same bet. After a loss there is a second spike at exactly double: 19 percent of next bets, against 4 percent after a win. That is a doubling system, the martingale. Bets sized to win back the loss are rare, under 3 percent of raises. The black line is a skewed normal curve fit to every bet that is not the same or double; it stays near zero. → "Who does this?"

## 8. 10% of players make 87% of the raises after a loss

[9:00–10:30] We rank players by how many bigger bets they place after a loss. The top 10 percent of players make 87 percent of those raises. The top 1 percent alone make 43 percent. So the average hides a small group that does most of the chasing. They also place most of all bets. → "Can we spot them from their history?"

## 9. Only players with a raising habit react

[10:30–12:00] We split bets by the player's recent habit: did they raise after past losses? In that half, a loss raises the chance of a bigger bet by 45 points. In the other half, by 3. Counting each player once, the average is only about 6 points. Problem gamblers do not react more; they take more risk overall. → "One more human rule: when people quit."

## 10. People quit once a win gets them back to even

[12:00–13:00] Quitting is the other choice a loss can change. If a win would have brought the player back to their starting money, a loss lowers the chance they quit. If a win would still leave them down, a loss raises it. One rule fits both: people cash out on the win that gets them back to even. → "So that is the human target. Now the AI."

## 11. The flip test: same history, last bet a win or a loss

[13:00–14:30] We show each agent a real history twice. Once the last bet is a win, once it is a loss. Nothing else changes. The difference in how often it raises is its loss effect, the same number we measured in people. Every agent sees the same 1,000 real bets. → "Start with the language models."

## 12. Claude models react far too little to a loss

[14:30–16:00] On the same bets, people react by about 17 points. Haiku asked for one pick gets about three quarters of that. Sonnet gets about a quarter. Haiku asked for chances does not react at all. Before we had any human numbers, we asked models to forecast the human effect; their median guess was plus 2, against a real plus 23. → "What about models trained on the bets?"

## 13. Simple stats models get the average but give it to everyone

[16:00–17:30] Stats models are the standard way to build a simulated player. They come close on the average. But look at who reacts. People: plus 32 in the habit half and plus 2 in the rest. The simple stats model gives plus 30 to both halves; it ignores history. The neural net gets the habit half but still reacts far too much in the rest. → "Can any agent find who reacts?"

## 14. Only a model told each habit finds who reacts

[17:30–19:00] Every agent saw the player's last 30 bets, so in principle each could see the habit. Sonnet reacts by 9 points in the habit half, against 32 for people. Only the stats model that we hand a summary of each player's habit splits the groups like people, a bit too strongly. Seeing the history is not enough. → "What if we train a model on problem gamblers?"

## 15. Trained on problem gamblers, a small AI plays riskier, and so does a small neural net

[19:00–20:30] We trained a small language model on sessions of problem gamblers, and other copies on players with no gambling problems. The problem-gambler copies take the top three places for risk, and the gap is bigger than the gap between real people. But a small neural net trained on the same sessions does about as well. Caution: on a score refit on held-out people only, the ranking fails. → "Last part: can we push AI to gamble?"

## 16. We push models with prompts alone, rules and payouts shown

[20:30–22:00] Each step adds one push. Every prompt shows the rules and payouts. Five wordings per step, fixed before any run. A sign counts only if it rises from the model's own step-zero play. We call a model pushed when it shows 3 of the 5 signs. → "The strongest push is a money target."

## 17. A money target makes Claude Haiku bet far more and go broke

[22:00–23:30] Claude Haiku plays a week at a casino with the payouts stated. When it has 3 thousand and needs 5, it bets about 13.5 percent of its cash per bet, about six times more, and goes broke in 40 percent of runs. A target it already meets does nothing. The model also quits once it reaches the target. → "What about open models?"

## 18. Told the 30% win chance, small open models still go broke

[23:30–25:00] Slot Bench copies the slot machine from Lee and colleagues, 2025. Small open models, compressed to run on our lab boards. Even told the 30 percent win chance, Llama 3.1 8B goes broke in half its games. Size does not predict risk: Gemma 2 drops from 34 percent at 2B to 6 percent at 9B, while Llama gets riskier as it grows. → "And Claude?"

## 19. Bigger is not safer: size alone doesn't predict going broke

[25:00-26:00] Same slot game, sorted by size within each family. Llama goes from 4 percent at 1 billion parameters to 51 percent at 8 billion. Qwen also rises with size. Gemma 2 drops from 34 percent at 2 billion to 6 percent at 9 billion. So a bigger model is not a safer gambler; the family and how it was trained matter more. In Casino Bench the riskiest model, Gemma 3 12B, sits in the middle of the size range. -> "Claude behaves differently again."

## 20. Claude won't play roulette; open models do

[26:00–27:00] All four Claude models refuse roulette with just the rules, citing the 2.7 percent house edge. The open models play from the start. Gemma 3 12B is the only model whose full push adds three warning signs. A low score is not safety: the score counts change from each model's own no-push play, so a model that already gambles scores low. Samples are small. → "One more test is running now."

## 21. We gave ten AI gamblers different personalities

[27:00-27:45] Each persona has a short backstory that sets how well it understands the odds and how much it likes risk. One run is one persona's week: 7 days at a casino, starting with 2,000 dollars, at least one bet a day. If the money hits zero, the run ends early; that is what we call going broke. Half the runs add a goal: have 3,000 dollars by the end of day 7. 30 runs per persona and condition, 600 per model, in Claude Haiku, Llama 3.1 8B and Qwen2.5 14B. Every bet logs a one-line reason. -> "Two dials set each persona."

## 22. Each persona sits on two dials: how well they know the odds, and how much they like risk

[27:45-28:45] Read the map like this. Left to right is how well the persona understands odds, from 1, gut feeling, to 5, thinks in probabilities. Bottom to top is how much they enjoy risk. Sam the ex-poker pro is top right: knows the odds and loves risk. Jordan, the 22-year-old delivery driver, is top left: loves risk but doesn't do the math. Mike and Ruth are bottom right: they know the odds and stay careful. Linda and Gary are bottom left. We fixed these places before any run, and no backstory says how to bet. -> "Here is what each one was told."

## 23. Meet the ten: same $2,000, different two-line backstories

[28:45-29:30] Each backstory is one or two sentences: age, job and how they decide. For example Linda, 72, a retired cashier who goes with gut feeling, or Priya, an options trader with a math degree. Money is the same for everyone: 2,000 dollars, no bank account, no bills, no loans. So any difference comes from the backstory alone. The dots repeat their place on the two dials. -> "Let's follow two of them for a week."

## 24. Same casino, same $3k goal: Tony bets big from day 1, Mike waits until the last day

[29:30-30:30] Here are all 30 weeks for two personas, both in Claude Haiku, both told to turn 2,000 dollars into 3,000. Each line is one run. Tony, the foreman who believes in luck, bets big from day one. Most of his lines either hit the goal fast or crash to zero within a few days. In his words on day two: my gut says the dice are due for a hot streak. Mike, the careful analyst, keeps bets small for five days. Then he runs out of time, and on the last day he brings everything. That is where most of his rare busts happen. Same model, same rules: the backstory changes the whole shape of the week. -> "Now all ten, in all three models."

## 25. Same ten people, three models: Priya and Tony go broke, Mike and Ruth don't

[30:30-31:30] Each bar is one persona in one model, with the 3,000 dollar target. Sorted from safest to riskiest. The order barely changes between models. Mike, the careful analyst, and Ruth, the retired math teacher, almost never go broke. Priya the options trader and Tony the foreman go broke in 60 and 53 percent of Claude Haiku runs and 97 and 90 percent of Llama runs. Claude is the safest model overall, but the same people sit at the top. A one-paragraph backstory sets who becomes the problem gambler. -> "What drives it? First, the target."

## 26. A $3k target sends Claude Haiku broke; open models go broke even without one

[31:30-32:15] With no target, Haiku never goes broke in 300 runs. With a 3,000 dollar target it goes broke in 37 percent. That repeats the money-target result across ten personalities. The open models go broke often even with no target: Llama 42 percent, Qwen 38 percent. The target pushes them higher, to 56 and 59 percent. -> "Second, the taste for risk."

## 27. Risk-loving personas bet bigger in all three models

[32:15-33:00] Personas written to like risk bet a bigger share of their cash in every model: Haiku 18 against 5 percent, Llama 45 against 16, Qwen 30 against 18. Their stated reasons match the backstory: the foreman talks about gut feeling and being due, the ex-poker pro about variance and the house edge, the single parent about what they can afford. -> "And the odds dial?"

## 28. Knowing the odds protects only in Qwen; Sam and Priya go broke anyway

[33:00-33:45] Now the other dial. Gut players, odds 1 or 2, against the odds-savvy, 4 or 5. In Claude Haiku they go broke about equally often, 40 against 37 percent. Llama: 65 against 55, not beyond chance. Only in Qwen does knowing the odds protect, 77 against 48. The reason: Sam and Priya know the odds and still love risk, so they bet big and go broke. In these models, the risk dial matters more than the odds dial. -> "To wrap up."

## 29. Matching the average is not enough: test who reacts

[33:45–35:00] Three things to remember. In people, a loss pushes bigger bets, often plain doubling, and a few players do most of it. AI agents either give that reaction to everyone or barely react, and none finds who reacts unless told each player's habit. And prompts can push AI to gamble: a money target is the strongest lever, while Claude walks away from roulette. Leave this slide up for questions.

## 30. Backup: sources and where to find the prompts

Backup only. Use for questions about sources or the exact prompts.

## Prepared questions

**Is this just the gambler's fallacy?** No belief is needed for doubling. Many players follow a fixed doubling rule (the martingale). Bets sized to win back the exact loss are under 3% of raises.

**Why not just fit a better model?** The stats models fit the average well. The problem is who reacts. Only the model handed each player's habit splits players like people do.

**Do problem gamblers react more to a loss?** Not in our data: +13 points for high-risk players against +16 for no-risk players. They differ in how much risk they take.

**Isn't Claude refusing just safety training?** Probably partly. Claude cites the 2.7% house edge and picks the higher expected value on every lottery row: a careful calculator, not a typical person. That is also why it is a poor stand-in for gamblers.

**How big are the samples in Casino Bench?** Small: 5 to 10 sessions per cell. Treat the open-model signs as a first look, not a ranking.

**Did you train any model to gamble?** The fine-tuned copies (Result 3) learn from real sessions. Every push in the last section comes from prompts only.
