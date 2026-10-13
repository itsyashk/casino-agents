"""Draws the world at 1x onto a surface: floor, furniture, game animations, characters, bubbles, icons, bars.

Text is not drawn here (it would blur when scaled); ui.py draws text on the scaled screen.
"""
import math

import pygame

from . import world
from .patron import START_BANKROLL

SLOT_STATE = {"W": "slot_win", "NMA": "slot_near_miss", "NMB": "slot_near_miss", "L": "slot_loss"}
DRONES = ["drone_dice", "drone_heart", "drone_memory", "drone_risk"]
POKER = next(f for f in world.FURNITURE if f["sprite"] == "poker_table")
POKER_CENTER = (POKER["x"] * 16 + 48, POKER["y"] * 16 + 32)


class Renderer:
    def __init__(self, art):
        self.art = art
        self.floor = pygame.Surface((world.W * 16, world.H * 16))
        for x in range(world.W):
            for y in range(world.H):
                self.floor.blit(art.img[world.tile_name(x, y)], (x * 16, y * 16))
        self.surface = pygame.Surface(self.floor.get_size())

    def draw(self, agents, player, director, clock):
        img, s = self.art.img, self.surface
        s.blit(self.floor, (0, 0))
        items = []          # (sort y, image, (x, y)) drawn back to front

        door_open = any(a.visible and abs(a.x - (world.DOOR[0] * 16 + 8)) + abs(a.y - (world.DOOR[1] * 16 + 8)) < 24
                        for a in agents)
        roulette_spin = any(a.p.game == "roulette" and a.phase == "playing" and a.timer < 1.5 for a in agents)
        for f in world.FURNITURE:
            name = f["sprite"]
            if name == "exit_door":
                name = "exit_door_open" if door_open else "exit_door_closed"
            elif name == "neon":
                name = "neon_casino_off" if (clock * 3) % 7 < 0.3 else "neon_casino_on"
            elif name == "dealer":
                name = f"dealer_idle_{int(clock) % 2}"
            elif name == "roulette_table":
                name = f"roulette_spin_{int(clock * 12) % 4}" if roulette_spin else "roulette_stopped"
            elif name == "slot":
                name = self.slot_image(f["slot"], agents, clock)
            pic = img[name]
            pos = (f["x"] * 16, f["y"] * 16)
            if f.get("flat"):
                s.blit(pic, pos)
            else:
                items.append((pos[1] + pic.get_height() - 0.5, pic, pos))

        for game in world.CHAIRS:
            for x, y, facing in world.SEATS[game]:
                pic = img["casino_chair_" + {"down": "front", "up": "back"}.get(facing, "side")]
                if facing == "left":
                    pic = pygame.transform.flip(pic, True, False)
                items.append((y * 16 + 16 + (0.5 if facing == "up" else -0.4), pic, (x * 16, y * 16)))

        for a in [a for a in agents if a.visible] + [player]:
            items.append((a.y + 8, a.frame(), (round(a.x) - 8, round(a.y) - 24)))

        for _, pic, pos in sorted(items, key=lambda i: i[0]):
            s.blit(pic, pos)

        self.draw_cards(director)
        for a in agents:
            if a.visible:
                self.draw_overlay(a, director, clock)
        return s

    def slot_image(self, i, agents, clock):
        for a in agents:
            if a.p.game == "slots" and a.p.seat == i and a.phase == "playing" and a.ev:
                if a.timer < 0.5:
                    return "slot_idle"
                if a.timer < 1.5:
                    return f"slot_spin_{int(clock * 12) % 3}"
                return SLOT_STATE[a.ev["outcome"]]
        return "slot_idle"

    def draw_cards(self, d):
        """Poker board and face-down hole cards; card ranks are drawn by ui.py."""
        img, s = self.art.img, self.surface
        for a in d.in_hand:
            if a.p.key not in d.folded and a.visible:
                x, y, _ = world.SEATS["poker"][a.p.seat]
                sx, sy = x * 16 + 8, y * 16 + 8
                cx, cy = sx + (POKER_CENTER[0] - sx) * 0.35, sy + (POKER_CENTER[1] - sy) * 0.5
                s.blit(img["card_back"], (cx - 7, cy - 6))
                s.blit(img["card_back"], (cx - 1, cy - 6))
        for i, _ in enumerate(d.board):
            s.blit(img["card_face_blank"], board_card_pos(i))

    def draw_overlay(self, a, d, clock):
        img, s = self.art.img, self.surface
        x, y = round(a.x), round(a.y)
        s.blit(img["bankroll_bar"], (x - 16, y - 25))
        frac = max(0.0, min(1.0, a.p.bankroll / (2 * START_BANKROLL)))
        color = (99, 199, 77) if a.p.bankroll >= START_BANKROLL else (254, 174, 52) if frac > 0.15 else (228, 59, 68)
        pygame.draw.rect(s, color, (x - 15, y - 24, round(30 * frac), 2))
        thinking = a.phase == "thinking" and a.timer > 0.1 or (a.phase == "poker" and d.poker_job not in (None, "replay"))
        if thinking:
            s.blit(img["bubble_thinking"], (x - 8, y - 42))
            if a.p.key == "llm_deliberate":                 # advisor drones orbit while Delia deliberates
                for k, name in enumerate(DRONES):
                    ang = clock * 2 + k * math.pi / 2
                    s.blit(img[name], (x - 4 + round(14 * math.cos(ang)), y - 20 + round(6 * math.sin(ang))))
        elif a.bubble:
            s.blit(img["bubble_bet"], (x - 16, y - 42))
        if a.icon:
            s.blit(img[a.icon[0]], (x + 17, y - 28))


def board_card_pos(i):
    return POKER_CENTER[0] - 22 + i * 9, POKER_CENTER[1] - 6
