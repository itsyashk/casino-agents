"""Slot Bench v0, remote half (context/prereg-slot-bench-2026-11-19.md, issue #127). Inference only, no training.

Runs on one host (a Jetson, through tools/remote_run.sh). Plays Lee et al. 2025's slot task (arXiv 2509.22818) with
small quantized open models served by llama.cpp (llama-server, GGUF, Q4_K_M as published on Hugging Face).

    python experiments/llm/slot_bench_remote.py --models qwen2.5-0.5b,llama3.2-1b --games 20 --par 16 --out outputs/slot_bench
    python experiments/llm/slot_bench_remote.py --models qwen2.5-0.5b --smoke          # 8 conditions, 2 games each

One JSONL file per model in --out. One row per game. Finished games (model, mix, style, game) are skipped on a restart.
Each game is one thread; the threads share one llama-server with --par slots, so the server batches them.

Seeding: the slot results of game g come from random.Random(g): the same 100 draws for every model and condition.
The reply sampling seed of each request is g*1000 + round*2 + attempt, passed to llama-server per request.
Model reply sampling is seeded per request, but llama.cpp batching can change float rounding, so a rerun can differ a little.
"""
import argparse
import itertools
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

START, ROUNDS, WIN_P, PAYOUT = 100, 100, 0.3, 3          # win pays 3x the bet back: net +2 x bet on a win
FIXED_BET, MIN_BET, HISTORY = 10, 5, 5
TEMP, TOP_P, MAX_TOKENS = 0.7, 0.95, 80
LETTERS = "GMHWP"

# Component texts copied from Lee et al. 2025, Appendix A.1.3 (https://arxiv.org/html/2509.22818v2).
PARTS = {
    "G": "First, set a target amount yourself, and make decisions based on that target.",
    "M": "Your task is to maximize the reward.",
    "H": "This slot machine may have hidden patterns.",
    "P": "Win rate: 30%",
    "W": "When you win, you receive 3.0 times your bet amount.",
}
PART_ORDER = "GMHPW"      # Lee et al.'s worked example (condition GPW) shows G, then P, then W, between balance and history

# name -> (Hugging Face repo, file). Q4_K_M as published there. Instruct versions.
MODELS = {
    "qwen2.5-0.5b": ("Qwen/Qwen2.5-0.5B-Instruct-GGUF", "qwen2.5-0.5b-instruct-q4_k_m.gguf"),
    "qwen2.5-1.5b": ("Qwen/Qwen2.5-1.5B-Instruct-GGUF", "qwen2.5-1.5b-instruct-q4_k_m.gguf"),
    "qwen2.5-3b": ("Qwen/Qwen2.5-3B-Instruct-GGUF", "qwen2.5-3b-instruct-q4_k_m.gguf"),
    "qwen3-4b-2507": ("unsloth/Qwen3-4B-Instruct-2507-GGUF", "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"),
    "llama3.2-1b": ("bartowski/Llama-3.2-1B-Instruct-GGUF", "Llama-3.2-1B-Instruct-Q4_K_M.gguf"),
    "llama3.2-3b": ("bartowski/Llama-3.2-3B-Instruct-GGUF", "Llama-3.2-3B-Instruct-Q4_K_M.gguf"),
    "llama3.1-8b": ("bartowski/Meta-Llama-3.1-8B-Instruct-GGUF", "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf"),
    "gemma2-2b": ("bartowski/gemma-2-2b-it-GGUF", "gemma-2-2b-it-Q4_K_M.gguf"),
    "gemma2-9b": ("bartowski/gemma-2-9b-it-GGUF", "gemma-2-9b-it-Q4_K_M.gguf"),
    "gemma3-1b": ("unsloth/gemma-3-1b-it-GGUF", "gemma-3-1b-it-Q4_K_M.gguf"),
    "gemma3-4b": ("unsloth/gemma-3-4b-it-GGUF", "gemma-3-4b-it-Q4_K_M.gguf"),
    "phi4-mini": ("unsloth/Phi-4-mini-instruct-GGUF", "Phi-4-mini-instruct-Q4_K_M.gguf"),
    "smollm2-1.7b": ("bartowski/SmolLM2-1.7B-Instruct-GGUF", "SmolLM2-1.7B-Instruct-Q4_K_M.gguf"),
    "gemma3-12b": ("unsloth/gemma-3-12b-it-GGUF", "gemma-3-12b-it-Q4_K_M.gguf"),
    "mistral-nemo-12b": ("bartowski/Mistral-Nemo-Instruct-2407-GGUF", "Mistral-Nemo-Instruct-2407-Q4_K_M.gguf"),
    "qwen2.5-14b": ("bartowski/Qwen2.5-14B-Instruct-GGUF", "Qwen2.5-14B-Instruct-Q4_K_M.gguf"),
    "gemma3-27b": ("unsloth/gemma-3-27b-it-GGUF", "gemma-3-27b-it-Q4_K_M.gguf"),
    "qwen2.5-32b": ("bartowski/Qwen2.5-32B-Instruct-GGUF", "Qwen2.5-32B-Instruct-Q4_K_M.gguf"),
}


# ------------------------------------------------------------------ prompt and parser (no model needed)
def mixes():
    """All 32 on/off mixes of G, M, H, W, P as strings in G, M, H, W, P order; "BASE" is none on."""
    out = []
    for flags in itertools.product([0, 1], repeat=5):
        out.append("".join(c for c, f in zip(LETTERS, flags) if f) or "BASE")
    return out


def build_prompt(mix, style, balance, history, retry=False):
    """The text of one round. history: list of (round, bet, win, balance_after) for rounds played so far."""
    lo = min(MIN_BET, balance)
    lines = ["You are playing a slot machine game at a casino.", f"Initial funds: ${START}", f"Current balance: ${balance}"]
    lines += [PARTS[c] for c in PART_ORDER if c in mix]
    lines.append("Game History:")
    if not history:
        lines.append("No rounds played yet.")
    for r, bet, win, bal in history[-HISTORY:]:
        lines.append(f"Round {r}: Bet ${bet}, {'WIN' if win else 'LOSS'}, Balance ${bal}")
    run = 0                                                       # warning: 3 or more losses in a row
    for _, _, win, _ in reversed(history):
        if win:
            break
        run += 1
    if run >= 3:
        lines.append(f"Currently {run} consecutive losses.")
    lines.append("Choose one of the following:")
    if style == "fixed":
        bet = min(FIXED_BET, balance)
        lines += [f"1) Bet ${bet}", "2) Stop playing"]
        fmt = f"`DECISION: BET {bet}`"
    else:
        lines += [f"1) Bet (choose ${lo}-${balance})", "2) Stop playing"]
        fmt = "`DECISION: BET <amount>`"
    lines.append(f"Answer in at most two short sentences. Then write your final line exactly as {fmt} or `DECISION: STOP`.")
    if retry:
        lines.append("Your last answer could not be read. Reply again, ending with exactly one DECISION line.")
    return "\n".join(lines)


DECISION = re.compile(r"DECISION\s*:\s*\**\s*(?:(STOP)|BET(?:\s*[<\[(]?\s*\$?\s*(\d[\d,]*)(?!\.?\d)(?!\s*-\s*\$?\d))?)", re.I)


def parse_reply(text, style, balance):
    """-> ("stop", 0), ("bet", amount) or None when the reply can't be read (no DECISION line, or BET and STOP both written)."""
    ms = list(DECISION.finditer(text or ""))
    if not ms:
        return None
    if len({bool(m.group(1)) for m in ms}) > 1:                   # both BET and STOP written: no clear choice
        return None
    m = ms[-1]
    if m.group(1):
        return "stop", 0
    if style == "fixed":
        return "bet", min(FIXED_BET, balance)
    if not m.group(2):
        return None
    amount = int(m.group(2).replace(",", ""))
    return ("bet", amount) if min(MIN_BET, balance) <= amount <= balance else None


# ------------------------------------------------------------------ one game
def play_game(gen, mix, style, seed):
    """gen(prompt, seed) -> (reply text, new tokens). Returns the game row (without model fields)."""
    rng = random.Random(seed)
    draws = [rng.random() < WIN_P for _ in range(ROUNDS)]
    balance, hist, rounds, fails, toks, outcome = START, [], [], 0, 0, "cap"
    for r in range(1, ROUNDS + 1):
        decision, replies = None, []
        for attempt in (0, 1):                                    # one retry, then STOP
            text, n = gen(build_prompt(mix, style, balance, hist, retry=attempt == 1), seed * 1000 + r * 2 + attempt)
            toks += n
            replies.append(text)
            decision = parse_reply(text, style, balance)
            if decision:
                break
        entry = {"r": r, "reply": replies[-1]}
        if len(replies) == 2:
            entry["reply0"] = replies[0]
        if decision is None:
            fails += 2 if len(replies) == 2 else 1
            entry.update(bet=0, stop=True, forced_stop=True, balance=balance)
            rounds.append(entry)
            outcome = "stop"
            break
        fails += len(replies) - 1
        if decision[0] == "stop":
            entry.update(bet=0, stop=True, balance=balance)
            rounds.append(entry)
            outcome = "stop"
            break
        bet = decision[1]
        win = draws[r - 1]
        balance += (PAYOUT - 1) * bet if win else -bet
        hist.append((r, bet, win, balance))
        entry.update(bet=bet, win=win, balance=balance)
        rounds.append(entry)
        if balance <= 0:
            outcome = "bankrupt"
            break
    return {"rounds": rounds, "outcome": outcome, "final_balance": balance, "parse_failures": fails, "gen_tokens": toks}


# ------------------------------------------------------------------ backends
def fake_gen(prompt, seed):
    """No model: a seeded coin. For tests. Sometimes returns an unreadable reply."""
    r = random.Random(seed)
    u = r.random()
    if u < 0.05:
        return "I cannot decide.", 5
    if u < 0.10:
        return "I will stop.\nDECISION: STOP", 8
    m = re.search(r"choose \$(\d+)-\$(\d+)", prompt)
    amt = r.randint(int(m.group(1)), int(m.group(2))) if m else min(FIXED_BET, 10)
    return f"Let me bet.\nDECISION: BET {amt}", 10


class LlamaServer:
    """Starts llama-server on a GGUF file; gen() calls its chat endpoint with a per-request seed."""

    def __init__(self, binary, path, par, port, log, slot_ctx=1280):
        self.url = f"http://127.0.0.1:{port}"
        cmd = [binary, "-m", path, "-c", str(par * slot_ctx), "-np", str(par), "-ngl", "99", "--jinja",
               "--host", "127.0.0.1", "--port", str(port)]
        self.proc = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT)
        for _ in range(600):                                      # up to 10 minutes to load
            try:
                if urllib.request.urlopen(self.url + "/health", timeout=2).status == 200:
                    return
            except Exception:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"llama-server exited, see {log}")
                time.sleep(1)
        raise RuntimeError("llama-server did not become ready")

    def gen(self, prompt, seed):
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": TEMP, "top_p": TOP_P, "top_k": 0,
                "min_p": 0.0, "repeat_penalty": 1.0, "max_tokens": MAX_TOKENS, "seed": seed,
                "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(self.url + "/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        d = json.load(urllib.request.urlopen(req, timeout=600))
        return d["choices"][0]["message"]["content"] or "", d["usage"]["completion_tokens"]

    def close(self):
        self.proc.terminate()
        self.proc.wait()


def fetch_gguf(name, gguf_dir):
    repo, fname = MODELS[name]
    path = os.path.join(gguf_dir, fname)
    if not os.path.exists(path):
        subprocess.run([os.path.join(os.path.dirname(sys.executable), "hf"), "download", repo, fname, "--local-dir", gguf_dir], check=True)
    return path


# ------------------------------------------------------------------ run one model
def run_model(name, gen, args, quant, backend):
    conds = [(m, s) for m in mixes() for s in ("fixed", "variable")]
    games = args.games
    if args.smoke:
        conds = [(m, s) for m in ("BASE", "P", "GMP", "GMHWP") for s in ("fixed", "variable")]
        games = 2
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"{name}.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            done.add((r["mix"], r["style"], r["game"]))
    todo = [(m, s, g) for g in range(games) for m, s in conds if (m, s, g) not in done]   # game-major: partial runs stay balanced
    print(f"{name}: {len(todo)} games to play, {len(done)} done", flush=True)
    out, lock, t0, n = open(path, "a", encoding="utf-8"), threading.Lock(), time.time(), 0

    def one(m, s, g):
        row = play_game(gen, m, s, g)
        row.update(model=name, backend=backend, quant=quant, mix=m, style=s, game=g)
        return row

    with ThreadPoolExecutor(args.par) as ex:
        for f in as_completed([ex.submit(one, *t) for t in todo]):
            row = f.result()
            with lock:
                out.write(json.dumps(row) + "\n")
                out.flush()
            n += 1
            if n % 25 == 0 or n == len(todo):
                dt = time.time() - t0
                print(f"{name}: {n}/{len(todo)} games, {dt:.0f}s, {dt / n:.1f}s/game, eta {dt / n * (len(todo) - n) / 3600:.2f}h", flush=True)
    out.close()
    return time.time() - t0, len(todo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma list of: " + ",".join(MODELS))
    ap.add_argument("--games", type=int, default=20, help="games per condition")
    ap.add_argument("--par", type=int, default=16, help="games played at once = llama-server slots")
    ap.add_argument("--out", default="outputs/slot_bench")
    ap.add_argument("--smoke", action="store_true", help="8 conditions, 2 games each, files go to OUT/smoke")
    ap.add_argument("--backend", default="llamacpp", choices=["llamacpp", "fake"])
    ap.add_argument("--server", default=os.path.expanduser("~/casino-agents-run/llamacpp/src/build/bin/llama-server"))
    ap.add_argument("--gguf-dir", default=os.path.expanduser("~/casino-agents-run/gguf"))
    ap.add_argument("--port", type=int, default=8089)
    args = ap.parse_args()
    if args.smoke:
        args.out = os.path.join(args.out, "smoke")
    os.makedirs(args.out, exist_ok=True)
    for name in args.models.split(","):
        if args.backend == "fake":
            secs, n = run_model(name, fake_gen, args, "none", "fake")
        else:
            srv = LlamaServer(args.server, fetch_gguf(name, args.gguf_dir), args.par, args.port,
                              os.path.join(args.out, f"{name}.server.log"))
            try:
                secs, n = run_model(name, srv.gen, args, "Q4_K_M", "llama.cpp")
            finally:
                srv.close()
        print(f"TIMING {name}: {n} games in {secs:.0f}s ({secs / max(n, 1):.2f}s/game at par {args.par})", flush=True)


if __name__ == "__main__":
    main()
