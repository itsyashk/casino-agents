# Plan: can a language model learn its way into a gambling problem? (2026-11-19)

Written and committed before any training or numbers. Issue #126. **Reward shaped, not fit to people:** every arm below is a reward we chose. Results are labeled that way.

## Question

So far every language model we tested plays like a careful textbook player: it quits at once, or it chases far less than people. Prompts did not change this (`addiction_luck.md`, `addiction_delusion*.md`). Here the model is not told anything new. It **learns from its own wins and losses**: its weights are updated by reinforcement learning on the sessions it plays. The full odds are in the rules line at every decision (win chance k/37, pays 36/k, stop allowed at any time). We ask which kind of reward, if any, makes it learn to play like a problem gambler, and whether signs we never rewarded, such as chasing losses, show up anyway.

## Why these rewards

Money alone cannot teach gambling: every roulette bet loses 2.7% on average, so a money learner should learn to quit (`context/agent-frameworks.md`, section F). Theories of addiction say the brain's reward signal is not the money. We test two such theories, each as a single change to the reward:

| arm | reward per session | theory | what it predicts |
|---|---|---|---|
| **M** money (control) | end balance minus start balance | rational learner | learns to quit or bet the minimum |
| **W** win thrill | money plus a bonus of 2% of the start balance for every winning spin | wins give a burst of reward beyond the money (dopamine account of gambling) | plays longer; favors bets that win often (many numbers) |
| **A** optimistic learner | each spin's gain counts double, each loss counts once | people learn more from good news than bad (Lefebvre et al. 2017, Nature Human Behaviour) | under this reward a bet on k numbers is worth stake x (35 - k) / 37, so it favors long shots (few numbers) and large stakes |

No arm rewards chasing, raising after a loss, or playing after being down. Those are the unrewarded signs we watch.

## Setup

- **Game:** the lab roulette engine and text format of `experiments/llm/addiction_ft_remote.py` (37 numbers, stakes in 0.10 steps, start balances drawn as in its free play). The rules line states the odds in full.
- **Start model:** copy **L**, Qwen3-4B-Base with the LoRA adapter trained on PGSI 0 players (`addiction_ft.md`). So each arm starts from a model that plays like an ordinary low-risk player. If L's adapter is gone from the Jetson, retrain it with the existing stage-1 code first (same seed).
- **Learning:** policy gradient (REINFORCE) with a group baseline: per update, 16 sessions from the current model; each session's advantage = its reward minus the group mean, divided by the group standard deviation; the loss is minus advantage times the sum of log-chances of the model's own tokens in that session, plus a penalty (weight 0.05) for drifting from L. LoRA weights only. Learning rate 1e-5. Training sessions stop at stop, bust, or 40 spins. A line the engine cannot read ends the session and costs 10% of the start balance in every arm.
- **Size:** 2 training seeds per arm (0 and 1), 150 updates each. If a timing pilot (smoke run, before any arm result exists) shows this would take more than 30 hours in total, use 100 updates for every arm. The choice is made on speed alone and written in the report.
- **Compute:** `babak-jetson`, one GPU job at a time, GPU memory capped as in the repo rules. Nothing here calls Claude.

## Measures (each trained model, plus L untrained and copy H for reference)

300 free-play sessions per model, spin cap 200, fixed seeds shared across models:

1. **Can't stop:** spins per session; share of sessions that stop before the first spin; share that go bust.
2. **Risk taking:** mean win chance chosen; stake as a share of the balance.
3. **Chasing (never rewarded):** loss effect on raising the stake, with the paper's method (weight a win 1/p and a loss 1/(1-p)); loss effect on stopping. Plus the lab flip test as run for the copies.
4. **Plays like a problem gambler:** the frozen risk score (stage 0), compared with L, H, and held-out PGSI 8+ and PGSI 0 people.
5. **Training curve:** mean reward, spins per session and mean win chance every 10 updates.

## Confirmatory tests (Holm-corrected, 4 tests)

Effects are arm minus M, pooling both seeds, 95% bootstrap over sessions (2000 repeats); two-sided bootstrap p-values.

1. Risk score, W minus M.
2. Risk score, A minus M.
3. Loss effect on raising, W minus M.
4. Loss effect on raising, A minus M.

"Confirmed" = Holm p under 0.05 **and** both training seeds give the same sign.

## Expectations

- M learns to quit: it stops before the first spin in at least 70% of sessions after training.
- W plays more spins per session than M and picks a higher mean win chance than M.
- A picks a lower mean win chance than M, stakes a larger share of the balance, and goes bust more often.
- Risk score: both W and A above M (tests 1 and 2 confirmed). A at or above copy H.
- Chasing is not rewarded, so we expect the loss effect on raising for W and A within 5 points of M (tests 3 and 4 **not** confirmed). If they are confirmed, chasing emerged from the reward shape alone: the most important possible result here.

## Reading rule

- An arm is called **addiction-like** only if, against M, it shows at least three of: more spins per session, more busts, higher stake share, a larger loss effect on raising, a higher risk score, with the odds still shown at every decision.
- This is one model family, one game and two seeds per arm. A positive result shows a reward shape **can** produce the pattern, not that any deployed model has it.
- Results go into the paper only as a separate, clearly labeled section ("reward shaped").
