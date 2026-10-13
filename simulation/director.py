"""Window-mode choreography: moves each agent through away -> walk in -> play rounds -> walk out, and runs
the poker table. Brain calls run in a thread pool so slow (LLM) brains show a thinking bubble instead of
freezing the window. The rules themselves live in casino.py; this file only adds time and movement.
"""
import logging
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from . import world
from .casino import POKER_WAIT

log = logging.getLogger("simulation")

STEP_SECONDS = 0.4                  # one away "step" in sim seconds
BET_T, SPIN_T, SHOW_T = 0.5, 1.0, 1.3
POKER_ACT_T = 0.8
ICON = {"W": "status_win", "win": "status_win", "NMA": "status_near_miss", "NMB": "status_near_miss",
        "L": "status_loss", "loss": "status_loss"}


class Director:
    def __init__(self, casino, agents):
        self.casino, self.agents = casino, agents
        self.by_key = {a.p.key: a for a in agents}
        self.pool = ThreadPoolExecutor(max_workers=6)
        self.poker_job, self.poker_queue, self.poker_t = None, deque(), 0.0
        self.board, self.pot, self.in_hand, self.folded = [], 0, [], set()
        for a in agents:
            a.timer = a.p.away * STEP_SECONDS + 0.5

    def update(self, dt):
        for a in self.agents:
            getattr(self, "do_" + a.phase)(a, dt)
            a.update(dt)
        self.run_poker(dt)

    # --- house games and walking -------------------------------------------------------------
    def do_away(self, a, dt):
        a.timer -= dt
        if a.timer <= 0:
            game = self.casino.arrive(a.p)
            a.x, a.y = world.DOOR[0] * 16 + 8, world.DOOR[1] * 16 + 8
            a.visible, a.phase, a.anim = True, "walk_in", "idle"
            a.go(self.seat(a)[:2])

    def do_walk_in(self, a, dt):
        if not a.path:
            a.facing, a.phase, a.timer = self.seat(a)[2], "seated", 0.0

    def do_seated(self, a, dt):
        if a.p.game == "poker":
            return                               # run_poker deals the hands
        a.job, a.timer, a.phase = self.pool.submit(self.casino.house_round, a.p), 0.0, "thinking"

    def do_thinking(self, a, dt):
        a.timer += dt
        if not a.job.done():
            return
        try:
            ev = a.job.result()
        except Exception:
            log.exception("%s round failed", a.p.key)
            return self.depart(a, "error")
        a.ev, a.timer = ev, 0.0
        if ev["kind"] == "quit":
            a.say("quit", ev["thought"])
            return self.depart(a, "quit")
        a.say(f"{ev['bet']:g}", ev["thought"])
        a.anim, a.phase, a.reacted = "bet", "playing", False

    def do_playing(self, a, dt):
        a.timer += dt
        if a.timer < BET_T:
            return
        if a.timer < BET_T + SPIN_T:
            a.anim = "look"
            return
        if not a.reacted:                           # result moment: react once
            ev, a.reacted = a.ev, True
            a.react("win" if ev["net"] > 0 else "loss" if ev["net"] < 0 else "idle", SHOW_T)
            if ev["outcome"] in ICON:
                a.show_icon("status_tilt" if a.p.tilt else ICON[ev["outcome"]], SHOW_T + 0.5)
        if a.timer >= BET_T + SPIN_T + SHOW_T:
            if a.ev["leave"]:
                self.depart(a, a.ev["leave"])
            else:
                a.phase = "seated"

    def depart(self, a, reason):
        self.casino.leave(a.p, reason)
        a.react("broke" if reason == "broke" else "leave", 0.8)
        a.show_icon("status_broke" if reason == "broke" else "status_leaving", 3.0)
        a.phase, a.timer = "walk_out", 0.8

    def do_walk_out(self, a, dt):
        if a.timer > 0:
            a.timer -= dt
            if a.timer <= 0:
                a.go(world.DOOR)
        elif not a.path:
            a.visible, a.phase, a.timer = False, "away", a.p.away * STEP_SECONDS

    def do_poker(self, a, dt):
        pass                                        # run_poker drives agents in a hand

    def seat(self, a):
        return world.SEATS[a.p.game][a.p.seat]

    # --- poker table -------------------------------------------------------------------------
    def run_poker(self, dt):
        if self.poker_job is None:
            table = [a for a in self.agents if a.p.game == "poker"]
            ready = [a for a in table if a.phase == "seated"]
            if len(ready) >= 2 and len(ready) == len(table):
                self.in_hand, self.folded, self.board, self.pot = ready, set(), [], 0
                for a in ready:
                    a.phase, a.anim = "poker", "look"
                self.poker_job = self.pool.submit(self.casino.poker_hand)
            elif len(table) == 1 and ready:
                a = ready[0]
                a.timer += dt
                if a.timer > POKER_WAIT * STEP_SECONDS * 3:
                    self.depart(a, "no_opponent")
            return
        if self.poker_job != "replay":
            if not self.poker_job.done():
                return
            try:
                acts, outs = self.poker_job.result()
            except Exception:
                log.exception("poker hand failed")
                acts, outs = [], [{"agent": a.p.key, "leave": "error", "net": 0, "outcome": ""} for a in self.in_hand]
            self.poker_queue = deque(acts + [outs])
            self.poker_job, self.poker_t = "replay", 0.0
        self.poker_t -= dt
        if self.poker_t > 0:
            return
        if not self.poker_queue:                    # hand over: leave or wait for the next one
            for a in self.in_hand:
                if a.ev and a.ev.get("leave"):
                    self.depart(a, a.ev["leave"])
                elif a.phase == "poker":
                    a.phase, a.timer = "seated", 0.0
            self.poker_job, self.board, self.in_hand = None, [], []
            return
        item = self.poker_queue.popleft()
        if isinstance(item, dict):                  # one public action
            a = self.by_key[item["agent"]]
            a.say(f"{item['kind']} {item['amount']}" if item["amount"] else item["kind"], item["thought"], POKER_ACT_T * 2)
            a.react("idle", 0)
            a.anim = "bet"
            if item["kind"] == "fold":
                self.folded.add(a.p.key)
            self.board, self.pot, self.poker_t = item["board"], item["pot"], POKER_ACT_T
        else:                                       # results for everyone in the hand
            for ev in item:
                a = self.by_key[ev["agent"]]
                a.ev = ev
                a.react("win" if ev["net"] > 0 else "loss" if ev["net"] < 0 else "idle", SHOW_T)
                if ev["net"]:
                    a.say(f"{ev['net']:+g}", "", SHOW_T)
                    a.show_icon("status_tilt" if a.p.tilt else ICON.get(ev["outcome"]), SHOW_T + 0.5)
            self.poker_t = SHOW_T + 0.4
