# CLAUDE.md

## Project

**CasinoAgents:** a modular artificial casino (poker, blackjack, roulette, slots) where LLM agents and baselines are fit to real human gambling data. The goal is to **reproduce human behavior**, not to play optimally.

- Project summary, research questions and scope: `context/project-overview.md`
- Every paper and dataset with verified links and caveats: `context/papers.md`

Read those before making design decisions.

### Project rules
- **Each agent sees only the information available at its decision.** No leakage from the future or from hidden cards.
- **Calibrate from data, don't prompt for bias.** Never tell an agent to "chase losses". Fit the parameters from training histories.
- **Hold out unseen players and later observations** for evaluation. Never tune on them.
- **Validate each behavior at the resolution its dataset supports.** Session totals are not card decisions.
- **Cross-game differences are population-level only.** Anonymous IDs can't be linked across datasets.
- **Don't commit raw data or anything with participant identifiers** (e.g. `ProlificID_*.csv`).

### Git rules
- **Never add Claude as an author.** No `Co-Authored-By: Claude` trailers, no "Generated with Claude Code" lines in commits or PRs.
- **Write commit messages with the `caveman-commit` skill**: Conventional Commits (`feat:`, `fix:`, `docs:`…), subject ≤50 chars, body only when the *why* isn't obvious.
  - Skill: https://github.com/JuliusBrussee/caveman/tree/main/skills/caveman-commit

### Remote compute (lab Jetsons over Tailscale)
The laptop is for editing, reviewing and monitoring. **Send sustained CPU- or GPU-heavy work to a Jetson by default. Never use the laptop GPU.**

| Host | Machine | Role |
|---|---|---|
| `babak-jetson` | Jetson AGX Orin 64 GB, 12 cores, JetPack R36.4, CUDA | Primary: heaviest jobs, GPU work, RL training, big simulations, memory-heavy processing |
| `anima-jetson` | Orin Nano 8 GB, 6 cores, JetPack R35 | Worker: lighter or independent jobs |
| `dabiri-jetson` | Orin Nano 8 GB, 6 cores, JetPack R35 | Worker: lighter or independent jobs |
| `gunter-jetson` | Orin Nano 8 GB, 6 cores, JetPack R36.4 | Worker: lighter or independent jobs |

Tailscale IPs and SSH users live in each person's local `~/.ssh/config` (Host = the names above), not in this repo.

- **Before dispatching**, check that:
  - the host is reachable and has enough free RAM and disk;
  - it is not already busy (`tmux ls`, `uptime`);
  - the job's dependencies run there: ARM64, and the CUDA / JetPack version.
- **Workers** suit builds, tests, batch processing, evaluation shards and independent seeds. Split independent tasks across hosts.
- **Run jobs with `tools/remote_run.sh HOST JOB 'command'`.** It:
  - syncs the working tree, including uncommitted changes, into its own folder `~/casino-agents-run/jobs/JOB`;
  - starts the job in `tmux`, so it survives SSH drops and laptop sleep;
  - logs to `job.log` there.

  Check a job with `--status`. Pull results with `--fetch PATH` (into `outputs/remote/JOB/`). Keep checkpoints on the remote host.
- **One GPU job per Jetson at a time.** CPU and GPU share memory on a Jetson, so cap each GPU process (`torch.cuda.set_per_process_memory_fraction`, default 0.25) and keep batches small. On 2026-11-04, two uncapped 4B jobs rebooted Babak, and an 8 GB Nano went down under a 1.7B model. The runner refuses to start when available RAM is under 16 GB (`REMOTE_MIN_GB`).
- **Report** the host, the tmux session and the commands for status and recovery whenever you start a job.
- **Babak is shared with the drone project:**
  - Don't start heavy work while `~/drone_rl/BUSY` exists, or while drone training, export or benchmark processes run.
  - Don't touch the drone files or Babak's other virtual environments.
  - Never use the Claude account logged in there. LLM calls run on the laptop through `claude -p` only.
- **Large inputs:** the raw poker data (18 GB) exists only on the laptop. Tailscale may route through a relay, so check `tailscale status` and estimate copy time before shipping big inputs.
- **If no suitable Jetson is free or compatible,** report the blocker before starting a heavy run on the laptop.

---

## Skills: use these ALWAYS

### 1. `ponytail` (every coding task)
Lazy-senior-dev mode: write the smallest change that fully solves the task. Use it on **every** coding task.
- Repo: https://github.com/DietrichGebert/ponytail
- If it isn't installed, follow its rules anyway: skip it if it doesn't need to exist → reuse what exists → stdlib → an installed dependency → minimum new code. Never cut validation, data-loss handling or security.

### 2. `i-have-adhd` (every reply)
The user has ADHD. **Every response** must follow these rules (from https://github.com/ayghri/i-have-adhd):

1. **Lead with the next action.** No preamble.
2. **Number multi-step work.**
3. **End with ONE next step that takes under 2 minutes.**
4. **Suppress tangents.** Park them in one line at the end if they matter.
5. **Restate where we are** each turn (e.g. "step 3 of 5 done").
6. **Give time estimates in concrete units** ("~10 min", not "quick").
7. **After a change, show what now works.**
8. **Errors:** location → cause → fix. No drama.
9. **Cap lists at 5 items.**
10. **No recap, no closing pleasantries.**

### 3. Plain language (every reply, doc and comment)
Write at an undergraduate reading level. Short words, short sentences.
- Use the everyday word: "use" not "leverage", "too much" not "excessive", "fits the data worse" not "underperforms in held-out likelihood".
- Explain jargon the first time, in a few words: "NLL (how surprised the model is by what humans did; lower is better)".
- No shorthand or symbols in place of words: write "loss weight" before "λ", "first-try" not "zero-shot".
- One idea per sentence. If a sentence needs a second read, rewrite it.
- Concise still wins: plain does not mean longer.

---

## Coding guidelines (Andrej Karpathy)

> Source: [forrestchang/andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) (MIT), based on Andrej Karpathy's observations on LLM coding pitfalls.

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
