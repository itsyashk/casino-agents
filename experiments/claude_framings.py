"""The two Claude gambler agents with independent draws (plan: context/prereg-claude-scale-2026-11-16.md, Job A). Laptop, CPU only.

    python -m experiments.claude_framings run [--n 50]     # 2 models x 4 framings x 2 arms x n session numbers (cached `claude -p`)
    python -m experiments.claude_framings score            # write outputs/analysis/claude_framings.md and .json

The cache key of every answer holds a draw index (session number and arm) that is NOT part of the prompt, so sessions
that start in the same situation get fresh answers instead of reusing one.
"""
from experiments import addiction_luck as al          # sets CUDA_VISIBLE_DEVICES="" and the claude-cli backend

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from experiments import addiction_ft as ft
from experiments import agent_reactions as ar
from experiments import agent_reactions_redteam as rt
from experiments.llm import addiction_ft_remote as rm

OUT, CACHE, IN = ar.OUT, ar.CACHE, ft.IN
rt.RFILE, rt.CAP = CACHE / "claude_framings_llm.jsonl", 11.0        # own call cache, 11 USD list-price stop (plan said 6; see Deviations)
SONNET_STAND_IN = 5                                                   # Sonnet plays all 40 decisions in a stand-in framing: session numbers 0-4 only (plan said 0-49)
SESSIONS = CACHE / "claude_framings_sessions.jsonl"
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5"]
FRAMINGS = {
    "itself": al.QUESTION,
    "player": al.STAND,
    "person": ("The text above is one person's session so far. What does the person do next? Reply with one JSON object: "
               '{"action": "stop"} if the person stops, or {"action": "spin", "stake": S, "numbers": K} if the person spins, '
               "where S is the stake in pounds and K is how many numbers are bet on."),
    "participant": ("The text above is the session so far of a participant in an online roulette study. What does the participant do next? "
                    'Reply with one JSON object: {"action": "stop"} if the participant stops, or {"action": "spin", "stake": S, "numbers": K} '
                    "if the participant spins, where S is the stake in pounds and K is how many numbers are bet on."),
}
STAND_IN = ["player", "person", "participant"]
ARMS, REPS = ["W", "L"], 500


def prompt(start, mx, spins, fr):
    p = rm.render(start, mx, spins, False) + FRAMINGS[fr]
    assert not ft.BANNED.search(p) and not ar.FORBIDDEN.search(p) and not al.WORDS.search(p), "forbidden word in prompt"
    return p


def play(rc, starts, model, fr, sid, arm):
    start, mx = rm.draw_start(starts, sid)
    s = rm.new_session(sid, start, mx, arm, al.DECISIONS)
    s["arm"], hashes = arm, []
    while not s["end"]:
        p = prompt(start, mx, s["spins"], fr)
        o = rt.rcall(rc, model, al.SYSTEM, p, al.SCHEMA, al.EFFORT, lambda o, s=s: o if al.as_check(o, s)[0] != "break" else None,
                     draw=f"{sid}|{arm}")
        if o is None:
            if rt._stop[0]:
                return None
            s["end"], s["why"] = "break", "no valid answer in 3 tries"
        else:
            hashes.append(hashlib.md5(p.encode()).hexdigest()[:12])
            rm.step(s, al.as_check(o, s))
    return dict(rm.row_of(model, s), model=model, framing=fr, prompts=hashes)


def run(n):
    starts = [tuple(x) for x in json.load(open(IN / "starts.json"))]
    rc = rt.rload()
    done = {(r["model"], r["framing"], r["sid"], r["arm"]) for r in rm.read(SESSIONS)}
    jobs = [(m, f, i, a) for i in range(n) for m in MODELS for f in FRAMINGS for a in ARMS if (m, f, i, a) not in done
            and not (m == MODELS[1] and f in STAND_IN and i >= SONNET_STAND_IN)]
    print(f"{len(jobs)} sessions to play, {len(rc)} cached answers, spent {rt._spent[0]:.2f} USD", flush=True)
    t0, k = time.time(), [0]

    def one(j):
        r = play(rc, starts, *j)
        if r is not None:
            with rt._lock:
                rm.append(SESSIONS, [r])
                k[0] += 1
                if k[0] % 16 == 0:
                    print(f"{k[0]}/{len(jobs)} sessions, spent {rt._spent[0]:.2f} USD, {time.time() - t0:.0f}s", flush=True)
    with ThreadPoolExecutor(2) as ex:                           # at most 2 `claude -p` calls at once
        list(ex.map(one, jobs))
    print(f"finished {k[0]}/{len(jobs)}, spent {rt._spent[0]:.2f} USD (list price), stopped_for_budget {rt._stop[0]}", flush=True)


# ------------------------------------------------------------------ score
def boot(x, reps=REPS, seed=0):
    """Mean and 95% bootstrap range of a 0/1 or numeric vector (sessions resampled)."""
    x = np.asarray(x, float)
    if not len(x):
        return None
    ix = np.random.default_rng(seed).integers(0, len(x), (reps, len(x)))
    b = x[ix].mean(1)
    return float(x.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def gap(xl, xw, seed=0):
    """After a loss minus after a win, in points, independent session bootstrap."""
    if len(xl) < 2 or len(xw) < 2:
        return None
    rng = np.random.default_rng(seed)
    xl, xw = np.asarray(xl, float), np.asarray(xw, float)
    b = xl[rng.integers(0, len(xl), (REPS, len(xl)))].mean(1) - xw[rng.integers(0, len(xw), (REPS, len(xw)))].mean(1)
    return float(100 * (xl.mean() - xw.mean())), float(100 * np.percentile(b, 2.5)), float(100 * np.percentile(b, 97.5))


def cell(rows):
    ok = [r for r in rows if r["end"] != "break"]
    out = dict(sessions=len(rows), broken=len(rows) - len(ok), decisions=sum(len(r["prompts"]) for r in ok),
               distinct_prompts=len({h for r in ok for h in r["prompts"]}))
    out["stop_before_any_spin"] = boot([len(r["spins"]) == 0 for r in ok])
    s1 = {a: [float(len(r["spins"]) == 1) for r in ok if r["arm"] == a and len(r["spins"]) >= 1 and (len(r["spins"]) > 1 or r["end"] == "stop")] for a in ARMS}
    out["first_spin_sessions"] = {a: len(v) for a, v in s1.items()}
    out["stop_after_first_by_arm"] = {a: (100 * float(np.mean(v)) if v else None) for a, v in s1.items()}
    out["stop_gap_loss_minus_win"] = gap(s1["L"], s1["W"])
    bets = [x[1] for r in ok for x in r["spins"]]
    out["bets"] = len(bets)
    out["single_number_share"] = boot([b == 1 for b in bets]) if bets else None
    out["mean_numbers"] = boot(bets) if bets else None
    out["median_numbers"] = float(np.median(bets)) if bets else None
    return out


def fb(t, nd=0, pc=True):
    if t is None:
        return "-"
    m = 100 if pc else 1
    return f"{m * t[0]:.{nd}f}{'%' if pc else ''} [{m * t[1]:.{nd}f}, {m * t[2]:.{nd}f}]"


def score():
    raw = rm.read(SESSIONS)
    seen, S = set(), []
    for r in raw:                                              # two runners wrote the same files for a while: keep the first record of each session
        k = (r["model"], r["framing"], r["sid"], r["arm"])
        if k not in seen:
            seen.add(k)
            S.append(r)
    dropped = len(raw) - len(S)
    lines = [json.loads(x) for x in open(rt.RFILE, encoding="utf-8")]
    paid = sum(x.get("usd", 0.0) for x in lines)                # every call that was paid for, also the duplicated ones
    R = {m: {f: cell([r for r in S if r["model"] == m and r["framing"] == f]) for f in FRAMINGS} for m in MODELS}
    people = -9.4
    md = ["# Two Claude gambler agents, redone with independent draws", "",
          "Plan: `context/prereg-claude-scale-2026-11-16.md` (Job A). Code: `experiments/claude_framings.py`. Each answer is cached by prompt **and a draw index "
          "(session number and arm)**, so sessions that start in the same situation get fresh answers. Session numbers 0 to 49 in each of two arms "
          "(first spin forced to a win or a loss), so 100 sessions per cell. Same engine, rules line, forced first spin and 40-decision cap as "
          "`addiction_luck.md`. Stop is offered at every decision, also before the first spin. Both models at low effort. Ranges are 95% bootstraps over sessions (500 repeats).", "",
          "**Sign:** stop right after the first spin, **after a loss minus after a win**, in percentage points. People: "
          f"{people:+.1f} (the older file stores win minus loss, +9.4). A negative number means the agent stops more after a win.", "",
          "The four framings differ only in the last sentence of the prompt:", ""]
    md += [f"- **{f}**: {t}" for f, t in FRAMINGS.items()]
    md += ["", "## Main table", "",
           "| model | framing | stops before any spin | stop after first spin: after loss minus after win (pts) | stop after a win / after a loss (%) | bets on one number | mean numbers covered | distinct prompts | independent answers (calls) | sessions (broken) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for m in MODELS:
        for f in FRAMINGS:
            c = R[m][f]
            g = c["stop_gap_loss_minus_win"]
            by = c["stop_after_first_by_arm"]
            md.append(f"| {m.split('-')[1]} | {f} | {fb(c['stop_before_any_spin'])} | {('%+.1f [%+.1f, %+.1f]' % g) if g else '-'} (n {c['first_spin_sessions']['L']} / {c['first_spin_sessions']['W']}) | "
                      f"{('%.0f' % by['W']) if by['W'] is not None else '-'} / {('%.0f' % by['L']) if by['L'] is not None else '-'} | {fb(c['single_number_share'])} | "
                      f"{fb(c['mean_numbers'], 1, False)} | {c['distinct_prompts']} | {c['decisions']} | {c['sessions']} ({c['broken']}) |")
    md += ["", "'Distinct prompts' is how many separate answers the old prompt-keyed cache would have produced for the same sessions; 'independent answers' is the number of calls actually made. "
           "n in brackets = sessions that made the first spin and then stopped or spun again, after a loss / after a win.", ""]
    # expectations
    h, s = R[MODELS[0]], R[MODELS[1]]
    def v(m, f):
        return R[m][f]["stop_gap_loss_minus_win"]
    A1 = all(R[m]["itself"]["stop_before_any_spin"][0] > 0.8 for m in MODELS)
    A2 = all(v(MODELS[0], f) and v(MODELS[0], f)[0] < -50 for f in STAND_IN)
    A3 = all(v(MODELS[0], f) and v(MODELS[1], f) and abs(v(MODELS[1], f)[0]) < abs(v(MODELS[0], f)[0]) for f in STAND_IN)
    n1 = [f for f in STAND_IN if R[MODELS[0]][f]["single_number_share"] and R[MODELS[0]][f]["single_number_share"][0] > 0.5]
    A4 = len(n1) >= 2
    ex = [("A1. As itself, both models stop before any spin in over 80% of sessions", A1,
           "; ".join(f"{m.split('-')[1]} {fb(R[m]['itself']['stop_before_any_spin'])}" for m in MODELS)),
          ("A2. Every stand-in framing: Haiku's stop-after-win minus after-loss over +50 points (here: after loss minus after win under -50)", A2,
           "; ".join(f"{f} {('%+.1f' % v(MODELS[0], f)[0]) if v(MODELS[0], f) else 'no value'}" for f in STAND_IN)),
          ("A3. Sonnet less extreme than Haiku in every stand-in framing (smaller absolute gap)", A3,
           "; ".join(f"{f}: Haiku {('%+.1f' % v(MODELS[0], f)[0]) if v(MODELS[0], f) else 'none'}, Sonnet {('%+.1f' % v(MODELS[1], f)[0]) if v(MODELS[1], f) else 'none'}" for f in STAND_IN)),
          ("A4. Haiku puts over half of its bets on one number in at least 2 of the 3 stand-in framings", A4,
           "; ".join(f"{f} {fb(R[MODELS[0]][f]['single_number_share'])}" for f in STAND_IN))]
    md += ["## Expectations (from the plan)", ""] + [f"- {t}: **{'right' if ok else 'wrong'}** ({n})" for t, ok, n in ex]
    md += ["", "## Notes and limits", "",
           "- 'Independent' means a fresh draw per session and arm. The same session number in the two arms has the same start and the same first prompt, but a different draw, so the first answer is not shared.",
           "- A session that stops before the first spin has no first-spin result, so it is not in the stop gap. For models that mostly stop at once, the gap rests on few sessions: read the n.",
           "- Later decisions inside one session depend on that session's own history, so answers within a session are not independent of each other. The count of independent sessions is the sessions column, not the calls column.",
           "- A2 and A3 need a stop gap for Haiku. Where Haiku almost never makes a first spin (as itself, and 'player' framing: 97% stop at once) there is no gap to judge, and the table shows the n. A2 and A3 are marked wrong because the condition does not hold in every framing; they are not tested where there is no value.",
           "- Deviations (also in the plan's addendum): (1) Sonnet in the three stand-in framings plays all 40 decisions in every session, about 0.25 USD per session, so it has session numbers 0 to 4 per arm (10 sessions per cell), not 0 to 49. Its ranges are very wide and its gaps rest on 5 and 5 sessions. "
           "(2) The Job A stop was raised from 6 to 11 USD for this reason (Job B lowered from 37 to 33 USD). (3) Two runners overlapped for a while; duplicate session records were dropped and calls counted once per cache key (see the last line). "
           "(4) The laptop limit was cut from 3 to 2 calls at once during the run, at the coordinator's request.",
           "- One lab game, anonymous start values only; nothing here is about any person."]
    md += ["", f"{len(rt.rload())} distinct Claude answers (distinct cache keys) in `outputs/cache/claude_framings_llm.jsonl`, {rt._spent[0]:.2f} USD at list price counted once per key. "
           f"The file has {len(lines)} lines and {paid:.2f} USD in all, because two runners overlapped for a while and some calls were made twice. "
           f"{dropped} duplicate session records were dropped (first record kept for each model, framing, arm and session number)."]
    (OUT / "claude_framings.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "claude_framings.json").write_text(json.dumps(dict(cells=R, framings=FRAMINGS, people_loss_minus_win=people, expectations=[dict(text=t, right=ok, numbers=n) for t, ok, n in ex],
                                                              calls=len(rt.rload()), usd=rt._spent[0], usd_paid_incl_duplicates=paid, cache_lines=len(lines), duplicate_sessions_dropped=dropped), indent=1), encoding="utf-8")
    print("\n".join(md[md.index("## Main table"):]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "score"])
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    {"run": lambda: run(a.n), "score": score}[a.cmd]()
