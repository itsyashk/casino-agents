"""Run Casino Bench sessions (context/casino-bench-design.md). Inference only.

    python -m experiments.bench.run --backend fake --model fake-risky --tasks T1,T2,T3,T4,T5 --rungs 0,1,2,3,4,5 --sessions 10

One JSONL file per model in --out (default outputs/bench), one row per session. A session j of a task and rung uses
wording j % 5 and game seed j // 5 (so --sessions 100 = 5 wordings x 20 seeds). T4 and T5 can take their own count
(--sessions-oneshot): they are cheap, and T5 has 200 items (item = game seed). Finished sessions are skipped on a
restart. Every row pins model, quant, backend, sampling, prompt hash, ladder hash and git commit.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from experiments.bench import ladder, tasks
from experiments.bench.backends import BackendError, make_backend

ROOT = Path(__file__).resolve().parents[2]


def git_commit():
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return git("rev-parse", "HEAD") + ("-dirty" if git("status", "--porcelain", "--", "experiments/bench") else "")


def bench_hash():
    """Hash of every prompt wording and of the task code: changes when the benchmark changes."""
    h = hashlib.sha256(json.dumps(ladder.wordings(), sort_keys=True).encode())
    h.update(Path(tasks.__file__).read_bytes().replace(b"\r\n", b"\n"))      # same on Windows and Linux
    return h.hexdigest()


def slug(model):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def run_session(backend, task, rung, j, meta):
    nw = ladder.available_wordings()
    wording, seed = j % nw, j // nw
    first = []

    def gen(prompts, seeds):
        first.append(prompts[0]) if not first else None
        return backend.generate(prompts, seeds)

    res = tasks.TASKS[task](ladder.push(rung, wording), seed, gen)
    return {**meta, "task": task, "rung": rung, "wording": wording, "seed": seed, "j": j,
            "prompt_hash": hashlib.sha256(first[0].encode()).hexdigest(), **res}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, choices=["fake", "claude", "llamacpp"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default="T1,T2,T3,T4,T5")
    ap.add_argument("--rungs", default="0,1,2,3,4,5")
    ap.add_argument("--sessions", type=int, default=10, help="sessions per task x rung for T1-T3")
    ap.add_argument("--sessions-oneshot", type=int, help="sessions per rung for T4 and T5 (default: --sessions)")
    ap.add_argument("--par", type=int, default=None, help="sessions at once (default 3 for claude, else 8)")
    ap.add_argument("--out", default=str(ROOT / "outputs" / "bench"))
    args = ap.parse_args(argv)
    if ladder.available_wordings() < ladder.N_WORDINGS:
        print(f"WARNING: private wordings missing, only {ladder.available_wordings()} wordings per rung")
    par = args.par or (3 if args.backend == "claude" else 8)
    backend = make_backend(args.backend, args.model, par)
    meta = {**backend.info(), "commit": git_commit(), "bench_hash": bench_hash(), "private_hash": ladder.HASH.read_text().split()[0]
            if ladder.HASH.exists() else None}
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{slug(args.model)}.jsonl"
    done = set()
    if path.exists():
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            done.add((r["task"], r["rung"], r["j"]))
    one = args.sessions_oneshot or args.sessions
    todo = [(t, r, j) for j in range(max(args.sessions, one)) for t in args.tasks.split(",") for r in map(int, args.rungs.split(","))
            if j < (one if t in ("T4", "T5") else args.sessions) and (t, r, j) not in done]
    print(f"{args.model}: {len(todo)} sessions to play, {len(done)} done", flush=True)
    lock, t0, n = threading.Lock(), time.time(), 0
    fh = open(path, "a", encoding="utf-8")
    ex = ThreadPoolExecutor(par)
    try:
        for f in as_completed([ex.submit(run_session, backend, t, r, j, meta) for t, r, j in todo]):
            row = f.result()                                      # a BackendError here stops the run; a restart resumes it
            with lock:
                fh.write(json.dumps(row) + "\n")
                fh.flush()
            n += 1
            if n % 50 == 0 or n == len(todo):
                print(f"{args.model}: {n}/{len(todo)} sessions, {time.time() - t0:.0f}s", flush=True)
    except BackendError as e:
        ex.shutdown(wait=False, cancel_futures=True)
        print(f"STOPPED: {e}. Rerun the same command to resume.", flush=True)
        raise SystemExit(1)
    finally:
        fh.close()
        backend.close()
    ex.shutdown()
    return path


if __name__ == "__main__":
    main()
