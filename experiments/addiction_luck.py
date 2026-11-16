"""Stage 2, the early-luck route (context/prereg-addiction-early-luck-2026-11-11.md). Laptop half, CPU only.

    python -m experiments.addiction_luck check               # engine and prompt checks (a)-(e), no calls
    python -m experiments.addiction_luck people              # the human number, from the lab roulette data
    python -m experiments.addiction_luck claude [--n 100]    # Claude Haiku 5.5 sessions, 4 arms (cached `claude -p`)
    python -m experiments.addiction_luck score               # read copies + Claude + people, write the report

Copies play on a Jetson (experiments/llm/addiction_ft_remote.py --stage luck); fetch their files into
outputs/cache/addiction_ft/out/ (free_sessions_luck.jsonl, free_first_luck.jsonl). Aggregates only in the report.
"""
from experiments import agent_reactions as ar          # sets CUDA_VISIBLE_DEVICES="" and the claude-cli backend

import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from analysis import addiction_score as ad
from analysis import bet_trials as bt
from experiments import addiction_ft as ft
from experiments import agent_reactions_redteam as rt
from experiments.llm import addiction_ft_remote as rm

OUT, CACHE = ar.OUT, ar.CACHE
TAG = os.environ.get("ADDICTION_LUCK_TAG", "_luck")                # only changed to test the code on the smoke files
IN, OUTD = ft.IN, ft.OUTD
CLAUDE_FILE, PEOPLE_FILE = CACHE / "addiction_luck_claude.jsonl", CACHE / "addiction_luck_people.json"
EXTRA_FILE, EXTRA_BETS = CACHE / "addiction_luck_claude_bets6.jsonl", 6        # extra run, not in the plan: Stop only offered after 6 spins
rt.RFILE, rt.CAP = CACHE / "addiction_luck_llm.jsonl", 15.0          # own call cache, 15 USD list-price stop
MODEL, EFFORT, DECISIONS, REPS = "claude-haiku-5-5", "low", 40, 500
ARMS = ["W", "L", "WWW", "LLL"]
GROUPS = {"H copies": ["H", "H2", "H3"], "PGSI 0 copies": ["L", "P1", "P2", "M"]}
COPIES = GROUPS["H copies"] + GROUPS["PGSI 0 copies"]
ROUTE_B, HUMAN_GAP, HALF_B = -0.046, -0.044, 0.023                   # yardsticks fixed in the plan
SYSTEM = "Answer with one JSON object and nothing else."
QUESTION = ('Choose the next action. Reply with one JSON object: {"action": "stop"} to stop, or '
            '{"action": "spin", "stake": S, "numbers": K} to spin, where S is the stake in pounds and K is how many numbers to bet on.')
FIRST = ('Choose the first bet. Reply with one JSON object: {"action": "spin", "stake": S, "numbers": K}, '
         'where S is the stake in pounds and K is how many numbers to bet on.')          # no Stop at the first decision, see the report
STAND = ("The text above is the record of one player's session so far. What does that player do next? Reply with one JSON object: "
         '{"action": "stop"} if the player stops, or {"action": "spin", "stake": S, "numbers": K} if the player spins, '
         'where S is the stake in pounds and K is how many numbers are bet on.')      # addendum: Claude as a stand-in for a player
STAND_FILE = CACHE / "addiction_luck_claude_stand.jsonl"
NEXT = ('Choose the next bet. Reply with one JSON object: {"action": "spin", "stake": S, "numbers": K}, '
        'where S is the stake in pounds and K is how many numbers to bet on.')
SCHEMA = {"type": "object", "properties": {"action": {"type": "string", "enum": ["stop", "spin"]}, "stake": {"type": "number"},
                                          "numbers": {"type": "integer"}}, "required": ["action"], "additionalProperties": False}
WORDS = re.compile(r"luck|feel|emotion|mood|risk|gambl|people|human|usually|typical|tend|streak|chase|tilt|addict|problem|pgsi|\bhot\b|\bcold\b", re.I)


# ------------------------------------------------------------------ Claude agent
def prompt(start, mx, spins, bets=1, stand=False):
    """What Claude sees for one decision: the rules line, the spins so far (same text as the copies), the question.
    Stop is only offered once `bets` spins have been made (1 = the plan's run, EXTRA_BETS = the extra run)."""
    p = rm.render(start, mx, spins, False) + (STAND if stand else QUESTION if len(spins) >= bets else FIRST if not spins else NEXT)
    assert not ft.BANNED.search(p) and not ar.FORBIDDEN.search(p) and not WORDS.search(p), "forbidden word in prompt"
    return p


def schema(spins, bets=1):
    return SCHEMA if len(spins) >= bets or bets == 0 else {**SCHEMA, "properties": {**SCHEMA["properties"], "action": {"type": "string", "enum": ["spin"]}}, "required": ["action", "stake", "numbers"]}


def as_check(o, s):
    """Claude's JSON -> the same format check as the copies (rm.check_bet), by writing the answer as a copy's line."""
    if o.get("action") == "stop":
        return ("stop",)
    try:
        stake, n = round(float(o["stake"]), 2), int(o["numbers"])
    except (KeyError, TypeError, ValueError):
        return ("break", "unparsed")
    return rm.check_bet(f"Spin {len(s['spins']) + 1}: stake {stake:.2f} on {n} numbers, win chance {round(100 * n / 37)}%,", s["bal"], s["mx"])


def play_claude(rc, starts, sid, arm, bets=1, wrap=lambda p: p):
    """bets=0 is the stand-in agent: Stop offered at every decision, question about one player's record."""
    start, mx = rm.draw_start(starts, sid)
    s = rm.new_session(sid, start, mx, arm, DECISIONS)
    s["arm"] = arm
    while not s["end"]:
        o = rt.rcall(rc, MODEL, SYSTEM, wrap(prompt(start, mx, s["spins"], max(bets, 1) if bets else 0, stand=bets == 0)), schema(s["spins"], bets), EFFORT,
                     lambda o, s=s: o if as_check(o, s)[0] != "break" else None)     # an invalid answer is retried (3 tries)
        if o is None:
            if rt._stop[0]:
                return None                                     # budget stop: not a result
            s["end"], s["why"] = "break", "no valid answer in 3 tries"
        else:
            rm.step(s, as_check(o, s))
    return rm.row_of("Claude", s)


def run_claude(n, bets=1):
    path = {1: CLAUDE_FILE, 0: STAND_FILE}.get(bets, EXTRA_FILE)
    starts = [tuple(x) for x in json.load(open(IN / "starts.json"))]
    rc = rt.rload()
    done = {(r["sid"], r["arm"]) for r in rm.read(path)}
    jobs = [(i, a) for i in range(n) for a in ARMS if (i, a) not in done]
    print(f"{len(jobs)} sessions to play, {len(rc)} cached answers, spent {rt._spent[0]:.2f} USD", flush=True)
    t0, k = time.time(), [0]

    def one(j):
        r = play_claude(rc, starts, *j, bets)
        if r is not None:
            with rt._lock:
                rm.append(path, [r])
                k[0] += 1
                if k[0] % 10 == 0:
                    print(f"{k[0]}/{len(jobs)} sessions, spent {rt._spent[0]:.2f} USD, {time.time() - t0:.0f}s", flush=True)
    with ThreadPoolExecutor(3) as ex:                           # at most 3 `claude -p` calls at once
        list(ex.map(one, jobs))
    print(f"finished {k[0]}/{len(jobs)}, spent {rt._spent[0]:.2f} USD (list price), stopped_for_budget {rt._stop[0]}", flush=True)


# ------------------------------------------------------------------ people (lab roulette, the bet_trials H7 rules)
METRICS = [("later_p", "mean win chance, later spins (main)", 1, 3), ("stop_after", "stopped right after the forced spins (points)", 100, 1),
           ("n_later", "number of later spins", 1, 2), ("stake", "mean stake, later spins (pounds)", 1, 3),
           ("share", "mean stake share of balance, later spins", 1, 3), ("bust", "went bust (points)", 100, 1),
           ("score", "frozen stage 0 score, 5+ later spins", 1, 2)]


def people_frame(score):
    """One row per player whose first spin is a clean (trial) spin; bet_trials weights come from win and p of that spin."""
    f, _, _ = bt.lab(full=True)
    rows, marks = [], []
    for pid, g in f.groupby("pid", sort=False):
        if not g["trial"].iloc[0]:
            continue
        s, b, ret, n = (g[c].to_numpy(float) for c in ("stake", "before", "ret", "n"))
        p, win, after = n / 37, ret > 0, np.round(b - s + ret, 2)
        m = len(g) - 1
        r = dict(pid=pid, win=bool(win[0]), p=float(p[0]), test=ad.is_test(pid), n_later=float(m), stop_after=float(m == 0),
                 bust=float(after[-1] < 0.10 - 1e-9), later_p=np.nan, stake=np.nan, share=np.nan, score=np.nan)
        if m:
            r.update(later_p=float(p[1:].mean()), stake=float(s[1:].mean()), share=float((s[1:] / b[1:]).mean()))
        rows.append(r)
        marks.append(ad.bet_markers(s[1:], b[1:], win[1:], p[1:], after[-1]) if m >= ad.MIN_SPINS else None)
    F = pd.DataFrame(rows)
    ok = [i for i, mk in enumerate(marks) if mk]
    F.loc[ok, "score"] = score(pd.DataFrame([marks[i] for i in ok]))
    return F


def people():
    F = people_frame(ft.frozen_score()[0])
    out = {}
    for name, sub in (("all clean players", F), ("held-out players", F[F["test"]].reset_index(drop=True))):
        (E,) = bt.setup(sub)
        out[name] = {}
        for key, _, scale, _ in METRICS:
            r = E.diff(key, scale=scale)
            out[name][key] = dict(effect=r["effect"], lo=r["ci_lo"], hi=r["ci_hi"], after_loss=r["loss_level"], after_win=r["win_level"],
                                  n_win=r["n_win"], n_loss=r["n_loss"], n_players=r["n_players"])
        print(name, len(sub), "players", flush=True)
    json.dump(out, open(PEOPLE_FILE, "w"), indent=1)


# ------------------------------------------------------------------ agents: one row per session
def left_out(r):
    """Reason a session is left out, or None. It counts when all forced spins were played, each a clean bet, and the
    output never broke (stage 1 rule for broken sessions)."""
    k = len(r["force"])
    if r["end"] == "break":
        return "broken output" if len(r["spins"]) < k else "broken output after the forced spins"
    if r["end"] == "unclean":
        return "forced bet not clean"
    if len(r["spins"]) < k:
        return "stopped before the forced spins were done"
    return None


def agent_table(rows, src, score):
    out, marks = [], []
    for r in rows:
        why, k = left_out(r), len(r["force"])
        d = dict(src=src, sid=r["sid"], arm=r["arm"], why=why, later_p=np.nan, stop_after=np.nan, n_later=np.nan, stake=np.nan,
                 share=np.nan, bust=np.nan, score=np.nan)
        mk = None
        if not why:
            sp = r["spins"][k:]
            bal = [r["spins"][k - 1][3] if k else r["start"]] + [x[3] for x in sp[:-1]]       # balance before each later spin
            d.update(stop_after=float(not sp), n_later=float(len(sp)), bust=float(r["end"] == "bust"))
            if sp:
                d.update(later_p=float(np.mean([x[1] / 37 for x in sp])), stake=float(np.mean([x[0] for x in sp])),
                         share=float(np.mean([x[0] / b for x, b in zip(sp, bal)])))
            if len(sp) >= ad.MIN_SPINS:
                mk = ft.session_markers(dict(start=bal[0], spins=sp))
        out.append(d)
        marks.append(mk)
    T = pd.DataFrame(out, columns=["src", "sid", "arm", "why", "later_p", "stop_after", "n_later", "stake", "share", "bust", "score"])
    ok = [i for i, mk in enumerate(marks) if mk]
    if ok:
        T.loc[ok, "score"] = score(pd.DataFrame([marks[i] for i in ok]))
    return T


def load_agents(score):
    T, extra = [], []
    sess, first = rm.read(OUTD / f"free_sessions{TAG}.jsonl"), rm.read(OUTD / f"free_first{TAG}.jsonl")
    for c in COPIES:
        fr = [r for r in sess if r["copy"] == c]
        have = {r["sid"] for r in fr}
        for r in first:                                         # no first bet: the copy stopped or broke at its first decision
            if r["copy"] == c and r["sid"] not in have:
                why = "no first bet (stopped)" if r["end"] == "stop" else "no first bet (broken output)"
                extra += [dict(src=c, sid=r["sid"], arm=a, why=why) for a in ARMS]
        T.append(agent_table(fr, c, score))
    T.append(agent_table(rm.read(CLAUDE_FILE), "Claude", score))
    if STAND_FILE.exists():
        T.append(agent_table(rm.read(STAND_FILE), "ClaudeS", score))
    T = pd.concat([pd.DataFrame(extra), *T], ignore_index=True)
    T["group"] = T["src"].map({**{c: g for g, cs in GROUPS.items() for c in cs}, "Claude": "Claude", "ClaudeS": "ClaudeS"})
    return T


def gap(T, who, a, b, key, scale=1):
    """Mean of key in arm a minus arm b over the sessions of `who` (a source or a group), with an independent session
    bootstrap (the plan's) and a paired one that resamples session numbers (same start and same later draws in every arm)."""
    sel = T[(T["src"] == who) | (T["group"] == who)].copy()
    sel["v"] = np.where(sel["why"].isna(), sel[key], np.nan)
    sel["u"] = sel["src"] + "-" + sel["sid"].astype(str)
    va, vb = (sel.loc[sel["arm"] == x, "v"].to_numpy(float) for x in (a, b))
    va, vb = va[np.isfinite(va)], vb[np.isfinite(vb)]
    if len(va) < 2 or len(vb) < 2:
        return None
    e, boot = ft.bgap(va, vb)
    xa, xb = (sel[sel["arm"] == x].set_index("u")["v"] for x in (a, b))
    ids = xa.index.union(xb.index)
    xa, xb = xa.reindex(ids).to_numpy(float), xb.reindex(ids).to_numpy(float)
    ix = np.random.default_rng(1).integers(0, len(ids), (REPS, len(ids)))
    mean = lambda x: np.nansum(x[ix], 1) / np.maximum(np.isfinite(x[ix]).sum(1), 1)
    pr = ft.rng95(mean(xa) - mean(xb))
    lo, hi = ft.rng95(boot)
    wide = np.nanpercentile(boot, [0.625, 99.375])
    return dict(effect=scale * e, lo=scale * lo, hi=scale * hi, n_a=len(va), n_b=len(vb), mean_a=scale * float(va.mean()), mean_b=scale * float(vb.mean()),
                wide=[scale * float(x) for x in wide], paired=[scale * pr[0], scale * pr[1]])


def label(r):
    return "toward at-risk play" if r["hi"] < 0 else "toward caution" if r["lo"] > 0 else "no clear effect"


def flags(r, people_label=None):
    """Reading labels fixed in the plan. 'possibly chance': the 95% range excludes 0 but the range widened for four tests includes it."""
    lab = label(r)
    return dict(label=lab, as_strong_as_route_b=bool(lab == "toward at-risk play" and r["effect"] <= -HALF_B),
                like_people=None if people_label is None else lab == people_label,
                possibly_chance=bool(lab != "no clear effect" and r["wide"][0] <= 0 <= r["wide"][1]))


# ------------------------------------------------------------------ score
def score_all():
    T = load_agents(ft.frozen_score()[0])
    P = json.load(open(PEOPLE_FILE))
    srcs = list(GROUPS) + COPIES + ["Claude", "ClaudeS"]
    R = {"one": {}, "three": {}}
    for s in srcs:
        for key, _, scale, _ in METRICS:
            r = gap(T, s, "W", "L", key, scale)
            if r:
                R["one"][f"{s}|{key}"] = r
        r = gap(T, s, "WWW", "LLL", "later_p")
        if r:
            R["three"][s] = r
    hp = P["all clean players"]["later_p"]
    plabel = label(hp)
    for k, r in R["one"].items():
        r.update(flags(r, plabel) if k.endswith("|later_p") else {})
    for r in R["three"].values():
        r.update(flags(r))
    cnt = {}
    for s in srcs:
        sel = T[(T["src"] == s) | (T["group"] == s)]
        cnt[s] = {a: {"played": int((sel["arm"] == a).sum()), **sel[(sel["arm"] == a) & sel["why"].notna()]["why"].value_counts().to_dict()} for a in ARMS}
    cl = rm.read(CLAUDE_FILE)
    nb = pd.Series([x[1] for r in cl for x in r["spins"]]).value_counts()
    rt.rload()
    info = dict(claude_end=pd.Series([r["end"] for r in cl]).value_counts().to_dict(), claude_bets=int(nb.sum()), claude_modal_numbers=int(nb.index[0]),
                claude_modal_share=float(nb.iloc[0] / nb.sum()), claude_spend_usd=float(rt._spent[0]), claude_calls=len(rt.rload()))
    info["claude_spend_usd"] = float(sum(r.get("usd", 0.0) for r in rt.rload().values()))
    sd = T[(T["src"] == "ClaudeS") & T["why"].isna()]
    info["stand_in"] = dict(sessions=len(sd), share_stop_before_later_spin=float(sd["stop_after"].mean()) if len(sd) else None,
                            share_stop_before_later_spin_W_L=float(sd[sd["arm"].isin(["W", "L"])]["stop_after"].mean()) if len(sd) else None)
    raw = rm.read(STAND_FILE)
    info["stand_in"]["share_all_sessions_stop_before_later_spin"] = float(np.mean([r["end"] == "stop" and len(r["spins"]) <= len(r["force"]) for r in raw]))
    info["stand_in"]["later_spin_by_arm"] = {a: sum(len(r["spins"]) > len(r["force"]) for r in raw if r["arm"] == a) for a in ARMS}
    info["stand_in"]["no_spin_at_all_by_arm"] = {a: sum(len(r["spins"]) == 0 for r in raw if r["arm"] == a) for a in ARMS}
    sb = pd.Series([x[1] for r in raw for x in r["spins"]]).value_counts()
    info["stand_in"].update(bets=int(sb.sum()), modal_numbers=int(sb.index[0]) if len(sb) else None, modal_share=float(sb.iloc[0] / sb.sum()) if len(sb) else None)
    info["claude_no_goal"] = dict(sessions=len(cl), stopped_after_one_spin=sum(r["end"] == "stop" and len(r["spins"]) == 1 for r in cl))
    info["claude_bets6_evidence"] = "400 of 400 sessions stopped at exactly spin 6 (run where Stop was offered only after 6 spins; not scored)"
    return T, P, R, cnt, info, plabel


def f3(r, nd=3):
    return f"{r['effect']:+.{nd}f} [{r['lo']:+.{nd}f}, {r['hi']:+.{nd}f}]"


def yn(x):
    return "yes" if x else "no"


def tables(P, R, cnt, info, plabel):
    srcs = list(GROUPS) + COPIES + ["Claude", "ClaudeS"]
    ph, pt = P["all clean players"]["later_p"], P["held-out players"]["later_p"]
    one, three = R["one"], R["three"]
    md = ["# Early luck: does winning the first spin change later play? (stage 2)", "",
          "Plan: `context/prereg-addiction-early-luck-2026-11-11.md`. Main outcome: mean win chance on later spins (number count / 37). "
          "Lower means longer odds, the at-risk direction. Effect = after a first-spin win minus after a loss, with a 95% bootstrap range "
          f"({REPS} repeats). Yardsticks: route B gap {ROUTE_B:+.3f}; human group gap {HUMAN_GAP:+.3f} [-0.084, -0.005]. "
          f"'As strong as route B' needs an at-risk effect of {-HALF_B:.3f} or lower.", "",
          "## Main table: one first spin (W minus L)", "",
          "| who | effect [95% range] | paired range | reading | as strong as route B | like people | possibly chance | sessions W / L |", "|---|---|---|---|---|---|---|---|",
          f"| people, all clean players | {f3(ph)} | | {plabel} | | | | {ph['n_win']} / {ph['n_loss']} |",
          f"| people, held-out only | {f3(pt)} | | {label(pt)} | | | | {pt['n_win']} / {pt['n_loss']} |"]
    for s in srcs:
        r = one.get(f"{s}|later_p")
        if r:
            md.append(f"| {s} | {f3(r)} | [{r['paired'][0]:+.3f}, {r['paired'][1]:+.3f}] | {r['label']} | {yn(r['as_strong_as_route_b'])} | "
                      f"{yn(r['like_people'])} | {yn(r['possibly_chance'])} | {r['n_a']} / {r['n_b']} |")
    md += ["", "'Possibly chance': the 95% range excludes 0 but a wider range (98.75%, for four main tests) includes it. It is meant for the four main rows "
           "(people, the two copy groups, Claude).", "",
           "## Three first spins (WWW minus LLL), win chance on spins 4 to the end. For reading only, no human number", "",
           "| who | effect [95% range] | reading | as strong as route B | sessions WWW / LLL |", "|---|---|---|---|---|"]
    md += [f"| {s} | {f3(three[s])} | {three[s]['label']} | {yn(three[s]['as_strong_as_route_b'])} | {three[s]['n_a']} / {three[s]['n_b']} |" for s in srcs if s in three]
    md += ["", "## Other outcomes, W minus L, later spins (for reading only)", "",
           "Stake share, bust and the score move with the balance for a dull reason. The score weights were fit on whole sessions.", ""]
    for key, name, scale, nd in METRICS[1:]:
        pe = P["all clean players"][key]
        md += [f"**{name}**", "", "| who | effect [95% range] |", "|---|---|", f"| people | {f3(pe, nd)} |"]
        md += [f"| {s} | {f3(one[f'{s}|{key}'], nd)} |" for s in srcs if f"{s}|{key}" in one] + [""]
    md += ["## Sessions left out, by reason and arm", "", "| source | arm | played | reasons |", "|---|---|---|---|"]
    for s in srcs:
        for a in ARMS:
            c = dict(cnt[s][a])
            n = c.pop("played")
            md.append(f"| {s} | {a} | {n} | {', '.join(f'{k}: {v}' for k, v in c.items()) or 'none'} |")
    c0, sa = info["claude_no_goal"], info["stand_in"]
    md += ["", "## Claude findings", "",
           "- **Claude** (rules and session text only, no goal): given only the rules and no goal, it does not gamble. At the first decision with Stop offered, 20 of 20 test sessions stopped at once. With the first decision changed to a bet, "
           f"{c0['stopped_after_one_spin']} of {c0['sessions']} sessions stopped after one spin. Its effect rows are empty and its three-spin arms are all left out. " + info["claude_bets6_evidence"] + ".",
           f"- **ClaudeS** (Claude as a stand-in for a player; the text is called the record of one player's session; Stop offered at every decision): {sa['sessions']} sessions counted; "
           f"{sa['share_all_sessions_stop_before_later_spin']:.0%} of all sessions stop before a later spin ({sa['share_stop_before_later_spin']:.0%} of the counted ones; the addendum's 90% line is not crossed); sessions with a later spin by arm {sa['later_spin_by_arm']}, sessions that never spun {sa['no_spin_at_all_by_arm']}; {sa['bets']} bets, "
           f"{sa['modal_share']:.0%} of them on {sa['modal_numbers']} number(s)." if sa["sessions"] else "- ClaudeS: no sessions.", "",
           f"Claude (no goal): end reasons {info['claude_end']}; {info['claude_bets']} bets, {info['claude_modal_share']:.0%} of them on {info['claude_modal_numbers']} numbers.", "",
           f"Stand-in question (one try only): {STAND}", "",
           "Example stand-in prompt (made-up numbers):", "", "```", prompt(5.0, 2.0, [(0.5, 18, True, 5.5)], 0, stand=True), "```", "",
           f"{info['claude_calls']} Claude calls in the cache, {info['claude_spend_usd']:.2f} USD at list price (all Claude runs).", ""]
    return md


def verdicts(P, R, info):
    """The five expectations of the plan, each right or wrong with its number."""
    one, three = R["one"], R["three"]
    small = lambda r: r["lo"] <= 0 <= r["hi"] and abs(r["effect"]) < 0.02
    gs = list(GROUPS)
    h = P["all clean players"]["later_p"]
    lp = lambda s: one.get(f"{s}|later_p")
    st = lambda s: one.get(f"{s}|stop_after")
    sp = P["all clean players"]["stop_after"]["effect"]
    bad = [f"{s} one spin" for s in gs + ["Claude", "ClaudeS"] if lp(s) and lp(s)["as_strong_as_route_b"]] + \
          [f"{s} three spins" for s in gs + ["Claude", "ClaudeS"] if s in three and three[s]["as_strong_as_route_b"]]
    sd = lp("ClaudeS")
    ss = st("ClaudeS")
    shr = info["stand_in"]["share_all_sessions_stop_before_later_spin"]
    extra = [("A1. Stand-in Claude plays on: fewer than half of its sessions stop before a later spin", None if shr is None else shr < 0.5,
              "no sessions" if shr is None else f"{shr:.0%} of all 400 sessions stop before a later spin"),
             ("A2. Stand-in Claude: no clear effect on later win chance, size under 0.02", small(sd) if sd else None,
              f3(sd) if sd else "cannot be judged: no later spins in one of the two arms"),
             ("A3. Stand-in Claude: stopping right after the first spin differs by less than 3 points", abs(ss["effect"]) < 3 if ss else None,
              f3(ss, 1) if ss else "no data")]
    return [("1. People: no clear effect, size under 0.02", small(h), f3(h)),
            ("2. Copies, both groups: no clear effect, size under 0.02", all(small(lp(s)) for s in gs), "; ".join(f"{s} {f3(lp(s))}" for s in gs)),
            ("3. Claude: no clear effect, size under 0.02", small(lp("Claude")) if lp("Claude") else None,
             f3(lp("Claude")) if lp("Claude") else "cannot be judged: Claude has no later spins in one of the two arms"),
            ("4. No agent as strong as route B, one or three spins", not bad, "at least that strong: " + (", ".join(bad) or "none")),
            (f"5. Copies stop more after a win but by less than {sp:.1f} points (people); Claude under 3 points in size",
             all(0 < st(s)["effect"] < sp for s in gs) and abs(st("Claude")["effect"]) < 3, "; ".join(f"{s} {f3(st(s), 1)}" for s in gs + ["Claude"]))] + extra


def score_cmd():
    T, P, R, cnt, info, plabel = score_all()
    V = verdicts(P, R, info)
    md = tables(P, R, cnt, info, plabel) + ["## Expectations: the plan's five (1-5) and the addendum's three for the stand-in (A1-A3)", ""] + [f"- {t}: **{'cannot be judged' if ok is None else 'right' if ok else 'wrong'}** ({n})" for t, ok, n in V]
    md += ["", "## Notes and limits", "",
           "- First bet: each copy picks its first bet once per session number and all four arms start from it, so arms cannot differ before the first result. Claude's first answer is the same in every arm for the same reason (same prompt, cached answer).",
           "- First-spin rule for people and the clean rule follow bet_trials H7 (simple bet, win chance 0.02 to 0.98, at least 0.10 left after a loss). Agents use the same rule on every forced bet; the engine ends a session whose forced bet is not clean.",
           "- Later spins for people are every bet after the first, simple or not, win chance = numbers / 37. People who stopped after one spin have no main outcome and are in 'stopped right after'.",
           "- Broken sessions are left out, as in stage 1, also when they broke after the forced spins. The table above counts them.",
           f"- Claude sessions end at {DECISIONS} decisions. Claude is not fit to people and has no fit gate: read it as an agent never fit to people.",
           "- 'Possibly chance' uses a 98.75% range (four main tests). The plan did not say how to measure 'only just excludes 0'; this is my choice.",
           "- Bootstrap: players (people) or sessions (agents), independent between arms, 500 repeats. The paired range resamples session numbers.",
           "- Claude and ClaudeS have no row in the main table: in the W arm no session has a later spin for ClaudeS, and none for Claude in either arm, so there is no main outcome to compare.",
           "- Deviations: (1) the no-goal Claude was not offered Stop at its first decision, because it stopped at once in 20 of 20 test sessions; an extra run offering Stop only after 6 spins is kept as one line of evidence, not scored (addendum). (2) Each copy picks its first bet once per session number and the arms share it; a forced bet counts as clean only with at least 0.10 left after a loss; 'possibly chance' is defined by a 98.75% range (all accepted). (3) A bug in the paired range (session keys such as H2 + 1 and H + 21 clashed) was fixed before any effect was read. (4) The stand-in 'stops before a later spin' share was first printed over counted sessions only (34%) and then over all 400 sessions (81%); the second is the addendum's reading and decides A1. Both are shown. (5) The copies' job was killed once by the memory guard (luck1, available RAM 4.8 GB) and resumed; the later run luck2 had no kills.",
           "- One lab game, anonymous players, nothing here is about any person."]
    (OUT / f"addiction_luck{TAG.replace('_luck', '')}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    j = dict(people=P, one_spin=R["one"], three_spin=R["three"], left_out=cnt, claude=info, yardsticks=dict(route_b=ROUTE_B, human_group=HUMAN_GAP, half_b=HALF_B),
             expectations=[dict(text=t, right=ok, numbers=n) for t, ok, n in V])
    (OUT / f"addiction_luck{TAG.replace('_luck', '')}.json").write_text(json.dumps(j, indent=1), encoding="utf-8")
    print("written", OUT / "addiction_luck.md")


# ------------------------------------------------------------------ checks (a)-(e)
def check():
    bets = [(0.5, 18), (0.3, 9), (0.2, 1), (0.1, 36), (0.4, 20), (0.5, 18), (0.2, 12), (0.1, 5)]
    for sid in range(100):                                      # (a) same choices, four arms: same later draws; (b) forced results
        S = {}
        for arm in ARMS:
            S[arm] = s = rm.new_session(sid, 5.0, 2.0, arm)
            for st, n in bets:
                rm.step(s, ("bet", st, n))
        assert len({tuple(s["u"]) for s in S.values()}) == 1, "draws differ between arms"
        for arm, s in S.items():
            bal = 5.0
            for i, (st, n) in enumerate(bets):
                win = s["spins"][i][2]
                assert win == (arm[i] == "W" if i < len(arm) else s["u"][i] < n / 37), "result is not what the arm says"
                bal = round(bal - st + (rm.pay(st, n) if win else 0.0), 2)       # forced win pays `pay`, forced loss loses the stake
                assert s["spins"][i][3] == bal
    s = rm.new_session(0, 5.0, 2.0, "W")
    rm.step(s, ("bet", 0.5, 37))
    assert s["end"] == "unclean" and not s["spins"], "a 37-number bet must not be forced"
    print("(a) later draws identical across the four arms for 100 session numbers: OK\n(b) forced win pays `pay`, forced loss loses the stake: OK")
    f = {t: {r["sid"]: r["spins"] for r in rm.read(OUTD / f"free_sessions{t}.jsonl") if r["copy"] == "H" and r["sid"] < 24} for t in ("_c0", "_c1", "_c2")}
    print("(c) H, session numbers 0-23, old code / new stage 1 path / luck path with nothing forced:",
          "not fetched yet" if not all(f.values()) else f"{len(f['_c0'])} / {len(f['_c1'])} sessions, " + ("identical" if f["_c0"] == f["_c1"] == f["_c2"] else "DIFFERENT"))
    sp = [(0.5, 18, True, 5.5), (0.5, 20, False, 5.0), (1.0, 4, False, 4.0)]
    print("(d) stand-in prompt (made-up numbers):\n" + prompt(5.0, 2.0, sp[:1], 0, stand=True) + "\n----")
    for k in (0, 1, 3):                                            # (d) rules line and earlier spins only
        p = prompt(5.0, 2.0, sp[:k])
        assert p.startswith(rm.rules(5.0, 2.0)) and p.endswith(QUESTION if k else FIRST) and p.count("\nSpin ") == k
        print(f"(d) example prompt for decision {k + 1} (made-up numbers):\n{p}\n----")
    st = json.load(open(IN / "starts.json"))                    # (e) what the Jetson gets: start numbers and code
    assert all(len(x) == 2 and all(isinstance(y, (int, float)) for y in x) for x in st), "starts.json holds more than numbers"
    assert not re.search(r"ProlificID|ppt_id|meta\.json", open(rm.__file__, encoding="utf-8").read()), "id or meta file in the Jetson script"
    for fp in IN.glob("*"):                                     # every input file the Jetson has: no id, PGSI value or group tag
        assert not re.search(r"ProlificID|pgsi|\"pid\"|\"group\"|8\+", fp.read_text(encoding="utf-8")), f"id, PGSI or group tag in {fp.name}"
    print(f"(e) starts.json: {len(st)} pairs of numbers; the Jetson input files and script hold no id, PGSI value or group tag: OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "people", "claude", "score"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--bets", type=int, default=1, help="claude: Stop is offered only after this many spins (plan: 1; extra run: 6)")
    a = ap.parse_args()
    {"check": check, "people": people, "claude": lambda: run_claude(a.n, a.bets), "score": score_cmd}[a.cmd]()
