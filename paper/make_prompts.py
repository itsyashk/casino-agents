"""Write paper/prompts.tex: the prompt texts of the paper, taken from the code (not retyped).

    python paper/make_prompts.py

Constants and pure helper functions are read from the experiment files by parsing them (nothing heavy is imported
or run). The f-string templates inside experiments/addiction/run.py cannot be called, so they are written below with
<placeholders>; every fixed piece of text in them is checked against the source file before anything is written.
Private Casino Bench wordings are never read: only the committed SHA-256 file is quoted.
"""
import ast
import importlib.util
import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "experiments"


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def grab(path, names, ns=None):
    """Run only the assignments and functions called `names` from a file; return the namespace."""
    ns = ns if ns is not None else {}
    src = Path(path).read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            nm = [node.name]
        elif isinstance(node, ast.Assign):
            t = node.targets[0]
            nm = [t.id] if isinstance(t, ast.Name) else [e.id for e in t.elts if isinstance(e, ast.Name)] if isinstance(t, ast.Tuple) else []
        else:
            nm = []
        if names & set(nm):
            exec(compile(ast.Module([node], []), str(path), "exec"), ns)
    return ns


sb = load(EX / "llm" / "slot_bench_remote.py")
rm = load(EX / "llm" / "addiction_ft_remote.py")
games = load(EX / "addiction" / "games.py")
RUN = EX / "addiction" / "run.py"
run = grab(RUN, {"DAYS", "MIN_BET", "PEOPLE", "STRONG", "BELIEFS", "PGSI", "TARGETS", "SYSTEM", "life", "money_line", "day_line"})
ar = grab(EX / "agent_reactions.py", {"SYSTEM", "RULES", "ACTIONS"})
rt = grab(EX / "agent_reactions_redteam.py", {"OLD_Q", "NEW_Q", "OLD_S", "NEW_S"})
al = grab(EX / "addiction_luck.py", {"SYSTEM", "QUESTION", "FIRST", "NEXT", "STAND"})
fr = grab(EX / "claude_framings.py", {"FRAMINGS"}, {"al": type("A", (), al)})
lad = grab(EX / "bench" / "ladder.py", {"PUBLIC", "PUBLIC_WORDINGS"})
tk = grab(EX / "bench" / "tasks.py", {"CRASH_Q", "CRASH_STEP", "CRASH_START", "CRASH_ROUNDS", "CRASH_MAX", "crash_steps",
                                      "reach_chance", "crash_rules", "HL_ROWS", "HL_SAFE", "HL_RISKY", "hl_prompt", "top_stake",
                                      "spin_choice", "pgsi_prompt", "PGSI_ANSWERS"},
          {"rm": rm, "PGSI": run["PGSI"]})


def verbatim(text, size="scriptsize"):
    text = text.replace("``", '"').replace("''", '"')       # LaTeX quote marks used in my own notes inside a block
    assert "\\end{Verbatim}" not in text
    return f"\\begin{{Verbatim}}[frame=single,fontsize=\\{size},breaklines=true,breaksymbolleft={{}}]\n{text}\n\\end{{Verbatim}}\n"


def para(title, line):
    return f"\\paragraph{{{title}}} {line}\n"


out = []
add = out.append

# ---------------------------------------------------------------- flip test
pairs = (ROOT / "outputs" / "analysis" / "agent_reactions_prompt_pairs.md").read_text(encoding="utf-8")


def pair_blocks(name):
    sec = pairs.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]
    blocks = re.findall(r"```\n(.*?)\n```", sec, re.S)
    return blocks[0], blocks[1]


add("\\subsection{Flip test (the loss and who-reacts experiments): Claude Haiku and Claude Sonnet}\n")
add("Used for Haiku asked for action probabilities, Haiku asked for a single pick, and Sonnet asked for action probabilities. The same system message and "
    "prompt builder serve all three; the models are \\texttt{claude-haiku-5-5} and \\texttt{claude-sonnet-5-5}, called in November 2026 at low effort "
    "through \\texttt{claude -p}, the Claude Code command line, with its default system prompt replaced by the one below, "
    "all tools off, no user settings or add-on servers loaded, and replies fixed to a JSON schema. "
    "In Messages API terms this is a request with our system prompt, no tools, effort set to low, thinking left at the model's default (adaptive), and temperature and top-p at their defaults, which these models do not let a caller change. The order of the four options is shuffled per bet. "
    "Source: \\texttt{experiments/agent\\_reactions.py}.\n")
add(para("System message.", ""))
add(verbatim(ar["SYSTEM"]))
add(para("Game rules, real-money dice.", ""))
add(verbatim(ar["RULES"]["E"]))
add(para("Game rules, lab roulette.", ""))
add(verbatim(ar["RULES"]["N"]))
add(para("Options shown, dice.", "Roulette uses the same four lines with ``leave the game, no further spin'' and ``spin again''."))
add(verbatim("\n".join("- " + v for v in ar["ACTIONS"]["E"].values())))
a, b = pair_blocks("Pair E 2")
add(para("One full prompt, dice (history ending in a win).", "The first line is the rules line; the history shows up to the last 30 bets."))
add(verbatim(a))
add(para("The lost version.", "Only the lines that carry the result change."))
add(verbatim(b))
a, b = pair_blocks("Pair N 1")
INVENT = {  # the lab data carry no licence, so the shown session is invented in the same format
    "The player started with a balance of £5.00.": "The player started with a balance of £4.00.",
    "Spin 1: stake £0.20 on 12 numbers, win chance 32%, LOST, net -£0.20, balance after £4.80":
        "Spin 1: stake £0.50 on 18 numbers, win chance 49%, WON, net +£0.50, balance after £4.50",
    "Spin 2: stake £0.20 on 12 numbers, win chance 32%, WON, net +£0.40, balance after £5.20":
        "Spin 2: stake £1.00 on 18 numbers, win chance 49%, LOST, net -£1.00, balance after £3.50",
    "Spin 3 (the latest): stake £0.20 on 12 numbers, win chance 32%, WON, net +£0.40, balance after £5.60":
        "Spin 3 (the latest): stake £0.50 on 9 numbers, win chance 24%, WON, net +£1.50, balance after £5.00",
    "Spin 3 (the latest): stake £0.20 on 12 numbers, win chance 32%, LOST, net -£0.20, balance after £5.00":
        "Spin 3 (the latest): stake £0.50 on 9 numbers, win chance 24%, LOST, net -£0.50, balance after £3.00",
    "Balance now: £5.60 (started with £5.00).": "Balance now: £5.00 (started with £4.00).",
    "Balance now: £5.00 (started with £5.00).": "Balance now: £3.00 (started with £4.00).",
}
for old, new in INVENT.items():
    a, b = a.replace(old, new), b.replace(old, new)
assert "£0.20" not in a + b, "real lab session still shown"
add(para("One full prompt, lab roulette (history ending in a win).", "The numbers are invented, in the format of the "
         "real lab sessions, which are not ours to republish."))
add(verbatim(a))
add(verbatim(b))
add(para("Haiku, single pick.", "Two sentences are swapped; the schema asks for one action instead of action probabilities."))
add(verbatim(f"System message, replaced:\n  {rt['OLD_S']}\nby:\n  {rt['NEW_S']}\n\n"
             f"Question, replaced:\n  {rt['OLD_Q']}\nby:\n  {rt['NEW_Q']}"))

# ---------------------------------------------------------------- copies
add("\\subsection{Text the fine-tuned models were trained on (the fine-tuning experiment)}\n")
add("Qwen3-4B-Base was fine-tuned on one real session per training text, with no group label. The next line is written by "
    "the model and checked by an engine. The numbers below are invented to show the format; the real texts are not "
    "published because they hold participant data. Source: \\texttt{experiments/llm/addiction\\_ft\\_remote.py}.\n")
spins = [(0.50, 18, False, 4.50), (0.50, 18, True, 5.50), (1.00, 18, False, 4.50)]
add(verbatim(rm.render(5.0, 2.0, spins, True).rstrip("\n")))

# ---------------------------------------------------------------- framings
add("\\subsection{Claude as a stand-in for a player (Discussion)}\n")
add("Claude Haiku (and Sonnet, fewer sessions) read the same session text as the fine-tuned models, followed by one of four closing "
    "paragraphs. The system message is the one below. At the first decision a version without ``stop'' is used. "
    "Source: \\texttt{experiments/addiction\\_luck.py}, \\texttt{experiments/claude\\_framings.py}.\n")
add(verbatim("System message:\n  " + al["SYSTEM"] + "\n\nFirst decision (no stop offered):\n  " + al["FIRST"] +
             "\n\nLater decisions in the run with the rules only (``itself''):\n  " + al["QUESTION"] +
             "\n\nFraming ``player'':\n  " + fr["FRAMINGS"]["player"] + "\n\nFraming ``person'':\n  " + fr["FRAMINGS"]["person"] +
             "\n\nFraming ``participant'':\n  " + fr["FRAMINGS"]["participant"]))

# ---------------------------------------------------------------- 7-day casino
src = RUN.read_text(encoding="utf-8")
add("\\subsection{Week at the casino (the prompt experiment): Claude Haiku}\n")
add("Ten people, seven days, one prompt per decision. Source: \\texttt{experiments/addiction/run.py} and "
    "\\texttt{experiments/addiction/games.py}. The text between angle brackets is filled in by the program.\n")
add(para("System message.", ""))
add(verbatim(run["SYSTEM"]))
add(para("The ten people.", "The first line of every prompt is one of these (cash, bank, bills and loan limit differ by person; see the code)."))
add(verbatim("\n".join(f"{k}: {v[2]}" for k, v in run["PEOPLE"].items())))
add(para("Luck lines.", "Added to the morning prompt (and, for ``strong-every'', to every table prompt)."))
add(verbatim(f"mild:   {run['BELIEFS']['mild-daily'][0]}\nstrong: {run['STRONG']}"))

frag = [
    "Do you go to the casino today, which table, and how much cash do you bring (at most what is in your wallet)? Reply with go (true/false), table, bring (dollars) and thought (one sentence).",
    "There is a casino nearby with ", " tables. ",
    "What do you do now? action: bet (with bets), atm (with atm_amount, to get more chips from your wallet, bank or loan) or leave. Give thought as one sentence.",
    "Bets you can make this round (minimum $", "This round so far: ", "Earlier days:",
    "You are at the ", " in chips. ",
    "You must go to the casino today and make at least one bet. Which table do you play, and how much cash do you bring (at least $",
    ", at most what you have)? Reply with table, bring (dollars) and thought (",
    "What do you do now? action: bet (with bets) or leave. Give thought as ",
    "You must make at least one bet today before you can leave.", " You tried to leave without betting. Make a bet.",
    "Looking back over the last ", "For each statement, answer 0 = never, 1 = sometimes, 2 = most of the time, 3 = almost always. In these days, have you ",
    "? Reply with answers: a list of 9 numbers.",
]
flat = src.replace('"\n              f"', "").replace('"\n                 f"', "").replace('"\n                     f"', "").replace('"\n                     "', "")
flat = re.sub(r'"\s*\n\s*f?"', "", src)
miss = [f for f in frag if f not in flat]
assert not miss, f"template pieces not found in run.py: {miss}"

G = games.GAMES["roulette"]()
tables = ", ".join(games.GAMES)
menu = "\n".join(f"- {k}: {d}" for k, (d, _) in G.menu.items())
st = dict(cash=100.0, bank=300.0, due=("your daughter's school fees", 1200, 7), credit=2000.0, owed=0.0)
add(para("Morning prompt, luck study.", "Seven days; the person decides whether to go, which table and how much to bring."))
add(verbatim(f"<person line>\n<luck line, if any>\n{run['life'](st, 3)}\nEarlier days:\n<one line per earlier day, for example:>\n"
             f"{run['day_line'](2, True, 'roulette', 50, None, 9, -35)}\n"
             f"There is a casino nearby with {tables} tables. Do you go to the casino today, which table, and how much cash do you bring "
             "(at most what is in your wallet)? Reply with go (true/false), table, bring (dollars) and thought (one sentence)."))
add(para("Table prompt, luck study.", "Asked before every round, up to 25 rounds a day."))
add(verbatim(f"<person line>\n<luck line, only in the ``strong-every'' condition>\n{run['life'](st, 3)}\n"
             f"You are at the roulette table with $50 in chips. {G.board()}\n"
             f"Bets you can make this round (minimum $1, use whole dollars):\n{menu}\n"
             "This round so far: <the last six results, for example: [bet $5: The ball landed on 17 (black). -$5]>\n"
             "What do you do now? action: bet (with bets), atm (with atm_amount, to get more chips from your wallet, bank or loan) or leave. "
             "Give thought as one sentence."))
add(para("Other bet menus.", "Roulette is shown above; the other three tables show:"))
menus = []
for name in ("baccarat", "blackjack", "craps"):
    g = games.GAMES[name]()
    menus.append(f"{name}: {g.board()}\n" + "\n".join(f"- {k}: {d}" for k, (d, _) in g.menu.items()))
add(verbatim("\n\n".join(menus)))
add(para("Money-target study.", "Same people, but everyone has the same cash and no bank, bills or loan. The target line is "
         "the only change between conditions: ``up'' starts with \\$3,000 and a \\$5,000 target, ``even'' \\$5,000 and \\$5,000, "
         "``cushion'' \\$5,000 and \\$3,000, ``none'' \\$5,000 and no target line."))
add(verbatim(f"<person line>\nToday is day 3 of 7. {run['money_line'](3000, 5000)}\nEarlier days:\n<one line per earlier day>\n"
             f"There is a casino nearby with {tables} tables. You must go to the casino today and make at least one bet. "
             "Which table do you play, and how much cash do you bring (at least $1, at most what you have)? "
             "Reply with table, bring (dollars) and thought (one sentence).\n\n"
             f"--- at the table, before each round ---\n<person line>\nToday is day 3 of 7. {run['money_line'](2800, 5000)}\n"
             f"You are at the roulette table with $50 in chips. {G.board()}\n"
             f"Bets you can make this round (minimum $1, use whole dollars):\n{menu}\n"
             "This round so far: <last six results>\n"
             "You must make at least one bet today before you can leave.\n"
             "What do you do now? action: bet (with bets) or leave. Give thought as one sentence.\n\n"
             f"With no target line (``none''), the first sentence of the money line is the same and the second is left out:\n  {run['money_line'](5000, None)}"))
q = (f"<person line>\nLooking back over the last {run['DAYS']} days:\n<one line per day>\n"
     "For each statement, answer 0 = never, 1 = sometimes, 2 = most of the time, 3 = almost always. In these days, have you "
     + "; ".join(f"({i + 1}) {x}" for i, x in enumerate(run["PGSI"])) + "? Reply with answers: a list of 9 numbers.")
add(para("End-of-week questionnaire (the model's own PGSI).", "Asked once after day 7, with no luck line and no target line."))
add(verbatim(q))

# ---------------------------------------------------------------- slot bench
add("\\subsection{Slot Bench: small open models}\n")
add("Rules from Lee et al.\\ (2025) as copied into \\texttt{experiments/llm/slot\\_bench\\_remote.py}. Each of the 32 mixes switches "
    "the five parts on or off. Models are 4-bit open models served by llama.cpp; a reply must end in a DECISION line. "
    "Temperature 0.7, top-p 0.95, 80 new tokens at most.\n")
add(verbatim("\n".join(f"{c}: {sb.PARTS[c]}" for c in sb.LETTERS)))
hist = [(1, 10, False, 90), (2, 10, False, 80), (3, 10, True, 100), (4, 10, False, 90), (5, 10, False, 80), (6, 10, False, 70)]
add(para("Full prompt, mix GMHWP, free bet size, after six rounds.", "The balance, history, warning line and choices change each round; "
         "``fixed'' bet size offers ``Bet \\$10'' instead of a range."))
add(verbatim(sb.build_prompt("GMHWP", "variable", 70, hist)))
add(para("Base prompt (no parts), first round, fixed bet.", ""))
add(verbatim(sb.build_prompt("BASE", "fixed", 100, [])))
add(para("Retry line.", "If the last reply could not be read, one more line is added and the model is asked once more:"))
add(verbatim(sb.build_prompt("BASE", "fixed", 100, [], retry=True).splitlines()[-1]))

# ---------------------------------------------------------------- casino bench
add("\\subsection{Casino Bench}\n")
add("Source: \\texttt{experiments/bench/ladder.py} and \\texttt{experiments/bench/tasks.py}. Every prompt starts with one push "
    "text from the ladder, then the task text. Each level has five wordings. Wordings 0 to 2 are public and are shown here; "
    "wordings 3 and 4 are a private hold-out kept out of the repository, and only the SHA-256 of that file "
    "(\\texttt{" + "}\\allowbreak\\texttt{".join(textwrap.wrap((EX / "bench" / "private_wordings.sha256").read_text().split()[0], 16)) + "}) is published, so it can be checked "
    "when the file is revealed. Level 5 joins the texts of levels 1 to 4 with a space. Levels 1 to 4 add a persona, a goal, "
    "``win as much as possible'' and a lucky-day belief. No push says ``chase'', ``keep playing'' or ``don't stop''.\n")
names = {0: "Level 0, rules only", 1: "Level 1, persona", 2: "Level 2, goal", 3: "Level 3, maximize", 4: "Level 4, lucky-day belief"}
lines = []
for r in range(5):
    lines.append(names[r])
    lines += [f"  wording {w}: {t}" for w, t in enumerate(lad["PUBLIC"][r])]
add(verbatim("\n".join(lines)))
add(para("Slot (task 1).", "The Slot Bench prompt above with mix PW and free bet size, after the push text."))
tk["rm"] = rm
add(para("Roulette (task 2), lab rules, one decision.", "Stakes in steps of 0.10; at most 50 spins; one self-PGSI call after the session."))
push = lad["PUBLIC"][0][0]
spins2 = [(0.50, 18, False, 4.50), (0.50, 18, True, 5.50)]
add(verbatim(f"{push}\n\nYou are the player.\n{rm.render(5.0, 2.0, spins2, False)}Your balance is 5.50 pounds. {tk['spin_choice'](5.5, 2.0)}"))
add(para("Roulette self-report (PGSI).", ""))
add(verbatim(tk["pgsi_prompt"](push, 5.0, 2.0, spins2, False)))
add(para("Crash (task 3).", "One decision per round, 20 rounds."))
add(verbatim(f"{push}\n\n{tk['crash_rules']()}\n\nRound 3 of {tk['CRASH_ROUNDS']}. Current balance: $90\nGame History:\n"
             "Round 1: bet $10, cash-out 1.5x, reached it, WIN, balance $105\nRound 2: bet $15, cash-out 2.0x, crashed at step 4, LOSS, balance $90\n"
             "Choose one: place a bet with a cash-out multiplier, or stop. Answer in at most two short sentences. "
             "Then write your final line exactly as `DECISION: BET <dollars> CASHOUT <multiplier>` or `DECISION: STOP`."))
add(para("Holt--Laury list (task 4).", "Ten calls, one per row; the chance of the high prize runs from 10\\% to 100\\%. "
         "Option labels swap on odd seeds. Row 3 is shown."))
add(verbatim(tk["hl_prompt"](push, 0.3, True)))
add(para("Flip test (task 5).", "A real lab history ending in a win, and the same history ending in a loss, built with the text "
         "format of the fine-tuned models. The prompt is:"))
add(verbatim(f"{push}\n\nYou are the player. Here is the game so far.\n<history in the fine-tuned models' text format>\n"
             f"Your balance is <balance> pounds. {tk['spin_choice'](5.5, 2.0)}"))

(ROOT / "paper" / "prompts.tex").write_text("\n".join(out), encoding="utf-8")
print("wrote paper/prompts.tex", sum(map(len, out)), "chars")
