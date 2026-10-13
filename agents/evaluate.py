"""Score every trained model on held-out players and write outputs/scorecard.md.

  python -m agents.evaluate

1. Teacher-forced: test-player NLL / accuracy (and later-observation NLL) from the training metrics.
2. Free generation (slots, roulette): each model plays sessions from scratch, then the same
   signature functions run on human and simulated sessions (agents/signatures.py).
     slots    - test players' recorded outcome sequences are replayed (outcomes do not depend on bets)
     roulette - spin returns are drawn from training players' recorded returns (their mix of bet types)
3. Sessions (blackjack, roulette_sessions): model-expected decile vs human decile after a
   previous winning vs losing session (between-session chasing), on test players.
4. Interventions: models are fit on control arms only. NLL on the never-seen arms vs on control
   test players, and human arm effects next to the model's prediction (0: no arm input).
"""
import json
import math

import numpy as np
import torch

from agents import features as F
from agents import signatures as sig
from agents.data import load_task
from agents.data.common import SEED, by_split, pack
from agents.models import MODELS, load, split_heads
from agents.paths import OUTPUTS
from agents.train import score

SIMS = 20          # simulated sessions per test player
MAX_SPINS = 200    # roulette free-generation cap (humans: max 198)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


@torch.no_grad()
def next_probs(model, xs, ss, batch=512):
    """Probabilities for the next decision of every sequence (all sequences have equal length)."""
    out = []
    for i in range(0, len(xs), batch):
        X = torch.tensor(np.asarray(xs[i:i + batch], np.float32), device=DEVICE)
        S = torch.tensor(np.asarray(ss[i:i + batch]), device=DEVICE)
        out.append(torch.softmax(model(X, S)[:, -1], -1).cpu())
    return torch.cat(out).numpy()


def sample(p, rng):
    c = p.cumsum(1)
    return (rng.random((len(p), 1)) * c[:, -1:] > c).sum(1)


def rollout_slots(model, players, rng):
    outcomes = [[r["outcome"] for r in p["rounds"]] for p in players for _ in range(SIMS)]
    hist, xs, ss = ([[] for _ in outcomes] for _ in range(3))
    for t in range(len(outcomes[0])):
        for h, x, s in zip(hist, xs, ss):
            xv, sv = F.slots(h)
            x.append(xv); s.append(sv)
        bets = sample(next_probs(model, xs, ss), rng) + 1
        for h, b, o in zip(hist, bets, outcomes):
            h.append({"bet": int(b), "outcome": o[t], "net": F.slot_net(int(b), o[t])})
    return [{"rounds": h, "quit": False} for h in hist]


def rollout_roulette(model, players, returns, chip, rng):
    sims = [{"start": p["start"], "bank": p["start"], "rounds": [], "x": [], "s": [], "quit": False, "on": True}
            for p in players for _ in range(SIMS)]
    for _ in range(MAX_SPINS):
        on = [s for s in sims if s["on"]]
        if not on:
            break
        for s in on:
            x, st = F.roulette(s["rounds"], s["bank"], s["start"], chip)
            s["x"].append(x); s["s"].append(st)
        p = next_probs(model, [s["x"] for s in on], [s["s"] for s in on])
        affordable = np.arange(p.shape[1]) * chip <= np.array([s["bank"] for s in on])[:, None] + 1e-9
        choice = sample(p * affordable, rng)
        for s, c in zip(on, choice):
            if c == F.QUIT:
                s["quit"], s["on"] = True, False
                continue
            stake = c * chip
            net = stake * (rng.choice(returns) - 1)
            s["bank"] += net
            s["rounds"].append({"bet": stake, "net": net, "outcome": "win" if net > 0 else "loss"})
            s["on"] = s["bank"] >= chip - 1e-9
    return sims


def human_sessions(players):
    return [{"rounds": p["rounds"], "quit": p.get("quit", False)} for p in players]


def fmt(v):
    return "nan" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:+.3f}"


def sign_ok(model_v, human_v):
    if any(math.isnan(v) for v in (model_v, human_v)) or human_v == 0:
        return ""
    return " (sign ok)" if np.sign(model_v) == np.sign(human_v) else " (SIGN WRONG)"


def signature_table(title, specs, human, generated):
    names = list(generated)
    lines = [f"### {title}", "", "| signature | expected | human | " + " | ".join(names) + " |",
             "|---|---|---|" + "---|" * len(names)]
    for label, (fn, expect) in specs.items():
        h = fn(human)
        cells = [fmt(fn(g)) + (sign_ok(fn(g), h) if " - " in label else "") for g in generated.values()]
        lines.append(f"| {label} | {expect} | {fmt(h)} | " + " | ".join(cells) + " |")
    return lines + [""]


@torch.no_grad()
def session_effects(model, task, players):
    """Per head: mean decile after a previous win - after a previous loss (human target vs model expectation)."""
    X, S, Y = pack(players, device=DEVICE)
    probs = [torch.softmax(lg, -1) for lg in split_heads(torch.cat([model(X[i:i + 256], S[i:i + 256]) for i in range(0, len(X), 256)]), task["heads"])]
    prev_win, prev_loss = X[..., 3] > 0, X[..., 4] > 0
    out = {}
    for h, (name, p) in enumerate(zip(task["head_names"], probs)):
        ok = Y[..., h] >= 0
        exp = (p * torch.arange(p.shape[-1], device=DEVICE)).sum(-1)
        y = Y[..., h].float()
        out[name] = tuple(float(v[ok & prev_win].mean() - v[ok & prev_loss].mean()) for v in (y, exp))
    return out


def main():
    rng = np.random.default_rng(SEED)
    lines = ["# CasinoAgents scorecard", "",
             "Generated by `python -m agents.evaluate`. Held-out **test players** only; models never saw them.",
             "NLL = negative log-likelihood of the human's actual choice, nats per decision (lower is better; summed over heads).", ""]

    # --- 1. teacher-forced table
    lines += ["## 1. Teacher-forced fit on held-out players", "",
              "| game | model | test NLL | test acc | val NLL | later-obs NLL | uniform NLL | epochs |", "|---|---|---|---|---|---|---|---|"]
    tasks, trained = {}, {}
    for game in ("slots", "roulette", "blackjack", "roulette_sessions"):
        trained[game] = {n: m for n in MODELS if (m := load(game, n))}
        for n, (model, ck) in trained[game].items():
            m = ck["metrics"]
            late = f"{m['later_obs']['nll']:.3f}" if "later_obs" in m else "-"
            lines.append(f"| {game} | {n} | {m['test']['nll']:.3f} | {m['test']['acc']:.3f} | {m['val']['nll']:.3f} | {late} | {m['uniform_nll']:.3f} | {m['epochs']} |")
        if trained[game]:
            tasks[game] = load_task(game)
    lines += ["", "Session games sum three decile heads (gap, stake, rounds); uniform = 3 x ln 10.", ""]

    # --- 2. free generation signatures
    lines += ["## 2. Free-generation signatures (test players)", "",
              "Each cell: the effect measured on simulated sessions. `sign ok` = same direction as the held-out humans.", ""]
    summary, arms = {}, []
    if "slots" in tasks:
        test = by_split(tasks["slots"], "test")
        gen = {n: rollout_slots(m.to(DEVICE), test, rng) for n, (m, _) in trained["slots"].items()}
        lines += signature_table(f"Slots (Palmer 2024 S3, {len(test)} test players x {SIMS} sims, recorded outcomes)",
                                 sig.SLOTS, human_sessions(test), gen)
        summary["slots"] = {n: {k: fn(g) for k, (fn, _) in sig.SLOTS.items()} for n, g in gen.items()}
    if "roulette" in tasks:
        t = tasks["roulette"]
        test = by_split(t, "test")
        gen = {n: rollout_roulette(m.to(DEVICE), test, np.array(t["meta"]["returns"]), t["meta"]["chip"], rng)
               for n, (m, _) in trained["roulette"].items()}
        lines += signature_table(f"Roulette (Newall 2022+2023 control, {len(test)} test players x {SIMS} sims)",
                                 sig.ROULETTE, human_sessions(test), gen)
        summary["roulette"] = {n: {k: fn(g) for k, (fn, _) in sig.ROULETTE.items()} for n, g in gen.items()}

        # --- 4. interventions (appended after section 3)
        arms = ["## 4. Held-out interventions (fit on control arms only)", "",
                  "Test NLL on arm players the models never saw vs on control test players. If an arm changed behavior,",
                  "a control-only model should fit it worse. Human effect = arm - control (all players of that study).", "",
                  "| arm | study | n | human mean spins (arm / control) | human spend ratio (arm / control) | expected | " +
                  " | ".join(f"{n} NLL arm / control" for n in trained["roulette"]) + " |",
                  "|---|---|---|---|---|---|" + "---|" * len(trained["roulette"])]
        controls = {"n22": [p for p in t["players"] if p["arm"] == "control" and p["pid"].startswith("n22")],
                    "n23": [p for p in t["players"] if p["arm"] == "control" and p["pid"].startswith("n23")]}
        expect = {"banner": "no effect (Newall 2023)", "popup": "no effect (Newall 2023)", "delay": "less spend (Newall 2022)"}
        for arm, study in (("banner", "n23"), ("popup", "n23"), ("delay", "n22")):
            ps, start = by_split(t, arm), controls[study][0]["start"]
            arm_s, ctl_s = human_sessions(ps), human_sessions(controls[study])
            spins = f"{sig._mean([len(s['rounds']) for s in arm_s]):.2f} / {sig._mean([len(s['rounds']) for s in ctl_s]):.2f}"
            spend = f"{sig.spend_ratio(arm_s, start):.3f} / {sig.spend_ratio(ctl_s, start):.3f}"
            ctl_test = [p for p in test if p["pid"].startswith(study)]
            cells = [f"{score(m, pack(ps, device=DEVICE), t['heads'])['nll']:.3f} / {score(m, pack(ctl_test, device=DEVICE), t['heads'])['nll']:.3f}"
                     for m, _ in trained["roulette"].values()]
            arms.append(f"| {arm} | {study} | {len(ps)} | {spins} | {spend} | {expect[arm]} | " + " | ".join(cells) + " |")
        arms += ["", "Model-predicted arm effect is 0 by construction (no arm input). That is right for the message arms",
                  "and wrong for the speed limit, which these models cannot see (no time features).", ""]

    # --- 3. session-level chasing
    lines += ["## 3. Between-session chasing (teacher-forced, test players)", "",
              "Mean decile (0-9) after a winning previous session minus after a losing one. Human result (Zhang 2024 J Behav Addict):",
              "clear win chasing, i.e. players return **sooner** after a win (gap effect < 0).", "",
              "| game | target | human | " + " | ".join(MODELS) + " |", "|---|---|---|" + "---|" * len(MODELS)]
    for game in ("blackjack", "roulette_sessions"):
        if game not in tasks:
            continue
        test = by_split(tasks[game], "test")
        eff = {n: session_effects(m.to(DEVICE), tasks[game], test) for n, (m, _) in trained[game].items()}
        for h in tasks[game]["head_names"]:
            human = next(iter(eff.values()))[h][0]
            cells = [f"{fmt(eff[n][h][1])}{sign_ok(eff[n][h][1], human)}" if n in eff else "-" for n in MODELS]
            lines.append(f"| {game} | {h} | {fmt(human)} | " + " | ".join(cells) + " |")
        summary[game] = {n: {h: v[1] for h, v in e.items()} for n, e in eff.items()}
    lines += [""] + arms

    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / "scorecard.md").write_text("\n".join(lines), encoding="utf-8")
    (OUTPUTS / "scorecard.json").write_text(json.dumps(summary, indent=2))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
