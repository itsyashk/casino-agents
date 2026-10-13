"""Characters on screen: Walker (position, path, animation frame), Agent (a patron's avatar) and the Pit Boss player.

Sheet columns: 0-2 walk, 3-4 place bet, 5-6 look. Reaction sheet: 0-1 win, 2-3 loss, 4 leave, 5 broke.
"""
from . import world

WALK_SPEED = 40          # px per sim second
PLAYER_SPEED = 60        # px per real second
REACT = {"win": (0, 1), "loss": (2, 3), "leave": (4,), "broke": (5,)}


def center(tile):
    return tile[0] * 16 + 8, tile[1] * 16 + 8


class Walker:
    def __init__(self, frames, tile):
        self.frames = frames
        self.x, self.y = center(tile)
        self.facing, self.anim, self.t = "down", "idle", 0.0
        self.path = []

    @property
    def tile(self):
        return int(self.x // 16), int(self.y // 16)

    def go(self, goal):
        self.path = world.path(self.tile, goal)

    def update(self, dt):
        self.t += dt
        if not self.path:
            if self.anim == "walk":
                self.anim = "idle"
            return
        self.anim = "walk"
        tx, ty = center(self.path[0])
        dx, dy = tx - self.x, ty - self.y
        step = WALK_SPEED * dt
        if abs(dx) + abs(dy) <= step:
            self.x, self.y = tx, ty
            self.path.pop(0)
        else:
            self.x += max(-step, min(step, dx))
            self.y += max(-step, min(step, dy))
        if dx or dy:
            self.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")

    def frame(self):
        f, k = self.frames, int(self.t * 6)
        if self.anim in REACT:
            cols = REACT[self.anim]
            return f["react"][cols[k % len(cols)]]
        col = {"walk": (1, 0, 2, 0), "bet": (3, 4), "look": (5, 6), "idle": (0,)}[self.anim]
        return f[self.facing][col[k % len(col)]]


class Agent(Walker):
    """A patron's avatar. The director sets phase/timers; render and ui read bubble/icon/stage."""

    def __init__(self, patron, frames):
        super().__init__(frames, world.DOOR)
        self.p = patron
        self.visible = False
        self.phase, self.timer = "away", 0.0
        self.job, self.ev = None, None
        self.bubble = None        # (text, thought, seconds left)
        self.icon = None          # (ui image name, seconds left)
        self.hold = 0.0           # seconds left on a reaction pose

    def say(self, text, thought="", secs=2.0):
        self.bubble = (text, thought or "", secs)

    def show_icon(self, name, secs=2.0):
        self.icon = (name, secs)

    def react(self, pose, secs=1.0):
        self.anim, self.hold = pose, secs

    def update(self, dt):
        if self.bubble:
            self.bubble = self.bubble[:2] + (self.bubble[2] - dt,) if self.bubble[2] > dt else None
        if self.icon:
            self.icon = (self.icon[0], self.icon[1] - dt) if self.icon[1] > dt else None
        if self.hold > 0:
            self.hold -= dt
            self.t += dt
            if self.hold <= 0:
                self.anim = "idle"
            return
        super().update(dt)


class Player(Walker):
    """The Pit Boss: WASD movement with collision against walls and furniture."""

    def move(self, dx, dy, dt):
        if not (dx or dy):
            self.anim = "idle"
            return
        self.t += dt
        self.anim = "walk"
        self.facing = ("right" if dx > 0 else "left") if dx else ("down" if dy > 0 else "up")
        for ax, ay in ((dx, 0), (0, dy)):
            nx, ny = self.x + ax * PLAYER_SPEED * dt, self.y + ay * PLAYER_SPEED * dt
            corners = [(nx + ox, ny + oy) for ox in (-5, 5) for oy in (0, 7)]   # feet box
            if all(world.walkable(int(cx // 16), int(cy // 16)) for cx, cy in corners):
                self.x, self.y = nx, ny
