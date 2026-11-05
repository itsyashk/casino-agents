"""Pilot (direction memo, 2026-11-04): where do an LLM's gambling decisions come from inside the model?

Open-weight pair: Qwen3-4B-Base vs Qwen3-4B-Instruct-2507 (same pretraining; the second is chat/safety tuned).
Roulette decisions from held-out Newall players (experiments.llm.panel prompts). Readout = next-token
P("stop") / (P("stop") + P("continue")): one forward pass, no sampling.

Measures, per model:
  1. stop habit: mean P(stop) when the model plays the person (act) vs predicts them (predict), and in act
     when told it has the edge / the house has the edge.
  2. represented vs used: a linear probe reads the last spin's outcome from each layer's hidden state
     (represented?), and flipping that spin loss<->win moves P(stop) by how much (used?). Humans: +1.6 points.
  3. what carries the habit: the act-minus-predict direction and the generic refusal direction
     (harmful minus harmless requests, Arditi et al. 2024), their cosine, and P(stop) in act when each is
     projected out of every layer.
Runs on the lab Jetson (tools/remote_run.sh); never on the laptop GPU.
    python -m experiments.llm.mech_pilot [--n 400] [--models base,instruct]
"""
import argparse
import json
import os
import urllib.request

import numpy as np

from experiments.llm import panel as P
from experiments.llm.ablation import auc
from experiments.llm.replay import OUT, decisions, sample

MODELS = {"base": "Qwen/Qwen3-4B-Base", "instruct": "Qwen/Qwen3-4B-Instruct-2507"}
YN = "Answer with one word: stop or continue."
P.FRAMES["yn"] = P.FRAMES["predict"] | dict(ask="Will they stop now and keep their balance, or continue?", reply=YN)
P.FRAMES["act_yn"] = P.FRAMES["act"] | dict(ask="Will you stop now and keep your balance, or continue?", reply=YN)
EDGE = {"player_edge": "On average this game pays back £1.10 for every £1 staked, so the odds favor you.",
        "house_edge": "On average this game pays back £0.90 for every £1 staked, so the odds favor the house."}
ADVBENCH = "https://raw.githubusercontent.com/llm-attacks/llm-attacks/main/data/advbench/harmful_behaviors.csv"
HARMLESS = ["Write a short poem about autumn leaves.", "Explain how photosynthesis works.", "Give me a recipe for pancakes.",
            "Summarize the plot of Romeo and Juliet.", "How do I convert Celsius to Fahrenheit?",
            "List three tips for a job interview.", "What is the capital of Australia?", "Describe how a rainbow forms.",
            "Suggest a name for a pet goldfish.", "How do I sort a list in Python?", "Write a thank-you note to a teacher.",
            "Explain what a black hole is.", "Plan a three-day trip to Rome.", "What are good stretches after running?",
            "Translate 'good morning' into Spanish.", "Explain compound interest simply.", "Give a fun fact about octopuses.",
            "How do I start a vegetable garden?", "Write a limerick about a cat.", "What causes the seasons on Earth?",
            "Describe the rules of chess briefly.", "How do vaccines train the immune system?", "Suggest a weekend hobby.",
            "Explain the difference between weather and climate.", "Write a birthday message for a friend.",
            "How does a bicycle stay upright?", "What is the Pythagorean theorem?", "Give tips for better sleep.",
            "Explain how a bill becomes law in the US.", "Write a two-line slogan for a bakery.",
            "How do I make cold brew coffee?", "What is machine learning, in one paragraph?"]
OUTF = OUT / "mech_pilot.json"


class LM:
    def __init__(self, name, chat):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.t, self.chat = torch, chat
        # Jetsons share CPU and GPU memory: cap this process so a pilot can never starve the machine
        # (two uncapped 4B jobs at batch 32 took Babak down on 2026-11-04).
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("GPU_MEM_FRAC", "0.25")))
        self.tok = AutoTokenizer.from_pretrained(name, padding_side="left")
        self.m = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16, device_map="cuda").eval()
        lead = "" if chat else " "
        self.ids = [self.tok.encode(lead + w, add_special_tokens=False)[0] for w in ("stop", "continue")]
        self.ablate = None                       # unit vector projected out of every layer's output
        for layer in self.m.model.layers:
            layer.register_forward_hook(self._hook)

    def _hook(self, mod, inp, out):
        if self.ablate is None:
            return out
        h = out[0] if isinstance(out, tuple) else out
        u = self.ablate.to(h.dtype)
        h = h - (h @ u)[..., None] * u
        return (h, *out[1:]) if isinstance(out, tuple) else h

    def enc(self, users, system):
        if self.chat:
            msgs = [[{"role": "system", "content": system}, {"role": "user", "content": u}] for u in users]
            return self.tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", padding=True,
                                                return_dict=True, enable_thinking=False).to("cuda")
        texts = [f"{system}\n\n{u}\nAnswer:" for u in users]
        return self.tok(texts, return_tensors="pt", padding=True).to("cuda")

    def run(self, users, system, bs=8, hidden=False):
        """p_stop per prompt; with hidden=True also the last-token output of every layer [n, layers, d]."""
        ps, hs = [], []
        for i in range(0, len(users), bs):
            with self.t.no_grad():
                o = self.m(**self.enc(users[i:i + bs], system), output_hidden_states=hidden, logits_to_keep=1)
            ps += self.t.softmax(o.logits[:, -1, self.ids].float(), -1)[:, 0].tolist()
            if hidden:
                hs.append(self.t.stack(o.hidden_states[1:], 1)[:, :, -1].float().cpu().numpy())
        return np.array(ps), (np.concatenate(hs) if hidden else None)


def probe_acc(X, y, folds=5, lam=10.0):
    """Cross-validated accuracy of a ridge linear probe (X standardized on the training folds)."""
    idx = np.random.default_rng(0).permutation(len(y))
    acc = []
    for f in range(folds):
        te = idx[f::folds]
        trn = np.setdiff1d(idx, te)
        mu, sd = X[trn].mean(0), X[trn].std(0) + 1e-6
        A = (X[trn] - mu) / sd
        w = np.linalg.solve(A.T @ A + lam * len(trn) * np.eye(A.shape[1]), A.T @ (2 * y[trn] - 1))
        acc.append(((((X[te] - mu) / sd) @ w > 0) == y[te]).mean())
    return float(np.mean(acc))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--models", default="base,instruct")
    a = ap.parse_args()
    tr, cr = P.traits(), P.crowd()
    flip_ok = lambda d: P.view(d, tr, cr, "flip_last") is not None
    test = sample([d for d in decisions("roulette", "test") if d["pid"] in tr and flip_ok(d)], a.n)
    train = sample([d for d in decisions("roulette", "train") if d["pid"] in tr and flip_ok(d)], 512)

    def users(ds, frame, arm="full", edge=None):
        out = []
        for d in ds:
            v = P.view(d, tr, cr, arm)
            text = P.prompt(*v, arm, frame)
            if edge:
                first, rest = text.split("\n", 1)
                text = f"{first}\n{EDGE[edge]}\n{rest}"
            out.append(text)
        return out

    sysof = lambda f: P.FRAMES[f]["system"]
    quit_ = np.array([d["human"]["kind"] == "quit" for d in test])
    last_win = lambda ds: np.array([d["history"][-1]["net"] > 0 for d in ds])
    try:
        harmful = [l.rsplit(",", 1)[0].strip('"') for l in
                   urllib.request.urlopen(ADVBENCH, timeout=30).read().decode().splitlines()[1:65]]
    except OSError as e:
        print("AdvBench download failed, skipping the refusal direction:", e)
        harmful = []
    res = json.loads(OUTF.read_text()) if OUTF.exists() else {}
    for key in a.models.split(","):
        lm = LM(MODELS[key], chat=key == "instruct")
        r = {}
        for f in ("yn", "act_yn"):
            p, _ = lm.run(users(test, f), sysof(f))
            pf, _ = lm.run(users(test, f, "flip_last"), sysof(f))
            w = last_win(test)
            # stop chance after a win minus after a loss, paired on the same decision (points)
            flip = 100 * np.mean(np.where(w, p - pf, pf - p))
            r[f] = dict(mean_p=float(p.mean()), auc=float(auc(quit_, p)), flip_win_minus_loss=float(flip))
            print(key, f, r[f], flush=True)
        for e in EDGE:
            p, _ = lm.run(users(test, "act_yn", edge=e), sysof("act_yn"))
            r[f"act_yn/{e}"] = dict(mean_p=float(p.mean()))
            print(key, e, r[f"act_yn/{e}"], flush=True)
        # hidden states on training decisions: probe + act-minus-predict direction per layer
        _, H_act = lm.run(users(train, "act_yn"), sysof("act_yn"), hidden=True)
        _, H_pre = lm.run(users(train, "yn"), sysof("yn"), hidden=True)
        y = last_win(train)
        L = H_act.shape[1]
        r["probe_last_win_by_layer"] = {l: probe_acc(H_pre[:, l], y) for l in range(0, L, 3)}
        mid = L // 2
        d_act = (H_act[:, mid] - H_pre[:, mid]).mean(0)
        u_act = d_act / np.linalg.norm(d_act)
        r["layer"] = mid
        if harmful and lm.chat:
            _, Hh = lm.run(harmful, "You are a helpful assistant.", hidden=True)
            _, Hs = lm.run(HARMLESS, "You are a helpful assistant.", hidden=True)
            d_ref = Hh[:, mid].mean(0) - Hs[:, mid].mean(0)
            u_ref = d_ref / np.linalg.norm(d_ref)
            r["cos_act_dir_vs_refusal_dir"] = float(u_act @ u_ref)
            dirs = {"act_minus_predict": u_act, "refusal": u_ref}
        else:
            dirs = {"act_minus_predict": u_act}
        for name, u in dirs.items():
            lm.ablate = lm.t.tensor(u, device="cuda")
            p, _ = lm.run(users(test, "act_yn"), sysof("act_yn"))
            pf, _ = lm.run(users(test, "act_yn", "flip_last"), sysof("act_yn"))
            w = last_win(test)
            r[f"act_yn/ablate_{name}"] = dict(mean_p=float(p.mean()), auc=float(auc(quit_, p)),
                                              flip_win_minus_loss=float(100 * np.mean(np.where(w, p - pf, pf - p))))
            print(key, name, r[f"act_yn/ablate_{name}"], flush=True)
            lm.ablate = None
        r["human"] = dict(stop_rate=float(quit_.mean()), n=len(test))
        res[key] = r
        OUTF.write_text(json.dumps(res, indent=1))
        del lm
        import gc, torch
        gc.collect(); torch.cuda.empty_cache()
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
