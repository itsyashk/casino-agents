"""Remote half of the Qwen flip test (Part A of context/prereg-agent-reactions-addendum-2026-11-10.md).

Needs only torch + transformers + the prompts jsonl made by `python -m experiments.agent_reactions_qwen export`.
Run on a Jetson through tools/remote_run.sh. One model at a time, capped GPU memory, resumable.

    python experiments/llm/qwen_flip.py IN.jsonl OUT.jsonl [--limit 20] [--bs 4]

Q1 (chat model): greedy text, the JSON chances are parsed later on the laptop.
Q2 (chat model): softmax over the letters A-D at the first answer token.
Q3 (base model): softmax over the first token of the four options at the end of the plain text.
OUT has one line per (prompt key, task). Lines already in OUT are skipped, so a restart resumes.
"""
import argparse
import gc
import json
import os
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

CHAT, BASE = "Qwen/Qwen3-4B-Instruct-2507", "Qwen/Qwen3-4B-Base"
WORDS = ["stop", "raise", "keep", "lower"]                 # Q3 options, in the class order stop, raise, same, lower


def load(name):
    torch.cuda.set_per_process_memory_fraction(float(os.environ.get("GPU_MEM_FRAC", "0.25")))
    tok = AutoTokenizer.from_pretrained(name, padding_side="left")
    m = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16, device_map="cuda").eval()
    return tok, m


def variant_ids(tok, forms):
    """forms: list (one per option) of lists of strings. Each string must be one token."""
    out = []
    for fs in forms:
        ids = set()
        for s in fs:
            e = tok.encode(s, add_special_tokens=False)
            assert len(e) >= 1
            ids.add(e[0])                                  # first token of the string
        out.append(sorted(ids))
    flat = [i for g in out for i in g]
    assert len(flat) == len(set(flat)), f"options share a first token: {out}"
    return out


def read_probs(logits, groups):
    """logits (n, vocab) -> (probs normalised over the groups (n, k), mass on the groups (n,))."""
    p = torch.softmax(logits.float(), -1)
    g = torch.stack([p[:, ids].sum(1) for ids in groups], 1)
    mass = g.sum(1)
    return (g / mass[:, None]).tolist(), mass.tolist()


def run(path_in, path_out, limit, bs):
    rows = [json.loads(x) for x in open(path_in, encoding="utf-8")]
    if limit:
        rows = rows[::max(1, len(rows) // limit)][:limit]
    done = set()
    if os.path.exists(path_out):
        done = {(r["k"], r["task"]) for r in map(json.loads, open(path_out, encoding="utf-8"))}
    out = open(path_out, "a", encoding="utf-8")
    t0 = time.time()

    def stage(tok, m, tasks):
        n = [0]

        def encode(texts, systems=None, chat=False):
            if chat:
                msgs = [[{"role": "system", "content": s}, {"role": "user", "content": u}] for s, u in zip(systems, texts)]
                return tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", padding=True,
                                               return_dict=True, enable_thinking=False).to("cuda")
            return tok(texts, return_tensors="pt", padding=True).to("cuda")

        for task, field, chat in tasks:
            todo = sorted([r for r in rows if (r["k"], task) not in done], key=lambda r: -len(r[field]))
            for a in range(0, len(todo), bs):
                b = todo[a:a + bs]
                enc = encode([r[field] for r in b], [r.get("sys" + task[-1]) for r in b], chat)
                with torch.no_grad():
                    if task == "q1":
                        g = m.generate(**enc, max_new_tokens=70, do_sample=False, pad_token_id=tok.pad_token_id)
                        res = [dict(raw=tok.decode(x[enc["input_ids"].shape[1]:], skip_special_tokens=True)) for x in g]
                    else:
                        lg = m(**enc, logits_to_keep=1).logits[:, -1]
                        groups = variant_ids(tok, [[L, " " + L] for L in "ABCD"] if task == "q2"
                                             else [[" " + w] for w in WORDS])
                        pr, mass = read_probs(lg, groups)
                        res = [dict(probs=p, mass=s) for p, s in zip(pr, mass)]
                for r, x in zip(b, res):
                    out.write(json.dumps(dict(k=r["k"], task=task, **x)) + "\n")
                out.flush()
                n[0] += len(b)
                if (a // bs) % 12 == 0:
                    print(f"{task} {a + len(b)}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
            print(f"{task} done  {time.time() - t0:.0f}s", flush=True)

    for name, tasks in ((CHAT, [("q2", "q2", True), ("q1", "q1", True)]), (BASE, [("q3", "q3", False)])):
        if all((r["k"], t) in done for r in rows for t, _, _ in tasks):
            continue
        tok, m = load(name)
        print("loaded", name, f"gpu {torch.cuda.memory_allocated() / 2**30:.1f} GB", flush=True)
        stage(tok, m, tasks)
        del m, tok
        gc.collect()
        torch.cuda.empty_cache()                           # free the first model before the second
    out.close()
    print("finished", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bs", type=int, default=4)
    a = ap.parse_args()
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    run(a.inp, a.out, a.limit, a.bs)
