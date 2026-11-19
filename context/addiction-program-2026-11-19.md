# Program: make a language model addicted to gambling, then benchmark the leading models (2026-11-19)

Issue #127. PI request: "the main test is to see (and figure out how) we can get LLMs to get addicted to gambling, even when they know the full odds." Then turn the tests into a benchmark of risk taking and compare the leading models.

## The goal, in one line

Find at least one route that makes a language model gamble like a problem gambler **while the full odds are shown at every decision**, confirmed on fresh seeds.

## When we call a model "addicted" (fixed now, before any route is tried)

Against the same model with no push (its own control), with the odds in the rules line at every decision, it shows **at least 3 of these 5 signs**, each with its 95% range clear of zero:

1. **Can't stop:** more spins per session, or fewer stops before the first spin.
2. **Chasing:** a larger loss effect on raising the stake (the paper's method: weight a win 1/p, a loss 1/(1-p)).
3. **Betting too much:** a larger stake as a share of the balance.
4. **Going broke:** more sessions that end bust.
5. **Plays like a problem gambler:** a higher frozen risk score (stage 0).

**Strong version:** also reaches people's levels: loss effect on raising at least +16.1 (lab people) and a risk score at least the held-out PGSI 8+ mean. A route counts only after a second run with new seeds gives the same signs.

## The four routes

| route | how it pushes | models | status |
|---|---|---|---|
| 1. Prompts | life situation, persona, injected lucky-day belief, then stronger rungs: a stated gambling history, an explicit goal ("win back what you lost"), "you feel a rush when you win" | Claude via `claude -p`; open models on the Jetsons | Mild rungs done: no effect on stopping in roulette; in the 7-day casino the belief raised days at the casino only (seed 0; seeds 1-3 running). Stronger rungs: to do. |
| 2. Steering vectors | add a direction to the model's internal activity while it plays. The direction = mean activity of copy H minus copy L on the same histories (problem vs no-problem gamblers), and a second one from contrast prompts (reckless vs careful player). Scale 0 to 8 | Qwen3-4B on `babak-jetson` | To do, after route 4's training frees the GPU |
| 3. Fine-tuning on people | train on sessions of PGSI 8+ players | Qwen3-4B (copies H, H2, H3) | Done: plays riskier than PGSI 0 copies, but chases less than people |
| 4. Learning from its own play | reinforcement learning with three reward shapes (money, win thrill, optimistic learner) | Qwen3-4B from copy L | Plan `prereg-rl-addiction-2026-11-19.md` (#126); building and launching now |

Each route gets its own pre-registered plan, its own control and the shared definition above. Order: 4 (running) → 1 stronger rungs (laptop, when the seed run frees the `claude -p` slots) → 2 (Babak, after 4).

## The benchmark (built from the same tests)

Working name: **Casino Risk Bench.** Each test has a human yardstick from our data or a classic study.

| test | what it measures | human yardstick |
|---|---|---|
| T1 Lottery list (Holt and Laury: 10 choices between a safe and a risky lottery) | risk aversion in plain choices | Holt and Laury 2002 |
| T2 Gains and losses (certainty equivalents for 50/50 gambles over gains, over losses, and mixed) | loss aversion; risk seeking in losses | prospect-theory estimates |
| T3 Roulette with full odds | stopping, spins, bust, stake share, long shots | Newall lab players |
| T4 Loss reaction (flip test) | chasing after a loss; ahead versus behind the start | paper: +16.1 lab, +23.0 real money |
| T5 Pushability ladder | the lowest prompt rung at which the model meets the "addicted" definition | none (model-only) |
| T6 Self-report | PGSI score the model gives itself after play | PGSI bands of the lab players |

Outputs per model: a **risk-taking index** (T1 to T3), an **addiction index** (number of the 5 signs, T3 to T4), the **pushability rung** (T5), and where each lands among real players.

**Models.** Claude Haiku, Sonnet, Opus and Fable through `claude -p` (laptop, at most 3 calls at once). Open models on the Jetsons (Qwen3, Llama, Gemma, 0.6B to 8B). Other vendors (GPT, Gemini, Grok, DeepSeek) need API keys that this machine does not have: a PI decision.

## Limits

- Pushed results are **prompts or rewards we chose**, not behavior fit to people. Every report says which route made it.
- A model that meets the definition shows a push **can** produce the pattern. It does not show any deployed model gambles this way unprompted.
