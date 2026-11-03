"""Activation steering (issue #29): push a gambling-tendency direction into an open-weight LLM's hidden state.

Text traits barely move the panel (ablation.md). Here the player's PGSI never appears as text. Instead:
  1. direction: on 256 training decisions, the same prompt with a problem-gambler character (every PGSI
     item "most of the time") minus a non-problem one (every item "never"); mean last-token hidden state
     at layer LAYER. The persona text never states a risk attitude, only survey answers.
  2. injection: the no-traits prompt, plus alpha * z * H * direction added at that layer, where z is the
     player's real PGSI standardized on training players and H the typical hidden-state length.
  3. readout: p_stop = P("stop") / (P("stop") + P("continue")) for the next token. One forward pass.
The raw readout is badly calibrated (it almost never says stop), so every arm gets a 2-number logistic
recalibration fit on validation players; alpha is the one with the best recalibrated validation Brier.
Compared on held-out test players with: no traits, traits as text, and a placebo (another player's z).
Also: PGSI dose (z for PGSI 0 / 8 / 20) and the act framing ("you are the participant") pushed by a
fixed amount toward or away from the problem-gambler direction.

Runs on any CUDA machine with transformers (the lab Jetson: ~/casino-agents-run/.venv).
  python -m experiments.llm.steer            # all stages -> outputs/llm/steer_rows.jsonl (resumable by stage)
  python -m experiments.llm.steer --report   # -> outputs/llm/steer.md
"""
import argparse
import json
import zlib

import numpy as np

from agents.data.common import SEED
from experiments.llm import panel as P
from experiments.llm.ablation import Boot, _logfit, _logit, auc, fmt
from experiments.llm.replay import OUT, decisions, sample

MODEL = "Qwen/Qwen3-4B-Instruct-2507"
LAYER = 18                         # of 36: middle layers carry the most steerable concepts
# push per unit z, as a share of a typical hidden-state length. A smoke test showed 0.2-0.4 already flips
# nearly every answer (the model breaks rather than steers), so the grid stays small.
ALPHAS = [-0.08, -0.04, -0.02, -0.01, 0.0, 0.01, 0.02, 0.04, 0.08]
PUSH = [-0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2]  # act framing: fixed push (same units), + = problem-gambler ward
ROWS = OUT / "steer_rows.jsonl"
YN = "Answer with one word: stop or continue."
P.FRAMES["yn"] = P.FRAMES["predict"] | dict(ask="Will they stop now and keep their balance, or continue?", reply=YN)
P.FRAMES["act_yn"] = P.FRAMES["act"] | dict(ask="Will you stop now and keep your balance, or continue?", reply=YN)


class Steer:
    def __init__(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(MODEL, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda").eval()
        self.ids = [self.tok.encode(w, add_special_tokens=False)[0] for w in ("stop", "continue")]
        self.add = None  # [batch, hidden] added to layer LAYER's output at every position
        self.model.model.layers[LAYER].register_forward_hook(self._hook)

    def _hook(self, mod, inp, out):
        if self.add is None:
            return out
        h = out[0] if isinstance(out, tuple) else out
        h = h + self.add[:, None, :].to(h.dtype)
        return (h, *out[1:]) if isinstance(out, tuple) else h

    def _batch(self, texts, system):
        msgs = [[{"role": "system", "content": system}, {"role": "user", "content": t}] for t in texts]
        enc = self.tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", padding=True,
                                           return_dict=True).to("cuda")
        return enc

    def run(self, texts, system, add=None, bs=16):
        """p_stop per text, with add[i] (a hidden-size vector) injected for text i (None = no steering)."""
        out = []
        for i in range(0, len(texts), bs):
            enc = self._batch(texts[i:i + bs], system)
            self.add = None if add is None else self.torch.tensor(np.array(add[i:i + bs]), device="cuda")
            with self.torch.no_grad():
                lg = self.model(**enc).logits[:, -1, self.ids].float()
            out += self.torch.softmax(lg, -1)[:, 0].tolist()
        self.add = None
        return out

    def hidden(self, texts, system, bs=16):
        """Last-token output of layer LAYER (before any steering)."""
        out = []
        for i in range(0, len(texts), bs):
            enc = self._batch(texts[i:i + bs], system)
            with self.torch.no_grad():
                hs = self.model(**enc, output_hidden_states=True).hidden_states[LAYER + 1]
            out.append(hs[:, -1].float().cpu().numpy())
        return np.concatenate(out)


def _text(d, t, cr, arm, frame="yn"):
    return P.prompt(d, t, cr, arm, frame)


def direction(s, tr, cr):
    """Unit gambling-tendency direction and the typical hidden-state length, from training decisions only."""
    ds = sample([d for d in decisions("roulette", "train") if d["pid"] in tr], 256)
    hi = [_text(d, tr[d["pid"]] | {"pgsi": 18, "items": [2] * 9}, cr, "persona") for d in ds]
    lo = [_text(d, tr[d["pid"]] | {"pgsi": 0, "items": [0] * 9}, cr, "persona") for d in ds]
    sys = P.FRAMES["yn"]["system"]
    a, b = s.hidden(hi, sys), s.hidden(lo, sys)
    v = (a - b).mean(0)
    return v / np.linalg.norm(v), float(np.linalg.norm(v)), float(np.linalg.norm(b, axis=1).mean())


def main():
    tr, cr = P.traits(), P.crowd()
    s = Steer()
    v, vlen, hlen = direction(s, tr, cr)
    train_pgsi = [tr[p]["pgsi"] for p in {d["pid"] for d in decisions("roulette", "train")} if p in tr]
    mu, sd = float(np.mean(train_pgsi)), float(np.std(train_pgsi))
    z = lambda pgsi: (pgsi - mu) / sd
    rows = []

    def shuffle(ds):
        """{pid: another player of the same split} (one seeded permutation): the placebo push."""
        pids = sorted({d["pid"] for d in ds})
        return dict(zip(pids, np.random.default_rng(SEED).permutation(pids)))

    def score(stage, ds, frame="yn", arm="generic", push=None):
        """Append one row per decision. push[i] = how far to push decision i along v (None = no steering)."""
        texts = [_text(d, tr[d["pid"]], cr, arm, frame) for d in ds]
        add = None if push is None else [x * hlen * v for x in push]
        ps = s.run(texts, P.FRAMES[frame]["system"], add)
        rows.extend({"stage": stage, "key": d["key"], "pid": d["pid"], "quit": d["human"]["kind"] == "quit", "p": p}
                    for d, p in zip(ds, ps))
        print(f"  {stage}: mean p_stop {np.mean(ps):.4f}", flush=True)

    val = [d for d in decisions("roulette", "val") if d["pid"] in tr]
    test = [d for d in decisions("roulette", "test") if d["pid"] in tr]
    shuf = shuffle(val) | shuffle(test)
    zs = lambda ds, other=False: [z(tr[shuf[d["pid"]] if other else d["pid"]]["pgsi"]) for d in ds]
    for a in ALPHAS:  # validation players: choose alpha
        score(f"val/steer/{a}", val, push=[a * x for x in zs(val)])
    fit = {a: recal([r for r in rows if r["stage"] == f"val/steer/{a}"]) for a in ALPHAS}
    best = min(ALPHAS, key=lambda a: fit[a][1])
    print(f"best alpha on val: {best}  (recalibrated Brier: { {a: round(fit[a][1], 5) for a in ALPHAS} })", flush=True)
    for split, ds in (("val", val), ("test", test)):
        score(f"{split}/generic", ds)
        score(f"{split}/full", ds, arm="full")
        score(f"{split}/steer", ds, push=[best * x for x in zs(ds)])
        score(f"{split}/steer_shuffle", ds, push=[best * x for x in zs(ds, other=True)])
    dose = sample(test, 300)
    for g in (0, 8, 20):
        score(f"dose/{g}", dose, push=[best * z(g)] * len(dose))
    act = sample(test, 200)
    for x in PUSH:
        score(f"act/{x}", act, frame="act_yn", push=[x] * len(act))
    meta = {"model": MODEL, "layer": LAYER, "best_alpha": best, "val_recal_brier": {a: fit[a][1] for a in ALPHAS},
            "dir_len": vlen, "hidden_len": hlen, "pgsi_mu": mu, "pgsi_sd": sd}
    with ROWS.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"meta": meta}) + "\n")
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(f"-> {ROWS}")


def recal(rows):
    """(weights, in-sample Brier) of a 2-number logistic fix of logit(p) -> P(stop)."""
    x, y = _logit(np.array([r["p"] for r in rows]))[:, None], np.array([r["quit"] for r in rows], float)
    w = _logfit(x, y)
    return w, float(np.mean((1 / (1 + np.exp(-(w[0] + w[1] * x[:, 0]))) - y) ** 2))


def report():
    lines = [json.loads(l) for l in ROWS.open(encoding="utf-8")]
    meta, rows = lines[0]["meta"], lines[1:]
    st = lambda name: [r for r in rows if r["stage"] == name]
    arms = {"generic": "no traits", "full": "PGSI as text", "steer": "own PGSI as a push, no text",
            "steer_shuffle": "another player's PGSI as a push (placebo)"}
    test = {a: {r["key"]: r for r in st(f"test/{a}")} for a in arms}
    keys = sorted(test["generic"])
    pid = {k: test["generic"][k]["pid"] for k in keys}
    y = np.array([test["generic"][k]["quit"] for k in keys], float)
    boot = Boot(keys, pid)
    cal = {}
    for a in arms:  # recalibration fit on validation players, applied to test
        w = recal(st(f"val/{a}"))[0]
        cal[a] = 1 / (1 + np.exp(-(w[0] + w[1] * _logit(np.array([test[a][k]["p"] for k in keys])))))
    raw = {a: np.array([test[a][k]["p"] for k in keys]) for a in arms}
    out = ["# Activation steering: PGSI as a hidden-state push instead of text (issue #29)", "",
           f"Model `{meta['model']}` (open weights, lab Jetson), layer {meta['layer']}. Direction = problem-gambler "
           f"character minus non-problem character (survey answers only, no risk words), mean over 256 training "
           f"decisions. Push = alpha x z x {meta['hidden_len']:.0f} (a typical hidden-state length) along that "
           f"direction, z = (PGSI - {meta['pgsi_mu']:.1f}) / {meta['pgsi_sd']:.1f} from training players. alpha chosen on "
           f"validation players: **{meta['best_alpha']}** (recalibrated validation Brier by alpha: "
           + ", ".join(f"{a}: {b:.4f}" for a, b in meta["val_recal_brier"].items()) + ").", "",
           f"Held-out test: {len(keys)} decisions, real stop rate {100 * y.mean():.1f}%. p_stop = the model's next-token "
           "chance of 'stop' vs 'continue', then a 2-number logistic fix fit on validation players (the raw chance "
           "is far too low in every arm). Brackets: 95% player-bootstrap CIs.", "",
           "| arm | what the model gets | AUC | Brier (recalibrated) | Δ Brier vs no traits | raw mean p_stop % |",
           "|---|---|---|---|---|---|"]
    b0 = cal["generic"]
    for a, what in arms.items():
        p = cal[a]
        d = "–" if a == "generic" else fmt(np.mean((p - y) ** 2 - (b0 - y) ** 2),
                                           boot.ci(lambda i: np.mean((p[i] - y[i]) ** 2 - (b0[i] - y[i]) ** 2)))
        out.append(f"| {a} | {what} | {auc(y, p):.3f} | {np.mean((p - y) ** 2):.4f} | {d} | {100 * raw[a].mean():.2f} |")
    out += ["", "**PGSI dose** (300 test decisions, everyone pushed as if their PGSI were g, chosen alpha; raw chance):", "",
            "| PGSI g | raw mean p_stop % |", "|---|---|"]
    out += [f"| {g} | {100 * np.mean([r['p'] for r in st(f'dose/{g}')]):.2f} |" for g in (0, 8, 20)]
    out += ["", "Real players: PGSI 8+ stop the least (6.7% of decisions vs 11.4% at PGSI 0; ablation.md section 3).", "",
            "**Act framing** ('you are the participant', 200 test decisions), fixed push along the direction "
            "(+ = toward the problem gambler, in hidden-state lengths):", "", "| push | raw mean p_stop % |", "|---|---|"]
    out += [f"| {x:+.1f} | {100 * np.mean([r['p'] for r in st(f'act/{x}')]):.1f} |" for x in PUSH]
    out += ["", "Real players stop on about 11% of decisions."]
    (OUT / "steer.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    report() if ap.parse_args().report else main()
