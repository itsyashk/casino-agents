"""Screen-space text and panels drawn after the world is scaled: name tags, bubble text, card ranks,
HUD, event ticker, the inspect panel and the scorecard overlay.
"""
import pygame

from . import render
from .games.roulette import RED as RED_NUMBERS

WHITE, DARK, GOLD = (255, 255, 255), (24, 20, 37), (254, 231, 97)
RED, GREEN, GREY = (228, 59, 68), (99, 199, 77), (139, 155, 180)
SUITS = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
AGENT_COLORS = [(0, 149, 233), (99, 199, 77), (228, 59, 68), (181, 80, 136), (247, 118, 34), (44, 232, 245)]


class UI:
    def __init__(self, art, scale):
        self.art, self.S = art, scale
        self.small = pygame.font.Font(None, 18)
        self.font = pygame.font.Font(None, 22)
        self.big = pygame.font.Font(None, 28)
        self.cards_font = pygame.font.SysFont("segoeuisymbol,dejavusans,arial", 14)
        self.logo = pygame.transform.scale_by(art.img["title_logo"], 2)
        self.prompt = pygame.transform.scale_by(art.img["prompt_e"], scale)

    def text(self, screen, s, pos, color=WHITE, font=None, center=True, bg=None):
        surf = (font or self.font).render(str(s), True, color)
        r = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
        if bg:
            pygame.draw.rect(screen, bg, r.inflate(6, 2))
        screen.blit(surf, r)
        return r

    def world_overlay(self, screen, to_screen, agents, director, near):
        for a in agents:
            if not a.visible:
                continue
            x, y = to_screen(a.x, a.y)
            self.text(screen, a.p.name, (x, y + 11 * self.S), WHITE, self.small, bg=DARK)
            thinking = a.phase == "thinking" or (a.phase == "poker" and director.poker_job not in (None, "replay"))
            if a.bubble and not thinking:
                text, thought, _ = a.bubble
                self.text(screen, text, (x, y - 35 * self.S), DARK, self.font)
                if thought:
                    self.text(screen, thought[:48], (x, y - 46 * self.S), WHITE, self.small, bg=DARK)
            if a.phase == "playing" and a.ev and a.timer > 1.5:
                self.round_detail(screen, to_screen, a)
        for i, c in enumerate(director.board):
            cx, cy = render.board_card_pos(i)
            self.card(screen, c, to_screen(cx + 4, cy + 6))
        if director.board or director.in_hand:
            self.text(screen, f"pot {director.pot}", to_screen(render.POKER_CENTER[0], render.POKER_CENTER[1] + 14),
                      GOLD, self.small, bg=DARK)
        if near:
            x, y = to_screen(near.x, near.y)
            screen.blit(self.prompt, (x + 6 * self.S, y - 24 * self.S))

    def card(self, screen, c, pos):
        rank, suit = c[:-1], c[-1]
        self.text(screen, rank + SUITS.get(suit, suit), pos, RED if suit in "hd" else DARK, self.cards_font)

    def round_detail(self, screen, to_screen, a):
        ev, (x, y) = a.ev, to_screen(a.x, a.y - 22)
        if ev["game"] == "roulette":
            n = ev["number"]
            color = GREEN if n == 0 else RED if n in RED_NUMBERS else DARK
            self.text(screen, n, (x, y), WHITE, self.big, bg=color)
        elif ev["game"] == "blackjack":
            self.text(screen, f"{' '.join(ev['player'])} vs {' '.join(ev['dealer'])}", (x, y), WHITE, self.small, bg=DARK)

    def hud(self, screen, paused, speed, follow, ticker, registry_ok):
        screen.blit(self.logo, (8, 8))
        status = f"{'PAUSED' if paused else 'speed'} x{speed:g}   following: {follow}"
        if not registry_ok:
            status += "   [stub brains: agents.registry missing]"
        self.text(screen, status, (8, 74), WHITE, self.small, center=False, bg=DARK)
        h = screen.get_height()
        for i, line in enumerate(ticker):
            self.text(screen, line, (8, h - 20 - 18 * (len(ticker) - 1 - i)), WHITE, self.small, center=False, bg=DARK)
        keys = "WASD move  E inspect  C scorecard  Tab follow  Space pause  +/- speed  Esc quit"
        self.text(screen, keys, (screen.get_width() - 8 - self.small.size(keys)[0], h - 20), GREY, self.small,
                  center=False, bg=DARK)

    def inspect(self, screen, a):
        p, w = a.p, 380
        r = pygame.Rect(screen.get_width() - w - 8, 8, w, 330)
        pygame.draw.rect(screen, DARK, r)
        pygame.draw.rect(screen, GOLD, r, 2)
        s = p.stats
        lines = [(f"{p.name}  ({p.key})", GOLD, self.big),
                 (p.design, WHITE, self.font),
                 (f"brain trained: {'yes' if p.trained else 'NO (fallback policy)'}", GREEN if p.trained else RED, self.font),
                 (f"bankroll {p.bankroll:.1f}   game: {p.game or 'away'}   status: {a.phase}", WHITE, self.font),
                 (f"rounds {s['rounds']}  net {s['net']:+.1f}  quits {s['quits']}  busts {s['busts']}", WHITE, self.font),
                 ("last decisions:", GREY, self.small)]
        for d in reversed(p.decisions):
            bet = f"{d['kind']} {d['bet']:g}" if d["kind"] != "quit" else "quit"
            line = f"{d['game'][:5]:5} {bet:9} {d['outcome']:5} {d['net']:+g}  {d['thought'][:30]}"
            lines.append((line, WHITE, self.small))
        y = r.y + 8
        for text, color, font in lines:
            self.text(screen, text, (r.x + 10, y), color, font, center=False)
            y += font.get_linesize() + 1

    # --- scorecard overlay (C) ----------------------------------------------------------------
    def scorecard(self, screen, game, page_no, rows):
        """Human vs agents for one game: effect bars on the left, session survival curve on the right."""
        r = pygame.Rect(8, 96, 640, 430)
        pygame.draw.rect(screen, DARK, r)
        pygame.draw.rect(screen, GOLD, r, 2)
        self.text(screen, f"SCORECARD  {game}  ({page_no}/4)", (r.x + 10, r.y + 6), GOLD, self.big, center=False)
        hint = "C next page   gold = human data, colors = agents this run"
        self.text(screen, hint, (r.right - 10 - self.small.size(hint)[0], r.y + 10), GREY, self.small, center=False)
        y, lh = r.y + 32, self.small.get_linesize()
        for row in rows:
            if row[0] == "bars":
                y = self.bar_block(screen, r.x + 10, y, lh, *row[1:]) + 6
            else:
                self.curve(screen, pygame.Rect(r.x + 345, r.y + 32, 285, 385), lh, *row[1:])

    def bar_block(self, screen, x, y, lh, title, entries, human, fmt, note):
        self.text(screen, title, (x, y), WHITE, self.small, center=False)
        y += lh
        if note:
            self.text(screen, note, (x + 8, y), GREY, self.small, center=False)
            y += lh
        vals = [abs(v) for _, v, _ in entries if v is not None] + ([abs(human)] if human is not None else [])
        scale, mid, half = max(vals, default=0) or 1, x + 135, 70
        for i, (name, v, n) in enumerate([("human", human, None)] + entries):
            color = GOLD if i == 0 else AGENT_COLORS[(i - 1) % len(AGENT_COLORS)]
            self.text(screen, name, (x + 8, y), color, self.small, center=False)
            pygame.draw.line(screen, GREY, (mid, y), (mid, y + lh - 3))
            if v is not None:
                w = round(half * v / scale)
                pygame.draw.rect(screen, color, (min(mid, mid + w), y + 2, abs(w) or 1, lh - 6))
            self.text(screen, "n/a" if v is None else fmt.format(v), (mid + half + 6, y), color if v is not None else GREY,
                      self.small, center=False)
            if n is not None:
                self.text(screen, f"n {n}", (mid + half + 62, y), GREY, self.small, center=False)
            y += lh
        return y

    def curve(self, screen, r, lh, title, series, human_pts, note):
        from .scorecard import SURV_K
        self.text(screen, title, (r.x, r.y), WHITE, self.small, center=False)
        plot = pygame.Rect(r.x + 26, r.y + lh + 6, r.w - 34, 170)
        pygame.draw.rect(screen, GREY, plot, 1)
        px = lambda k, s: (plot.x + (k - 1) * (plot.w - 1) / (SURV_K - 1), plot.bottom - 1 - s * (plot.h - 2))
        for s in (0, 0.5, 1):
            self.text(screen, f"{s:g}", (plot.x - 14, px(1, s)[1]), GREY, self.small)
        for k in (1, 10, 20, 30, 40):
            self.text(screen, k, (px(k, 0)[0], plot.bottom + 8), GREY, self.small)
        for i, (name, ys) in enumerate(series.items()):          # all agents, so colors match the bars
            if ys:
                pygame.draw.lines(screen, AGENT_COLORS[i % len(AGENT_COLORS)], False,
                                  [px(k + 1, s) for k, s in enumerate(ys)], 2)
        for k, s in human_pts:
            if 1 <= k <= SURV_K:
                pygame.draw.circle(screen, GOLD, [round(c) for c in px(k, s)], 4)
        y = plot.bottom + 20
        self.text(screen, "round k", (plot.centerx, y), GREY, self.small)
        y += lh
        for i, (name, ys) in enumerate(series.items()):
            self.text(screen, name if ys else f"{name} -", (r.x + (i % 3) * 90, y + (i // 3) * lh),
                      AGENT_COLORS[i % len(AGENT_COLORS)] if ys else GREY, self.small, center=False)
        y += 2 * lh + 4
        if not any(series.values()):
            self.text(screen, "no finished sessions yet", (r.x, y), GREY, self.small, center=False)
            y += lh
        if note:
            self.text(screen, ("gold dot = " if human_pts else "") + note, (r.x, y), GOLD if human_pts else GREY,
                      self.small, center=False)
