"""One command for the overnight poker run: preprocess all non-IPN hands, train, then test.

    python -m agents.poker.overnight              # ~20 min preprocessing + 6 h training + ~2 min test
    python -m agents.poker.overnight --hours 7.5

Safe to re-run after a crash: preprocessing skips finished shards and training resumes from
checkpoints/poker/last.pt (the hour budget counts time already trained).
Output: checkpoints/poker/best.pt (used by brain.py), outputs/poker/overnight.log, train_log.jsonl, test_report.json.
"""
import argparse
import os
import subprocess
import sys
import time

from agents.poker.preprocess import ROOT


def run(args, log):
    t0 = time.time()
    msg = f"$ {' '.join(args)}"
    print(msg, flush=True); log.write(msg + "\n"); log.flush()
    subprocess.run([sys.executable, "-m", *args], cwd=ROOT, check=True)
    msg = f"  finished in {(time.time() - t0) / 60:.1f} min"
    print(msg, flush=True); log.write(msg + "\n"); log.flush()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=float, default=6.0, help="training budget")
    ap.add_argument("--files-per-folder", type=int, default=0, help="0 = every file (recommended)")
    args = ap.parse_args()
    os.makedirs(os.path.join(ROOT, "outputs", "poker"), exist_ok=True)
    with open(os.path.join(ROOT, "outputs", "poker", "overnight.log"), "a") as log:
        run(["agents.poker.preprocess", "--block", "16", "--files-per-folder", str(args.files_per_folder)], log)
        run(["agents.poker.train", "--hours", str(args.hours)], log)
        run(["agents.poker.train", "--eval-test"], log)


if __name__ == "__main__":
    main()
