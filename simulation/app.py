"""Window mode: opens the casino, handles input and runs the frame loop.

Controls: WASD move the Pit Boss, E inspect the nearest agent, C cycle the scorecard overlay
(slots -> roulette -> blackjack -> poker -> off), Tab cycle follow-cam, Space pause, +/- sim speed, Esc quit.
"""
from collections import deque
from pathlib import Path

import pygame

from . import world
from .assets import Art
from .casino import Casino
from .director import Director
from .entities import Agent, Player
from .render import Renderer
from .scorecard import GAMES, Scorecard
from .ui import UI

SCALE = 3
SCREEN = (960, 624)
SPEEDS = [0.25, 0.5, 1, 2, 4, 8]
INSPECT_RANGE = 28          # px (world) between the Pit Boss and an agent for E to work


def describe(e, names):
    """One ticker line for an event, or None to skip it."""
    n, t = names.get(e.get("agent"), ""), e["type"]
    if t == "enter":
        return f"{n} sits down at {e['game']} with {e['bankroll']:.0f}"
    if t == "leave":
        return f"{n} leaves {e['game']} ({e['reason']}) with {e['bankroll']:.0f}"
    if t == "round" and e["kind"] == "bet":
        return f"{n} {e['game']}: bet {e['bet']:g} -> {e['outcome']} ({e['net']:+g})"
    if t == "round" and e["kind"] == "hand" and e["net"]:
        return f"{n} poker hand: {e['net']:+g}"
    return None


def nearest(agents, player):
    best = min((a for a in agents if a.visible), default=None,
               key=lambda a: abs(a.x - player.x) + abs(a.y - player.y))
    if best and abs(best.x - player.x) + abs(best.y - player.y) <= INSPECT_RANGE:
        return best
    return None


def run(seed=0, frames=0, speed=1.0, scorecard=None):
    """scorecard: game name to start with the scorecard overlay open on that page (None = closed)."""
    pygame.init()
    screen = pygame.display.set_mode(SCREEN)
    pygame.display.set_caption("CasinoAgents")
    ticker, names = deque(maxlen=5), {}

    def on_event(e):
        line = describe(e, names)
        if line:
            ticker.append(line)
        card.add(e)                 # bound below; Casino() emits nothing while it is constructed

    casino = Casino(seed, on_event)
    names.update({p.key: p.name for p in casino.patrons})
    card = Scorecard(names, casino.return_time)
    page = GAMES.index(scorecard) if scorecard else None
    art = Art()
    agents = [Agent(p, art.char(p.sprite)) for p in casino.patrons]
    player = Player(art.char("char_player.png"), world.PLAYER_START)
    director, renderer, ui = Director(casino, agents), Renderer(art), UI(art, SCALE)
    view = (SCREEN[0] // SCALE, SCREEN[1] // SCALE)
    clock = pygame.time.Clock()
    speed = min(SPEEDS, key=lambda s: abs(s - speed))
    paused, follow, inspect, clock_t, n, running = False, None, None, 0.0, 0, True

    while running:
        dt = min(clock.tick(60) / 1000, 0.1)
        clock_t += dt
        near = nearest(agents, player)
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    speed = SPEEDS[min(SPEEDS.index(speed) + 1, len(SPEEDS) - 1)]
                elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    speed = SPEEDS[max(SPEEDS.index(speed) - 1, 0)]
                elif e.key == pygame.K_TAB:
                    shown = [a for a in agents if a.visible]
                    i = shown.index(follow) + 1 if follow in shown else 0
                    follow = shown[i] if i < len(shown) else None
                elif e.key == pygame.K_e:
                    inspect = None if inspect else near
                elif e.key == pygame.K_c:
                    page = 0 if page is None else page + 1 if page + 1 < len(GAMES) else None

        keys = pygame.key.get_pressed()
        dx, dy = keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w]
        player.move(dx, 0 if dx else dy, dt)              # 4 directions: horizontal wins
        if not paused:
            director.update(dt * speed)
        if follow and not follow.visible:
            follow = None

        target = follow or player
        cam_x = int(max(0, min(target.x - view[0] / 2, world.W * 16 - view[0])))
        cam_y = int(max(0, min(target.y - view[1] / 2, world.H * 16 - view[1])))
        surf = renderer.draw(agents, player, director, clock_t)
        screen.blit(pygame.transform.scale(surf.subsurface((cam_x, cam_y, *view)), SCREEN), (0, 0))
        to_screen = lambda x, y: ((x - cam_x) * SCALE, (y - cam_y) * SCALE)
        ui.world_overlay(screen, to_screen, agents, director, near)
        ui.hud(screen, paused, speed, follow.p.name if follow else "Pit Boss", ticker, casino.registry_ok)
        if page is not None:
            ui.scorecard(screen, GAMES[page], page + 1, card.page(GAMES[page]))
        if inspect:
            ui.inspect(screen, inspect)
        pygame.display.flip()

        n += 1
        if frames and n >= frames:
            out = Path("outputs/sim")
            out.mkdir(parents=True, exist_ok=True)
            pygame.image.save(screen, str(out / ("overlay.png" if page is not None else "last_frame.png")))
            running = False

    director.pool.shutdown(wait=False, cancel_futures=True)
    pygame.quit()
