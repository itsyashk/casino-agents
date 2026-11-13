"""Make the four paper figures (vector PDF) from committed report files.

Run from anywhere: python paper/make_figures.py
Sign rule: every effect is "after a loss minus after a win", in points.
Report files store people / flip-test numbers as win minus loss, so flip()
negates them and swaps the range ends. addiction_ft numbers are not flipped.
Reads only outputs/analysis/*.json. No raw data. Nothing is recomputed.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "figures"
A = ROOT / "outputs" / "analysis"


def load(name):
    return json.loads((A / f"{name}.json").read_text(encoding="utf-8"))


bt = load("bet_trials")
ar = load("agent_reactions")
rt = load("agent_reactions_redteam")
ft = load("addiction_ft")
hrep = load("addiction_ft_hrep")
red = load("addiction_ft_redteam")


def est(d):
    """(effect, lo, hi) from a dict with effect/ci_lo/ci_hi, or effect/rng."""
    if isinstance(d, tuple):
        return d
    if "eff" in d:
        return est(d["eff"])
    if "ci_lo" in d:
        return d["effect"], d["ci_lo"], d["ci_hi"]
    return d["effect"], d["rng"][0], d["rng"][1]


def flip(t):
    e, lo, hi = est(t)
    return -e, -hi, -lo


# ---------- style ----------
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["cmr10", "CMU Serif", "DejaVu Serif"],
    "axes.formatter.use_mathtext": True,
    "mathtext.fontset": "cm",
    "font.size": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "figure.dpi": 150,
})
GRAY, GRAY_L = "#4a4a4a", "#8a8a8a"
BLUE = "#1f5fa8"
ORANGE = "#d9730d"
W = 6.3
LAB = "after a loss minus after a win (points)"


def whisk(ax, x, t, color, marker, ms=4.5, filled=True, horizontal=False):
    e, lo, hi = est(t)
    mfc = color if filled else "white"
    kw = dict(fmt=marker, color=color, mfc=mfc, mec=color, ms=ms, lw=1, capsize=0, mew=1)
    if horizontal:
        ax.errorbar(e, x, xerr=[[e - lo], [hi - e]], **kw)
    else:
        ax.errorbar(x, e, yerr=[[e - lo], [hi - e]], **kw)


def zero_line(ax, horizontal=False):
    (ax.axvline if horizontal else ax.axhline)(0, color="0.55", lw=0.6, ls="--", zorder=0)


def letter(ax, s):
    ax.text(-0.02, 1.04, s, transform=ax.transAxes, fontweight="bold", fontsize=10,
            ha="right", va="bottom")


# ---------- Figure 1: people ----------
# Matched even-money stop (win minus loss): E +3.6 [+2.1, +5.3], N +3.0 [+2.0, +4.1].
# Not in any outputs/analysis file. Source: context/report-bet-trials-2026-11-09.md line 44
# (also context/paper-draft-2026-11.md Table 1). Hardcoded.
MATCHED_WIN_MINUS_LOSS = {"E": (3.6, 2.1, 5.3), "N": (3.0, 2.0, 4.1)}

tg = bt["targets"]
hu = ar["human"]
rows1 = [  # label, E (win-minus-loss), N (win-minus-loss)
    ("Raise the stake", tg["F3"], tg["F4"]),
    ("Lower the stake", tg["F5"], tg["F6"]),
    ("Stop, all bets", tg["F1"], tg["F2"]),
    ("Stop, matched even odds", MATCHED_WIN_MINUS_LOSS["E"], MATCHED_WIN_MINUS_LOSS["N"]),
    ("Stop: a win would restore\nthe start balance$^{\\dagger}$", hu["E|all|ahead_mid|stop"], hu["N|all|ahead|stop"]),
    ("Stop: a win would leave the\nplayer below it$^{\\dagger}$", hu["E|all|behind_mid|stop"], hu["N|all|behind|stop"]),
]
fig1 = [(l, flip(e), flip(n)) for l, e, n in rows1]


def fig_human():
    fig, ax = plt.subplots(figsize=(W, 2.75))
    n = len(fig1)
    for i, (lab, e, nn) in enumerate(fig1):
        y = n - 1 - i
        whisk(ax, y + 0.14, e, GRAY, "o", horizontal=True)
        whisk(ax, y - 0.14, nn, GRAY_L, "s", filled=False, horizontal=True)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in fig1][::-1])
    ax.axhline(3.5, color="0.8", lw=0.5)  # between stake rows and stop rows
    zero_line(ax, True)
    ax.set_xlim(-15, 31)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlabel(LAB)
    ax.xaxis.grid(True, color="0.92", lw=0.5)
    ax.set_axisbelow(True)
    ax.legend(handles=[
        Line2D([], [], marker="o", color=GRAY, lw=1, ms=4.5, label="real-money dice"),
        Line2D([], [], marker="s", color=GRAY_L, mfc="white", lw=1, ms=4.5, label="lab roulette"),
    ], loc="lower right", frameon=False, handletextpad=0.4)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_human.pdf")
    plt.close(fig)


# ---------- Figure 2: who reacts ----------
c2 = rt["check2"]["E"]["groups"]
hab_top = flip(c2["top half"]["human"])
hab_bot = flip(c2["bottom half"]["human"])
odds = {k: flip(hu[f"E|all|{k}|raise"]) for k in ("long", "mid", "safe")}
per_bet_h = flip(tg["F3"])
typ_h = flip(rt["check4"]["E|raise"]["human_equal_all"])
typ_test = flip(rt["check4"]["E|raise"]["human_equal_test"])
per_bet_mix = flip(rt["check1"]["E|raise"]["human"])
typ_mix = flip(rt["check4"]["E|raise"]["human_equal_mix_all"])

AG = ["A1", "A2", "L1", "H1", "L3"]
perbet = {  # A1, A2, L1, L3 from agent_reactions.json; H1 from redteam check1 'single'
    k: flip(ar["agents"][k]["E"]["eff"]["all"]["raise"]) for k in ("A1", "A2", "L1", "L3")
}
perbet["H1"] = flip(rt["check1"]["E|raise"]["single"])
typical = {k: flip(rt["check4"]["E|raise"][k]) for k in AG}
habit = {k: flip(c2["top half"][k]) for k in AG}

SER = {  # name: (color, marker, filled, label)
    "people": (GRAY, "o", True, "people"),
    "mix": (GRAY, "D", False, "people, language-model bets"),
    "A1": (BLUE, "s", True, "A1 logistic"),
    "A2": (BLUE, "^", True, "A2 recurrent net"),
    "L1": (ORANGE, "v", True, "L1 Haiku, 4 chances"),
    "H1": (ORANGE, "D", True, "H1 Haiku, 1 pick"),
    "L3": (ORANGE, "o", True, "L3 Sonnet"),
}


def fig_who():
    fig = plt.figure(figsize=(W, 3.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.2, 1.35], wspace=0.26,
                          left=0.085, right=0.995, top=0.80, bottom=0.25)
    a = fig.add_subplot(gs[0])
    xs = [0, 2.0, 3.9, 5.3, 6.7, 8.6, 10.0]
    vals = [hab_top, hab_bot, odds["long"], odds["mid"], odds["safe"], per_bet_h, typ_h]
    labs = ["stronger\nhalf", "other\nhalf", "long", "middle", "safe", "per\nbet", "per\nplayer"]
    for x, v in zip(xs, vals):
        whisk(a, x, v, GRAY, "o")
    a.set_xticks(xs)
    a.set_xticklabels(labs, fontsize=7.5)
    zero_line(a)
    a.set_xlim(-0.9, 10.8)
    a.set_ylim(-5, 52)
    a.set_ylabel(LAB)
    for x, t in [(1.0, "habit in own bets"), (5.3, "odds band"), (9.3, "weighting")]:
        a.text(x, -0.2, t, transform=a.get_xaxis_transform(), ha="center", va="top", fontsize=8,
               style="italic")
    letter(a, "A")

    b = fig.add_subplot(gs[1])
    order = ["people", "mix", "A1", "A2", "L1", "H1", "L3"]
    step = 0.118
    off = {k: (i - 3) * step for i, k in enumerate(order)}
    groups = [
        {"people": per_bet_h, "mix": per_bet_mix, **perbet},
        {"people": typ_h, "mix": typ_mix, **typical},
        {"people": hab_top, **habit},
    ]
    for g, d in enumerate(groups):
        for k, t in d.items():
            c, m, f, _ = SER[k]
            whisk(b, g + off[k], t, c, m, ms=4.2, filled=f)
    b.set_xticks([0, 1, 2])
    b.set_xticklabels(["per bet", "per player", "stronger habit"])
    zero_line(b)
    b.set_xlim(-0.5, 2.5)
    b.set_ylim(-5, 52)
    b.set_ylabel(LAB)
    letter(b, "B")
    handles = [Line2D([], [], marker=SER[k][1], color=SER[k][0], mfc=SER[k][0] if SER[k][2] else "white",
                      lw=1, ms=4.2, label=SER[k][3]) for k in order]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.995, 1.0), ncol=4, frameon=False,
               columnspacing=1.0, handletextpad=0.3, fontsize=7.5)
    fig.savefig(OUT / "fig2_who_reacts.pdf")
    plt.close(fig)


# ---------- Figure 3: odds ----------
c3 = rt["check3"]
bands = [("raise|long", "long shots"), ("raise|mid", "middle"), ("raise|safe", "safe")]
f3 = {
    "people": [flip(c3[k]["human"]) for k, _ in bands],
    "A1": [flip(c3[k]["A1"]) for k, _ in bands],
    "A2": [flip(c3[k]["A2"]) for k, _ in bands],
}


def fig_odds():
    fig, ax = plt.subplots(figsize=(4.3, 2.5))
    style = {"people": (GRAY, "o", "-", -0.07, "people (held-out)"),
             "A1": (BLUE, "s", "-", 0.0, "A1 logistic"),
             "A2": (BLUE, "^", "--", 0.07, "A2 recurrent net")}
    for k, (c, m, ls, dx, lab) in style.items():
        xs = [i + dx for i in range(3)]
        ax.plot(xs, [t[0] for t in f3[k]], ls=ls, color=c, lw=0.8, zorder=1)
        for x, t in zip(xs, f3[k]):
            whisk(ax, x, t, c, m, ms=5)
        ax.text(2.16, f3[k][2][0], lab, color=c, va="center", ha="left", fontsize=8)
    ax.set_xticks(range(3))
    ax.set_xticklabels([b for _, b in bands])
    ax.set_xlim(-0.3, 3.1)
    ax.set_ylim(-9, 48)
    zero_line(ax)
    ax.set_ylabel(LAB)
    ax.set_xlabel("odds of the bet (win chance)")
    fig.tight_layout()
    fig.savefig(OUT / "fig3_odds.pdf")
    plt.close(fig)


# ---------- Figure 4: fine-tuned copies ----------
own = hrep["own_means"]  # score, win chance, bust, stake share per copy (no per-copy ranges in any report)
mk = ft["markers"]
ref8 = red["C"]["mean_score"]["heldout_8"]
ref0 = red["C"]["mean_score"]["heldout_0"]
GROUP = {"H": 8, "H2": 8, "H3": 8, "P1": 0, "P2": 0, "L": 0, "M": 0}


def fig_copies():
    fig = plt.figure(figsize=(W, 4.5))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.45, 1.0], hspace=0.62, wspace=0.22,
                          left=0.115, right=0.985, top=0.93, bottom=0.13)
    a = fig.add_subplot(gs[0, :])
    names = sorted(own, key=lambda k: -own[k]["score"])
    n = len(names)
    for i, k in enumerate(names):
        y = n - 1 - i
        m = "o" if GROUP[k] == 8 else "s"
        a.plot(own[k]["score"], y, m, color=ORANGE, ms=6, mew=1)
    a.set_yticks(range(n))
    a.set_yticklabels(names[::-1])
    for v, lab, ls in [(ref8, "people PGSI 8+\n(%+.2f)" % ref8, "-"), (ref0, "people PGSI 0\n(%+.2f)" % ref0, ":")]:
        a.axvline(v, color=GRAY, lw=0.9, ls=ls, zorder=0)
        a.text(v + (0.008 if v > 0 else -0.008), n - 0.15, lab, ha="left" if v > 0 else "right",
               va="center", fontsize=7.5, color=GRAY)
    a.set_ylim(-0.6, n + 0.3)
    a.set_xlim(-0.30, 0.30)
    a.set_xlabel("mean risk score (higher = more like PGSI 8+ players)")
    a.xaxis.grid(True, color="0.92", lw=0.5)
    a.set_axisbelow(True)
    a.legend(handles=[
        Line2D([], [], marker="o", color=ORANGE, ls="", ms=6, label="trained on PGSI 8+ players"),
        Line2D([], [], marker="s", color=ORANGE, ls="", ms=6, label="trained on PGSI 0 players"),
    ], loc="lower right", frameon=False, handletextpad=0.2)
    letter(a, "A")

    rows = [("H", ORANGE, "o"), ("L", ORANGE, "s"), ("human 8+", GRAY, "o"), ("human 0", GRAY, "s")]
    metrics = [("mean_win_chance", "mean win chance"), ("bust", "bust rate"),
               ("stake_share", "stake share\nof balance")]
    ypos = {"H": 4.0, "H2": 3.35, "H3": 2.7, "L": 1.7, "human 8+": 0.7, "human 0": 0.0}
    axes = []
    for j, (key, title) in enumerate(metrics):
        b = fig.add_subplot(gs[1, j], sharey=axes[0] if axes else None)
        axes.append(b)
        for r, c, m in rows:
            whisk(b, ypos[r], (mk[r][key]["mean"], mk[r][key]["rng"][0], mk[r][key]["rng"][1]),
                  c, m, ms=5, horizontal=True)
        for r in ("H2", "H3"):
            b.plot(own[r][key], ypos[r], "o", color=ORANGE, mfc="white", ms=3.8, mew=0.9)
        b.set_xlabel(title)
        b.xaxis.grid(True, color="0.92", lw=0.5)
        b.set_axisbelow(True)
        b.tick_params(axis="x", labelsize=7.5)
        if j == 0:
            lab_order = ["H", "H2", "H3", "L", "human 8+", "human 0"]
            b.set_yticks([ypos[r] for r in lab_order])
            b.set_yticklabels(["H", "H2", "H3", "L", "people 8+", "people 0"])
            for t, r in zip(b.get_yticklabels(), lab_order):
                if r in ("H2", "H3"):
                    t.set_fontsize(7)
            letter(b, "B")
        else:
            plt.setp(b.get_yticklabels(), visible=False)
            b.tick_params(axis="y", length=0)
    axes[0].set_ylim(-0.6, 4.6)
    fig.savefig(OUT / "fig4_copies.pdf")
    plt.close(fig)


# ---------- figure_numbers.md ----------
def pm(t):
    return "%+.1f [%+.1f, %+.1f]" % est(t)


def write_numbers():
    L = []
    L.append("# Numbers behind the paper figures\n")
    L.append("Sign rule: every effect is after a loss minus after a win, in points. "
             "'Flipped' = the report stores win minus loss, so the value was negated and the range ends swapped and negated. "
             "All values come from `outputs/analysis/*.json` (key given) except where a line says HARDCODED.\n")
    L.append("## Figure 1 (fig1_human.pdf)\n")
    L.append("| row | data | plotted [95% range] | flipped | source |\n|---|---|---|---|---|")
    src = [
        "bet_trials.json targets.F3 (E), F4 (N)",
        "bet_trials.json targets.F5 (E), F6 (N)",
        "bet_trials.json targets.F1 (E), F2 (N)",
        "HARDCODED: context/report-bet-trials-2026-11-09.md line 44 (not in any outputs/analysis file); stored there as win minus loss: E +3.6 [+2.1, +5.3], N +3.0 [+2.0, +4.1]",
        "agent_reactions.json human['E|all|ahead_mid|stop'] (E, middle odds), human['N|all|ahead|stop'] (N)",
        "agent_reactions.json human['E|all|behind_mid|stop'] (E, middle odds), human['N|all|behind|stop'] (N)",
    ]
    for (lab, e, n), s in zip(fig1, src):
        lab = lab.replace("\n", " ").replace("$^{\\dagger}$", " (dagger)")
        L.append(f"| {lab} | E real money | {pm(e)} | yes | {s} |")
        L.append(f"| {lab} | N lab | {pm(n)} | yes | same |")
    L.append("\nDagger rows: the real-money value is for middle odds only (the caption must say so).\n")

    L.append("## Figure 2 (fig2_who_reacts.pdf)\n")
    L.append("Panel A, real-money raise effect, people only.\n")
    L.append("| label | plotted [95% range] | flipped | source |\n|---|---|---|---|")
    for lab, t, s in [
        ("strong habit", hab_top, "agent_reactions_redteam.json check2.E.groups['top half'].human"),
        ("no habit", hab_bot, "agent_reactions_redteam.json check2.E.groups['bottom half'].human"),
        ("long shots", odds["long"], "agent_reactions.json human['E|all|long|raise']"),
        ("middle", odds["mid"], "agent_reactions.json human['E|all|mid|raise']"),
        ("safe", odds["safe"], "agent_reactions.json human['E|all|safe|raise']"),
        ("per bet", per_bet_h, "bet_trials.json targets.F3"),
        ("each player equal", typ_h, "agent_reactions_redteam.json check4['E|raise'].human_equal_all"),
    ]:
        L.append(f"| {lab} | {pm(t)} | yes | {s} |")
    L.append("\nPanel B, real-money raise effect, flip test. Hollow gray diamond = the people value the report pairs with the language models (the 'LLM mix' of middle-odds and safe bets).\n")
    L.append("| group | series | plotted [95% range] | flipped | source |\n|---|---|---|---|---|")
    L.append(f"| per bet | people (all players) | {pm(per_bet_h)} | yes | bet_trials.json targets.F3 (report pairs A1, A2 with this) |")
    L.append(f"| per bet | people, LLM mix (hollow) | {pm(per_bet_mix)} | yes | agent_reactions_redteam.json check1['E|raise'].human (report pairs L1, H1, L3 with this) |")
    for k in AG:
        s = ("agent_reactions_redteam.json check1['E|raise'].single" if k == "H1"
             else f"agent_reactions.json agents.{k}.E.eff.all.raise")
        L.append(f"| per bet | {k} | {pm(perbet[k])} | yes | {s} |")
    L.append(f"| each player equal | people (all players) | {pm(typ_h)} | yes | agent_reactions_redteam.json check4['E|raise'].human_equal_all |")
    L.append(f"| each player equal | people, LLM mix (hollow) | {pm(typ_mix)} | yes | check4['E|raise'].human_equal_mix_all (report pairs L1, H1, L3 with this) |")
    L.append(f"| each player equal | (not plotted) people, test players only | {pm(typ_test)} | yes | check4['E|raise'].human_equal_test (report pairs A1, A2 with this) |")
    for k in AG:
        L.append(f"| each player equal | {k} | {pm(typical[k])} | yes | agent_reactions_redteam.json check4['E|raise'].{k}.eff |")
    L.append(f"| strong habit | people | {pm(hab_top)} | yes | check2.E.groups['top half'].human (all players; the report uses this one human value for every agent here) |")
    for k in AG:
        L.append(f"| strong habit | {k} | {pm(habit[k])} | yes | check2.E.groups['top half'].{k} |")
    L.append("\nSample sizes (not plotted): L1 400 bets, L3 100 bets (39 in the habit half), so their ranges are wide.\n")

    L.append("## Figure 3 (fig3_odds.pdf)\n")
    L.append("Real-money raise effect by odds band. People = test players only. All from agent_reactions_redteam.json check3.\n")
    L.append("| band | series | plotted [95% range] | flipped | source |\n|---|---|---|---|---|")
    for i, (k, b) in enumerate(bands):
        for s in ("people", "A1", "A2"):
            key = "human" if s == "people" else s
            L.append(f"| {b} | {s} | {pm(f3[s][i])} | yes | check3['{k}'].{key} |")
    L.append("\nA1 ranges are very narrow (the model is fixed; the range comes from the test bets).\n")

    L.append("## Figure 4 (fig4_copies.pdf)\n")
    L.append("Panel A. Not flipped (scores, not effects). **No report gives a 95% range for a single copy's score** (only differences between copies, e.g. addiction_ft_hrep.json gaps_score), so these points have no whiskers.\n")
    L.append("| copy | trained on | mean frozen score | range | source |\n|---|---|---|---|---|")
    for k in sorted(own, key=lambda k: -own[k]["score"]):
        L.append(f"| {k} | PGSI {'8+' if GROUP[k] == 8 else '0'} players | {own[k]['score']:+.4f} | none in reports | addiction_ft_hrep.json own_means.{k}.score |")
    L.append(f"| people PGSI 8+ (line) | held-out people | {ref8:+.4f} | none | addiction_ft_redteam.json C.mean_score.heldout_8 |")
    L.append(f"| people PGSI 0 (line) | held-out people | {ref0:+.4f} | none | addiction_ft_redteam.json C.mean_score.heldout_0 |")
    L.append("\nPanel B. Not flipped. Ranges are 95% ranges from addiction_ft.json markers. The people rows (keys markers['human 8+'] and markers['human 0'], listed in the table below) are held-out people only: the 30% of stage 0 players that no fit saw (addiction_ft.md line 3 and its markers table, rows 'held-out people PGSI 8+' and 'PGSI 0'; 126 and 406 players). H2 and H3 are small hollow markers with no range (hrep reports none).\n")
    L.append("| who | metric | value [95% range] | source |\n|---|---|---|---|")
    for r, nm in [("H", "H"), ("L", "L"), ("human 8+", "people 8+"), ("human 0", "people 0")]:
        for key, t in [("mean_win_chance", "win chance"), ("bust", "bust rate"), ("stake_share", "stake share")]:
            d = mk[r][key]
            L.append(f"| {nm} | {t} | {d['mean']:.3f} [{d['rng'][0]:.3f}, {d['rng'][1]:.3f}] | addiction_ft.json markers['{r}'].{key} |")
    for r in ("H2", "H3"):
        for key, t in [("mean_win_chance", "win chance"), ("bust", "bust rate"), ("stake_share", "stake share")]:
            L.append(f"| {r} | {t} | {own[r][key]:.3f} [none] | addiction_ft_hrep.json own_means.{r}.{key} |")
    (Path(__file__).resolve().parent / "figure_numbers.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    fig_human()
    fig_who()
    fig_odds()
    fig_copies()
    write_numbers()
