"""Intervention test (ticket #19): fit on control arms only, then predict arms the models never saw.

  python -m experiments.interventions      # ~4 min on the RTX 3050 Ti -> outputs/interventions.md (+ .json)

1. Data: three Newall roulette RCTs, one stake-or-quit decision per spin (agents/data/newall_roulette.py
   builds the task from the pooled raw lists). Control arms (2022 speed-of-play "normal", 2023 take-time-to-think expt_cond 0,
   2022 fun-stops "none") are split 70/15/15 by player. Message arms (banner, popup, yellow, white) and
   the speed limit (delay) are never trained on or tuned on.
2. Fit markov / logistic / gru / transformer on control train players (early stop on control val players).
3. Free generation: each arm player and each control TEST player gets SIMS sessions from scratch (study start
   balance; spin returns drawn from training players' real returns, as in experiments/evaluate.py).
   Predicted effect = simulated arm - simulated control. No model has a message or time input, so the
   prediction is 0 by construction and any difference is Monte Carlo noise.
4. Observed effect = human arm - human control (all players of that study), 95% bootstrap CI over players.
Outcomes (Newall's): proportion bet = staked / (start + returned) capped at 1, spins played,
P(stopped with money left). Plus a per-decision check: NLL and quit rate on arm players vs control test players.
"""
import json

import numpy as np
import torch

from agents.data import newall_2022, newall_2023, newall_funstops, newall_roulette
from agents.data.common import SEED, by_split, pack
from experiments.evaluate import DEVICE, SIMS, human_sessions, rollout_roulette
from agents.models import MODELS, save, split_heads
from agents.paths import OUTPUTS
from agents.train import fit, score

BOOT = 2000
STUDIES = {  # prefix -> (name, arms, what the paper found)
    "n23": ("Newall 2023 take time to think", ["banner", "popup"], "no credible effect (Bayesian evidence for the null)"),
    "fs": ("Newall 2022 when the fun stops, stop", ["yellow", "white"],
           "no protective effect; authors' Rmd notes some evidence of a small *backfire* (more bet) for yellow, null for white"),
    "n22": ("Newall 2022 speed-of-play limit", ["delay"], "**reduced** spend (max 1 spin / 60 s)"),
}
OUTCOMES = {"proportion bet": "prop", "spins": "spins", "P(stop with money left)": "stopped"}


def outcomes(sessions, start):
    """Per-session arrays of the three Newall outcomes."""
    staked = np.array([sum(r["bet"] for r in s["rounds"]) for s in sessions])
    returned = np.array([sum(r["net"] + r["bet"] for r in s["rounds"]) for s in sessions])
    return {"prop": np.minimum(1.0, staked / (start + returned)),
            "spins": np.array([len(s["rounds"]) for s in sessions], float),
            "stopped": np.array([bool(s["quit"]) for s in sessions], float)}


def diff_ci(a, b, rng):
    """Mean(a) - mean(b) and a 95% bootstrap CI (resampling sessions / players)."""
    boots = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(BOOT)]
    return a.mean() - b.mean(), *np.percentile(boots, [2.5, 97.5])


def cell(d, lo, hi):
    star = "" if lo <= 0 <= hi else " *"
    return f"{d:+.3f} [{lo:+.3f}, {hi:+.3f}]{star}"


@torch.no_grad()
def quit_rates(model, players, heads):
    """(human quit share, model mean P(quit)) over all decisions of these players, teacher-forced."""
    X, S, Y = pack(players, device=DEVICE)
    p = torch.cat([torch.softmax(split_heads(model(X[i:i + 256], S[i:i + 256]), heads)[0], -1)[..., 0]
                   for i in range(0, len(X), 256)])
    ok = Y[..., 0] >= 0
    return float((Y[..., 0][ok] == 0).float().mean()), float(p[ok].mean())


def main():
    rng = np.random.default_rng(SEED)
    raw = newall_2022.load_raw() + newall_2023.load_raw() + newall_funstops.load_raw()
    task = newall_roulette.load(raw) | {"game": "interventions"}
    returns, chip = np.array(task["meta"]["returns"]), task["meta"]["chip"]
    study = {p["pid"]: p["pid"].split("_")[0] for p in task["players"]}
    models = {}
    for name in MODELS:
        model, epochs = fit(name, task, DEVICE)
        m = {"epochs": epochs, **{s: score(model, pack(by_split(task, s), device=DEVICE), task["heads"]) for s in ("val", "test")}}
        save(model.cpu(), name, task, m)
        models[name] = model.to(DEVICE)
        print(f"{name:<12} val {m['val']['nll']:.3f} test {m['test']['nll']:.3f} ({epochs} ep)", flush=True)

    res, eff_lines, lvl_lines, tf_lines = {}, [], [], []
    for pre, (title, arms, paper) in STUDIES.items():
        ps = [p for p in task["players"] if study[p["pid"]] == pre]
        start = ps[0]["start"]
        ctl_all = [p for p in ps if p["arm"] == "control"]
        ctl_test = [p for p in ctl_all if p["split"] == "test"]
        h_ctl = outcomes(human_sessions(ctl_all), start)
        h_ctl_test = outcomes(human_sessions(ctl_test), start)
        sim_ctl = {n: outcomes(rollout_roulette(m, ctl_test, returns, chip, rng), start) for n, m in models.items()}
        lvl_lines += [f"| {title} | {k} | {h_ctl_test[v].mean():.3f} | " + " | ".join(f"{sim_ctl[n][v].mean():.3f}" for n in models) + " |"
                      for k, v in OUTCOMES.items()]
        for n, m in models.items():
            q = quit_rates(m, ctl_test, task["heads"])
            tf_lines.append(f"| {title} | control (test, n={len(ctl_test)}) | {n} | {score(m, pack(ctl_test, device=DEVICE), task['heads'])['nll']:.3f} | {q[0]:.3f} | {q[1]:.3f} |")
        for arm in arms:
            arm_ps = [p for p in ps if p["arm"] == arm]
            h_arm = outcomes(human_sessions(arm_ps), start)
            sim_arm = {n: outcomes(rollout_roulette(m, arm_ps, returns, chip, rng), start) for n, m in models.items()}
            for k, v in OUTCOMES.items():
                obs = diff_ci(h_arm[v], h_ctl[v], rng)
                pred = {n: diff_ci(sim_arm[n][v], sim_ctl[n][v], rng) for n in models}
                res[f"{arm}/{v}"] = {"observed": obs, **pred}
                eff_lines.append(f"| {title} | {arm} (n={len(arm_ps)}) vs control (n={len(ctl_all)}) | {k} | "
                                 f"{h_ctl[v].mean():.3f} / {h_arm[v].mean():.3f} | {cell(*obs)} | " + " | ".join(cell(*pred[n]) for n in models) + " |")
            for n, m in models.items():
                q = quit_rates(m, arm_ps, task["heads"])
                tf_lines.append(f"| {title} | {arm} (all, n={len(arm_ps)}) | {n} | {score(m, pack(arm_ps, device=DEVICE), task['heads'])['nll']:.3f} | {q[0]:.3f} | {q[1]:.3f} |")
        print(f"done {title}", flush=True)

    names = " | ".join(models)
    n_split = {s: len(by_split(task, s)) for s in ("train", "val", "test")}
    lines = [
        "# Intervention test: control-only models vs never-seen arms", "",
        "Generated by `python -m experiments.interventions` (ticket #19).", "",
        f"Models were fit on **control arms only** of three Newall roulette RCTs ({n_split['train']} train / {n_split['val']} val / "
        f"{n_split['test']} test control players, split by player). Message arms (banner, popup, yellow, white) and the speed limit (delay) "
        "were never trained or tuned on. None of the models gets a message or a clock as input.", "",
        "## Published findings", "",
        *[f"- **{t}** ({', '.join(a)}): {p}" for t, a, p in STUDIES.values()], "",
        "## 1. Arm effects: observed (humans) vs predicted (free generation)", "",
        f"Effect = arm - control. Observed: all players of the study. Predicted: {SIMS} simulated sessions per arm player and per",
        "control **test** player. 95% bootstrap CI in brackets; `*` = CI excludes 0.", "",
        f"| study | comparison | outcome | human control / arm | observed effect | {names} |",
        "|---|---|---|---|---|" + "---|" * len(models), *eff_lines, "",
        "## 2. Levels: control test players vs the models' free generation", "",
        "Is the simulator calibrated at all? (Effects above are only meaningful if the levels are in the right range.)", "",
        f"| study | outcome | human (control test) | {names} |", "|---|---|---|" + "---|" * len(models), *lvl_lines, "",
        "## 3. Per decision (teacher-forced)", "",
        "NLL of the human's stake-or-quit choice (nats per decision) and the quit rate per decision, human vs model mean P(quit).",
        "If an arm changed the per-spin policy, a control-only model should fit arm players worse than unseen control players.", "",
        "| study | players | model | NLL | human quit / decision | model P(quit) |", "|---|---|---|---|---|---|", *tf_lines, "",
        "## 4. Verdict (this run)", "",
    ]
    for arm in [a for _, arms, _ in STUDIES.values() for a in arms]:
        obs = [k for k, v in OUTCOMES.items() if not res[f"{arm}/{v}"]["observed"][1] <= 0 <= res[f"{arm}/{v}"]["observed"][2]]
        pred = sum(not r[n][1] <= 0 <= r[n][2] for v in OUTCOMES.values() for r in [res[f"{arm}/{v}"]] for n in models)
        lines.append(f"- **{arm}**: observed human effect " + (f"**non-zero** on {', '.join(obs)}" if obs else "~null (all 3 CIs include 0)")
                     + f"; predicted effect non-zero in {pred} of {len(OUTCOMES) * len(models)} model x outcome cells (expected ~5% by chance).")
    lines.append("")
    (OUTPUTS / "interventions.md").parent.mkdir(exist_ok=True)
    (OUTPUTS / "interventions.md").write_text("\n".join(lines) + "\n" + INTERPRET, encoding="utf-8")
    (OUTPUTS / "interventions.json").write_text(json.dumps({k: {n: [float(x) for x in v] for n, v in d.items()} for k, d in res.items()}, indent=2))
    print("\n".join(lines))


INTERPRET = """## 5. What this does and does not show

- **Message arms (banner, popup, yellow, white).** A model with no message input predicts zero effect, and that is
  what section 1 shows (predicted CIs straddle 0; any non-zero value is simulation noise). The published human effect
  is ~null for both message studies: Newall 2023 found no credible effect of "take time to think", and Newall 2022
  found no protective effect of "when the fun stops, stop". Whether our re-analysis reproduces the null is in the
  `observed effect` column: no `*` means the 95% CI includes 0. Agreement here is weak evidence for the simulator: a
  model that ignores the message is right whenever the message does nothing. The stronger check is section 3: if arm
  players are fit about as well as unseen control players, their spin-by-spin choices look like control choices.
- **Speed-of-play limit (delay).** The delay arm spaced spins at most one per 60 s; the paper found lower spend.
  Our models **cannot** predict this: they have no clock, no elapsed-time or time-budget feature, and the control
  arm never shows a forced 60 s wait, so there is nothing to extrapolate from. They predict 0, which is wrong in
  direction whenever the observed effect is negative. What they **can** say: given the spins the delay players did
  play, section 3 compares the per-decision stake/quit policy with control. The human quit rate per decision there is
  the place the delay shows up (compare the delay and control quit rates there), and the models,
  never having seen a delay, keep the control quit rate. Per-decision NLL barely moves because quits are a small share
  of decisions, so NLL alone would not flag this arm. Predicting the effect would need
  a time feature (bet_time / play_ms exist in the raw files) and a model of quitting as a function of elapsed time,
  fit on natural speed variation in control and then extrapolated to a 60 s pace; that is not done here.
- **Resolution.** All three studies are single short Prolific sessions with small stakes. Results are spin-level and
  session-level only; nothing here says anything about real-money gamblers or between-session behavior.
- **Known simulation simplifications.** Spin returns are drawn from training players' pooled real returns (all bet
  types, all three studies), and the model may stake up to 20 chips in every study, although fun-stops capped stakes at
  10 chips (GBP 1.00). Both affect levels (section 2), not the arm - control difference, which uses the same simulator.
"""


if __name__ == "__main__":
    main()
