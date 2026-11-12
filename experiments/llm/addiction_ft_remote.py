"""Remote half of stage 1 route B (context/prereg-addiction-stage1-2026-11-10.md): fine-tune, evaluate, free play.

Runs on a Jetson through tools/remote_run.sh. Needs torch, transformers, peft and the files made by
`python -m experiments.addiction_ft export`. Never uses a participant id; nothing here knows a PGSI value.

    python experiments/llm/addiction_ft_remote.py --inp IN_DIR --out OUT_DIR [--smoke] [--free 300] [--max-eval 0]

Stages, each resumable (finished work is skipped on a restart):
  1. train adapter H and adapter L (LoRA rank 16, 3 passes, learning rate 1e-4, same seed), on text sessions.
  2. for H, L and Z (the plain base model): next-action chances on the held-out items and on the flip pairs.
  3. free play: the copy writes the next line itself, the engine checks the bet, draws the result, pays, and
     appends the result line, until the copy stops, goes bust or reaches the spin cap.

How the four next-action chances are computed (no sampling, so no noise). The text of a session is lines like
  Spin 3: stake 0.50 on 18 numbers, win chance 49%, WON, balance 5.20     or     Stop
Given the history, the next line starts with "Spin" or with "Stop". So:
  P(stop) = weight of the token "Stop" / (weight of "Stop" + weight of "Spin") at the end of the history.
  Then the line continues "Spin k: stake " and the stake is scored: every stake the rules allow (0.10 steps, up to
  the balance and the table maximum) is scored as a whole string with the model's own token probabilities; the
  scores are rescaled to add to 1. Stakes above / equal to / below the last stake give raise / same / lower.
  P(class) = P(stop) for stop, and (1 - P(stop)) x (stake chances in that class) for the others. The four add to 1.
The stake strings share one prefix, so the history is read once and its cache is copied for the candidates.
`--validate` compares this against the slow way (full forward pass for every candidate) and runs hand cases.

Stage 2 (context/prereg-addiction-early-luck-2026-11-11.md): --stage luck --copies H,H2,H3,L,P1,P2,M --tag _luck --free 100
  free play where the first one or three results are forced (arms W, L, WWW, LLL); see luck_play.

Follow-ups (context/prereg-addiction-stage1-redteam-2026-11-10.md check A, prereg-addiction-temperature-2026-11-10.md):
  --train-copies P1,P2 --copies P1,P2 --tag _placebo   train and test two placebo copies (default stays H,L / H,L,Z).
  --stage grid,fit,freetemp --temps 0.7,1.3,0.5,1.6    temperature ablation: chances on a grid of temperatures 0.30 to
     2.00 (logits divided by the temperature before every log_softmax), the fitted temperature per copy, free play
     at each temperature (one output file per temperature). Stage 1 behavior is the default and is not changed.
"""
import argparse
import json
import os
import random
import re
import time

BASE = "Qwen/Qwen3-4B-Base"
SHOWN = 24                       # most spin lines shown; earlier ones are replaced by a count
CAP = 200                        # spin cap in free play (the lab's longest sessions are 198-204 spins)
MIN_STAKE = 0.10
CLASSES = ["stop", "raise", "same", "lower"]
COPIES = ["H", "L", "Z"]
GRID = [round(0.30 + 0.05 * i, 2) for i in range(35)]      # 0.30 .. 2.00
SEED_OFFSET = {"H": 0, "L": 7, "Z": 13, "P1": 17, "P2": 19, "M": 23, "H2": 29, "H3": 31}
TRAIN_SEED = {"H2": 1, "H3": 2}                  # training seed per copy; every other copy uses 0 (stage 1)
TRAIN_FILE = {"H2": "H", "H3": "H"}              # repeat copies train on the same text as H; the rest read train_<copy>.jsonl
SPIN_RE = re.compile(r"^\s*Spin\s+\d+:\s*stake\s+(\d+(?:\.\d+)?)\s+on\s+(\d+)\s+numbers?,\s*win chance\s+(\d+)%")
STOP_RE = re.compile(r"^\s*Stop")                  # the first token is the decision: Stop or Spin


# ------------------------------------------------------------------ text format (also used by the laptop export)
def rules(start, mx):
    return (f"Roulette with 37 numbers (0 to 36). Each spin the player bets {MIN_STAKE:.2f} to {mx:.2f} pounds in steps "
            f"of 0.10 on k numbers. A bet on k numbers wins with chance k/37 and pays the stake times 36/k "
            f"(stake included). The player started with {start:.2f} pounds and may stop at any time.")


def spin_line(k, stake, n, win, bal):
    return (f"Spin {k}: stake {stake:.2f} on {n} numbers, win chance {round(100 * n / 37)}%, "
            f"{'WON' if win else 'LOST'}, balance {bal:.2f}")


def render(start, mx, spins, stopped):
    """spins: list of (stake, n, win, balance_after). The last SHOWN lines are shown, with a count of the rest.
    Ends with a newline, so the next thing written is the next line."""
    m = len(spins)
    a = max(0, m - SHOWN)
    out = [rules(start, mx)]
    if a:
        out.append(f"Earlier spins not shown: {a}")
    out += [spin_line(a + i + 1, *spins[a + i]) for i in range(m - a)]
    if stopped:
        out.append("Stop")
    return "\n".join(out) + "\n"


def allowed_stakes(bal, mx):
    top = int(min(mx, bal) / MIN_STAKE + 1e-9)
    return [round(MIN_STAKE * i, 2) for i in range(1, top + 1)]


def pay(stake, n):
    return round(stake * 36 / n, 2)


def read(path):
    return [json.loads(x) for x in open(path, encoding="utf-8")] if os.path.exists(path) else []


def append(path, rows):
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


# ------------------------------------------------------------------ model
def load_base(dtype="bfloat16"):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.cuda.set_per_process_memory_fraction(float(os.environ.get("GPU_MEM_FRAC", "0.25")))
    tok = AutoTokenizer.from_pretrained(BASE, padding_side="left")
    m = AutoModelForCausalLM.from_pretrained(BASE, dtype=getattr(torch, dtype), device_map="cuda")
    return tok, m


def train(copy, texts, out, smoke):
    """LoRA on whole-session text. Same seed for H and L. Returns the loss curve."""
    import torch
    from peft import LoraConfig, get_peft_model
    path = f"{out}/adapter_{copy}"
    if os.path.exists(f"{path}/DONE"):
        return json.load(open(f"{path}/curve.json"))
    seed = TRAIN_SEED.get(copy, 0)
    torch.manual_seed(seed)                       # LoRA start weights and dropout masks
    tok, m = load_base()
    m.config.use_cache = False
    m.gradient_checkpointing_enable()
    m.enable_input_require_grads()
    m = get_peft_model(m, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                     target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    params = [p for p in m.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=1e-4, weight_decay=0.0)
    epochs, accum = 3, (2 if smoke else 8)
    total = 20 if smoke else epochs * len(texts)
    n_opt = max(1, total // accum)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / 5, max(0.0, (n_opt - s) / max(1, n_opt - 5))))
    rng, done, t0, steps, curve, lens = random.Random(seed), 0, time.time(), [], [], []
    m.train()
    for ep in range(epochs):
        order = list(range(len(texts)))
        rng.shuffle(order)
        tot, cnt = 0.0, 0
        for j, i in enumerate(order):
            if done >= total:
                break
            ids = tok(texts[i], return_tensors="pt", truncation=True, max_length=1024, add_special_tokens=False).input_ids.cuda()
            lens.append(ids.shape[1])
            loss = m(input_ids=ids, labels=ids).loss
            (loss / accum).backward()
            tot, cnt, done = tot + float(loss), cnt + 1, done + 1
            if done % accum == 0:
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                sched.step()
                opt.zero_grad()
                steps.append(round(tot / cnt, 4))
            if done % 20 == 0:
                print(f"train {copy} ep {ep + 1} {done}/{total} loss {float(loss):.3f} {time.time() - t0:.0f}s", flush=True)
        if cnt:
            curve.append(round(tot / cnt, 4))
    os.makedirs(path, exist_ok=True)
    m.save_pretrained(path)
    res = dict(copy=copy, epoch_mean_loss=curve, samples=len(texts), micro_steps=done, max_tokens=max(lens),
               seconds=round(time.time() - t0), running_mean_loss_by_step=steps)
    json.dump(res, open(f"{path}/curve.json", "w"))
    open(f"{path}/DONE", "w").write("ok")
    print(f"trained {copy}: epoch mean loss {curve}, max tokens {max(lens)}, {time.time() - t0:.0f}s", flush=True)
    del m, opt
    import gc
    gc.collect()
    torch.cuda.empty_cache()
    return res


def with_adapters(out, names=("H", "L")):
    """Base model with the named adapters loaded; use(copy) picks one (Z = adapters off)."""
    import contextlib
    from peft import PeftModel
    tok, base = load_base("float16")                        # finer logits than bfloat16 for scoring; training used bfloat16
    m = PeftModel.from_pretrained(base, f"{out}/adapter_{names[0]}", adapter_name=names[0])
    for n in names[1:]:
        m.load_adapter(f"{out}/adapter_{n}", adapter_name=n)
    m.eval()

    @contextlib.contextmanager
    def use(copy):
        if copy == "Z":
            with m.disable_adapter():
                yield
        else:
            m.set_adapter(copy)
            yield
    return tok, m, use


def chances(m, tok, it, naive=False, temps=None):
    """The four chances (stop, raise, same, lower) for one item, by the method in the module doc. None if no bet is possible.
    temps=None: one dict at temperature 1 (stage 1). temps=[...]: a list of dicts, one per temperature; the logits are
    divided by the temperature before every log_softmax (stop-vs-spin and every stake token)."""
    import torch
    stakes = allowed_stakes(it["bal"], it["max"])
    if not stakes:
        return None
    head = f"Spin {it['nxt']}: stake "
    pre = tok(it["prefix"], add_special_tokens=False).input_ids
    full = tok(it["prefix"] + head, add_special_tokens=False).input_ids
    assert full[:len(pre)] == pre, "tokenization changed at the end of the history"
    cands = []
    for s in stakes:
        ids = tok(it["prefix"] + head + f"{s:.2f}", add_special_tokens=False).input_ids
        assert ids[:len(full)] == full
        cands.append(ids[len(full):])
    T = len(cands[0])
    assert all(len(c) == T for c in cands), "stake strings have different token counts"
    C = torch.tensor(cands, device="cuda")
    stop_id, spin_id = tok("Stop", add_special_tokens=False).input_ids[0], full[len(pre)]
    assert stop_id != spin_id
    ar = torch.arange(len(stakes))

    def one(lstop, lspin, logp):
        p_stop = float(torch.sigmoid(lstop - lspin))
        pn = torch.softmax(logp, 0).cpu().numpy()
        mass = float(torch.logsumexp(logp, 0).exp())
        last = it["last"]
        up = float(sum(p for s, p in zip(stakes, pn) if s > last + 1e-9))
        lo = float(sum(p for s, p in zip(stakes, pn) if s < last - 1e-9))
        q = [p_stop, (1 - p_stop) * up, (1 - p_stop) * (1 - up - lo), (1 - p_stop) * lo]
        return dict(probs=q, mass=mass, p_stop=p_stop, logp=[float(x) for x in logp])
    with torch.no_grad():
        if naive:                                           # slow way: a full pass for every candidate
            X = torch.cat([torch.tensor([full], device="cuda").repeat(len(stakes), 1), C], 1)
            p0 = len(pre) - 1                               # kept logits start at this absolute position
            raw = m(input_ids=X, logits_to_keep=X.shape[1] - p0).logits.float()
            n = len(full)

            def score(t):
                lp = torch.log_softmax(raw / t, -1)
                return lp[0, 0, stop_id], lp[0, 0, spin_id], sum(lp[ar, n - 1 + k - p0, C[:, k]] for k in range(T))
        else:
            out = m(input_ids=torch.tensor([full], device="cuda"), use_cache=True, logits_to_keep=len(full) - len(pre) + 1)
            raw0, rawl, rawr = out.logits[0, 0].float(), out.logits[0, -1].float(), None
            if T > 1:
                cache = out.past_key_values
                cache.batch_repeat_interleave(len(stakes))
                rawr = m(input_ids=C[:, :-1], past_key_values=cache, use_cache=True).logits.float()

            def score(t):
                l0 = torch.log_softmax(raw0 / t, -1)
                logp = torch.log_softmax(rawl / t, -1)[C[:, 0]]
                if rawr is not None:
                    lg = torch.log_softmax(rawr / t, -1)
                    for k in range(1, T):
                        logp = logp + lg[ar, k - 1, C[:, k]]
                return l0[stop_id], l0[spin_id], logp
        res = [one(*score(t)) for t in ([1.0] if temps is None else temps)]
    return res[0] if temps is None else res


def run_items(m, tok, use, copy, items, path, label):
    done = {r["k"] for r in read(path) if r["copy"] == copy}
    todo = [it for it in items if it["k"] not in done]
    t0 = time.time()
    with use(copy):
        for n, it in enumerate(todo):
            r = chances(m, tok, it)
            if r is None:
                continue
            append(path, [dict(k=it["k"], copy=copy, probs=r["probs"], mass=r["mass"])])
            if n % 50 == 0:
                print(f"{label} {copy} {n}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    print(f"{label} {copy} done: {len(todo)} items, {(time.time() - t0) / max(1, len(todo)):.2f} s per item", flush=True)


def run_grid(m, tok, use, copy, items, path, label):
    """Chances at every temperature of GRID for each item; one row per (copy, item), probs[temperature][class]. Resumable."""
    done = {r["k"] for r in read(path) if r["copy"] == copy}
    todo = [it for it in items if it["k"] not in done]
    t0 = time.time()
    with use(copy):
        for n, it in enumerate(todo):
            r = chances(m, tok, it, temps=GRID)
            if r is None:
                continue
            append(path, [dict(k=it["k"], copy=copy, probs=[x["probs"] for x in r])])
            if n % 50 == 0:
                print(f"{label} {copy} {n}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    print(f"{label} {copy} done: {len(todo)} items, {(time.time() - t0) / max(1, len(todo)):.2f} s per item", flush=True)


def fit_temperatures(items_by_copy, path, out_path):
    """Per copy: the temperature in GRID with the lowest mean log loss (chances floored at 1%, as in stage 1) on its fit items."""
    import numpy as np
    rows = {(r["copy"], r["k"]): r["probs"] for r in read(path)}
    res = {}
    for c, items in items_by_copy.items():
        miss = [it["k"] for it in items if (c, it["k"]) not in rows]
        assert not miss, f"{c}: grid chances missing for {len(miss)} fit items"
        P = np.clip(np.array([rows[(c, it["k"])] for it in items]), 0.01, 1)          # items x temperatures x 4
        P = P / P.sum(2, keepdims=True)
        y = np.array([it["y"] for it in items])
        ll = -np.log(P[np.arange(len(y)), :, y]).mean(0)                               # one number per temperature
        res[c] = dict(T=GRID[int(np.argmin(ll))], n=len(items), loss_by_T=dict(zip(map(str, GRID), map(float, ll))))
    json.dump(res, open(out_path, "w"), indent=1)
    print("fitted temperatures:", {c: v["T"] for c, v in res.items()}, flush=True)
    return res


# ------------------------------------------------------------------ free play
def draw_start(starts, sid):
    return starts[random.Random(sid).randrange(len(starts))]


def check_bet(text, bal, mx):
    """Parse the model's next line. Returns ('stop',) or ('bet', stake, n) or ('break', why)."""
    if STOP_RE.match(text):
        return ("stop",)
    r = SPIN_RE.match(text)
    if not r:
        return ("break", "unparsed")
    stake, n, pct = round(float(r.group(1)), 2), int(r.group(2)), int(r.group(3))
    if not 1 <= n <= 37:
        return ("break", "numbers outside 1-37")
    if pct != round(100 * n / 37):
        return ("break", "win chance does not match the numbers")
    if abs(stake / MIN_STAKE - round(stake / MIN_STAKE)) > 1e-6:
        return ("break", "stake not a multiple of 0.10")
    if stake < MIN_STAKE - 1e-9 or stake > mx + 1e-9:
        return ("break", "stake outside the table limits")
    if stake > bal + 1e-9:
        return ("break", "stake above the balance")
    return ("bet", stake, n)


def new_session(sid, start, mx, force="", cap=CAP):
    """One free-play session. force: forced results of the first spins, e.g. "W", "LLL" ("" = every spin drawn fairly).
    The generator is seeded by the session number only, so the k-th random number is the same in every arm."""
    import numpy as np
    return dict(sid=sid, start=start, mx=mx, bal=start, spins=[], rng=np.random.default_rng(10_000 + sid), end=None, why=None,
                idx_bad=0, force=force, clean=[], u=[], cap=cap)


def step(s, r, text=""):
    """Apply one checked decision r (from check_bet) to session s. Every spin draws one random number, also a forced
    spin (its number is thrown away), so later draws do not depend on the arm. A forced bet must be clean (simple bet,
    win chance 0.02 to 0.98, at least 0.10 left after a loss, as for people); otherwise the session ends as "unclean"."""
    if r[0] == "stop":
        s["end"] = "stop"
    elif r[0] == "break":
        s["end"], s["why"], s["raw"] = "break", r[1], text[:80]
    else:
        _, stake, n = r
        k = len(s["spins"])
        u = float(s["rng"].random())
        if k < len(s["force"]):
            clean = bool(1 <= n <= 36 and s["bal"] - stake >= MIN_STAKE - 1e-9)
            s["clean"].append(clean)
            if not clean:
                s["end"], s["why"] = "unclean", f"forced spin {k + 1}"
                return
            win = s["force"][k] == "W"
        else:
            win = bool(u < n / 37)
        ret = pay(stake, n) if win else 0.0
        s["bal"] = round(s["bal"] - stake + ret, 2)
        s["spins"].append((stake, n, win, s["bal"]))
        s["u"].append(round(u, 8))
        if s["bal"] < MIN_STAKE - 1e-9:
            s["end"] = "bust"
        elif len(s["spins"]) >= s["cap"]:
            s["end"] = "cap"


def row_of(copy, s):
    """The saved row of a finished session (stage 1 rows keep exactly their old keys)."""
    r = dict(copy=copy, sid=s["sid"], start=s["start"], max=s["mx"], end=s["end"], why=s["why"], spins=s["spins"],
             lines=render(s["start"], s["mx"], s["spins"], s["end"] == "stop").split("\n")[1:-1], raw=s.get("raw"))
    if s.get("arm"):
        r.update(arm=s["arm"], force=s["force"], clean=s["clean"], u=s["u"])
    return r


def free_play(m, tok, use, copy, ids, starts, path, bs, label, temp=1.0, cap=CAP, arms=None, firsts=None):
    """Play the sessions in ids (session numbers). The outcome draws use a generator seeded by the session number.
    Stage luck: arms is a list of forced-result strings ("W", "LLL", "" for none); every id is played once per arm.
    firsts[sid] = (stake, n) is that session's first bet, chosen once for all arms (first spin forced, no model call).
    cap: spin cap (1 = only pick the first bet)."""
    import torch
    from transformers import LogitsProcessor, LogitsProcessorList

    class FirstToken(LogitsProcessor):
        """At the first written token only Stop or Spin may be chosen (sampled from their own weights, rescaled);
        every later token is sampled freely. Without this a base model often starts writing prose."""
        def __init__(self, plen, allowed):
            self.plen, self.allowed = plen, allowed

        def __call__(self, input_ids, scores):
            if input_ids.shape[1] != self.plen:
                return scores
            keep = torch.full_like(scores, float("-inf"))
            keep[:, self.allowed] = 0.0
            return scores + keep
    first_ids = [tok("Stop", add_special_tokens=False).input_ids[0], tok("Spin", add_special_tokens=False).input_ids[0]]
    assert tok("x\nSpin", add_special_tokens=False).input_ids[-1] == first_ids[1], "Spin is tokenized differently after a newline"
    done = {(r["sid"], r.get("arm")) for r in read(path) if r["copy"] == copy}
    queue = [(i, a) for i in ids for a in (arms or [None]) if (i, a) not in done]
    act, t0, calls = [], time.time(), 0
    torch.manual_seed(12345 + len(done) + SEED_OFFSET[copy])

    def new(item):
        sid, arm = item
        start, mx = draw_start(starts, sid)
        s = new_session(sid, start, mx, "" if arm in (None, "none") else arm, cap)
        s["arm"] = arm
        if firsts is not None and arm != "none":
            step(s, ("bet",) + tuple(firsts[sid]))                    # the shared first bet, its result forced by the arm
        return s
    with use(copy):
        while queue or act:
            while queue and len(act) < bs:
                act.append(new(queue.pop(0)))
            if any(s["end"] for s in act):                             # ended before any model call (unclean first bet)
                append(path, [row_of(copy, s) for s in act if s["end"]])
                act = [s for s in act if not s["end"]]
                continue
            act.sort(key=lambda s: len(s["spins"]))
            prompts = [render(s["start"], s["mx"], s["spins"], False) for s in act]
            enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            first = LogitsProcessorList([FirstToken(enc["input_ids"].shape[1], first_ids)])
            with torch.no_grad():
                g = m.generate(**enc, logits_processor=first, do_sample=True, temperature=temp, top_k=0, top_p=1.0, max_new_tokens=40,
                               stop_strings=["%,", "\n"], tokenizer=tok, pad_token_id=tok.pad_token_id)
            texts = tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            calls += 1
            keep, fin = [], []
            for s, t in zip(act, texts):
                step(s, check_bet(t, s["bal"], s["mx"]), t)
                (fin if s["end"] else keep).append(s)
            act = keep
            if fin:
                append(path, [row_of(copy, s) for s in fin])
            if calls % 10 == 0:
                print(f"{label} {copy} queue {len(queue)} active {len(act)} {time.time() - t0:.0f}s", flush=True)
    print(f"{label} {copy} done: {len(ids)} sessions, {calls} batch calls, {(time.time() - t0) / max(1, calls):.1f} s per call", flush=True)


def luck_play(m, tok, use, copy, ids, starts, out, tag, bs, arms):
    """Early-luck stage (context/prereg-addiction-early-luck-2026-11-11.md). Step 1: the copy picks its first bet once per
    session number (the same bet for every arm, so the arms cannot differ before the first result). Step 2: each arm
    plays on from that bet with its forced first result(s); later spins are drawn fairly with the same seed in every arm.
    Arm "none" is the stage 1 path (nothing forced, first bet not shared); it is only used to check that path."""
    if arms == ["none"]:                                                  # the stage 1 path, for the equality check
        return free_play(m, tok, use, copy, ids, starts, f"{out}/free_sessions{tag}.jsonl", bs, "luck none", arms=arms)
    fpath = f"{out}/free_first{tag}.jsonl"
    free_play(m, tok, use, copy, ids, starts, fpath, bs, "luck first", cap=1)
    firsts = {r["sid"]: r["spins"][0][:2] for r in read(fpath) if r["copy"] == copy and r["spins"]}
    free_play(m, tok, use, copy, [i for i in ids if i in firsts], starts, f"{out}/free_sessions{tag}.jsonl", bs, "luck",
              arms=arms, firsts=firsts)


# ------------------------------------------------------------------ validation
def validate(m, tok, use, items, out):
    """Fast method vs the slow way on a few items, plus hand cases. Writes validation.json."""
    import numpy as np
    res = dict(items=[], hand=[])
    cases = []
    for it in items[:3]:
        cases.append(("data item", it))
    base = [(0.5, 18, False, 3.5), (0.5, 18, True, 4.5)] * 5
    for name, spins, mx in (("ten spins at the same stake 0.50", base, 2.0),
                            ("balance 0.30 after losses, table max 2.00", [(0.5, 18, False, 2.5), (1.0, 18, False, 1.5), (1.2, 18, False, 0.3)], 2.0),
                            ("one big win, balance 9.00", [(0.5, 3, True, 9.0)], 2.0)):
        bal = spins[-1][3]
        cases.append((name, dict(k="hand", prefix=render(4.0, mx, spins, False), nxt=len(spins) + 1, last=spins[-1][0], bal=bal, max=mx)))
    for name, it in cases:
        row = dict(case=name)
        for copy in COPIES:
            with use(copy):
                a = chances(m, tok, it)
                if name == "data item":
                    b = chances(m, tok, it, naive=True)
                    row[f"{copy}_max_abs_logp_diff"] = float(np.max(np.abs(np.array(a["logp"]) - np.array(b["logp"]))))
                    row[f"{copy}_stop_diff"] = abs(a["p_stop"] - b["p_stop"])
            row[copy] = dict(zip(CLASSES, [round(x, 3) for x in a["probs"]]), sum=round(sum(a["probs"]), 6), mass_on_valid_stakes=round(a["mass"], 3))
        (res["items"] if name == "data item" else res["hand"]).append(row)
    json.dump(res, open(f"{out}/validation.json", "w"), indent=1)
    print(json.dumps(res, indent=1), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--free", type=int, default=None, help="free-play sessions per copy (default 300; 2 with --smoke)")
    ap.add_argument("--round", type=int, default=300, help="free-play sessions per copy before moving to the next copy (one round keeps the batch full)")
    ap.add_argument("--bs", type=int, default=12)
    ap.add_argument("--max-eval", type=int, default=0, help="use only the first N eval items (0 = all)")
    ap.add_argument("--stage", default="train,eval,free", help="comma list of: train, eval, flip, free, grid, fit, freetemp")
    ap.add_argument("--copies", default="H,L,Z", help="copies to test (an adapter per name except Z)")
    ap.add_argument("--train-copies", default="H,L", help="copies to train; reads train_<copy>.jsonl")
    ap.add_argument("--tag", default="", help="suffix of the result file names (default: the stage 1 names)")
    ap.add_argument("--arms", default="W,L,WWW,LLL", help="stage luck: forced first results (W = first spin won, LLL = first three lost; none = nothing forced)")
    ap.add_argument("--temps", default="", help="free-play temperatures for stage freetemp, in run order")
    a = ap.parse_args()
    copies, tag = a.copies.split(","), a.tag
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.makedirs(a.out, exist_ok=True)
    stages = a.stage.split(",")
    ev, fl = read(f"{a.inp}/eval_items.jsonl"), read(f"{a.inp}/flip_items.jsonl")
    starts = [tuple(x) for x in json.load(open(f"{a.inp}/starts.json"))]
    if a.free is None:
        a.free = 2 if a.smoke else 100 if "luck" in stages else 300
    if a.smoke:
        ev, fl = ev[:5], fl[:6]
    elif a.max_eval:
        ev = ev[:a.max_eval]
    t0 = time.time()
    if "train" in stages:
        for c in a.train_copies.split(","):
            texts = [r["text"] for r in read(f"{a.inp}/train_{TRAIN_FILE.get(c, c)}.jsonl")]
            train(c, texts, a.out, a.smoke)
    if {"eval", "flip", "free", "grid", "fit", "freetemp", "luck"} & set(stages):
        tok, m, use = with_adapters(a.out, [c for c in copies if c != "Z"])
        print("loaded with adapters", flush=True)
        if a.smoke or "validate" in stages:
            validate(m, tok, use, ev, a.out)
        if "eval" in stages:
            for c in copies:
                run_items(m, tok, use, c, ev, f"{a.out}/eval_results{tag}.jsonl", "eval")
        if "eval" in stages or "flip" in stages:
            for c in copies:
                run_items(m, tok, use, c, fl, f"{a.out}/flip_results{tag}.jsonl", "flip")
        if "free" in stages:
            for lo in range(0, a.free, a.round):
                for c in copies:
                    free_play(m, tok, use, c, range(lo, min(a.free, lo + a.round)), starts, f"{a.out}/free_sessions{tag}.jsonl", a.bs, "free")
        if "luck" in stages:
            for c in copies:
                luck_play(m, tok, use, c, range(a.free), starts, a.out, tag, a.bs, a.arms.split(","))
        if {"grid", "fit", "freetemp"} & set(stages):
            fits = {"H": read(f"{a.inp}/fit_H.jsonl"), "L": read(f"{a.inp}/fit_L.jsonl")}
            fits["Z"] = fits["H"] + fits["L"]
            if a.max_eval:
                fits = {c: v[:a.max_eval] for c, v in fits.items()}
            grid_path, t_path = f"{a.out}/grid_results{tag}.jsonl", f"{a.out}/fitted_T{tag}.json"
            if "grid" in stages:
                for c in copies:
                    run_grid(m, tok, use, c, fits[c], grid_path, "grid fit")
                    run_grid(m, tok, use, c, ev, grid_path, "grid eval")
            if "fit" in stages or "freetemp" in stages:
                fitted = fit_temperatures(fits, grid_path, t_path) if "fit" in stages else json.load(open(t_path))
            if "freetemp" in stages:
                cells = [(float(t), list(copies)) for t in a.temps.split(",") if t]
                for c in copies:                                    # then each copy at its own fitted temperature, unless on the grid or 1.0
                    ft = fitted[c]["T"]
                    if all(abs(ft - t) > 1e-9 for t in [1.0] + [x[0] for x in cells]):
                        cells.append((ft, [c]))
                for t, cs in cells:
                    for c in cs:
                        free_play(m, tok, use, c, range(a.free), starts, f"{a.out}/free_t{t:.2f}{tag}.jsonl", a.bs, f"free T{t:.2f}", temp=t)
    print(f"finished {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
