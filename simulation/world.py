"""The casino floor: tile map, where each piece of furniture sits, seat positions, collision and pathfinding.

Coordinates are in 16 px tiles, (x, y) with y going down. No pygame here: render.py draws what this describes.
"""
from collections import deque

W, H = 30, 20
DOOR = (3, 2)                 # floor tile in front of the exit door; agents appear and vanish here
PLAYER_START = (12, 9)

# (sprite, x, y) = sprite's top-left tile; block = footprint tiles nobody can walk on.
FURNITURE = [
    {"sprite": "exit_door", "x": 3, "y": 0, "block": None},
    {"sprite": "neon", "x": 13, "y": 1, "block": None},
    {"sprite": "carpet_rug", "x": 2, "y": 5, "block": None, "flat": True},
    {"sprite": "cashier_cage", "x": 25, "y": 2, "block": (25, 2, 3, 2)},
    {"sprite": "rope_barrier", "x": 25, "y": 5, "block": (25, 5, 2, 1)},
    {"sprite": "roulette_table", "x": 15, "y": 5, "block": (15, 5, 6, 3)},
    {"sprite": "blackjack_table", "x": 4, "y": 11, "block": (4, 11, 5, 3)},
    {"sprite": "poker_table", "x": 17, "y": 12, "block": (17, 12, 6, 4)},
    {"sprite": "dealer", "x": 17, "y": 3, "block": (17, 4, 1, 1)},
    {"sprite": "dealer", "x": 6, "y": 9, "block": (6, 10, 1, 1)},
] + [{"sprite": "plant", "x": x, "y": y - 1, "block": (x, y, 1, 1)}
     for x, y in [(1, 2), (12, 2), (22, 2), (28, 2), (1, 18), (28, 18), (13, 18)]]

SLOT_MACHINES = [(6, 2), (7, 2), (8, 2), (9, 2)]          # top-left tile of each 16x32 machine
FURNITURE += [{"sprite": "slot", "x": x, "y": y, "block": (x, y, 1, 2), "slot": i}
              for i, (x, y) in enumerate(SLOT_MACHINES)]

# Seats per game: (tile x, tile y, facing). Chairs are drawn under blackjack and poker seats.
SEATS = {
    "slots": [(x, 4, "up") for x, _ in SLOT_MACHINES],
    "roulette": [(x, 8, "up") for x in (15, 16, 17, 18)],
    "blackjack": [(x, 14, "up") for x in (4, 5, 6, 7, 8)],
    "poker": [(18, 11, "down"), (21, 11, "down"), (23, 13, "left"),
              (21, 16, "up"), (18, 16, "up"), (16, 13, "right")],
}
CHAIRS = ("blackjack", "poker")

# Floor zones, later ones win: (tile name, x, y, w, h).
FLOOR = [("carpet_c", 1, 2, W - 2, H - 3), ("carpet_a", 14, 3, 8, 7), ("carpet_b", 15, 10, 10, 8),
         ("carpet_b", 3, 9, 7, 7), ("wood_floor", 1, 2, 4, H - 3), ("wood_floor", 23, 2, 6, 5)]


def tile_name(x, y):
    """Which tile image goes at (x, y)."""
    if y == 0 or y == H - 1 or x in (0, W - 1):
        return "wall_top"
    if y == 1:
        return "wall_corner_l" if x == 1 else "wall_corner_r" if x == W - 2 else "wall_front"
    name = "carpet_c"
    for n, zx, zy, zw, zh in FLOOR:
        if zx <= x < zx + zw and zy <= y < zy + zh:
            name = n
    return name


def _blocked():
    b = {(x, y) for x in range(W) for y in range(H) if tile_name(x, y).startswith("wall")}
    for f in FURNITURE:
        if f["block"]:
            bx, by, bw, bh = f["block"]
            b |= {(x, y) for x in range(bx, bx + bw) for y in range(by, by + bh)}
    return b


BLOCKED = _blocked()


def walkable(x, y):
    return 0 <= x < W and 0 <= y < H and (x, y) not in BLOCKED


def path(start, goal):
    """Shortest 4-way tile path from start to goal (excluding start). [] if unreachable."""
    prev = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        if cur == goal:
            out = []
            while cur != start:
                out.append(cur)
                cur = prev[cur]
            return out[::-1]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (cur[0] + dx, cur[1] + dy)
            if nxt not in prev and walkable(*nxt):
                prev[nxt] = cur
                q.append(nxt)
    return []
