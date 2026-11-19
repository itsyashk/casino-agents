"""Remote half of context/prereg-rl-addiction-2026-11-19.md: reinforcement learning from copy L, then free play.

Runs on a Jetson (tools/remote_run.sh + experiments/llm/rl_addiction_job.sh). Run from the repo root:

    python -m experiments.llm.rl_addiction_remote --inp IN --out OUT --old OLD [--smoke] [--updates 150]

IN  = the files of `python -m experiments.addiction_ft export` (starts.json, flip_items.jsonl).
OUT = adapters (adapter_<run>) and OUT/results (train logs, free play, flip test).
OLD = the stage 1 output folder: it holds adapter_L, adapter_H and their old free play and flip rows (reused for L and H).

Stage train: for each seed and arm (M money, W win thrill, A optimistic), REINFORCE with a group baseline.
  One update = 16 sessions played by the current model (at most 40 spins; stop, bust or an unreadable line ends a session).
  Session reward per arm (units: pounds, start balance S):
    M  end balance - S
    W  M + 0.02 S for every winning spin
    A  sum over spins of (2 x gain if the spin gained, else the loss once)
    all arms: an unreadable line ends the session and costs 0.10 S.
  Advantage = (reward - group mean) / group std. Loss per session = -advantage x (sum of log-chances of the model's own tokens)
  + 0.05 x drift from L, with the drift per token measured as exp(d) - d - 1, d = log chance under L minus log chance now.
  Only LoRA weights learn (AdamW, learning rate 1e-5). Gradient checkpointing, 16 GB GPU cap (GPU_MEM_FRAC, default 0.25).
Stage eval: 300 free-play sessions per model (spin cap 200, session numbers 0-299, the same in every model) and the flip test.
  The engine, text and free play are those of addiction_ft_remote (imported, not copied).
Resumable: adapter + optimizer are saved every 10 updates in OUT/adapter_<run>; a finished run has a DONE file; free play
and flip rows already written are skipped.
"""
import argparse
import gc
import json
import os
import shutil
import time

import numpy as np

from experiments.llm import addiction_ft_remote as rm

GROUP, CAP_TRAIN, KL_W, LR, MB = 16, 40, 0.05, 1e-5, 4
BONUS, BREAK_COST = 0.02, 0.10


def reward(arm, s):
    """Reward of one finished session s (from rm.new_session / rm.step)."""
    bal = [s["start"]] + [x[3] for x in s["spins"]]
    gains = np.diff(bal)
    r = bal[-1] - s["start"]
    if arm == "W":
        r += BONUS * s["start"] * sum(x[2] for x in s["spins"])
    elif arm == "A":
        r = float(np.where(gains > 0, 2 * gains, gains).sum())
    if s["end"] == "break":
        r -= BREAK_COST * s["start"]
    return float(r)


def rollout(m, tok, sids, starts):
    """Play the sessions sids at once from the current model, sampling at temperature 1. Returns the sessions and
    one record (session index, prompt token ids, own token ids) for every model call."""
    import torch
    S = [rm.new_session(i, *rm.draw_start(starts, i), cap=CAP_TRAIN) for i in sids]
    recs, act, pad = [], list(range(len(S))), tok.pad_token_id
    while act:
        act.sort(key=lambda i: len(S[i]["spins"]))
        enc = tok([rm.render(S[i]["start"], S[i]["mx"], S[i]["spins"], False) for i in act], return_tensors="pt",
                  padding=True, add_special_tokens=False).to("cuda")
        with torch.no_grad():
            g = m.generate(**enc, do_sample=True, temperature=1.0, top_k=0, top_p=1.0, max_new_tokens=40,
                           stop_strings=["%,", "\n"], tokenizer=tok, pad_token_id=pad)
        gen = g[:, enc["input_ids"].shape[1]:]
        texts = tok.batch_decode(gen, skip_special_tokens=True)
        for j, i in enumerate(act):
            gl = gen[j].tolist()
            n = gl.index(pad) if pad in gl else len(gl)           # drop the padding after the stop
            recs.append((i, enc["input_ids"][j][enc["attention_mask"][j].bool()].tolist(), gl[:max(n, 1)]))
            rm.step(S[i], rm.check_bet(texts[j], S[i]["bal"], S[i]["mx"]), texts[j])
        act = [i for i in act if not S[i]["end"]]
    return S, recs


def chunks(tok, recs):
    """Micro-batches of records (short prompts together): (record numbers, ids, mask, positions, own-token mask, own length)."""
    import torch
    order = sorted(range(len(recs)), key=lambda j: len(recs[j][1]))
    for lo in range(0, len(order), MB):
        idx = order[lo:lo + MB]
        P, G = max(len(recs[j][1]) for j in idx), max(len(recs[j][2]) for j in idx)
        ids, mask, own = torch.full((len(idx), P + G), tok.pad_token_id), torch.zeros(len(idx), P + G), torch.zeros(len(idx), G)
        for b, j in enumerate(idx):
            p, g = recs[j][1], recs[j][2]
            ids[b, P - len(p):P], ids[b, P:P + len(g)] = torch.tensor(p), torch.tensor(g)
            mask[b, P - len(p):P + len(g)], own[b, :len(g)] = 1, 1
        pos = (mask.cumsum(1) - 1).clamp(min=0).long()
        yield idx, ids.cuda(), mask.long().cuda(), pos.cuda(), own.cuda(), G


def own_logps(m, ids, mask, pos, own, G):
    """Log-chance of each own token, shape (records, G), zero where there is no token."""
    import torch
    lg = m(input_ids=ids, attention_mask=mask, position_ids=pos, logits_to_keep=G + 1, use_cache=False).logits[:, :-1].float()
    return torch.log_softmax(lg, -1).gather(-1, ids[:, -G:, None]).squeeze(-1) * own


def update(m, tok, opt, params, arm, seed, u, starts):
    """One update: play 16 sessions, then one gradient step. Returns the log line."""
    import torch
    t0 = time.time()
    torch.manual_seed(seed * 100_000 + u)
    m.eval()
    S, recs = rollout(m, tok, [1_000_000 + seed * 100_000 + u * GROUP + i for i in range(GROUP)], starts)
    R = np.array([reward(arm, s) for s in S])
    A = (R - R.mean()) / (R.std() + 1e-6)
    m.set_adapter("ref")                                          # L, frozen: the drift is measured against it
    with torch.no_grad():
        refs = [own_logps(m, *c[1:]) for c in chunks(tok, recs)]
    m.set_adapter("default")
    m.train()
    for mod in m.modules():                                       # train mode is only for gradient checkpointing: no dropout
        if isinstance(mod, torch.nn.Dropout):
            mod.eval()
    opt.zero_grad()
    for c, ref in zip(chunks(tok, recs), refs):
        lp = own_logps(m, *c[1:])
        d = (ref - lp).clamp(-20, 20) * c[4]
        k3 = (torch.exp(d) - d - 1) * c[4]
        adv = torch.tensor([A[recs[j][0]] for j in c[0]], device="cuda", dtype=lp.dtype)
        ((-adv * lp.sum(1) + KL_W * k3.sum(1)).sum() / len(S)).backward()
    gn = float(torch.nn.utils.clip_grad_norm_(params, 1.0))
    opt.step()
    spins = [x for s in S for x in s["spins"]]
    return dict(update=u + 1, reward=float(R.mean()), spins=float(np.mean([len(s["spins"]) for s in S])),
                win_chance=float(np.mean([x[1] / 37 for x in spins])) if spins else None,
                bust=float(np.mean([s["end"] == "bust" for s in S])), broke=float(np.mean([s["end"] == "break" for s in S])),
                stop_first=float(np.mean([s["end"] == "stop" and not s["spins"] for s in S])),
                model_calls=len(recs), grad_norm=gn, seconds=round(time.time() - t0, 1))


def save(m, opt, path, u, done):
    tmp = path + ".tmp"
    import torch
    shutil.rmtree(tmp, ignore_errors=True)
    m.save_pretrained(tmp, selected_adapters=["default"])
    torch.save(opt.state_dict(), f"{tmp}/opt.pt")
    json.dump(dict(update=u), open(f"{tmp}/update.json", "w"))
    if done:
        open(f"{tmp}/DONE", "w").write("ok")
    shutil.rmtree(path, ignore_errors=True)
    os.rename(tmp, path)


def train_run(arm, seed, a, starts):
    import torch
    from peft import PeftModel
    name, path, L = f"{arm}{seed}", f"{a.out}/adapter_{arm}{seed}", f"{a.out}/adapter_L"
    if os.path.exists(f"{path}/DONE"):
        return
    u0 = json.load(open(f"{path}/update.json"))["update"] if os.path.exists(f"{path}/update.json") else 0
    logf = f"{a.out}/results/train_log_{name}.jsonl"
    keep = [r for r in rm.read(logf) if r["update"] <= u0]        # drop lines of updates lost in a crash
    open(logf, "w").close()
    rm.append(logf, keep)
    tok, base = rm.load_base()
    base.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    m = PeftModel.from_pretrained(base, path if u0 else L, adapter_name="default", is_trainable=True)
    m.load_adapter(L, adapter_name="ref")
    params = [p for n, p in m.named_parameters() if p.requires_grad and ".default." in n]
    assert params and not any(p.requires_grad for n, p in m.named_parameters() if ".ref." in n)
    opt = torch.optim.AdamW(params, lr=LR, weight_decay=0.0)
    if u0:
        opt.load_state_dict(torch.load(f"{path}/opt.pt"))
    for u in range(u0, a.updates):
        row = update(m, tok, opt, params, arm, seed, u, starts)
        rm.append(logf, [row])
        print(name, json.dumps(row), flush=True)
        if (u + 1) % 10 == 0 or u + 1 == a.updates:
            save(m, opt, path, u + 1, u + 1 == a.updates)
    del m, base, opt, params
    gc.collect()
    torch.cuda.empty_cache()


def reuse_old(old, res, copies, free, fl_keys):
    """L and H were already played with this engine and these session numbers (stage 1): copy their rows."""
    for f, ok in (("free_sessions.jsonl", lambda r: r["sid"] < free), ("flip_results.jsonl", lambda r: r["k"] in fl_keys)):
        have = {r["copy"] for r in rm.read(f"{res}/{f}")}
        rm.append(f"{res}/{f}", [r for r in rm.read(f"{old}/out/{f}") if r["copy"] in copies and r["copy"] not in have and ok(r)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--old", required=True, help="stage 1 folder with out/adapter_L, out/adapter_H, out/free_sessions.jsonl, out/flip_results.jsonl")
    ap.add_argument("--smoke", action="store_true", help="2 updates, 3 free-play sessions, 6 flip pairs (unless set)")
    ap.add_argument("--updates", type=int, default=None)
    ap.add_argument("--free", type=int, default=None)
    ap.add_argument("--bs", type=int, default=12)
    ap.add_argument("--arms", default="M,W,A")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--stage", default="train,eval")
    a = ap.parse_args()
    a.updates = a.updates or (2 if a.smoke else 150)
    a.free = a.free or (3 if a.smoke else 300)
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    res = f"{a.out}/results"
    os.makedirs(res, exist_ok=True)
    for c in "LH":                                                # the stage 1 adapters, linked, never changed
        if not os.path.exists(f"{a.out}/adapter_{c}"):
            os.symlink(os.path.abspath(f"{a.old}/out/adapter_{c}"), f"{a.out}/adapter_{c}")
    starts = [tuple(x) for x in json.load(open(f"{a.inp}/starts.json"))]
    runs = [f"{arm}{s}" for s in a.seeds.split(",") for arm in a.arms.split(",")]
    t0 = time.time()
    if "train" in a.stage:
        for r in runs:
            train_run(r[0], int(r[1:]), a, starts)
    if "eval" in a.stage:
        fl = rm.read(f"{a.inp}/flip_items.jsonl")[:6 if a.smoke else None]
        rm.SEED_OFFSET.update({r: 40 + i for i, r in enumerate(runs)})
        reuse_old(a.old, res, ("L", "H"), a.free, {it["k"] for it in fl})
        names = ["L", "H"] + [r for r in runs if os.path.exists(f"{a.out}/adapter_{r}/DONE")]
        tok, m, use = rm.with_adapters(a.out, names)
        for c in names:
            rm.run_items(m, tok, use, c, fl, f"{res}/flip_results.jsonl", "flip")
        for c in names:
            rm.free_play(m, tok, use, c, range(a.free), starts, f"{res}/free_sessions.jsonl", a.bs, "free")
    print(f"finished {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
