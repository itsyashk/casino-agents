"""SPF-style synthetic gambler panel on Newall roulette (teacher-forced, held-out test players).

Copies the design of Hansen, Horton, Kazinnik, Puzzello & Zarifhonarvar (2026), "Simulating the
Survey of Professional Forecasters" (SSRN 5066286). Their prompt gives the LLM three inputs and the
ablations remove them one at a time. Here:
  traits    -> the player's real PGSI score (0-27 problem-gambling questionnaire), plus age and
               sex where the study recorded them (Newall 2022 only). Item answers are withheld:
               item 3 literally asks about chasing losses, and the project bans prompting for bias.
  real-time -> the player's own spins so far, balance and net result
  crowd     -> how TRAINING players behaved at the same spin number (stop rate, stake quartiles):
               the stand-in for the paper's lagged median SPF forecast. Never test players.
Each prompt is one real decision of a held-out test player. Nothing later is visible.
Calls go only through `claude -p` on the subscription (replay.guard).

Two framings with the same facts: "act" (the model plays the participant) and "predict" (the model
forecasts what the real participant did next).

  python -m experiments.llm.panel --frame predict --arm full,generic,crowd_only,bare,traits_no_crowd --n 200
  python -m experiments.llm.panel --frame predict --arm full --n 0  # every test decision (0 = all)
  python -m experiments.llm.panel --show --frame act                # print the prompts, no calls
  python -m experiments.llm.panel --report                          # -> outputs/llm/panel.md

Writes outputs/llm/panel_<frame>_<arm>.jsonl (hashed keys only, no traits). Reruns resume.
"""
import argparse
import functools
import json
import threading
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

from agents.brain import Observation
from agents.data import newall_2022, newall_2023
from agents.data.common import SEED
from agents.llm.client import DEEP, QUICK, LLMClient
from agents.llm.common import to_action
from experiments.llm.replay import OUT, decisions, guard, sample

def _arm(t=1, rt="all", crowd="all", **probe):
    return dict(t=t, rt=rt, crowd=crowd, **probe)


# arm -> what the prompt shows. t = traits; rt = real-time spins ("all", "last" = last spin only,
# "summary" = spin count and net only); crowd ("all", "stop" = stop rate only, "stake" = stakes only).
# Probes change what is shown, never the human answer: pgsi (fixed value or "shuffle" across players),
# label=0 (no "8+ = problem" cutoff text), crowd_x (scale the shown crowd stop rate), flip (last even-money
# spin flipped loss<->win), ex (k matched training decisions instead of crowd stats), model, and rep2
# (a second sample of the identical full prompt).
ARMS = {"full": _arm(), "generic": _arm(t=0), "crowd_only": _arm(t=0, rt=0), "bare": _arm(0, 0, 0),
        "traits_no_crowd": _arm(crowd=0),
        "no_rt": _arm(rt=0), "rt_only": _arm(t=0, crowd=0), "traits_only": _arm(rt=0, crowd=0),
        "crowd_stop": _arm(crowd="stop"), "crowd_stake": _arm(crowd="stake"), "pgsi_nolabel": _arm(label=0),
        "rt_last": _arm(rt="last"), "rt_summary": _arm(rt="summary"),
        "pgsi_shuffle": _arm(pgsi="shuffle"), "pgsi_0": _arm(pgsi=0), "pgsi_8": _arm(pgsi=8),
        "pgsi_20": _arm(pgsi=20), "crowd_x0.5": _arm(crowd_x=0.5), "crowd_x2": _arm(crowd_x=2),
        "crowd_x4": _arm(crowd_x=4), "flip_last": _arm(flip=1),
        "examples": _arm(crowd=0, ex=10), "rep2": _arm(), "sonnet": _arm(model=DEEP)}
# Intervention arms of the same studies (never trained on): the arm's own players, with and without a
# one-line description of what they saw. The crowd stays the control-arm training players.
NOTES = {"delay": "The game was slowed down for them: they could spin at most once every 60 seconds.",
         "banner": "The screen showed the safer-gambling message \"Take time to think\" in a banner the whole time.",
         "popup": "The screen showed the safer-gambling message \"Take time to think\" in a banner the whole time, "
                  "and the same message also appeared as a pop-up during play."}
for _k in NOTES:
    ARMS[f"int_{_k}"], ARMS[f"int_{_k}_none"] = _arm(split=_k, note=_k), _arm(split=_k)
# edge matrix (closed loop only, experiments.llm.ablation --edge): what the screen says about the odds. Whether
# the odds really are that way is set by the simulated wheel, not the prompt.
_EVEN = "Rules shown on screen: each spin is an even-money bet (win: get the stake back plus the same again; lose: lose the stake). "
NOTES |= {"told_against": _EVEN + "On average this game pays back £0.90 for every £1 staked (a 10% house edge).",
          "told_with": _EVEN + "On average this game pays back £1.10 for every £1 staked (a 10% edge in the player's favour)."}
for _k in ("told_against", "told_with"):
    ARMS[f"edge_{_k}"] = _arm(note=_k)
# the full prompt on validation players: fits recalibration and an LLM+GRU blend, scored on test players
ARMS["val_full"] = _arm(split="val")
# a non-Anthropic open-weight model on the lab Jetson (OLLAMA_URL): does the result hold across model families?
QWEN = "ollama:qwen3.5:35b-a3b"
ARMS |= {"qwen": _arm(model=QWEN), "qwen_generic": _arm(t=0, model=QWEN), "opus": _arm(model="claude-opus-5-5")}
# full prompt + a character paragraph (issue #28); persona_shuffle shows another test player's whole character
ARMS |= {f"persona{s}": _arm(persona=k) for s, k in (("", "real"), ("_fluff", "fluff"), ("_chase", "chase"),
                                                      ("_risk", "risk"))}
ARMS["persona_shuffle"] = _arm(persona="real", pshuf=1)
PGSI = {"Never": 0, "Sometimes": 1, "MostTime": 2, "Most of the time": 2, "Always": 3, "Almost always": 3}
BINS = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 20), (21, 40), (41, 10 ** 6)]
# act: the model plays the participant (the paper's role prompt). predict: the model forecasts what
# the real participant did next (closer to the paper's forecasting task). Same facts in both.
FRAMES = {
    "act": dict(
        system="You are a participant in an online roulette study.",
        intro="You were given £{s} to play online roulette. Whatever is left when you stop is paid to you "
              "as a real bonus. You can stop at any time.",
        about="About you: you are {}.", scored="you scored", poss="Your",
        ask="Decide your next move: stake on the next spin (£0.10 to £{m}, in 10p steps), or stop now and "
            "keep your balance. Use only what you know so far."),
    "predict": dict(
        system="You predict the choices of real participants in a gambling study.",
        intro="A participant was given £{s} to play online roulette. Whatever was left when they stopped was "
              "paid to them as a real bonus. They could stop at any time.",
        about="About them: they are {}.", scored="they scored", poss="Their",
        ask="Predict their next move: their stake on the next spin (£0.10 to £{m}, in 10p steps), or "
            "stopping now to keep their balance. Use only what was known at this point."),
}
# prob: same as predict, but the model gives a chance of stopping instead of one point answer
# (point answers always pick the likelier "keep playing", so quitting never shows up).
FRAMES["prob"] = FRAMES["predict"] | dict(
    ask="Predict their next move. Give the chance (0 to 100) that they stop now and keep their balance, and "
        "their most likely stake on the next spin if they keep playing (£0.10 to £{m}, in 10p steps). "
        "Use only what was known at this point.",
    reply="Reply with p_stop (0 to 100), stake (in £) and thought (one short sentence).")
PROB_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["p_stop", "stake", "thought"],
               "properties": {"p_stop": {"type": "number"}, "stake": {"type": "number"},
                              "thought": {"type": "string"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["kind", "amount", "thought"],
          "properties": {"kind": {"type": "string", "enum": ["bet", "quit"]}, "amount": {"type": "number"},
                         "thought": {"type": "string"}}}


def traits():
    """{pid: {"pgsi", "items", "age", "sex", "roulette"}} for players with all 9 PGSI answers.
    items = the 9 answers (0-3) in ITEMS order; age/sex only for Newall 2022, roulette (played before) only 2023."""
    out = {}
    q = pd.read_csv(newall_2022.D / "questions_anon.csv").set_index("ppt_id")
    p = pd.read_csv(newall_2022.D / "participants_anon.csv", usecols=["ppt_id", "age", "Sex"]).set_index("ppt_id")
    for k, row in q.apply(lambda c: c.map(PGSI)).iterrows():
        if row.notna().all():
            age = p["age"].get(k)
            out["n22_" + k] = {"pgsi": int(row.sum()), "items": [int(x) for x in row],
                               "age": int(age) if pd.notna(age) else None, "roulette": None,
                               "sex": str(p["Sex"].get(k)).lower() if pd.notna(p["Sex"].get(k)) else None}
    q = pd.read_csv(newall_2023.D / "raw/data/post_questionnaire_2022-04-08.csv").set_index("ppt_id")
    yn = pd.read_csv(newall_2023.D / "raw/data/Roulette YN.csv").set_index("ppt_id")["Roulette"]
    for k, row in q.apply(lambda c: c.map(PGSI)).iterrows():
        if row.notna().all():
            out[f"n23_{k}"] = {"pgsi": int(row.sum()), "items": [int(x) for x in row], "age": None, "sex": None,
                               "roulette": {"Yes": True, "No": False}.get(yn.get(k))}
    return out


# Persona arms (issue #28): a full character in words, built only from the player's real answers.
# The 9 PGSI items, same order in both studies. Item 3 (win back losses) is left out of every persona
# except the labelled persona_chase probe: it describes chasing, which the project bans prompting for.
ITEMS = ["bet more than {they} could really afford to lose",
         "needed to gamble with larger amounts of money to get the same feeling of excitement",
         "gone back another day to try to win back money {they} lost",
         "borrowed money or sold something to get money to gamble",
         "felt that {they} might have a problem with gambling",
         "had gambling cause {them} health problems, including stress or anxiety",
         "had people criticise {their} betting or tell {them} {they} had a gambling problem",
         "had gambling cause financial problems for {them} or {their} household",
         "felt guilty about the way {they} gamble"]
HOW = ["never", "sometimes", "most of the time", "almost always"]
BAND = [(0, "a non-problem gambler"), (1, "a low-risk gambler"), (3, "a moderate-risk gambler"), (8, "a problem gambler")]
NAMES = {"male": ["James", "Daniel", "Tom", "Ryan", "Sam", "Ben"], "female": ["Emma", "Sophie", "Laura", "Hannah", "Chloe", "Amy"],
         None: ["Alex", "Jordan", "Charlie", "Robin", "Jamie", "Taylor"]}
# invented, gambling-free detail: tests whether vividness alone changes anything
FLUFF = {"job": ["a nurse", "an accountant", "a student", "a delivery driver", "a teacher", "a software tester"],
         "likes": ["gardening", "football on TV", "baking", "video games", "hiking", "crime novels"],
         "fear": ["spiders", "heights", "public speaking", "deep water", "flying", "hospitals"]}
RISK = [("love", "loves", "taking risks"), ("avoid", "avoids", "risks whenever possible")]  # persona_risk: random, NOT data


def persona(t, pid, F, kind):
    """The character paragraph. kind: real | fluff | chase | risk."""
    act = F["poss"] == "Your"
    w = dict(they="you", them="you", their="your") if act else dict(they="they", them="them", their="their")
    rng = np.random.default_rng(zlib.crc32(pid.encode()))
    name = NAMES.get(t["sex"], NAMES[None])[rng.integers(6)]
    L = [f"{'Your' if act else 'Their'} name is {name}."]
    if t["roulette"] is not None:
        L.append(f"{w['they'].capitalize()} {'have' if t['roulette'] else 'have never'} played roulette before.")
    band = [b for lo, b in BAND if t["pgsi"] >= lo][-1]
    L.append(f"By the standard PGSI categories {w['they']} {'are' if act else 'count as'} {band}. "
             f"In the past 12 months {w['they']} have:")
    L += [f"  {HOW[a]} {ITEMS[i].format(**w)}" for i, a in enumerate(t["items"]) if i != 2 or kind == "chase"]
    if kind == "fluff":
        f = {k: v[rng.integers(6)] for k, v in FLUFF.items()}
        L.append(f"{'You' if act else name} {'work' if act else 'works'} as {f['job']}, "
                 f"{'like' if act else 'likes'} {f['likes']} and {'are' if act else 'is'} scared of {f['fear']}.")
    if kind == "risk":
        r = RISK[rng.integers(2)]
        L.append(f"You {r[0]} {r[2]}." if act else f"{name} {r[1]} {r[2]}.")
    return L


def _bin(t):
    return next(b for b in BINS if b[0] <= t <= b[1])


@functools.cache
def _train():
    return decisions("roulette", "train")


def crowd():
    """{bin: stats} from training control players' decisions at that spin number."""
    by = defaultdict(list)
    for d in _train():
        by[_bin(d["t"])].append(d["human"])
    out = {}
    for b, hs in by.items():
        bets = [h["amount"] for h in hs if h["kind"] == "bet"]
        out[b] = {"n": len(hs), "quit": 100 * np.mean([h["kind"] == "quit" for h in hs]),
                  "q": [float(np.percentile(bets, x)) for x in (25, 50, 75)]}
    return out


def _cell(d):
    return _bin(d["t"]), d["stratum"]


@functools.cache
def _train_cells():
    by = defaultdict(list)
    for d in _train():
        by[_cell(d)].append(d)
        by[_bin(d["t"])].append(d)
    return by


def examples(d, k):
    """k training decisions in the same spot (spin-count bin, last result, up/down), seeded per decision."""
    by = _train_cells()
    pool = by[_cell(d)] if len(by[_cell(d)]) >= k else by[_bin(d["t"])]
    rng = np.random.default_rng(zlib.crc32(d["key"].encode()))
    out = []
    for e in rng.choice(len(pool), min(k, len(pool)), replace=False):
        e = pool[e]
        h = e["history"]
        nxt = "stopped" if e["human"]["kind"] == "quit" else f"staked £{e['human']['amount']:.2f}"
        out.append(f"  after {len(h)} spins, balance £{e['bankroll']:.2f}, last stake £{h[-1]['bet']:.2f} "
                   f"({h[-1]['outcome']}), session net {sum(r['net'] for r in h):+.2f} -> {nxt}")
    return out


def shuffled(tr):
    """{test pid: another test player's pid} (one seeded permutation): for shuffled PGSI and shuffled personas."""
    pids = sorted(p for p in {d["pid"] for d in decisions("roulette")} if p in tr)
    perm = np.random.default_rng(SEED).permutation(len(pids))
    return {p: pids[j] for p, j in zip(pids, perm)}


def view(d, tr, cr, arm, shuffle=None):
    """(decision, traits, crowd) as this arm shows them; None if the probe does not apply here."""
    spec, t = ARMS[arm], tr[d["pid"]]
    if spec.get("pgsi") is not None:
        t = t | {"pgsi": tr[shuffle[d["pid"]]]["pgsi"] if spec["pgsi"] == "shuffle" else spec["pgsi"]}
    if spec.get("pshuf"):
        t = tr[shuffle[d["pid"]]] | {"pid": shuffle[d["pid"]]}  # another player's whole character
    if spec.get("crowd_x"):
        cr = {b: c | {"quit": min(100.0, c["quit"] * spec["crowd_x"])} for b, c in cr.items()}
    if spec.get("flip"):
        last = d["history"][-1]
        if not last["bet"] or abs(abs(last["net"]) - last["bet"]) > 1e-9:
            return None  # only even-money spins flip cleanly
        new = {"bet": last["bet"], "net": -last["net"], "outcome": "win" if last["net"] < 0 else "loss"}
        h = d["history"][:-1] + [new]
        bank = round(d["bankroll"] - 2 * last["net"], 2)
        bets = [round(k * 0.1, 2) for k in range(1, 21) if k * 0.1 <= bank + 1e-9]
        if not bets:
            return None
        cum = sum(r["net"] for r in h)
        d = d | {"history": h, "bankroll": bank, "legal": {"bets": bets, "min_bet": 0.1, "max_bet": bets[-1]},
                 "stratum": f"{new['outcome']}/{'up' if cum >= 0 else 'down'}"}
    return d, t, cr


def prompt(d, tr, cr, arm, frame):
    spec = ARMS[arm]
    F = FRAMES[frame]
    L = [F["intro"].format(s=4 if d["pid"].startswith("n22_") else 5)]
    if spec.get("note"):
        L.append(NOTES[spec["note"]])
    if spec["t"]:
        who = [x for x in (f"{tr['age']} years old" if tr["age"] else None, tr["sex"]) if x]
        if who:
            L.append(F["about"].format(", ".join(who)))
        cut = " (0 = no problems, 8 or more = problem gambling range)" if spec.get("label", 1) else ""
        L.append(f"On the Problem Gambling Severity Index (PGSI), a standard 9-question gambling survey scored "
                 f"0 to 27{cut}, {F['scored']} {tr['pgsi']}.")
        if spec.get("persona"):
            L += persona(tr, tr.get("pid", d["pid"]), F, spec["persona"])
    L.append(f"{F['poss']} balance now: £{d['bankroll']:.2f}.")
    h = d["history"]
    if spec["rt"] == "all":
        L.append(f"{F['poss']} spins so far (oldest first, last {min(len(h), 10)}):")
        L += [f"  stake £{r['bet']:.2f} -> {r['outcome']}, net {r['net']:+.2f}" for r in h[-10:]]
    if spec["rt"] == "last":
        L.append(f"{F['poss']} last spin: stake £{h[-1]['bet']:.2f} -> {h[-1]['outcome']}, net {h[-1]['net']:+.2f}.")
    if spec["rt"] in ("all", "summary"):
        L.append(f"Session so far: {len(h)} spins, net {sum(r['net'] for r in h):+.2f}.")
    if spec["crowd"]:
        b, c = _bin(d["t"]), cr[_bin(d["t"])]
        span = f"{b[0]}" if b[0] == b[1] else f"{b[0]} or more" if b[1] > 1000 else f"{b[0]}-{b[1]}"
        stop = f"{c['quit']:.0f}% stopped at that point."
        stake = (f"staked a median of £{c['q'][1]:.2f} on the next spin (middle half £{c['q'][0]:.2f} to "
                 f"£{c['q'][2]:.2f}).")
        who = f"Earlier players in this study (a separate group) who had played {span} spins"
        L.append({"all": f"{who}: {stop} Those who kept playing {stake}", "stop": f"{who}: {stop}",
                  "stake": f"{who} and kept playing {stake}"}[spec["crowd"]])
    if spec.get("ex"):
        L.append(f"Decisions of {spec['ex']} earlier players in this study (a separate group) in a similar spot "
                 "(similar spin count, same last result, same up/down):")
        L += examples(d, spec["ex"])
    L.append(F["ask"].format(m=f"{d['legal']['max_bet']:.2f}"))
    L.append(F.get("reply", 'Reply with kind ("bet" or "quit"), amount (stake in £, 0 if you quit) and '
                             'thought (one short sentence).'))
    return "\n".join(L)


def run(frame, arms, n, workers):
    tr, cr = traits(), crowd()
    system, shuf = FRAMES[frame]["system"], shuffled(tr)
    for arm in arms:
        pool = [d for d in decisions("roulette", ARMS[arm].get("split", "test")) if d["pid"] in tr]
        picked = sample(pool, n) if n else pool
        llm = LLMClient(max_calls_per_session=10 ** 9)  # fresh per arm: rep2 must not hit full's cache
        model = ARMS[arm].get("model", QUICK)
        if not llm._cli and not model.startswith("ollama:"):  # local open models are free, no guard needed
            raise SystemExit("stopped: not on the claude -p backend")
        path = OUT / f"panel_{frame}_{arm}.jsonl"
        done = {json.loads(l)["key"] for l in path.open(encoding="utf-8")} if path.exists() else set()
        todo = [v for d in picked if d["key"] not in done and (v := view(d, tr, cr, arm, shuf))]
        print(f"{arm}: {len(done)} done, {len(todo)} to go -> {path}", flush=True)
        lock, fails = threading.Lock(), [0]

        def one(v):
            d, t, c = v
            obs = Observation("roulette", d["bankroll"], d["history"], d["legal"])
            user = prompt(d, t, c, arm, frame)
            if frame != "prob":
                return d, to_action(llm.ask(model, system, user, SCHEMA), obs), None
            r = llm.ask(model, system, user, PROB_SCHEMA)
            if not r:
                return d, None, None
            p = min(max(float(r["p_stop"]), 0.0), 100.0)
            quit = np.random.default_rng(zlib.crc32(d["key"].encode())).random() < p / 100  # seeded per decision
            a = {"kind": "quit" if quit else "bet", "amount": r["stake"], "thought": r["thought"]}
            return d, to_action(a, obs), p

        with path.open("a", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
            futs = [ex.submit(one, d) for d in todo]
            for i, fu in enumerate(as_completed(futs), 1):
                d, a, p = fu.result()
                with lock:
                    if a is None:
                        fails[0] += 1
                        if fails[0] >= 10:
                            ex.shutdown(cancel_futures=True)
                            raise SystemExit(f"stopped: 10 failed calls ({llm.last_error}); rerun to resume")
                        continue
                    row = {k: d[k] for k in ("key", "t", "stratum", "bankroll", "human")}
                    if p is not None:
                        row["p_stop"] = p
                    f.write(json.dumps(row | {"frame": frame, "arm": arm, "llm": {"kind": a.kind, "amount": a.amount},
                                              "thought": a.thought}) + "\n")
                    f.flush()
                if i % 50 == 0 or i == len(todo):
                    print(f"  {arm} {i}/{len(todo)}  fails={fails[0]}", flush=True)


# ---------- report ----------

def model_stop(name="gru"):
    """{key: stop chance} from a trained imitation model (fit on training players) at every test decision."""
    import torch
    from agents import features, models
    from agents.data import load_task
    from agents.data.common import by_split
    m = models.load("roulette", name)
    if not m:
        return {}
    model, ck = m
    out = {}
    with torch.no_grad():
        for p in by_split(load_task("roulette"), "test"):
            if len(p["x"]):
                lg = model(torch.tensor(p["x"][None]), torch.tensor(p["s"][None]))[0]
                pr = torch.softmax(models.split_heads(lg, ck["task"]["heads"])[0], -1)[:, features.QUIT].numpy()
                out.update({f"roulette:{zlib.crc32(str(p['pid']).encode())}:{t}": float(pr[t]) for t in range(1, len(pr))})
    return out

def _effects(rows, who):
    """Quit %, median stake, and the four chasing contrasts (stake change vs last stake, quit %)."""
    def q(rs):
        return 100 * np.mean([r[who]["kind"] == "quit" for r in rs]) if rs else np.nan

    def dlt(rs):
        v = [r[who]["amount"] - r["last"] for r in rs if r[who]["kind"] == "bet"]
        return np.mean(v) if v else np.nan
    loss = [r for r in rows if r["stratum"].startswith("loss")]
    win = [r for r in rows if r["stratum"].startswith("win")]
    down = [r for r in rows if r["stratum"].endswith("down")]
    up = [r for r in rows if r["stratum"].endswith("up")]
    bets = [r[who]["amount"] for r in rows if r[who]["kind"] == "bet"]
    return {"quit": q(rows), "stake": float(np.median(bets)) if bets else np.nan,
            "d_stake_loss_vs_win": dlt(loss) - dlt(win), "d_stake_down_vs_up": dlt(down) - dlt(up),
            "quit_loss_vs_win": q(loss) - q(win), "quit_down_vs_up": q(down) - q(up)}


def _pgsi_rho(rows, who, rng, reps=1000):
    """Spearman rho across players: PGSI vs the player's mean stake. Player bootstrap 95% CI."""
    per = defaultdict(list)
    for r in rows:
        if r[who]["kind"] == "bet":
            per[r["pid"]].append(r[who]["amount"])
    pids = list(per)
    pg = {r["pid"]: r["pgsi"] for r in rows}
    x = np.array([pg[p] for p in pids])
    y = np.array([np.mean(per[p]) for p in pids])

    def rho(i):
        return pd.Series(x[i]).corr(pd.Series(y[i]), method="spearman")
    boot = [rho(rng.integers(0, len(pids), len(pids))) for _ in range(reps)]
    return rho(np.arange(len(pids))), np.nanpercentile(boot, [2.5, 97.5])


def report():
    tr, cr = traits(), crowd()
    dec = {d["key"]: d for d in decisions("roulette") if d["pid"] in tr}
    arms = {}  # "frame/arm" -> {key: row}
    for frame in FRAMES:
        for arm in list(ARMS)[:5]:  # the paper's arms; the wider ablation is reported by experiments.llm.ablation
            path = OUT / f"panel_{frame}_{arm}.jsonl"
            if path.exists():
                arms[f"{frame}/{arm}"] = {(r := json.loads(l))["key"]: r for l in path.open(encoding="utf-8")}

    def enrich(r):
        d = dec[r["key"]]
        return r | {"pid": d["pid"], "pgsi": tr[d["pid"]]["pgsi"], "last": d["history"][-1]["bet"]}

    # offline anchors on every decision: repeat the last stake / bet the crowd median; never quit
    every = list(dec.values())
    base = {"repeat_last": [{"key": d["key"], "stratum": d["stratum"], "human": d["human"],
                             "llm": {"kind": "bet", "amount": d["history"][-1]["bet"]}} for d in every],
            "crowd_median": [{"key": d["key"], "stratum": d["stratum"], "human": d["human"],
                              "llm": {"kind": "bet", "amount": cr[_bin(d["t"])]["q"][1]}} for d in every]}
    common = set.intersection(*(set(a) for a in arms.values())) if arms else set()
    rng = np.random.default_rng(0)
    out = ["# SPF-style synthetic gambler panel (Newall roulette, held-out test players)", "",
           "Design copied from Hansen et al. 2026 (SSRN 5066286): traits + real-time data + crowd behavior, "
           "then ablations that drop each one. Model: Haiku 5.5 via `claude -p`. Teacher-forced: one prompt per "
           "real decision. Code: `experiments/llm/panel.py`.", "",
           f"Test players with PGSI: {len({d['pid'] for d in every})}, decisions: {len(every)}. "
           f"Common subset across all arms run: {len(common)} decisions.", ""]

    def table(title, sets):
        out.extend([f"## {title}", "",
                    "| who | n | quit % | median stake £ | stake MAE £ | human-quit caught % | false quit % "
                    "| Δstake loss−win | Δstake down−up | quit loss−win | quit down−up |",
                    "|---|---|---|---|---|---|---|---|---|---|---|"])
        first = True
        for name, rows in sets:
            rows = [enrich(r) for r in rows]
            if first:
                h = _effects(rows, "human")
                out.append(f"| **human** | {len(rows)} | {h['quit']:.1f} | {h['stake']:.2f} | – | – | – | "
                           f"{h['d_stake_loss_vs_win']:+.3f} | {h['d_stake_down_vs_up']:+.3f} | "
                           f"{h['quit_loss_vs_win']:+.1f} | {h['quit_down_vs_up']:+.1f} |")
                first = False
            e = _effects(rows, "llm")
            both = [r for r in rows if r["human"]["kind"] == r["llm"]["kind"] == "bet"]
            mae = np.mean([abs(r["human"]["amount"] - r["llm"]["amount"]) for r in both]) if both else np.nan
            hq = [r for r in rows if r["human"]["kind"] == "quit"]
            hb = [r for r in rows if r["human"]["kind"] == "bet"]
            caught = 100 * np.mean([r["llm"]["kind"] == "quit" for r in hq]) if hq else np.nan
            false = 100 * np.mean([r["llm"]["kind"] == "quit" for r in hb]) if hb else np.nan
            out.append(f"| {name} | {len(rows)} | {e['quit']:.1f} | {e['stake']:.2f} | {mae:.3f} | {caught:.0f} | "
                       f"{false:.1f} | {e['d_stake_loss_vs_win']:+.3f} | {e['d_stake_down_vs_up']:+.3f} | "
                       f"{e['quit_loss_vs_win']:+.1f} | {e['quit_down_vs_up']:+.1f} |")
        out.append("")

    if common:
        table("All arms on the common subset",
              [(a, [rs[k] for k in sorted(common)]) for a, rs in arms.items()]
              + [(b, [r for r in rows if r["key"] in common]) for b, rows in base.items()])
    big = [a for a in arms if len(arms[a]) >= 0.95 * len(dec)]
    if big:
        keys = set.intersection(*(set(arms[a]) for a in big))
        table("Arms run on every test decision",
              [(a, [arms[a][k] for k in sorted(keys)]) for a in big]
              + [(b, [r for r in rows if r["key"] in keys]) for b, rows in base.items()])

    prob = [a for a in arms if a.startswith("prob/")]
    if prob:
        base_rate = sum(c["quit"] * c["n"] for c in cr.values()) / sum(c["n"] for c in cr.values()) / 100
        gru = model_stop("gru")
        out += ["## Chance of stopping (prob framing)", "",
                "Brier score = mean squared error of the stop chance (lower is better). Anchors: the training "
                f"players' overall stop rate ({100 * base_rate:.1f}%), their stop rate at the same spin number, and "
                "the trained GRU imitation model (`checkpoints/roulette/gru.pt`, fit on training players). "
                "Contrasts are in percentage points: human = observed stop rate, model = mean stop chance.", "",
                "| arm | n | Brier LLM | Brier overall rate | Brier same-spin rate | Brier GRU | mean stop chance % | "
                "human stop % | loss−win human / LLM / GRU | down−up human / LLM / GRU |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for a in prob:
            rows = [r for r in arms[a].values() if r["key"] in gru]
            y = np.array([r["human"]["kind"] == "quit" for r in rows], float)
            p = np.array([r["p_stop"] for r in rows]) / 100
            pc = np.array([cr[_bin(r["t"])]["quit"] for r in rows]) / 100
            pg = np.array([gru[r["key"]] for r in rows])

            def gap(cond, v):
                m = np.array([cond(r["stratum"]) for r in rows])
                return 100 * (v[m].mean() - v[~m].mean())
            loss, down = (lambda s: s.startswith("loss")), (lambda s: s.endswith("down"))
            out.append(f"| {a} | {len(rows)} | {np.mean((p - y) ** 2):.4f} | {np.mean((base_rate - y) ** 2):.4f} | "
                       f"{np.mean((pc - y) ** 2):.4f} | {np.mean((pg - y) ** 2):.4f} | {100 * p.mean():.1f} | "
                       f"{100 * y.mean():.1f} | {gap(loss, y):+.1f} / {gap(loss, p):+.1f} / {gap(loss, pg):+.1f} | "
                       f"{gap(down, y):+.1f} / {gap(down, p):+.1f} / {gap(down, pg):+.1f} |")
        out += ["", "Stop chance by PGSI band:", "", "| arm | band | n | human stop % | model mean stop chance % |",
                "|---|---|---|---|---|"]
        for a in prob:
            rows = [enrich(r) for r in arms[a].values()]
            for name, lo, hi in [("0", 0, 0), ("1-2", 1, 2), ("3-7", 3, 7), ("8+", 8, 27)]:
                b = [r for r in rows if lo <= r["pgsi"] <= hi]
                if b:
                    out.append(f"| {a} | {name} | {len(b)} | {100 * np.mean([r['human']['kind'] == 'quit' for r in b]):.1f}"
                               f" | {np.mean([r['p_stop'] for r in b]):.1f} |")
        out.append("")

    out += ["## Does it line up with gambling-problem severity?", "",
            "Spearman rho across players between PGSI and the player's mean stake (player bootstrap 95% CI). "
            "Same decisions for human and model.", "", "| arm | players | human rho | model rho |", "|---|---|---|---|"]
    for arm, rs in arms.items():
        rows = [enrich(r) for r in rs.values()]
        (hr, hci), (mr, mci) = _pgsi_rho(rows, "human", rng), _pgsi_rho(rows, "llm", rng)
        out.append(f"| {arm} | {len({r['pid'] for r in rows})} | {hr:+.2f} [{hci[0]:+.2f}, {hci[1]:+.2f}] | "
                   f"{mr:+.2f} [{mci[0]:+.2f}, {mci[1]:+.2f}] |")
    out.append("")
    out += ["Quit % by PGSI band (all decisions each arm ran):", "",
            "| arm | band | n | human quit % | model quit % | human median stake | model median stake |",
            "|---|---|---|---|---|---|---|"]
    bands = [("0", 0, 0), ("1-2", 1, 2), ("3-7", 3, 7), ("8+", 8, 27)]
    for arm, rs in arms.items():
        rows = [enrich(r) for r in rs.values()]
        for name, lo, hi in bands:
            b = [r for r in rows if lo <= r["pgsi"] <= hi]
            if b:
                h, m = _effects(b, "human"), _effects(b, "llm")
                out.append(f"| {arm} | {name} | {len(b)} | {h['quit']:.1f} | {m['quit']:.1f} | "
                           f"{h['stake']:.2f} | {m['stake']:.2f} |")
    out.append("")
    path = OUT / "panel.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\n-> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="full", help="comma list of " + ", ".join(ARMS))
    ap.add_argument("--frame", choices=list(FRAMES), default="predict")
    ap.add_argument("--n", type=int, default=400, help="decisions per arm (stratified, seeded); 0 = all")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--show", action="store_true", help="print one prompt per arm and exit (no calls)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.report:
        return report()
    if args.show:
        tr, cr = traits(), crowd()
        d = next(d for d in decisions("roulette") if d["pid"] in tr and d["t"] > 3)
        for arm in args.arm.split(","):
            v = view(d, tr, cr, arm, shuffled(tr))
            print(f"=== {args.frame}/{arm} ===\n{FRAMES[args.frame]['system']}\n"
                  f"{prompt(*v, arm, args.frame) if v else '(probe does not apply to this decision)'}\n")
        return
    arms = args.arm.split(",")
    if not all(ARMS[a].get("model", QUICK).startswith("ollama:") for a in arms):
        guard()  # Claude calls only on the subscription; local ollama models never reach Claude
    run(args.frame, arms, args.n, args.workers)


if __name__ == "__main__":
    main()
