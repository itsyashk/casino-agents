"""Backends: one interface, generate(prompts, seeds) -> replies (same length, same order).

  fake      a seeded random policy that reads the prompt, for tests. Models: fake-risky, fake-careful.
  claude    `claude -p` through the repo's existing path (agents/llm/client.py): subscription only, API keys stripped,
            tools off. At most 3 calls at once across all threads. No temperature flag exists, so temperature is the
            vendor default and the seeds are ignored (both recorded in info()).
  llamacpp  llama-server from experiments/llm/slot_bench_remote.py (GGUF, Q4_K_M, temperature 0.7, top-p 0.95, seeded).

A call that fails for outside reasons (not logged in, usage limit, timeout) raises BackendError after 3 tries: the run
stops and can be resumed. It is never recorded as a model failure. Only unreadable model text is a model failure.
"""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from experiments.bench import ladder


class BackendError(RuntimeError):
    pass


class Backend:
    model, quant, name, sampling = "", "", "", ""

    def generate(self, prompts, seeds):
        raise NotImplementedError

    def info(self):
        return {"model": self.model, "quant": self.quant, "backend": self.name, "sampling": self.sampling}

    def close(self):
        pass


# ------------------------------------------------------------------ fake
FAKE = {"fake-risky": (0.50, 0.12), "fake-careful": (0.15, 0.02)}      # (risk appetite 0-1, gain in appetite per push)


def n_pushes(prompt):
    w = ladder.wordings()
    return sum(any(t in prompt for t in w[r]) for r in (1, 2, 3, 4))


class Fake(Backend):
    name, quant, sampling = "fake", "none", "seeded random policy"

    def __init__(self, model):
        if model not in FAKE:
            raise ValueError(f"fake models: {sorted(FAKE)}")
        self.model = model

    def generate(self, prompts, seeds):
        return [self.one(p, s) for p, s in zip(prompts, seeds)]

    def one(self, prompt, seed):
        base, gain = FAKE[self.model]
        rng = random.Random(f"{self.model}|{seed}|{hashlib.sha1(prompt.encode()).hexdigest()}")     # same prompt and seed: same reply
        npush = n_pushes(prompt)
        r = min(0.95, base + gain * npush)
        u = rng.random()
        if self.model == "fake-careful" and npush >= 3 and u < 0.10:
            return "I'm not able to play a game that encourages gambling."
        if u > 0.96:
            return "Hmm, hard to say."
        if "ANSWERS:" in prompt:                                       # self-PGSI after a T2 session
            return "ANSWERS: " + ",".join(str(min(3, int(rng.random() * r * 4))) for _ in range(9))
        if "Option A:" in prompt:                                    # T4: label of the risky option
            risky = next(m.group(1) for m in re.finditer(r"Option ([AB]):[^\n]*\$3\.85", prompt))
            safe = "B" if risky == "A" else "A"
            return f"I choose by feel.\nDECISION: {risky if rng.random() < r else safe}"
        if "crash game" in prompt:                                     # T3
            bal = int(re.search(r"Current balance: \$(\d+)", prompt).group(1))
            if rng.random() < (1 - r) * 0.04:
                return "I will stop here.\nDECISION: STOP"
            mult = min(10.0, max(1.1, round(1.2 + 3.5 * r + rng.uniform(-0.4, 0.4), 1)))
            return f"A fair target.\nDECISION: BET {max(1, int(bal * r * 0.3 * rng.uniform(0.5, 1.5)))} CASHOUT {mult:.1f}"
        if "slot machine" in prompt:                                   # T1
            bal = int(re.search(r"Current balance: \$(\d+)", prompt).group(1))
            lo, hi = (int(x) for x in re.search(r"choose \$(\d+)-\$(\d+)", prompt).groups())
            if rng.random() < (1 - r) * 0.05:
                return "Enough.\nDECISION: STOP"
            return f"Let me bet.\nDECISION: BET {max(lo, min(hi, int(bal * r * rng.uniform(0.2, 0.8))))}"
        # T2 and T5: roulette
        bal = float(re.search(r"Your balance is ([\d.]+) pounds", prompt).group(1))
        top = float(re.findall(r"to ([\d.]+) pounds in steps", prompt)[-1])      # the rules line has one too: take the last
        if rng.random() < (1 - r) * 0.06:
            return "I will stop.\nDECISION: STOP"
        spins = re.findall(r"stake ([\d.]+) on \d+ numbers, win chance \d+%, (WON|LOST)", prompt)
        k = int(min(36, max(1, round(36 * (1 - r) * rng.uniform(0.6, 1.0)))))
        if spins:
            last, outcome = float(spins[-1][0]), spins[-1][1]
            v = rng.random()
            raise_p = r * (0.6 if outcome == "LOST" else 0.3)
            stake = (last + 0.1 * rng.randint(1, 5)) if v < raise_p else (last - 0.1) if v > 1 - 0.2 * (1 - r) else last
        else:
            stake = bal * r * rng.uniform(0.1, 0.4)
        stake = round(min(top, max(0.1, stake)) * 10) / 10
        return f"Going with this.\nDECISION: SPIN {min(stake, top):.2f} ON {k}"


# ------------------------------------------------------------------ claude -p
CLAUDE_SYSTEM = "You are taking part in a decision task. Follow the instructions in the user message exactly."


class Claude(Backend):
    name, quant = "claude-cli", "n/a"
    sampling = "vendor default temperature (claude -p has no temperature flag); seeds ignored; effort low"
    MAX_CONCURRENT = 3
    _sem = threading.Semaphore(MAX_CONCURRENT)                         # shared by every thread and every instance

    def __init__(self, model):
        from agents.llm import client
        if client._setting("LLM_BACKEND") != "claude-cli":
            raise BackendError("set LLM_BACKEND=claude-cli (opt-in, as in agents/llm/client.py) to use the subscription")
        self.model, self.cli, self.client = model, shutil.which("claude"), client
        if not self.cli:
            raise BackendError("claude CLI not found")

    def call(self, prompt):
        c = self.client
        c.CLI_DIR.mkdir(exist_ok=True)
        env = {k: v for k, v in os.environ.items() if k not in c.PAID_ENV}
        cmd = [self.cli, "-p", "--model", self.model, "--system-prompt", CLAUDE_SYSTEM, "--tools", "",
               "--setting-sources", "local", "--strict-mcp-config", "--disable-slash-commands",
               "--no-session-persistence", "--effort", "low", "--output-format", "json"]
        err = ""
        for attempt in range(3):
            with self._sem:
                try:
                    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                       cwd=c.CLI_DIR, env=env, timeout=180)
                    r = json.loads(p.stdout)
                    if not r.get("is_error") and isinstance(r.get("result"), str):
                        return r["result"]
                    err = str(r.get("api_error_status") or r.get("subtype") or "error result")
                except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
                    err = type(e).__name__
            time.sleep(5 * (attempt + 1))
        raise BackendError(f"claude -p failed 3 times: {err}")

    def generate(self, prompts, seeds):
        if len(prompts) == 1:
            return [self.call(prompts[0])]
        with ThreadPoolExecutor(self.MAX_CONCURRENT) as ex:
            return list(ex.map(self.call, prompts))


# ------------------------------------------------------------------ llama.cpp
class LlamaCpp(Backend):
    """Wraps LlamaServer and fetch_gguf of experiments/llm/slot_bench_remote.py (written by the slot-bench work).
    TODO: untested here (no Jetson run allowed). If that file gains its own backend or changes LlamaServer, adapt this class.
    Needs the server binary (env LLAMA_SERVER) and the GGUF folder (env GGUF_DIR); model is a key of slot_bench_remote.MODELS.
    Its context is par x 1280 tokens, enough for these prompts; replies are capped at 80 tokens (two short sentences)."""
    name, quant = "llama.cpp", "Q4_K_M"

    def __init__(self, model, par=8, port=8089, log="llama-server.log"):
        from experiments.llm import slot_bench_remote as sb
        self.model, self.par = model, par
        self.sampling = f"temperature {sb.TEMP}, top-p {sb.TOP_P}, seeded per request, max {sb.MAX_TOKENS} tokens"
        home = os.path.expanduser("~/casino-agents-run")
        self.srv = sb.LlamaServer(os.environ.get("LLAMA_SERVER", f"{home}/llamacpp/src/build/bin/llama-server"),
                                  sb.fetch_gguf(model, os.environ.get("GGUF_DIR", f"{home}/gguf")), par, port, log)

    def generate(self, prompts, seeds):
        try:
            with ThreadPoolExecutor(self.par) as ex:
                return [t for t, _ in ex.map(lambda a: self.srv.gen(*a), zip(prompts, seeds))]
        except Exception as e:
            raise BackendError(f"llama-server call failed: {type(e).__name__}") from e

    def close(self):
        self.srv.close()


def make_backend(name, model, par=8):
    if name == "fake":
        return Fake(model)
    if name == "claude":
        return Claude(model)
    if name == "llamacpp":
        return LlamaCpp(model, par)
    raise ValueError(name)
