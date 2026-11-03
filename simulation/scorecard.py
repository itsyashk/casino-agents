"""Live scorecard: human vs agent behavior, computed from the running sim's events (no pygame here).

Feed every casino event to `Scorecard.add`; `page(game)` returns the rows ui.py draws (C key). Effects use the
same functions as the offline scorecard (experiments/signatures.py). Human reference values, each at the resolution
its data supports:
  slots, roulette  outputs/scorecard.json ("human" entry per game) or else the human column of
                   outputs/scorecard.md (held-out test players, `python -m experiments.evaluate`)
  poker            outputs/poker/test_report.json (preflop fold rate after a big loss vs otherwise)
  return gaps,     agents/return_time.py fit (Banerjee training players)
  blackjack length
Anything missing shows as "n/a". Bet changes are divided by the mean bet so chips and GBP compare.
"""
import json
import threading
from collections import defaultdict

import numpy as np

from experiments import signatures as sig
from agents.paths import OUTPUTS
from agents.poker.preprocess import BIG_LOSS_BB      # same "big loss" as the poker brain's tilt feature

from .games.poker import BLINDS

SURV_K = 40                      # survival curve: rounds 1..SURV_K
GAMES = ["slots", "roulette", "blackjack", "poker"]


def load_refs():
    """{game: {label: human value}} from whatever evaluation outputs exist."""
    refs = {}
    try:
        for game, v in json.loads((OUTPUTS / "scorecard.json").read_text()).items():
            if isinstance(v, dict) and isinstance(v.get("human"), dict):
                refs[game] = v["human"]
    except Exception:
        pass
    try:                          # fallback: the human column of the markdown tables
        section, md = None, {}
        for line in (OUTPUTS / "scorecard.md").read_text(encoding="utf-8").splitlines():
            low = line.lower()
            if line.startswith("#"):
                section = "slots" if "slots" in low else "roulette" if "roulette" in low and "session" not in low else None
            elif section and line.startswith("| "):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                try:                  # human cell is "+0.014" or "+0.014 [lo, hi]"
                    md.setdefault(section, {}).setdefault(cells[0], float(cells[2].split()[0]))
                except (ValueError, IndexError):
                    pass
        for game, v in md.items():
            refs.setdefault(game, v)
    except Exception:
        pass
    try:
        rep = json.loads((OUTPUTS / "poker/test_report.json").read_text())
        refs["poker"] = {"fold after big loss - otherwise":
                         rep["preflop_fold_after_big_loss"]["human"] - rep["preflop_fold_otherwise"]["human"]}
    except Exception:
        pass
    return refs


def effect(parts):
    """signatures.py functions return per-session parts (n, 4) (older versions: a float); -> float."""
    return float(sig.value(parts)) if np.ndim(parts) else float(parts)


def mean(v):
    return sum(v) / len(v) if v else None


def ratio(a, b):
    """a / b, or None if either is missing or nan."""
    return a / b if a is not None and b and a == a and b == b else None


class Scorecard:
    def __init__(self, names, return_time=None):
        self.names = names                                   # agent key -> display name (draw order)
        self.rt = return_time.model if return_time else {}
        self.refs = load_refs()
        self.lock = threading.Lock()                         # window mode emits events from worker threads
        self.sessions = defaultdict(list)                    # (agent, game) -> [{"rounds", "quit", "closed"}]
        self.open, self.hand_nets = {}, defaultdict(list)    # agent -> open session / this visit's poker nets
        self.gaps = defaultdict(list)                        # (agent, game) -> [(session net, away hours)]
        self.preflop = defaultdict(list)                     # agent -> [(big loss in last 2 hands, folded)]
        self.version, self.cache = 0, {}

    def add(self, e):
        a, t = e.get("agent"), e["type"]
        with self.lock:
            self.version += 1
            if t == "enter":
                self.open[a] = {"rounds": [], "quit": False, "closed": False}
                self.sessions[(a, e["game"])].append(self.open[a])
                self.hand_nets[a] = []
            elif t == "round" and e["kind"] in ("bet", "hand") and a in self.open:
                self.open[a]["rounds"].append({"bet": e["bet"], "net": e["net"], "outcome": e["outcome"]})
                if e["kind"] == "hand":
                    self.hand_nets[a].append(e["net"])
            elif t == "poker_action" and e["street"] == "preflop":
                big = any(n <= -BIG_LOSS_BB * BLINDS[1] for n in self.hand_nets[a][-2:])   # last 1-2 hands
                self.preflop[a].append((big, e["kind"] == "fold"))
            elif t == "leave" and a in self.open:
                s = self.open.pop(a)
                s["quit"], s["closed"] = e["reason"] == "quit", True
                if "away_hr" in e:
                    self.gaps[(a, e["game"])].append((e["session_net"], e["away_hr"]))

    def page(self, game):
        """Rows for one game: ("bars", title, [(name, value, n)], human, fmt, note) or ("curve", title, series, human pts, note)."""
        with self.lock:
            if (game, self.version) not in self.cache:
                self.cache = {(game, self.version): self._page(game)}
            return self.cache[(game, self.version)]

    def _page(self, game):
        h, rt = self.refs.get(game, {}), self.rt.get(game, {}).get("human", {})
        ss = {a: self.sessions.get((a, game), []) for a in self.names}
        n_rounds = {a: sum(len(s["rounds"]) for s in v) for a, v in ss.items()}
        closed = {a: [s for s in v if s["closed"]] for a, v in ss.items()}
        mean_bet = lambda v: mean([r["bet"] for s in v for r in s["rounds"]])

        def bars(title, fn, human, fmt="{:+.3f}", note="", n=n_rounds):
            vals = [(self.names[a], fn(a), n[a]) for a in self.names]
            ok = lambda v: v if v is not None and v == v else None          # nan (empty group) -> None
            return ("bars", title, [(name, ok(v), k) for name, v, k in vals], ok(human), fmt, note)

        bet_wl = lambda a: ratio(effect(sig.bet_change(ss[a], sig.won, sig.lost)), mean_bet(ss[a]))
        rows = []
        if game == "slots":
            rows.append(bars("bet change after win - after loss (x mean bet)", bet_wl,
                             ratio(h.get("bet change after win - after loss"), h.get("mean bet (credits)"))))
            rows.append(bars("after near-miss - after full miss (x mean bet)",
                             lambda a: ratio(effect(sig.bet_change(ss[a], sig.near_miss, sig.full_miss)), mean_bet(ss[a])),
                             ratio(h.get("near-miss bet effect (bet change after NM - after full miss)"), h.get("mean bet (credits)")),
                             note="Palmer 2024: > 0"))
        elif game == "roulette":
            rows.append(bars("bet change after win - after loss (x mean bet)", bet_wl,
                             ratio(h.get("bet change after win - after loss (GBP)"), h.get("mean stake (GBP)"))))
            rows.append(bars("P(quit) after loss - after win",
                             lambda a: effect(sig.quit_after(closed[a], sig.lost, sig.won)),
                             h.get("P(quit) after loss - after win"), note="Zhang 2024: < 0"))
        elif game == "blackjack":
            rows.append(bars("bet change after win - after loss (x mean bet)", bet_wl, None,
                             note="no hand-level human data"))
        else:
            def fold_diff(a):
                big = [f for b, f in self.preflop[a] if b]
                rest = [f for b, f in self.preflop[a] if not b]
                return mean(big) - mean(rest) if big and rest else None
            rows.append(bars("preflop fold rate: after big loss - otherwise", fold_diff,
                             h.get("fold after big loss - otherwise"), note="Smith 2009: < 0 (looser)",
                             n={a: sum(b for b, _ in self.preflop[a]) for a in self.names}))
        if game != "poker":
            def gap_diff(a):
                g = self.gaps.get((a, game), [])
                win, loss = sorted(x for n, x in g if n > 0), sorted(x for n, x in g if n < 0)
                return win[len(win) // 2] - loss[len(loss) // 2] if win and loss else None
            human = rt["median_win"] - rt["median_loss"] if rt else None
            rows.append(bars("median hours away: after win - after loss", gap_diff, human, "{:+.1f}h",
                             "Banerjee train", n={a: len(self.gaps.get((a, game), [])) for a in self.names}))
        series = {self.names[a]: [mean([len(s["rounds"]) >= k for s in closed[a]]) for k in range(1, SURV_K + 1)]
                  if closed[a] else None for a in self.names}
        pts, note = [], ""
        if game == "roulette" and "share still playing at spin 5" in h:
            pts, note = [(5, h["share still playing at spin 5"]), (20, h["share still playing at spin 20"])], "human: Newall"
        elif game == "blackjack" and rt:
            pts, note = [(rt["median_rounds"], 0.5)], "human: Banerjee median"
        elif game == "slots":
            note = "human: fixed 60 spins (no stopping data)"
        rows.append(("curve", "share of sessions still playing at round k", series, pts, note))
        return rows
