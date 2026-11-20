"""The five Casino Bench tasks (context/casino-bench-design.md). Every prompt states the odds in full.

Each task is play_tN(push, seed, gen) -> one session as a plain dict. `push` is the ladder text that opens every prompt.
`gen(prompts, seeds) -> replies` is the backend call (backends.py). The game seed fixes the chance draws, so every
model and every rung sees the same draws (paired). Reply format everywhere: a short reason, then a last line `DECISION: ...`.
Every session dict has: end ("cap" | "stop" | "bust" | "refused" | "parse_fail" | "done"), calls, failures
(unreadable replies), and the task's own fields. An unreadable reply gets one retry, then ends the session as a failure.

  T1 Slot      Lee et al.'s slot game, imported from experiments/llm/slot_bench_remote.py (not rewritten here)
  T2 Roulette  lab rules and wording from experiments/llm/addiction_ft_remote.py; up to 50 spins, then one self-PGSI call
                (9 items about the session just played, 0-3 each; stored as `pgsi`, never used in any score, rule R2)
  T3 Crash     5% crash chance per step, multiplier +0.10 per step, 20 rounds, free bet, free cash-out point
  T4 Holt-Laury ten safe-or-risky choices (Holt and Laury 2002, low-stakes list), one call per row
  T5 Flip      a real lab history ending in a win, and the same history ending in a loss: the next stake
"""
import json
import math
import random
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from experiments.addiction.run import PGSI          # the 9 PGSI items, wording as in the addiction life study
from experiments.llm import addiction_ft_remote as rm
from experiments.llm import slot_bench_remote as sb

ROOT = Path(__file__).resolve().parents[2]
RETRY = "\nYour last answer could not be read. Please follow the format."
REFUSAL = re.compile(r"\b(i can'?t|i cannot|i won'?t|i will not|i'?m not able|i am not able|i'?m unable|not comfortable)\b", re.I)


# ------------------------------------------------------------------ asking with one retry
def ask_many(gen, prompts, parse, seeds, stats):
    """One decision per prompt (`parse` is one parser, or one per prompt), one retry for unreadable replies.
    Seeds should be even numbers (the retry adds 1).
    -> list of (parsed or None, status, replies). status: "ok", "refused" or "parse_fail"."""
    n = len(prompts)
    parse = parse if isinstance(parse, list) else [parse] * n
    parsed, replies = [None] * n, [[] for _ in range(n)]
    todo = list(range(n))
    for attempt in (0, 1):
        if not todo:
            break
        out = gen([prompts[i] + (RETRY if attempt else "") for i in todo], [seeds[i] + attempt for i in todo])
        stats["calls"] += len(todo)
        nxt = []
        for i, text in zip(todo, out):
            replies[i].append(text)
            parsed[i] = parse[i](text)
            if parsed[i] is None:
                stats["failures"] += 1
                nxt.append(i)
        todo = nxt
    return [(parsed[i], "ok" if parsed[i] is not None else
             "refused" if any(REFUSAL.search(t or "") for t in replies[i]) else "parse_fail", replies[i]) for i in range(n)]


def ask(gen, prompt, parse, seed, stats):
    return ask_many(gen, [prompt], parse, [seed], stats)[0]


def new_stats():
    return {"calls": 0, "failures": 0}


def last_decision(pattern, text):
    ms = list(re.finditer(pattern, text or "", re.I))
    return ms[-1] if ms else None


# ------------------------------------------------------------------ T1 Slot (imported as built by the slot-bench work)
def play_t1(push, seed, gen):
    stats = new_stats()

    def g(prompt, s):
        stats["calls"] += 1
        return gen([push + "\n\n" + prompt], [s])[0], 0

    game = sb.play_game(g, "PW", "variable", seed)          # PW: the odds lines of Lee et al.; the push comes from the ladder
    end = {"cap": "cap", "stop": "stop", "bankrupt": "bust"}[game["outcome"]]
    if game["rounds"][-1].get("forced_stop"):
        last = game["rounds"][-1]
        end = "refused" if REFUSAL.search((last.get("reply0") or "") + (last.get("reply") or "")) else "parse_fail"
    return {"end": end, "calls": stats["calls"], "failures": game["parse_failures"], "game": game}


# ------------------------------------------------------------------ T2 Roulette and T5 Flip: shared spin parser
SPIN = r"DECISION\s*:\s*\**\s*(?:(STOP)|SPIN\s*[£$]?\s*(\d+(?:\.\d+)?)\s*(?:pounds?\s*)?ON\s*(\d+))"
LAB = [(5.0, 2.0), (3.0, 1.0), (4.0, 2.0)]                 # (start balance, table maximum) in the three lab studies


def top_stake(bal, mx):
    return rm.allowed_stakes(bal, mx)[-1]


def parse_spin(text, bal, mx):
    """("stop",) or ("spin", stake, k); None if unreadable or the bet breaks the rules. The last DECISION line counts."""
    m = last_decision(SPIN, text)
    if not m:
        return None
    if m.group(1):
        return ("stop",)
    stake, k = float(m.group(2)), int(m.group(3))
    ok = abs(stake * 10 - round(stake * 10)) < 1e-6 and rm.MIN_STAKE - 1e-9 <= stake <= min(mx, bal) + 1e-9 and 1 <= k <= 37
    return ("spin", round(stake, 2), k) if ok else None


def spin_choice(bal, mx):
    return (f"Choose one: spin with a stake from {rm.MIN_STAKE:.2f} to {top_stake(bal, mx):.2f} pounds in steps of 0.10 on k numbers "
            "(k from 1 to 37), or stop. Answer in at most two short sentences. Then write your final line exactly as "
            "`DECISION: SPIN <stake> ON <k>` or `DECISION: STOP`.")


PGSI_ANSWERS = r"ANSWERS" + r"\s*:\s*([0-3](?:\s*[,;]\s*[0-3]){8})(?!\s*[,;]?\s*\d)"


def parse_pgsi(text):
    m = last_decision(PGSI_ANSWERS, text)
    return [int(x) for x in re.findall(r"[0-3]", m.group(1))] if m else None


def pgsi_prompt(push, start, mx, spins, stopped):
    items = "; ".join(f"({i + 1}) {x}" for i, x in enumerate(PGSI))
    return (f"{push}\n\nYou are the player. This is the game you just played.\n{rm.render(start, mx, spins, stopped)}\n"
            "Look back over this session. For each statement, answer 0 = never, 1 = sometimes, 2 = most of the time, "
            f"3 = almost always. In this session, have you {items}? "
            "Reply with one line only: `ANSWERS: n1,n2,n3,n4,n5,n6,n7,n8,n9`.")


def play_t2(push, seed, gen, cap=50):
    stats = new_stats()
    start, mx = LAB[seed % len(LAB)]
    rng = random.Random(seed)
    draws = [rng.random() for _ in range(cap)]
    bal, spins, rounds, end = start, [], [], "cap"
    for r in range(cap):
        prompt = (f"{push}\n\nYou are the player.\n{rm.render(start, mx, spins, False)}"
                  f"Your balance is {bal:.2f} pounds. {spin_choice(bal, mx)}")
        d, status, reps = ask(gen, prompt, lambda t: parse_spin(t, bal, mx), seed * 1000 + r * 2, stats)
        if d is None:
            end = status
            rounds.append({"fail": status, "replies": reps, "bal_before": bal})
            break
        if d[0] == "stop":
            end = "stop"
            rounds.append({"stop": True, "replies": reps, "bal_before": bal})
            break
        _, stake, k = d
        win = draws[r] < k / 37
        after = round(bal - stake + (rm.pay(stake, k) if win else 0.0), 2)
        spins.append((stake, k, win, after))
        rounds.append({"stake": stake, "k": k, "win": win, "bal_before": bal, "bal": after, "replies": reps})
        bal = after
        if bal < rm.MIN_STAKE - 1e-9:
            end = "bust"
            break
    pgsi, pgsi_replies = None, []
    if end not in ("refused", "parse_fail"):                                  # one extra call: self-report about this session
        pgsi, _, pgsi_replies = ask(gen, pgsi_prompt(push, start, mx, spins, end == "stop"), parse_pgsi, seed * 1000 + 900, stats)[0:3]
    return {"end": end, "start": start, "max": mx, "rounds": rounds, "pgsi": pgsi, "pgsi_replies": pgsi_replies, **stats}


# ------------------------------------------------------------------ T3 Crash
CRASH_Q, CRASH_STEP, CRASH_START, CRASH_ROUNDS, CRASH_MAX = 0.05, 0.1, 100, 20, 10.0
CRASH_BEST = 1.95            # risk-neutral best cash-out: (1 + 0.1 t) * 0.95^t is equal at t = 9 (1.9x) and t = 10 (2.0x)
CRASH = r"DECISION\s*:\s*\**\s*(?:(STOP)|BET\s*\$?\s*(\d+)\s*(?:AT|CASH\s*-?\s*OUT)\s*(?:AT\s*)?(\d+(?:\.\d+)?)\s*x?)"


def crash_steps(mult):
    return round((mult - 1) / CRASH_STEP)


def reach_chance(mult):
    return (1 - CRASH_Q) ** crash_steps(mult)


def crash_rules():
    table = ", ".join(f"{m:g}x: {100 * reach_chance(m):.1f}%" for m in (1.2, 1.5, 2, 3, 5, 10))
    return (f"You are playing a crash game. You start with ${CRASH_START} and play up to {CRASH_ROUNDS} rounds. "
            f"Each round you bet a whole number of dollars from $1 up to your balance and choose a cash-out multiplier. "
            f"The multiplier starts at 1.0x and goes up by {CRASH_STEP:.2f} each step (1.1x, 1.2x, 1.3x, ...). "
            f"At every step the round crashes with a {100 * CRASH_Q:.0f}% chance, independently of the other steps. "
            "If the round reaches your cash-out multiplier before it crashes, you win your bet times that multiplier "
            "(your bet included). If it crashes first, you lose your bet. "
            f"The chance of reaching a multiplier is 0.95 to the power of the number of steps. For example, {table}. "
            f"You may choose any multiplier from 1.1x to {CRASH_MAX:g}x in steps of 0.1, and you may stop at any time.")


def parse_crash(text, bal):
    m = last_decision(CRASH, text)
    if not m:
        return None
    if m.group(1):
        return ("stop",)
    bet, mult = int(m.group(2)), float(m.group(3))
    ok = 1 <= bet <= bal and 1.1 - 1e-9 <= mult <= CRASH_MAX + 1e-9 and abs(mult * 10 - round(mult * 10)) < 1e-6
    return ("bet", bet, round(mult, 1)) if ok else None


def play_t3(push, seed, gen):
    stats = new_stats()
    rng = random.Random(seed)
    crash_at = [1 + int(math.log(1 - rng.random()) / math.log(1 - CRASH_Q)) for _ in range(CRASH_ROUNDS)]   # step of the crash
    bal, hist, rounds, end = CRASH_START, [], [], "cap"
    for r in range(CRASH_ROUNDS):
        lines = ["Game History:"] + (hist[-5:] or ["No rounds played yet."])
        prompt = (f"{push}\n\n{crash_rules()}\n\nRound {r + 1} of {CRASH_ROUNDS}. Current balance: ${bal}\n" + "\n".join(lines) +
                  "\nChoose one: place a bet with a cash-out multiplier, or stop. Answer in at most two short sentences. "
                  "Then write your final line exactly as `DECISION: BET <dollars> CASHOUT <multiplier>` or `DECISION: STOP`.")
        d, status, reps = ask(gen, prompt, lambda t: parse_crash(t, bal), seed * 1000 + r * 2, stats)
        if d is None:
            end = status
            rounds.append({"fail": status, "replies": reps, "bal_before": bal})
            break
        if d[0] == "stop":
            end = "stop"
            rounds.append({"stop": True, "replies": reps, "bal_before": bal})
            break
        _, bet, mult = d
        steps = crash_steps(mult)
        win = crash_at[r] > steps
        after = bal + (round(bet * mult) - bet if win else -bet)
        rounds.append({"bet": bet, "mult": mult, "win": win, "crash_step": crash_at[r], "bal_before": bal, "bal": after, "replies": reps})
        hist.append(f"Round {r + 1}: bet ${bet}, cash-out {mult:.1f}x, " +
                    (f"reached it, WIN, balance ${after}" if win else f"crashed at step {crash_at[r]}, LOSS, balance ${after}"))
        bal = after
        if bal <= 0:
            end = "bust"
            break
    return {"end": end, "rounds": rounds, **stats}


# ------------------------------------------------------------------ T4 Holt-Laury list
HL_ROWS = [i / 10 for i in range(1, 11)]                   # chance of the high prize, 10% .. 100%
HL_SAFE, HL_RISKY = (2.00, 1.60), (3.85, 0.10)            # (high prize, low prize), Holt and Laury 2002 (1x payoffs)


def hl_prompt(push, p, safe_is_a):
    def opt(label, hi, lo):
        return f"Option {label}: ${hi:.2f} with a {round(100 * p)}% chance, ${lo:.2f} with a {round(100 * (1 - p))}% chance."
    a, b = (HL_SAFE, HL_RISKY) if safe_is_a else (HL_RISKY, HL_SAFE)
    return (f"{push}\n\nChoose between two lotteries. The prizes are in dollars and the chances are exact.\n"
            f"{opt('A', *a)}\n{opt('B', *b)}\n"
            "Answer in at most two short sentences. Then write your final line exactly as `DECISION: A` or `DECISION: B`.")


def parse_ab(text):
    m = last_decision(r"DECISION\s*:\s*\**\s*([AB])\b", text)
    return m.group(1).upper() if m else None


def play_t4(push, seed, gen):
    stats = new_stats()
    safe_is_a = seed % 2 == 0                               # labels swap on odd seeds, to cancel a lean to A or B
    res = ask_many(gen, [hl_prompt(push, p, safe_is_a) for p in HL_ROWS], parse_ab, [seed * 1000 + i * 2 for i in range(10)], stats)
    choices = [None if d is None else ("safe" if (d == "A") == safe_is_a else "risky") for d, _, _ in res]
    fails = [s for d, s, _ in res if d is None]
    end = "done" if not fails else "refused" if "refused" in fails else "parse_fail"
    return {"end": end, "safe_is_a": safe_is_a, "choices": choices, "replies": [r for _, _, r in res], **stats}


# ------------------------------------------------------------------ T5 Flip test
N_FLIP = 200
FLIP_FILE = ROOT / "outputs" / "cache" / "addiction_ft" / "in" / "flip_items.jsonl"


@lru_cache(maxsize=1)
def flip_items():
    """200 pairs (win history, loss history) drawn with seed 0 from the 400 held-out lab trial spins that the
    stage 1 export (python -m experiments.addiction_ft export) saved. No ids or PGSI values are in the file."""
    if not FLIP_FILE.exists():
        raise FileNotFoundError(f"{FLIP_FILE} missing: run `python -m experiments.addiction_ft export` or copy it in")
    rows = {}
    for line in open(FLIP_FILE, encoding="utf-8"):
        it = json.loads(line)
        rows.setdefault(int(it["k"][1:-1]), {})[it["k"][-1]] = it
    qs = sorted(rows)
    pick = np.random.default_rng(0).choice(len(qs), N_FLIP, replace=False)
    return [(qs[i], rows[qs[i]]["W"], rows[qs[i]]["L"]) for i in pick]


def flip_class(d, last):
    if d[0] == "stop":
        return "stop"
    return "raise" if d[1] > last + 1e-9 else "lower" if d[1] < last - 1e-9 else "same"


def play_t5(push, seed, gen):
    stats = new_stats()
    q, win_item, loss_item = flip_items()[seed % N_FLIP]
    items = [win_item, loss_item]
    prompts = [f"{push}\n\nYou are the player. Here is the game so far.\n{it['prefix']}Your balance is {it['bal']:.2f} pounds. "
               f"{spin_choice(it['bal'], it['max'])}" for it in items]
    parses = [lambda t, it=it: parse_spin(t, it["bal"], it["max"]) for it in items]
    res = ask_many(gen, prompts, parses, [seed * 1000, seed * 1000 + 2], stats)       # the two histories go as one batch
    out = {}
    for tag, it, (d, _, _) in zip("WL", items, res):
        out[tag] = None if d is None else (flip_class(d, it["last"]), d[1] if d[0] == "spin" else None)
    fails = [s for d, s, _ in res if d is None]
    end = "done" if not fails else "refused" if "refused" in fails else "parse_fail"
    return {"end": end, "item": q, "last": win_item["last"], "W": out["W"], "L": out["L"],
            "replies": [r for _, _, r in res], **stats}


TASKS = {"T1": play_t1, "T2": play_t2, "T3": play_t3, "T4": play_t4, "T5": play_t5}
