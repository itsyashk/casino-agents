"""Screen-space text and panels drawn after the world is scaled: name tags, bubble text, card ranks,
HUD, event ticker and the inspect panel.
"""
import pygame

from . import render
from .games.roulette import RED as RED_NUMBERS

WHITE, DARK, GOLD = (255, 255, 255), (24, 20, 37), (254, 231, 97)
RED, GREEN, GREY = (228, 59, 68), (99, 199, 77), (139, 155, 180)
SUITS = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}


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
        self.text(screen, "WASD move  E inspect  Tab follow  Space pause  +/- speed  Esc quit",
                  (screen.get_width() - 8 - 430, h - 20), GREY, self.small, center=False, bg=DARK)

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
