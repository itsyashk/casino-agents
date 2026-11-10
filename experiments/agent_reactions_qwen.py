"""Part A of the 2026-11-10 addendum: the flip test on Qwen (Q1, Q2, Q3), on the same sample bets as L1.

    python -m experiments.agent_reactions_qwen export   # prompts for the Jetson -> outputs/cache/qwen_prompts.jsonl
    python -m experiments.agent_reactions_qwen score    # reads outputs/cache/qwen_results.jsonl, writes the report

The model runs on the Jetson (experiments/llm/qwen_flip.py). This file only builds prompts and scores. CPU only.
Prompts, histories, sample and scoring come from experiments/agent_reactions.py (imported, not copied).
The prompts file holds no player ids and is never committed.
"""
import json
import re
import sys

import numpy as np

from experiments import agent_reactions as ar
from analysis import bet_trials as bt

CACHE, OUT, CLASSES = ar.CACHE, ar.OUT, ar.CLASSES
PROMPTS, RESULTS = CACHE / "qwen_prompts.jsonl", CACHE / "qwen_results.jsonl"
QA = ["Q1", "Q2", "Q3"]
TASK = {"Q1": "q1", "Q2": "q2", "Q3": "q3"}
SYSTEM_Q2 = ("You forecast what real people do in gambling sessions. You are told the rules of a game and shown one "
             "player's history. You are not playing and you are not giving advice. Predict what this player will do next.")
PLAIN = {"stop": "stop betting", "raise": "raise the stake", "same": "keep the same stake", "lower": "lower the stake"}


def q2_prompt(f, i, g, won):
    """The L1 prompt with the last instruction asking for one letter, options lettered in L1's per-bet order."""
    lines = ar.build_prompt(f, i, g, won).split("\n")
    k = next(n for n, s in enumerate(lines) if s.startswith("What will this player do next?"))
    order = ar.order_for(g, i)
    return "\n".join(lines[:k] + ["What will this player do next? Pick the one option that is most likely. Reply with "
                                  "one letter only: A, B, C or D.", ""] +
                     [f"{L}. {ar.ACTIONS[g][c]}" for L, c in zip("ABCD", order)])


def q3_text(f, i, g, won):
    """Plain text, no instructions: rules, the possible choices, the history, then the start of the answer."""
    order = ar.order_for(g, i)
    lines = ar.history(f, i, g, won, 30)
    return "\n".join([ar.RULES[g], "",
                      "After each result the player's choices are: " + "; ".join(PLAIN[c] for c in order) + ".",
                      "", "Player history (oldest first):", *lines, "", "Next, the player chose to:"])


def export():
    F = {g: ar.load(g) for g in ("E", "N")}
    n = 0
    with open(PROMPTS, "w", encoding="utf-8") as fh:
        for g, f in F.items():
            for i in ar.sample(f, g):
                i = int(i)
                for won in (True, False):
                    fh.write(json.dumps(dict(
                        k=f"{g}{i}{'W' if won else 'L'}", g=g, i=i, won=won, real_win=bool(f["win"].iloc[i]),
                        real_next=ar.CLASSES[int(f["y"].iloc[i])], band=f["band"].iloc[i], ahead=bool(f["ahead"].iloc[i]),
                        order=ar.order_for(g, i), sys1=ar.SYSTEM, q1=ar.build_prompt(f, i, g, won),
                        sys2=SYSTEM_Q2, q2=q2_prompt(f, i, g, won), q3=q3_text(f, i, g, won))) + "\n")
                    n += 1
    print(n, "prompts ->", PROMPTS)


# ------------------------------------------------------------------ scoring
def parse(raw):
    """Same rule as L1: a JSON object with four numeric chances that sum to more than 0."""
    m = re.search(r"\{.*?\}", raw or "", re.S)
    try:
        o = json.loads(m.group(0))
        v = np.array([float(o[c]) for c in CLASSES])
    except Exception:
        return None
    return v / v.sum() if v.sum() > 0 and (v >= 0).all() else None


def arrays(F, g, res):
    """{agent: (Pw, Pl, done rows, wanted, extra info)} for Q1-Q3 on the sample of game g."""
    f, S = F[g], ar.sample(F[g], g)
    out = {}
    for a in QA:
        Pw, Pl = (np.full((len(f), 4), np.nan) for _ in range(2))
        miss, mass = 0, []
        for i in S:
            i = int(i)
            for P, w in ((Pw, "W"), (Pl, "L")):
                r = res.get((f"{g}{i}{w}", TASK[a]))
                v = None
                if r is not None and a == "Q1":
                    v = parse(r["raw"])
                elif r is not None and np.isfinite(r["probs"]).all():
                    p = np.array(r["probs"])
                    v = np.empty(4)
                    if a == "Q2":
                        v[[CLASSES.index(c) for c in ar.order_for(g, i)]] = p      # letters A-D follow the option order
                    else:
                        v = p                                                      # stop, raise, keep(=same), lower
                    mass.append(r["mass"])
                if v is None:
                    miss += 1
                else:
                    P[i] = v
        done = np.array([int(i) for i in S if not np.isnan(Pw[int(i), 0]) and not np.isnan(Pl[int(i), 0])], int)
        out[a] = (Pw, Pl, done, len(S), dict(failed_prompts=miss, mean_mass=float(np.mean(mass)) if mass else None,
                                            min_mass=float(np.min(mass)) if mass else None))
    return out


def score():
    F = {g: ar.load(g) for g in ("E", "N")}
    H = {g: ar.human(F[g], g) for g in F}
    res = {}
    for line in open(RESULTS, encoding="utf-8"):
        r = json.loads(line)
        res[(r["k"], r["task"])] = r
    R, ref = {a: {} for a in QA}, {}
    for g, f in F.items():
        X = ar.three_inputs(f)
        P0 = ar.fit_a0(f)
        P1w, P1l, _ = ar.fit_a1(f, X)
        P2w, P2l, _, _ = ar.fit_a2(f, X)
        refs = {"A0": P0, "A1": (P1w, P1l), "A2": (P2w, P2l)}
        tr = np.nonzero((f["test"] & f["trial"]).to_numpy())[0]
        ref[g] = ar.log_loss(f, tr, P2w, P2l)                           # A2 on all test bets, to compare with the Claude report
        for a, (Pw, Pl, done, want, ex) in arrays(F, g, res).items():
            if not len(done):
                continue
            R[a][g] = dict(n=len(done), wanted=want, eff=ar.agent_effects(f, g, done, Pw, Pl), info=ex,
                           ll=ar.log_loss(f, done, Pw, Pl, 0.01),
                           same={b: ar.log_loss(f, done, *Q) for b, Q in refs.items()})
            R[a][g]["gate_ok"] = bool(R[a][g]["ll"] <= R[a][g]["same"]["A0"])
    return F, H, R, ref


hkey = lambda g, sub: "mix" if (g == "E" and sub == "all") else sub


def write(F, H, R, ref):
    A = [a for a in QA if R[a]]
    get = lambda a, g, sub, c: R[a].get(g, {}).get("eff", {}).get(sub, {}).get(c)
    href = lambda who, g, sub, c: H[g][(who, sub, c)]
    S = {(a, g, sub, c): ar.label(get(a, g, sub, c), href("all", g, hkey(g, sub), c))
         for a in A for g, sub, c, _ in ar.TARGETS if get(a, g, sub, c)}
    sm = lambda a, g, sub, c: "-" if (a, g, sub, c) not in S else "n/a" if S[(a, g, sub, c)][0] is None \
        else f"{S[(a, g, sub, c)][0]:.2f} {S[(a, g, sub, c)][1]}"
    gate = lambda a, g: "-" if g not in R[a] else "pass" if R[a][g]["gate_ok"] else "FAILED"
    tg = "| " + " | ".join(t[3] for t in ar.TARGETS) + " |"
    sep = "|---|" + "---|" * len(ar.TARGETS)
    fmt = ar.fmt
    md = ["# Agent reactions, open model: Qwen on the lab Jetson\n",
          "Part A of `context/prereg-agent-reactions-addendum-2026-11-10.md`. Made by `python -m experiments.agent_reactions_qwen score` "
          "from model outputs produced by `experiments/llm/qwen_flip.py` on `babak-jetson`. Same 400 E + 400 N sample bets, "
          "same won and lost histories, same scoring as `agent_reactions.md`.\n",
          "**The agents.** Q1: the chat model `Qwen3-4B-Instruct-2507`, the L1 prompt word for word, writes four chances "
          "(greedy). Q2: the same chat model, same prompt, but it is asked for one letter (A to D); its chances are its own "
          "weights on the four letters at the first answer token, so nothing is written. Q3: the base model "
          "`Qwen3-4B-Base` (no chat training) reads the history as plain text ending in \"Next, the player chose to:\"; "
          "its chances are its weights on the first word of each option (stop, raise, keep, lower).\n",
          "**How to read the numbers.** Same as before: percentage points (pp), win minus loss; brackets are 95% ranges from "
          "500 bootstrap repeats over players. Share = agent effect / human effect on the same bets. Labels: reverses "
          "(below 0), mutes (0 to 0.5), reproduces (0.5 to 1.5), overshoots (above 1.5). **Fit gate:** a reaction counts as "
          "evidence only if the log loss (how surprised the agent is by what the player really did; lower is better) is no "
          "worse than A0 (constant rates) on the same bets in that data set. Otherwise the reaction is shown but marked "
          "\"fit gate failed\".\n",
          "## Summary: share of the human effect, and label\n", tg.replace("| ", "| agent | ", 1), sep]
    md += [f"| {a} | " + " | ".join(sm(a, g, sub, c) for g, sub, c, _ in ar.TARGETS) + " |" for a in A]
    md += ["", "Fit gate (E, N): " + "; ".join(f"{a} {gate(a, 'E')}, {gate(a, 'N')}" for a in A) + ".",
           "", "## Effects with ranges (pp)\n", tg.replace("| ", "| who | ", 1), sep,
           "| human, all players | " + " | ".join(fmt(href("all", g, sub, c)) if not (g == "E" and sub == "all") else
                                                    fmt(href("all", g, "mix", c)) for g, sub, c, _ in ar.TARGETS) + " |"]
    md += [f"| {a} | " + " | ".join(fmt(get(a, g, sub, c)) if get(a, g, sub, c) else "-" for g, sub, c, _ in ar.TARGETS) + " |" for a in A]
    md += ["", "The human row uses the 50/50 mix of middle-odds and safe bets for the E columns marked 'E stop', 'E raise', "
           "'E lower' (the sample has only those two bands); 'E stop, middle odds' and 'E stop, safe bets' use their own band.",
           "", "## Cash-out rule: does the stop effect switch sign?\n",
           "| who | E ahead | E behind | E switches? | N ahead | N behind | N switches? |", "|---|---|---|---|---|---|---|"]
    cell, C = {"E": ("ahead_mid", "behind_mid"), "N": ("ahead", "behind")}, {}
    md.append("| human, all players | " + " | ".join(
        [fmt(href("all", "E", "ahead_mid", "stop")), fmt(href("all", "E", "behind_mid", "stop")), ""] +
        [fmt(href("all", "N", "ahead", "stop")), fmt(href("all", "N", "behind", "stop")), ""]) + " |")
    for a in A:
        r = []
        for g in "EN":
            u, d = get(a, g, cell[g][0], "stop"), get(a, g, cell[g][1], "stop")
            if u and d:
                C[(a, g)] = bool(u["effect"] > 0 > d["effect"])
            r += [fmt(u) if u else "-", fmt(d) if d else "-", ("yes" if C[(a, g)] else "no") if (a, g) in C else "-"]
        md.append(f"| {a} | " + " | ".join(r) + " |")
    md += ["", "## Fit: log loss on the real next action\n",
           "Natural log, lower is better. Each agent is scored with the prompt that carries the real result. Chances are "
           "floored at 1% first. 'Same bets' are A0 / A1 / A2 on exactly the bets of that row.\n",
           "| agent | E log loss | E same bets A0 / A1 / A2 | E fit gate | N log loss | N same bets A0 / A1 / A2 | N fit gate |",
           "|---|---|---|---|---|---|---|"]
    for a in A:
        cols = []
        for g in "EN":
            r = R[a].get(g)
            cols += ["-", "-", "-"] if not r else [f"{r['ll']:.3f} (n={r['n']})", " / ".join(f"{r['same'][b]:.3f}" for b in ("A0", "A1", "A2")), gate(a, g)]
        md.append(f"| {a} | " + " | ".join(cols) + " |")
    md += ["", "## Agents against people on the same bets\n", "| game | agent | stop | raise | lower |", "|---|---|---|---|---|"]
    for g in "EN":
        for a in A:
            if g in R[a]:
                md.append(f"| {g} | {a} | " + " | ".join(fmt(R[a][g]["eff"]["all"][c]) for c in ("stop", "raise", "lower")) + " |")
    sh = lambda a, g, sub="all", c="raise": S.get((a, g, sub, c), (None, None))[0]
    r2 = lambda v: "n/a" if v is None else f"{v:.2f}"
    mv = lambda a, g: abs(get(a, g, "all", "raise")["effect"]) if get(a, g, "all", "raise") else None
    ex = []
    v = [sh("Q1", g) for g in "EN"]
    ex.append(("1. Q1 mutes or reverses the raise effect in both data sets (share under 0.5)",
               "unclear" if None in v else "right" if all(x < 0.5 for x in v) else "wrong", f"Q1 raise shares E, N: {', '.join(map(r2, v))}"))
    v2 = [sh("Q2", g) for g in "EN"]
    more = [mv("Q2", g) is not None and mv("Q1", g) is not None and mv("Q2", g) > mv("Q1", g) for g in "EN"]
    ex.append(("2. Q2 moves more than Q1, but its raise share stays under 0.5 in both",
               "unclear" if None in v2 else "wrong" if any(x >= 0.5 for x in v2) else "right" if all(more) else "partly right (stays under 0.5, but does not move more than Q1 in both)",
               f"Q2 raise shares E, N: {', '.join(map(r2, v2))}; |raise effect| Q2 vs Q1: " +
               "; ".join(f"{g} {mv('Q2', g):.1f} vs {mv('Q1', g):.1f}" for g in "EN" if mv("Q2", g) is not None and mv("Q1", g) is not None) +
               ("; Q2 reaches 0.5, so the stated-chances worry was right" if any(x >= 0.5 for x in v2 if x is not None) else "")))
    g3 = [R["Q3"][g]["gate_ok"] for g in "EN" if g in R["Q3"]]
    ex.append(("3. Q3 fails the fit gate in at least one data set", "unclear" if not g3 else "right" if not all(g3) else "wrong",
               "Q3 log loss vs A0 on same bets: " + "; ".join(f"{g} {R['Q3'][g]['ll']:.3f} vs {R['Q3'][g]['same']['A0']:.3f}" for g in "EN" if g in R["Q3"])))
    n = [(a, get(a, "N", "all", "raise")) for a in A]
    neg = [a for a, e in n if e and e["effect"] < 0]
    ex.append(("4. No Qwen agent has the human sign for raise in the lab (human is negative)", "right" if not neg else "wrong",
               "N raise effects: " + "; ".join(f"{a} {e['effect']:+.1f}" for a, e in n if e) + ("" if not neg else f"; negative: {', '.join(neg)}")))
    md += ["", "## Checks\n"]
    for a in A:
        for g in "EN":
            if g in R[a]:
                i = R[a][g]["info"]
                md.append(f"- {a} {g}: {R[a][g]['n']} of {R[a][g]['wanted']} bet pairs usable; {i['failed_prompts']} prompts failed to parse or gave no number" +
                          ("" if i["mean_mass"] is None else f"; weight on the four answer tokens: mean {i['mean_mass']:.2f}, lowest {i['min_mass']:.2f}"))
    md += [f"- Reference: A2 log loss on all test bets is E {ref['E']:.3f}, N {ref['N']:.3f} (the Claude report has 1.083 and 0.949).",
           "", "## Expectations, scored without spin\n", "| expectation | outcome | numbers |", "|---|---|---|",
           *[f"| {e} | {o} | {n_} |" for e, o, n_ in ex], "",
           "## Deviations and choices\n",
           "- Q2 uses a shorter system line than L1 (it drops the sentence asking for four chances), because the answer is one letter. The user message is the L1 message up to the last question; the options are lettered A to D in L1's per-bet order.",
           "- Q3 text: the game rules, one plain sentence listing the four possible choices (in L1's per-bet order), the history lines, then \"Next, the player chose to:\". No instructions. Option first words: stop, raise, keep (= same stake), lower; each must be a different first token (checked by the script).",
           "- Q2 and Q3 chances: softmax over the full vocabulary, then the weights on the four answer tokens (Q2: with and without a leading space) are added per option and rescaled to 100%. The weight on the four tokens before rescaling is in Checks.",
           "- Q1 parse: the first {...} in the reply, four non-negative numbers, rescaled to add to 100 (the L1 rule). Failures drop the pair.",
           "- Log loss floors chances at 1%, as for L1. The fit gate compares to A0 on the same usable bets.",
           "- Model runs: fp16, batches of 4, left padding, thinking off, GPU memory capped at 25%, greedy decoding for Q1. Models were already cached; nothing was downloaded.",
           "- Human targets are the all-players weighted effects, with the E 50/50 mix for 'E stop / raise / lower', exactly as in the Claude report.",
           "- A0, A1, A2 are refit here with the same code and seeds as the Claude report.", "", "## What this shows\n"]
    for a in A:
        lab = [S[k][1] for k in S if k[0] == a and S[k][0] is not None]
        md.append(f"- **{a}**: of {len(lab)} scored targets, " + ", ".join(f"{lab.count(l)} {l}" for l in ("reproduces", "mutes", "reverses", "overshoots") if lab.count(l)) +
                  f". Cash-out switch: E {C.get((a, 'E'))}, N {C.get((a, 'N'))}. Fit gate: E {gate(a, 'E')}, N {gate(a, 'N')}.")
    md += ["", "Read these as one pre-registered test. Where the human range includes 0 no share is scored. One step ahead only; this does not test free play."]
    nl = chr(10)
    (OUT / "agent_reactions_qwen.md").write_text(nl.join(md) + nl, encoding="utf-8")
    js = dict(agents={a: {g: {k: v for k, v in r.items()} for g, r in R[a].items()} for a in A},
              scores={f"{k[0]}|{k[1]}|{k[2]}|{k[3]}": dict(share=v[0], label=v[1]) for k, v in S.items()},
              cash_out_switch={f"{k[0]}|{k[1]}": v for k, v in C.items()},
              expectations=[dict(what=e, outcome=o, numbers=n_) for e, o, n_ in ex], a2_reference_ll=ref)
    (OUT / "agent_reactions_qwen.json").write_text(json.dumps(bt.clean(js), indent=1), encoding="utf-8")
    print(nl.join(md))


if __name__ == "__main__":
    {"export": export, "score": lambda: write(*score())}[sys.argv[1]]()
