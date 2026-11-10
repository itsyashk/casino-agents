"""Score every house-game model on held-out players and write outputs/scorecard.md (--cv: outputs/scorecard_cv.md).

  python -m experiments.evaluate             # quick: the saved checkpoints on the fixed test split (~30 s)
  python -m experiments.evaluate --cv        # cross-validated scorecard + memory ablation -> outputs/scorecard_cv.md (retrains everything)
  python -m experiments.evaluate --cv --game slots --model gru --memory full   # fill one slice of the cache
  python -m experiments.evaluate --cv --cached     # re-render outputs/scorecard_cv.md from the cache only

Quick mode:
1. Teacher-forced: test-player NLL / accuracy (and later-observation NLL) from the training metrics.
2. Free generation (slots, roulette): each model plays sessions from scratch, then the same
   signature functions run on human and simulated sessions (experiments/signatures.py).
     slots    - test players' recorded outcome sequences are replayed (outcomes do not depend on bets)
     roulette - spin returns are drawn from training players' recorded returns (their mix of bet types)
3. Sessions (blackjack, roulette_sessions): model-expected decile vs human decile after a
   previous winning vs losing session (between-session chasing), on test players.
4. Interventions: models are fit on control arms only. NLL on the never-seen arms vs on control
   test players, and human arm effects next to the model's prediction (0: no arm input).

--cv (tickets #15, #18): player-level 5-fold x 3 seeds per game x model x memory (1, 3, full rounds).
Each fold retrains from scratch (validation players for early stopping come from the non-test folds;
late steps, Banerjee bins and roulette returns are refit on the fold's training players). Every player
is a test player once per seed. Signatures are computed per test player, pooled over seeds, and get
95% CIs from a bootstrap over players. Results are cached in outputs/cv/*.npz (delete to recompute).
"""
import argparse
import math
import zlib
import json
import time

import numpy as np
import torch

from agents import features as F
from experiments import signatures as sig
from agents.data import TASKS, banerjee_sessions, load_task
from agents.data.common import LATE, MAX_LEN, SEED, SPLIT, by_split, pack
from agents.models import MODELS, fits, load, split_heads
from agents.paths import OUTPUTS
from agents.train import fit, memory_arg, score, with_memory

SIMS = 20          # simulated sessions per test player
MAX_SPINS = 200    # roulette free-generation cap (humans: max 198)
FOLDS, SEEDS, BOOT = 5, 3, 2000
CV_DIR = OUTPUTS / "cv"
SESSION_GAMES = ("blackjack", "roulette_sessions")
DEVICE = "cpu"   # the laptop GPU is off limits (CLAUDE.md); GPU work goes through tools/remote_run.sh
SIGN_TOL = 0.005  # quick mode has no human interval: a human effect smaller than this counts as "not testable"


@torch.no_grad()
def next_probs(model, xs, ss, last=False, batch=512):
    """Probabilities for the next decision of every sequence (all sequences have equal length).
    last=True feeds only the current step (memory-ablation models look at nothing else)."""
    if last:
        xs, ss = [x[-1:] for x in xs], [s[-1:] for s in ss]
    out = []
    for i in range(0, len(xs), batch):
        X = torch.tensor(np.asarray(xs[i:i + batch], np.float32), device=DEVICE)
        S = torch.tensor(np.asarray(ss[i:i + batch]), device=DEVICE)
        out.append(torch.softmax(model(X, S)[:, -1], -1).cpu())
    return torch.cat(out).numpy()


def model_rng(name):
    """One generator per model, seeded from (SEED, model name): adding a model never shifts another model's draws."""
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def sample(p, rng):
    c = p.cumsum(1)
    return (rng.random((len(p), 1)) * c[:, -1:] > c).sum(1)


def rollout_slots(model, players, rng, memory=None):
    outcomes = [[r["outcome"] for r in p["rounds"]] for p in players for _ in range(SIMS)]
    hist, xs, ss = ([[] for _ in outcomes] for _ in range(3))
    for t in range(len(outcomes[0])):
        for h, x, s in zip(hist, xs, ss):
            xv, sv = F.slots(F.recent(h, memory))
            x.append(xv); s.append(sv)
        bets = sample(next_probs(model, xs, ss, bool(memory)), rng) + 1
        for h, b, o in zip(hist, bets, outcomes):
            h.append({"bet": int(b), "outcome": o[t], "net": F.slot_net(int(b), o[t])})
    return [{"rounds": h, "quit": False} for h in hist]


def rollout_roulette(model, players, returns, chip, rng, memory=None):
    sims = [{"start": p["start"], "bank": p["start"], "rounds": [], "x": [], "s": [], "quit": False, "on": True}
            for p in players for _ in range(SIMS)]
    for _ in range(MAX_SPINS):
        on = [s for s in sims if s["on"]]
        if not on:
            break
        for s in on:
            x, st = F.roulette(F.recent(s["rounds"], memory), s["bank"], s["start"], chip)
            s["x"].append(x); s["s"].append(st)
        p = next_probs(model, [s["x"] for s in on], [s["s"] for s in on], bool(memory))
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


def session_labels(task):
    return ([f"{h}: after win - after loss session" for h in task["head_names"]] +
            [f"{h}: when down - when up overall" for h in task["head_names"]])


SESSION_EXPECT = {"gap: after win - after loss session": "< 0: return sooner after a win (Zhang 2024)"}


@torch.no_grad()
def session_parts(model, task, players):
    """Per player (n, 2 x heads, 4) signature parts (signatures.py) for the human decile and the model's
    expected decile: after a winning - losing previous session, and when down - up overall.
    Groups come from the real history, never from (possibly truncated) model features."""
    X, S, _ = pack(players, device=DEVICE)
    lg = torch.cat([model(X[i:i + 256], S[i:i + 256]) for i in range(0, len(X), 256)])
    exp = torch.stack([(torch.softmax(l, -1) * torch.arange(l.shape[-1], device=DEVICE)).sum(-1)
                       for l in split_heads(lg, task["heads"])], -1).cpu().numpy()
    H, M, c = [], [], 0
    for p in players:
        T, n = len(p["y"]), math.ceil(len(p["y"]) / MAX_LEN)
        e, y = exp[c:c + n].reshape(-1, exp.shape[-1])[:T], p["y"]
        c += n
        nets = np.array([r["net"] for r in p["rounds"]])
        prev, cum = np.r_[np.nan, nets[:-1]], np.r_[0.0, np.cumsum(nets)[:-1]]
        hp, mp = [], []
        for a, b in ((prev > 0, prev < 0), (cum < 0, cum > 0)):
            for h in range(y.shape[1]):
                ok = y[:, h] >= 0
                for v, out in ((y[:, h], hp), (e[:, h], mp)):
                    out.append([v[a & ok].sum(), (a & ok).sum(), v[b & ok].sum(), (b & ok).sum()])
        H.append(hp); M.append(mp)
    return np.array(H, float), np.array(M, float)


def fmt(v):
    return "nan" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:+.3f}"


def sign_ok(model_v, human_v):
    if any(math.isnan(v) for v in (model_v, human_v)):
        return ""
    if abs(human_v) < SIGN_TOL:
        return " (not testable)"
    return " (sign ok)" if np.sign(model_v) == np.sign(human_v) else " (SIGN WRONG)"


def signature_table(title, specs, human, generated):
    names = list(generated)
    lines = [f"### {title}", "", "| signature | expected | human | " + " | ".join(names) + " |",
             "|---|---|---|" + "---|" * len(names)]
    for label, (fn, expect) in specs.items():
        h = sig.effect(fn, human)
        cells = [fmt(v := sig.effect(fn, g)) + (sign_ok(v, h) if " - " in label else "") for g in generated.values()]
        lines.append(f"| {label} | {expect} | {fmt(h)} | " + " | ".join(cells) + " |")
    return lines + [""]


def quick():
    lines = ["# CasinoAgents scorecard", "",
             "Generated by `python -m experiments.evaluate`. Held-out **test players** only; models never saw them.",
             "NLL = negative log-likelihood of the human's actual choice, nats per decision (lower is better; summed over heads).",
             "Cross-validated version with CIs: `python -m experiments.evaluate --cv`.", ""]

    # --- 1. teacher-forced table
    lines += ["## 1. Teacher-forced fit on held-out players", "",
              "| game | model | test NLL | test acc | val NLL | later-obs NLL | uniform NLL | epochs |", "|---|---|---|---|---|---|---|---|"]
    tasks, trained = {}, {}
    for game in TASKS:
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
              "Each cell: the effect measured on simulated sessions. `sign ok` = same direction as the held-out humans.",
              f"`not testable` = the human effect is smaller than {SIGN_TOL} in size, too close to zero to call a direction (quick mode has no human interval; the `--cv` scorecard does).", ""]
    summary, arms = {}, []
    if "slots" in tasks:
        test = by_split(tasks["slots"], "test")
        gen = {n: rollout_slots(m.to(DEVICE), test, model_rng(n)) for n, (m, _) in trained["slots"].items()}
        lines += signature_table(f"Slots (Palmer 2024 S3, {len(test)} test players x {SIMS} sims, recorded outcomes)",
                                 sig.SLOTS, human_sessions(test), gen)
        summary["slots"] = {n: {k: sig.effect(fn, g) for k, (fn, _) in sig.SLOTS.items()}
                            for n, g in (gen | {"human": human_sessions(test)}).items()}
    if "roulette" in tasks:
        t = tasks["roulette"]
        test = by_split(t, "test")
        gen = {n: rollout_roulette(m.to(DEVICE), test, np.array(t["meta"]["returns"]), t["meta"]["chip"], model_rng(n))
               for n, (m, _) in trained["roulette"].items()}
        lines += signature_table(f"Roulette (Newall 2022+2023 control, {len(test)} test players x {SIMS} sims)",
                                 sig.ROULETTE, human_sessions(test), gen)
        summary["roulette"] = {n: {k: sig.effect(fn, g) for k, (fn, _) in sig.ROULETTE.items()}
                               for n, g in (gen | {"human": human_sessions(test)}).items()}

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
                  "and wrong for the speed limit, which these models cannot see (no time features).",
                  "Predicted vs observed arm effects with CIs, plus the fun-stops arms: `python -m experiments.interventions`",
                  "-> outputs/interventions.md.", ""]

    # --- 3. session-level chasing
    lines += ["## 3. Between-session chasing (teacher-forced, test players)", "",
              "Mean decile (0-9) after a winning previous session minus after a losing one. Human result (Zhang 2024 J Behav Addict):",
              "clear win chasing, i.e. players return **sooner** after a win (gap effect < 0).", "",
              "| game | target | human | " + " | ".join(MODELS) + " |", "|---|---|---|" + "---|" * len(MODELS)]
    for game in SESSION_GAMES:
        if game not in tasks:
            continue
        test = by_split(tasks[game], "test")
        parts = {n: session_parts(m.to(DEVICE), tasks[game], test) for n, (m, _) in trained[game].items()}
        for i, h in enumerate(tasks[game]["head_names"]):
            human = float(sig.value(next(iter(parts.values()))[0][:, i]))
            eff = {n: float(sig.value(M[:, i])) for n, (_, M) in parts.items()}
            cells = [f"{fmt(eff[n])}{sign_ok(eff[n], human)}" if n in eff else "-" for n in MODELS]
            lines.append(f"| {game} | {h} | {fmt(human)} | " + " | ".join(cells) + " |")
            for n in eff:
                summary.setdefault(game, {}).setdefault(n, {})[h] = eff[n]
    lines += [""] + arms
    write(lines, summary)


def write(lines, summary=None, stem="scorecard"):
    OUTPUTS.mkdir(exist_ok=True)
    (OUTPUTS / f"{stem}.md").write_text("\n".join(lines), encoding="utf-8")
    if summary is not None:
        (OUTPUTS / f"{stem}.json").write_text(json.dumps(summary, indent=2))
    print("\n".join(lines))


# ---------------------------------------------------------------- cross-validation (--cv)

def cv_split(task, fold, seed):
    """Player-level fold: fold `fold` of a seeded permutation is test, 15% of all players are validation,
    the rest train. Late steps, Banerjee bins and roulette returns are refit on the new training players.
    Intervention-arm players keep their arm split. Returns the CV players in pid order."""
    pool = sorted(by_split(task, "train", "val", "test"), key=lambda p: str(p["pid"]))
    perm = np.random.default_rng(seed).permutation(len(pool))
    val = set([i for k, i in enumerate(perm) if k % FOLDS != fold][:int(SPLIT[1] * len(pool))])
    for k, i in enumerate(perm):
        p = pool[i]
        p["split"] = "test" if k % FOLDS == fold else "val" if i in val else "train"
        p["late"] = np.zeros(len(p["y"]), bool)
        if p["split"] == "train" and task["game"] != "roulette":   # roulette: the last step is the quit decision
            p["late"][math.ceil(LATE * len(p["y"])):] = True
    if task["game"] in SESSION_GAMES:
        banerjee_sessions.fit_bins(task)
    if task["game"] == "roulette":
        task["meta"]["returns"] = [r["net"] / r["bet"] + 1 for p in by_split(task, "train") for r in p["rounds"]]
    return pool


def cv_fold(name, task, fold, seed, rng):
    """Train on one fold. Returns test NLL and {pid: (human parts, model parts)}, each (n_signatures, 4)."""
    cv_split(task, fold, seed)
    model, _ = fit(name, task, DEVICE, seed)
    test, mem = by_split(task, "test"), task.get("memory")
    nll = score(model, pack(test, device=DEVICE), task["heads"])["nll"]
    if task["game"] in SESSION_GAMES:
        H, M = session_parts(model, task, test)
    else:
        if task["game"] == "slots":
            specs, gen = sig.SLOTS, rollout_slots(model, test, rng, mem)
        else:
            specs = sig.ROULETTE
            gen = rollout_roulette(model, test, np.array(task["meta"]["returns"]), task["meta"]["chip"], rng, mem)
        hs = human_sessions(test)
        H = np.stack([fn(hs) for fn, _ in specs.values()], 1)
        M = np.stack([fn(gen).reshape(len(test), SIMS, 4).sum(1) for fn, _ in specs.values()], 1)
    if DEVICE == "cuda":
        torch.cuda.empty_cache()   # hand cached VRAM back between folds (the GPU is shared)
    return nll, {p["pid"]: (h, m) for p, h, m in zip(test, H, M)}


def cv_run(game, name, memory, task, seeds):
    """Cached CV result for one game x model x memory: nll (S, K), human / model parts (S, n_players, n_sig, 4)."""
    path = CV_DIR / f"{game}_{name}_mem{memory or 'full'}.npz"
    if path.exists():
        return dict(np.load(path))
    t0, task = time.time(), with_memory(task, memory)
    nll, H, M = np.zeros((seeds, FOLDS)), [], []
    for seed in range(seeds):
        rng, parts = np.random.default_rng(seed), {}
        for fold in range(FOLDS):
            nll[seed, fold], p = cv_fold(name, task, fold, seed, rng)
            parts.update(p)
        pids = sorted(parts, key=str)
        H.append([parts[p][0] for p in pids]); M.append([parts[p][1] for p in pids])
    out = dict(nll=nll, human=np.array(H), model=np.array(M), seconds=np.array(time.time() - t0))
    CV_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(path, **out)
    print(f"cv {game:<18}{name:<12} memory {memory or 'full':<5} NLL {nll.mean():.3f} +- {nll.std():.3f}"
          f"  ({out['seconds']:.0f}s)", flush=True)
    return out


def boot_ci(parts, W):
    """Point value and 95% bootstrap CI of a signature from per-player parts (n, 4); W = (BOOT, n) resample counts."""
    b = sig.value((W @ parts)[:, None])
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return float(sig.value(parts)), lo, hi


def cell(v, lo, hi):
    return f"{fmt(v)} [{lo:+.3f}, {hi:+.3f}]"


def cv_tables(game, labels, expects, res, W):
    """Signature table (models as columns) for one game at full memory."""
    names = [n for n in MODELS if (n, None) in res]
    if not names:            # a run with ablation slices only
        return []
    first = res[(names[0], None)]
    lines = [f"### {game} ({first['human'].shape[1]} players, {first['nll'].shape[0]} seeds x {FOLDS} folds)", "",
             "| signature | expected | human [95% CI] | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
    for i, (label, expect) in enumerate(zip(labels, expects)):
        hp = first["human"][:, :, i].sum(0)
        cells = []
        for n in names:
            r = res[(n, None)]
            c = cell(*boot_ci(r["model"][:, :, i].sum(0), W))
            _, hlo, hhi = boot_ci(hp, W)
            if " - " in label and hlo <= 0 <= hhi:
                c += " sign n/a (human CI spans 0)"
            elif " - " in label:
                ok = sum(np.sign(sig.value(r["model"][s, :, i])) == np.sign(sig.value(r["human"][s, :, i]))
                         for s in range(len(r["nll"])))
                c += f" sign {ok}/{len(r['nll'])}"
            cells.append(c)
        lines.append(f"| {label} | {expect} | {cell(*boot_ci(hp, W))} | " + " | ".join(cells) + " |")
    return lines + [""]


def cv(games, names, memories, seeds, cached=False):
    lines = ["# CasinoAgents scorecard (cross-validated)", "",
             f"Generated by `python -m experiments.evaluate --cv`. Player-level {FOLDS}-fold CV x {seeds} seeds: every model is",
             "retrained per fold and scored only on that fold's held-out players (every player is a test player once per seed).",
             "Effects pool all seeds; [95% CI] = percentile bootstrap over players (2000 resamples, the same resamples for",
             "human and model). `sign k/n` = seeds (of n run) in which the model effect has the human's sign;",
             "`sign n/a` = the human 95% CI includes 0, so no direction is scored.",
             "NLL = nats per decision on the fold's test players, mean +- sd over folds x seeds (summed over heads for sessions).",
             "Quick single-split scorecard and held-out interventions: `python -m experiments.evaluate` (outputs/scorecard.md).", ""]
    res, specs = {}, {}
    for game in games:
        task = load_task(game)
        specs[game] = ((list(sig.SLOTS.items()) if game == "slots" else list(sig.ROULETTE.items())) if game not in SESSION_GAMES
                       else [(l, (None, SESSION_EXPECT.get(l, "data"))) for l in session_labels(task)])
        for n in [n for n in names if fits(n, game)]:
            for mem in memories:
                if cached and not (CV_DIR / f"{game}_{n}_mem{mem or 'full'}.npz").exists():
                    continue
                if mem is None or n not in ("markov", "prospect", "gail", "prospect_gail"):   # markov: memory 1 by construction; the rest: full only
                    res[(game, n, mem)] = cv_run(game, n, mem, task, seeds)
    rng = np.random.default_rng(SEED)

    lines += ["## 1. Test NLL (held-out players)", "", "| game | " + " | ".join(MODELS) + " |", "|---|" + "---|" * len(MODELS)]
    for game in games:
        lines.append(f"| {game} | " + " | ".join(f"{r['nll'].mean():.3f} +- {r['nll'].std():.3f}" if (r := res.get((game, n, None))) else "-"
                                                    for n in MODELS) + " |")
    lines += ["", "Uniform: slots 1.609, roulette 3.045, sessions 6.908 (3 x ln 10).", "",
              "## 2. Signatures: model effect [95% CI] next to the human estimate", "",
              "Slots and roulette: free generation (20 simulated sessions per held-out player; slots replays the player's",
              "recorded outcomes, roulette draws returns from the fold's training players). Sessions: teacher-forced expected",
              "decile (0-9) vs the human decile, grouped by the previous session's result or by the cumulative net so far.", ""]
    games = [g for g in games if any(k[0] == g for k in res)]  # skip games with no cached/run results
    for game in games:
        n_players = next(r for (g, _, _), r in res.items() if g == game)["human"].shape[1]
        W = np.zeros((BOOT, n_players))
        np.add.at(W, (np.arange(BOOT)[:, None], rng.integers(n_players, size=(BOOT, n_players))), 1)
        labels, expects = zip(*((l, e) for l, (_, e) in specs[game]))
        game_res = {(n, m): r for (g, n, m), r in res.items() if g == game}
        lines += cv_tables(game, labels, expects, game_res, W)
        specs[game] = (labels, expects, game_res, W)

    lines += ["## 3. Memory ablation (ticket #18)", "",
              "Each architecture retrained (same CV) with history truncated to the last 1 or 3 rounds: features are rebuilt",
              "from those rounds only and the model sees only the current step. The current bankroll stays visible (roulette",
              "shows it on screen), so roulette memory-1 still knows its cumulative result through the bankroll.",
              "Markov is memory 1 by construction (state = last bet x last outcome), so it has one row.",
              "Columns: test NLL and the cumulative (down - up) signatures, which need more than the last outcome.",
              "Rows show what was run (missing rows were not run); ablation slices may use fewer seeds (see sign k/n).", ""]
    for game in games:
        labels, expects, game_res, W = specs[game]
        cols = [i for i, l in enumerate(labels) if "down" in l]
        hum = next(iter(game_res.values()))["human"]
        lines += [f"### {game}", "", "| model | memory | test NLL | " + " | ".join(labels[i] for i in cols) + " |",
                  "|---|---|---|" + "---|" * len(cols),
                  "| human | - | - | " + " | ".join(cell(*boot_ci(hum[:, :, i].sum(0), W)) for i in cols) + " |"]
        for n in MODELS:
            for mem in memories:
                if (r := game_res.get((n, mem))) is None:
                    continue
                cells = []
                for i in cols:
                    _, hlo, hhi = boot_ci(hum[:, :, i].sum(0), W)
                    if hlo <= 0 <= hhi:
                        cells.append(cell(*boot_ci(r["model"][:, :, i].sum(0), W)) + " sign n/a (human CI spans 0)")
                        continue
                    ok = sum(np.sign(sig.value(r["model"][s, :, i])) == np.sign(sig.value(r["human"][s, :, i])) for s in range(len(r["nll"])))
                    cells.append(cell(*boot_ci(r["model"][:, :, i].sum(0), W)) + f" sign {ok}/{len(r['nll'])}")
                lines.append(f"| {n} | {mem or 'full'} | {r['nll'].mean():.3f} +- {r['nll'].std():.3f} | " + " | ".join(cells) + " |")
        lines.append("")
    secs = sum(float(r["seconds"]) for r in res.values())
    lines += [f"Compute: {secs / 60:.0f} min of training + scoring in total (summed over cached runs).", ""]
    write(lines, stem="scorecard_cv")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cv", action="store_true", help="cross-validated scorecard + memory ablation")
    ap.add_argument("--game", nargs="+", choices=TASKS, default=list(TASKS))
    ap.add_argument("--model", nargs="+", choices=list(MODELS), default=list(MODELS))
    ap.add_argument("--memory", nargs="+", choices=["1", "3", "full"], default=["1", "3", "full"])
    ap.add_argument("--seeds", type=int, default=SEEDS)
    ap.add_argument("--cached", action="store_true", help="--cv: only render slices already in outputs/cv/, train nothing")
    a = ap.parse_args()
    if a.cv:
        cv(a.game, a.model, [memory_arg(m) for m in a.memory], a.seeds, a.cached)
    else:
        quick()


if __name__ == "__main__":
    main()
