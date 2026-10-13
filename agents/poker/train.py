"""Train the poker policy (PokerNet) by imitation: maximize log-likelihood of the human's action.

Splits (never tune on test):
  test  = held-out players (crc32 bucket >= 90) OR later days (day >= 20)
  val   = other unseen players (bucket 80-89) OR days 18-19      -> model selection / early stop
  train = everything else (bucket < 80 and day <= 17)

Run (from the repo root):
    python -m agents.poker.train --minutes 4 --data data/processed/poker/sample --ckpt checkpoints/poker/sample
    python -m agents.poker.train --hours 6            # overnight; resumes from checkpoints/poker/last.pt
    python -m agents.poker.train --eval-test          # final report on the held-out test split
"""
import argparse
import glob
import json
import math
import os
import queue
import random
import threading
import time

import numpy as np
import torch
import torch.nn.functional as F

from agents.poker.model import PokerNet, legal_mask
from agents.poker.preprocess import ACTIONS, OUT as DATA, ROOT

CKPT = os.path.join(ROOT, "checkpoints", "poker")
LOGS = os.path.join(ROOT, "outputs", "poker")
KEYS = ("floats", "ints", "hist", "label", "legal")


def split_of(d):
    """0 train, 1 val, 2 test for every row of a shard."""
    test = (d["bucket"] >= 90) | (d["day"] >= 20)
    val = ~test & ((d["bucket"] >= 80) | (d["day"] >= 18))
    return np.where(test, 2, np.where(val, 1, 0))


def load(paths, split, cap=None, seed=0):
    parts = []
    for p in paths:
        d = np.load(p)
        if "floats" not in d:
            continue
        keep = split_of(d) == split
        parts.append({k: d[k][keep] for k in KEYS})
    out = {k: np.concatenate([p[k] for p in parts]) for k in KEYS}
    if cap and len(out["label"]) > cap:
        idx = np.random.default_rng(seed).choice(len(out["label"]), cap, replace=False)
        out = {k: v[idx] for k, v in out.items()}
    return out


def to_device(b, dev):
    return (torch.from_numpy(b["floats"]).to(dev, non_blocking=True).float(),
            torch.from_numpy(b["ints"]).to(dev, non_blocking=True).long(),
            torch.from_numpy(b["hist"]).to(dev, non_blocking=True).long(),
            legal_mask(torch.from_numpy(b["legal"].astype(np.int32)).to(dev, non_blocking=True)),
            torch.from_numpy(b["label"]).to(dev, non_blocking=True).long())


def train_batches(paths, batch, group, rng):
    """Forever: load `group` random shards, shuffle their train rows, yield batches (background thread)."""
    q = queue.Queue(maxsize=2)

    def work():
        while True:
            chunk = load(rng.sample(paths, min(group, len(paths))), 0)
            # group rows of similar history length into the same batch (less padding), then shuffle batch order
            length = (chunk["hist"][..., 1] > 0).sum(1) + np.random.rand(len(chunk["label"]))
            order = np.argsort(length)
            starts = list(range(0, len(order) - batch + 1, batch))
            random.shuffle(starts)
            for i in starts:
                q.put({k: v[order[i:i + batch]] for k, v in chunk.items()})

    threading.Thread(target=work, daemon=True).start()
    while True:
        yield q.get()


@torch.no_grad()
def evaluate(model, data, dev, batch=4096):
    model.eval()
    nll, correct, probs = 0.0, 0, []
    n = len(data["label"])
    for i in range(0, n, batch):
        f, ints, h, legal, y = to_device({k: v[i:i + batch] for k, v in data.items()}, dev)
        with torch.autocast("cuda", torch.float16, enabled=dev == "cuda"):
            logits = model(f, ints, h, legal)
        nll += F.cross_entropy(logits, y, reduction="sum").item()
        correct += (logits.argmax(1) == y).sum().item()
        probs.append(logits.softmax(1).cpu())
    model.train()
    return nll / n, correct / n, torch.cat(probs).numpy()


def baseline_nll(train, data):
    """NLL of a context-free baseline: global train action frequencies, renormalized over legal actions."""
    freq = np.bincount(train["label"], minlength=len(ACTIONS)) + 1.0
    legal = (data["legal"][:, None].astype(np.int64) >> np.arange(len(ACTIONS))) & 1
    p = legal * freq
    p = p / p.sum(1, keepdims=True)
    return float(-np.log(p[np.arange(len(p)), data["label"]]).mean())


def report_test(model, paths, dev, cap):
    data = load(paths, 2, cap)
    nll, acc, probs = evaluate(model, data, dev)
    train_sample = load(paths[::10] or paths, 0, 500_000)
    y = data["label"]
    rep = dict(test_examples=len(y), nll=round(nll, 4), accuracy=round(acc, 4),
               baseline_nll=round(baseline_nll(train_sample, data), 4),
               action_freq_human={a: round(float((y == i).mean()), 4) for i, a in enumerate(ACTIONS)},
               action_freq_model={a: round(float(probs[:, i].mean()), 4) for i, a in enumerate(ACTIONS)})
    # Signature 6 (looser after big losses): preflop fold rate, human vs model, right after a big loss vs not.
    pre = data["ints"][:, 2] == 0
    recent_big = data["floats"][:, 14].astype(np.float32) >= 0.5  # big loss in the previous 1-2 hands
    for name, m in (("after_big_loss", pre & recent_big), ("otherwise", pre & ~recent_big)):
        rep[f"preflop_fold_{name}"] = dict(n=int(m.sum()), human=round(float((y[m] == 0).mean()), 4),
                                           model=round(float(probs[m, 0].mean()), 4))
    print(json.dumps(rep, indent=1))
    with open(os.path.join(LOGS, "test_report.json"), "w") as f:
        json.dump(rep, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=float, default=0)
    ap.add_argument("--minutes", type=float, default=0)
    ap.add_argument("--batch", type=int, default=1024)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--d", type=int, default=128)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--use-cards", action="store_true", help="also feed showdown-revealed hole cards (leaks; see README)")
    ap.add_argument("--group", type=int, default=16, help="shards mixed per shuffle buffer")
    ap.add_argument("--eval-every", type=int, default=2000, help="steps between val evals")
    ap.add_argument("--val-max", type=int, default=200_000)
    ap.add_argument("--data", default=DATA, help="shard directory from preprocess.py")
    ap.add_argument("--ckpt", default=CKPT, help="checkpoint directory (brain.py loads checkpoints/poker/best.pt)")
    ap.add_argument("--fresh", action="store_true", help="ignore checkpoints/poker/last.pt")
    ap.add_argument("--eval-test", action="store_true", help="evaluate best.pt on the test split and exit")
    args = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    os.makedirs(args.ckpt, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
    paths = sorted(glob.glob(os.path.join(args.data, "*.npz")))
    if not paths:
        raise SystemExit(f"no shards in {args.data}; run python -m agents.poker.preprocess first (see README)")

    last, best = os.path.join(args.ckpt, "last.pt"), os.path.join(args.ckpt, "best.pt")
    if args.eval_test:
        ck = torch.load(best, map_location=dev, weights_only=True)
        model = PokerNet(**ck["config"]).to(dev)
        model.load_state_dict(ck["model"])
        return report_test(model, paths[::5] or paths, dev, 2_000_000)

    config = dict(d=args.d, layers=args.layers, heads=4, use_cards=args.use_cards)
    model = PokerNet(**config).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler(enabled=dev == "cuda")
    step, elapsed, best_nll = 0, 0.0, float("inf")
    if os.path.exists(last) and not args.fresh:
        ck = torch.load(last, map_location=dev, weights_only=True)
        config = ck["config"]; model = PokerNet(**config).to(dev); model.load_state_dict(ck["model"])
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01); opt.load_state_dict(ck["opt"])
        scaler.load_state_dict(ck["scaler"]); step, elapsed, best_nll = ck["step"], ck["elapsed"], ck["best_nll"]
        print(f"resumed from step {step} ({elapsed / 3600:.2f} h done)")
    budget = args.hours * 3600 + args.minutes * 60 or 3600
    print(f"{len(paths)} shards | {sum(p.numel() for p in model.parameters()) / 1e6:.2f}M params | {dev} | budget {budget / 3600:.2f} h")

    val = load(paths[::10] or paths, 1, args.val_max)
    base = baseline_nll(load(paths[::50] or paths, 0, 500_000), val)
    print(f"val examples {len(val['label'])} | frequency-baseline NLL {base:.4f}")
    batches = train_batches(paths, args.batch, args.group, random.Random(step))
    log = open(os.path.join(LOGS, "train_log.jsonl"), "a")
    t0, last_save, seen, loss_sum = time.time() - elapsed, time.time(), 0, 0.0
    t_window = time.time()
    while True:
        elapsed = time.time() - t0
        progress = elapsed / budget
        if progress >= 1:
            break
        lr = args.lr * min(1.0, (step + 1) / 1000) * 0.5 * (1 + math.cos(math.pi * progress))
        for g in opt.param_groups:
            g["lr"] = lr
        f, ints, h, legal, y = to_device(next(batches), dev)
        with torch.autocast("cuda", torch.float16, enabled=dev == "cuda"):
            loss = F.cross_entropy(model(f, ints, h, legal), y)
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt); scaler.update()
        step += 1; seen += len(y); loss_sum += loss.item() if step % 50 == 0 else 0.0
        if step % args.eval_every == 0:
            nll, acc, _ = evaluate(model, val, dev)
            dt = time.time() - t_window
            row = dict(step=step, hours=round(elapsed / 3600, 3), lr=lr, train_loss=round(loss_sum / (args.eval_every / 50), 4),
                       val_nll=round(nll, 4), val_acc=round(acc, 4), baseline_nll=round(base, 4),
                       steps_per_sec=round(args.eval_every / dt, 2), examples_per_sec=round(seen / dt))
            print(json.dumps(row), flush=True); log.write(json.dumps(row) + "\n"); log.flush()
            seen, loss_sum, t_window = 0, 0.0, time.time()
            if nll < best_nll:
                best_nll = nll
                torch.save(dict(model=model.state_dict(), config=config, step=step, val_nll=nll), best)
        if time.time() - last_save > 600:
            torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), scaler=scaler.state_dict(), config=config,
                            step=step, elapsed=time.time() - t0, best_nll=best_nll), last)
            last_save = time.time()
    nll, acc, _ = evaluate(model, val, dev)
    if nll < best_nll:
        best_nll = nll
        torch.save(dict(model=model.state_dict(), config=config, step=step, val_nll=nll), best)
    torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), scaler=scaler.state_dict(), config=config,
                    step=step, elapsed=time.time() - t0, best_nll=best_nll), last)
    print(f"done: step {step}, final val NLL {nll:.4f} (best {best_nll:.4f}, baseline {base:.4f}) -> {best}")


if __name__ == "__main__":
    main()
