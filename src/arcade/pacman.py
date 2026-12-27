"""Pac-Man style maze chase with four ghosts and power pellets."""

import math
import random
from collections import deque
from dataclasses import dataclass

import pygame as pg

from .common import DIM, GOLD, WHITE, Game, circle, line, rect, text

T = 14
COLS, ROWS = 28, 31
OX, OY = (880 - COLS * T) // 2, (440 - ROWS * T) // 2
PAC_SPEED = 86
DIR_LIST = [(1, 0), (-1, 0), (0, 1), (0, -1)]
KEY_DIRS = {
    pg.K_UP: (0, -1),
    pg.K_w: (0, -1),
    pg.K_DOWN: (0, 1),
    pg.K_s: (0, 1),
    pg.K_LEFT: (-1, 0),
    pg.K_a: (-1, 0),
    pg.K_RIGHT: (1, 0),
    pg.K_d: (1, 0),
}

# A hand-built, left/right symmetric maze. The two halves are joined below.
HALF_MAZE = (
    "##############",
    "#.............",
    "#.##.####.###.",
    "#o##.####.###.",
    "#.##.####.###.",
    "#.............",
    "#.##.##.##.##.",
    "#....##.##....",
    "#.............",
    "###.##.##.##.#",
    "###.##.##.##.#",
    "###...........",
    "###.##.######-",
    "###.##.##.#   ",
    "......##..#   ",
    "###.##.##.####",
    "###.##.##.#...",
    "###...........",
    "###.##.##.##.#",
    "###...........",
    "#.............",
    "#.##.####.###.",
    "#.##.####.###.",
    "#o........... ",
    "#.##.##.##.##.",
    "#.##.##.##.##.",
    "#....##.##....",
    "#.##.####.###.",
    "#.##.####.###.",
    "#.............",
    "##############",
)
MAZE = tuple(row + row[::-1] for row in HALF_MAZE)
FRUIT_TILE = (13, 20)
EXIT_TILE = (13, 11)
HOUSE_TILE = (13, 13)
FRUITS = (
    ("CHERRY", 100, (255, 70, 80)),
    ("STRAWBERRY", 300, (255, 100, 145)),
    ("ORANGE", 500, (255, 170, 65)),
)
FRUIT_THRESHOLDS = (70, 170, 270)
MODES = (
    (7, "scatter"),
    (20, "chase"),
    (7, "scatter"),
    (20, "chase"),
    (5, "scatter"),
    (20, "chase"),
    (5, "scatter"),
    (99999, "chase"),
)


@dataclass
class Mover:
    col: int
    row: int
    dx: int
    dy: int
    progress: float = 0.0
    moving: bool = True


@dataclass
class Ghost(Mover):
    index: int = 0
    color: tuple = (255, 64, 64)
    corner: tuple = (26, 1)
    state: str = "normal"
    house_timer: float = 0.0
    reverse_now: bool = False


class Pacman(Game):
    name = "PAC-MAN"
    color = GOLD
    goal = "Clear the maze. Power pellets make ghosts edible."
    controls = "Arrows / WASD   Move"

    def __init__(self):
        self.maze = MAZE
        self.walls = {(c, r) for r in range(ROWS) for c in range(COLS) if MAZE[r][c] == "#"}
        self.doors = {(c, r) for r in range(ROWS) for c in range(COLS) if MAZE[r][c] == "-"}
        self.pellets = {
            (c, r): MAZE[r][c]
            for r in range(ROWS)
            for c in range(COLS)
            if MAZE[r][c] in ".o"
        }
        self.wall_surface = self._build_walls()
        self.rng = random.Random()
        self.best = 0
        self.score = 0
        self.result = ""
        self.lives = 3
        self.popups = []
        self.anim_time = 0.0
        self.fruit_active = None
        self.fruit_timer = 0.0
        self.next_fruit = 0
        self.eaten = 0
        self.extra_life_awarded = False
        self._reset_round(initial=True)

    @staticmethod
    def _build_walls():
        size = (COLS * T, ROWS * T)
        surf = pg.Surface(size, pg.SRCALPHA)
        blue, glow = (47, 86, 255), (93, 137, 255)

        def is_wall(c, r):
            return 0 <= r < ROWS and 0 <= c < COLS and MAZE[r][c] == "#"

        for c, r in (
            (c, r)
            for r in range(ROWS)
            for c in range(COLS)
            if MAZE[r][c] == "#"
        ):
            x, y = c * T, r * T
            edges = []
            if not is_wall(c, r - 1):
                edges.append(((x, y + 1), (x + T, y + 1)))
            if not is_wall(c, r + 1):
                edges.append(((x, y + T - 1), (x + T, y + T - 1)))
            if not is_wall(c - 1, r):
                edges.append(((x + 1, y), (x + 1, y + T)))
            if not is_wall(c + 1, r):
                edges.append(((x + T - 1, y), (x + T - 1, y + T)))
            for a, b in edges:
                line(surf, blue, a, b, 2)
            # thin inner highlight gives the walls a neon-tube look
            for px, py in ((x + 1, y + 1), (x + T - 1, y + 1), (x + 1, y + T - 1), (x + T - 1, y + T - 1)):
                if any(px in (a[0], b[0]) and py in (a[1], b[1]) for a, b in edges):
                    surf.set_at((px, py), glow)
        for c, r in (
            (c, r)
            for r in range(ROWS)
            for c in range(COLS)
            if MAZE[r][c] == "-"
        ):
            line(surf, "#ffb8de", (c * T + 1, r * T + T // 2), ((c + 1) * T - 1, r * T + T // 2), 3)
        return surf

    def _reset_round(self, initial=False):
        if initial:
            self.lives = 3
            self.score = 0
            self.next_fruit = 0
            self.fruit_active = None
            self.fruit_timer = 0.0
            self.eaten = 0
            self.extra_life_awarded = False
            self.popups.clear()
        self.pac = Mover(13, 23, -1, 0, 0.0, True)
        self.desired = (-1, 0)
        self.ghosts = [
            Ghost(13, 11, -1, 0, 0.0, True, 0, (255, 64, 64), (26, 1), "normal", 0.0),
            Ghost(13, 13, 0, -1, 0.0, True, 1, (255, 155, 209), (1, 1), "house", 1.0),
            Ghost(11, 13, 0, 1, 0.0, True, 2, (62, 226, 255), (26, 29), "house", 3.6),
            Ghost(16, 13, 0, -1, 0.0, True, 3, (255, 176, 78), (1, 29), "house", 6.4),
        ]
        self.ready = 1.25
        self.frightened = 0.0
        self.chain = 0
        self.mode_index = 0
        self.mode = "scatter"
        self.mode_timer = MODES[0][0]
        self.result = ""

    def key(self, k):
        if k in KEY_DIRS:
            self.desired = KEY_DIRS[k]

    @staticmethod
    def _next(col, row, dx, dy):
        return (col + dx) % COLS, row + dy

    def _can_go(self, col, row, dx, dy, ghost=False, allow_door=False):
        nc, nr = self._next(col, row, dx, dy)
        if not 0 <= nr < ROWS:
            return False
        ch = self.maze[nr][nc]
        if ch == "#":
            return False
        return not (ch == "-" and not (ghost and allow_door))

    def _reverse(self, m):
        if m.progress > 0:
            nc, nr = self._next(m.col, m.row, m.dx, m.dy)
            m.col, m.row = nc, nr
            m.progress = 1.0 - m.progress
        m.dx, m.dy = -m.dx, -m.dy

    def _path_dir(self, start, target, allow_door, banned=None):
        """Return the first direction of a BFS path; works for unreachable targets."""
        sx, sy = start
        options = [
            d
            for d in DIR_LIST
            if self._can_go(sx, sy, *d, ghost=True, allow_door=allow_door)
        ]
        if banned is not None:
            filtered = [d for d in options if d != banned]
            if filtered:
                options = filtered
        queue = deque()
        parent = {}
        first = {}
        for d in options:
            nc, nr = self._next(sx, sy, *d)
            parent[(nc, nr)] = None
            first[(nc, nr)] = d
            queue.append((nc, nr))
        best = None
        best_dist = 10**9
        while queue:
            cur = queue.popleft()
            if cur == target:
                return first[cur]
            dist = abs(cur[0] - target[0]) + abs(cur[1] - target[1])
            if dist < best_dist:
                best_dist, best = dist, cur
            for d in DIR_LIST:
                if not self._can_go(cur[0], cur[1], *d, ghost=True, allow_door=allow_door):
                    continue
                nxt = self._next(cur[0], cur[1], *d)
                if nxt in first:
                    continue
                first[nxt] = first[cur]
                parent[nxt] = cur
                queue.append(nxt)
        return first.get(best) if best is not None else None

    def _ghost_target(self, g):
        if self.mode == "scatter":
            return g.corner
        p = self.pac
        if g.index == 0:
            return (p.col, p.row)
        if g.index == 1:
            return (p.col + p.dx * 4, p.row + p.dy * 4)
        if g.index == 2:
            ahead = (p.col + p.dx * 2, p.row + p.dy * 2)
            red = self.ghosts[0]
            return (ahead[0] * 2 - red.col, ahead[1] * 2 - red.row)
        if math.hypot(p.col - g.col, p.row - g.row) > 8:
            return (p.col, p.row)
        return g.corner

    def _choose_dir(self, g):
        target = self._ghost_target(g)
        d = self._path_dir(
            (g.col, g.row), target, allow_door=False, banned=(-g.dx, -g.dy)
        )
        if d is None:
            d = self._path_dir((g.col, g.row), target, allow_door=False)
        if d is not None:
            g.dx, g.dy = d
        else:
            g.moving = False

    def _ghost_arrive(self, g):
        if g.state == "exiting":
            if (g.col, g.row) == EXIT_TILE:
                g.state = "frightened" if self.frightened > 0 else "normal"
                self._choose_dir(g)
            else:
                d = self._path_dir(
                    (g.col, g.row),
                    EXIT_TILE,
                    allow_door=True,
                    banned=(-g.dx, -g.dy),
                )
                if d:
                    g.dx, g.dy = d
        elif g.state == "eaten":
            if (g.col, g.row) == HOUSE_TILE:
                g.state = "house"
                g.house_timer = 0.9
                g.progress = 0
            else:
                d = self._path_dir(
                    (g.col, g.row),
                    HOUSE_TILE,
                    allow_door=True,
                    banned=(-g.dx, -g.dy),
                )
                if d:
                    g.dx, g.dy = d
        elif g.state == "frightened":
            back = (-g.dx, -g.dy)
            options = [
                d
                for d in DIR_LIST
                if d != back
                and self._can_go(g.col, g.row, *d, ghost=True, allow_door=False)
            ]
            if not options:
                options = [
                    back
                    if self._can_go(g.col, g.row, *back, ghost=True, allow_door=False)
                    else DIR_LIST[0]
                ]
            g.dx, g.dy = self.rng.choice(options)
        else:
            self._choose_dir(g)

    def _add_score(self, points):
        self.score += points
        self.best = max(self.best, self.score)
        if not self.extra_life_awarded and self.score >= 10000:
            self.extra_life_awarded = True
            self.lives += 1
            px, py = self._screen_pos(self.pac)
            self.popups.append(["EXTRA LIFE", px, py - 20, 1.5, GOLD])

    def _eat_here(self):
        ch = self.pellets.pop((self.pac.col, self.pac.row), None)
        if ch == ".":
            self.eaten += 1
            self._add_score(10)
        elif ch == "o":
            self.eaten += 1
            self._add_score(50)
            self.frightened = 7.0
            self.chain = 0
            for g in self.ghosts:
                if g.state == "normal":
                    g.state = "frightened"
                    g.reverse_now = True
        while (
            self.next_fruit < len(FRUITS)
            and self.fruit_active is None
            and self.eaten >= FRUIT_THRESHOLDS[self.next_fruit]
        ):
            self.fruit_active = self.next_fruit
            self.fruit_timer = 9.0
            self.next_fruit += 1
        if not self.pellets:
            self.result = "MAZE CLEARED"

    def _update_pac(self, dt):
        p = self.pac
        # Instant reversal is comfortable and matches the arcade feel.
        if p.moving and self.desired == (-p.dx, -p.dy):
            self._reverse(p)
        if not p.moving:
            if self._can_go(p.col, p.row, *self.desired):
                p.dx, p.dy = self.desired
                p.moving = True
                p.progress = 0.0
            return
        p.progress += PAC_SPEED * dt / T
        while p.progress >= 1:
            p.progress -= 1.0
            p.col, p.row = self._next(p.col, p.row, p.dx, p.dy)
            self._eat_here()
            if self.result:
                return
            if self._can_go(p.col, p.row, *self.desired):
                p.dx, p.dy = self.desired
            elif not self._can_go(p.col, p.row, p.dx, p.dy):
                p.moving = False
                p.progress = 0.0
                break
        # collect a fruit
        if self.fruit_active is not None and (p.col, p.row) == FRUIT_TILE:
            _name, points, color = FRUITS[self.fruit_active]
            self._add_score(points)
            self.popups.append([f"+{points}", OX + (p.col + 0.5) * T, OY + (p.row - 1) * T, 1.1, color])
            self.fruit_active = None
            self.fruit_timer = 0.0

    def _update_ghosts(self, dt):
        for g in self.ghosts:
            if g.state == "house":
                g.house_timer -= dt
                if g.house_timer <= 0:
                    g.state = "exiting"
                    d = self._path_dir(
                        (g.col, g.row),
                        EXIT_TILE,
                        allow_door=True,
                        banned=(-g.dx, -g.dy),
                    )
                    if d:
                        g.dx, g.dy = d
                    g.progress = 0.0
                continue
            if g.reverse_now:
                g.reverse_now = False
                self._reverse(g)
            if g.state == "exiting":
                speed = 112
            elif g.state == "eaten":
                speed = 195
            elif g.state == "frightened":
                speed = 54
            else:
                speed = 69
            g.progress += speed * dt / T
            while g.progress >= 1 and g.moving:
                g.progress -= 1.0
                g.col, g.row = self._next(g.col, g.row, g.dx, g.dy)
                self._ghost_arrive(g)
                if g.state == "house":
                    g.progress = 0.0
                    break

    @staticmethod
    def _screen_pos(m):
        return (OX + (m.col + m.dx * m.progress + 0.5) * T, OY + (m.row + m.dy * m.progress + 0.5) * T)

    def update(self, dt, keys):
        self.anim_time += dt
        for k, d in KEY_DIRS.items():
            if keys[k]:
                self.desired = d
        for p in self.popups[:]:
            p[3] -= dt
            p[1] += 0.0
            p[2] -= 14 * dt
            if p[3] <= 0:
                self.popups.remove(p)
        if self.result:
            return
        if self.ready > 0:
            self.ready -= dt
            return
        if self.frightened > 0:
            self.frightened -= dt
            if self.frightened <= 0:
                self.frightened = 0.0
                for g in self.ghosts:
                    if g.state == "frightened":
                        g.state = "normal"
        else:
            self.mode_timer -= dt
            if self.mode_timer <= 0:
                self.mode_index = min(self.mode_index + 1, len(MODES) - 1)
                self.mode_timer, self.mode = MODES[self.mode_index]
        if self.fruit_active is not None:
            self.fruit_timer -= dt
            if self.fruit_timer <= 0:
                self.fruit_active = None

        self._update_pac(dt)
        if self.result:
            return
        self._update_ghosts(dt)

        px, py = self._screen_pos(self.pac)
        for g in self.ghosts:
            if g.state not in ("normal", "frightened"):
                continue
            gx, gy = self._screen_pos(g)
            if math.hypot(px - gx, py - gy) > 10:
                continue
            if g.state == "frightened":
                points = 200 * (2**self.chain)
                self.chain = min(self.chain + 1, 3)
                self._add_score(points)
                g.state = "eaten"
                self.popups.append([str(points), gx, gy, 1.15, WHITE])
            else:
                self.lives -= 1
                if self.lives <= 0:
                    self.result = "GAME OVER"
                else:
                    self._reset_round()
                return
            break

    def _draw_pac(self, s, cx, cy, radius, direction, mouth_phase=None):
        dx, dy = direction
        angle = math.atan2(-dy, dx)
        if mouth_phase is None:
            m = 0.10 * math.pi
        else:
            m = (0.04 + 0.30 * abs(math.sin(mouth_phase))) * math.pi
        pts = [(cx, cy)]
        for i in range(25):
            a = angle + m + (2 * math.pi - 2 * m) * i / 24
            pts.append((cx + math.cos(a) * radius, cy - math.sin(a) * radius))
        pg.draw.polygon(s, (255, 224, 52), pts)
        ex, ey = cx + dx * radius * 0.30 - dy * radius * 0.28, cy + dy * radius * 0.30 + dx * radius * 0.28
        circle(s, (92, 60, 15), (ex, ey), max(1, radius * 0.13))

    def _draw_ghost(self, s, cx, cy, g):
        r = 7.3
        if g.state == "eaten":
            self._ghost_eyes(s, cx, cy, g)
            return
        if g.state == "frightened":
            flash = self.frightened < 2.0 and int(self.frightened * 8) % 2 == 0
            body = (235, 240, 255) if flash else (38, 76, 235)
            face = (230, 60, 60) if flash else (245, 235, 255)
        else:
            body, face = g.color, WHITE
        pts = [
            (cx - r, cy + r - 1),
            (cx - r, cy - 1),
            (cx - r + 2, cy - 5),
            (cx - 2, cy - r),
            (cx + 2, cy - r),
            (cx + r - 2, cy - 5),
            (cx + r, cy - 1),
            (cx + r, cy + r - 1),
            (cx + r * 0.58, cy + r - 4),
            (cx + r * 0.22, cy + r - 1),
            (cx - r * 0.22, cy + r - 1),
            (cx - r * 0.58, cy + r - 4),
        ]
        pg.draw.polygon(s, body, pts)
        if g.state == "frightened":
            for ex in (-2.8, 2.8):
                circle(s, face, (cx + ex, cy - 2), 1.7)
            pts_mouth = [(cx - 4 + i * 1.6, cy + 3 + (1 if i % 2 else -1)) for i in range(6)]
            pg.draw.lines(s, face, False, pts_mouth, 1)
        else:
            self._ghost_eyes(s, cx, cy, g, face)

    @staticmethod
    def _ghost_eyes(s, cx, cy, g, face=WHITE):
        for ex in (-2.8, 2.8):
            pg.draw.ellipse(s, face, pg.Rect(cx + ex - 2.2, cy - 4.4, 4.4, 5.4))
            px = cx + ex + g.dx * 1.15
            py = cy - 1.7 + g.dy * 1.35
            circle(s, (28, 40, 190), (px, py), 1.35)

    def _draw_fruit(self, s, x, y, index, size=1.0):
        color = FRUITS[index][2]
        # tiny pixel fruit: two round lobes, stems, and a leaf
        r = int(5 * size)
        circle(s, color, (x - 4 * size, y + 1 * size), r)
        circle(s, color, (x + 4 * size, y + 1 * size), r)
        circle(s, (255, 180, 190), (x - 5 * size, y - 1 * size), max(1, r // 3))
        line(s, (90, 210, 95), (x - 3 * size, y - 3 * size), (x, y - 9 * size), 2)
        line(s, (90, 210, 95), (x + 3 * size, y - 3 * size), (x, y - 9 * size), 2)
        pg.draw.ellipse(s, (90, 210, 95), pg.Rect(x + 1, y - 10 * size, 7 * size, 4 * size))

    def draw(self, s):
        s.fill((4, 6, 18))
        # subtle side panels
        rect(s, (10, 14, 36), (18, 18, 206, 404), border_radius=12)
        rect(s, (10, 14, 36), (656, 18, 206, 404), border_radius=12)
        pg.draw.rect(s, (32, 46, 110), (18, 18, 206, 404), 1, border_radius=12)
        pg.draw.rect(s, (32, 46, 110), (656, 18, 206, 404), 1, border_radius=12)

        # Left HUD
        text(s, "1UP", 121, 38, 26, WHITE, True)
        text(s, f"{self.score:05d}", 121, 70, 46, WHITE, True)
        text(s, "HIGH SCORE", 121, 122, 23, DIM, True)
        text(s, f"{max(self.best, self.score):05d}", 121, 151, 39, GOLD, True)
        text(s, "LIVES", 121, 214, 23, DIM, True)
        for i in range(max(0, self.lives - 1)):
            self._draw_pac(s, 86 + i * 34, 250, 10, (1, 0), 0.7)
        text(s, "LEVEL 01", 121, 312, 27, (90, 190, 255), True)
        text(s, "READY!" if self.ready > 0 else "RUN!", 121, 350, 25, GOLD if self.ready > 0 else DIM, True)

        # Right HUD
        text(s, "FRUIT BONUS", 759, 39, 23, DIM, True)
        for i, (name, points, color) in enumerate(FRUITS):
            y = 86 + i * 42
            active = self.next_fruit == i or self.fruit_active == i
            c = color if active else (80, 92, 128)
            self._draw_fruit(s, 704, y + 6, i, 0.85)
            text(s, name, 722, y - 7, 21, c)
            text(s, str(points), 830, y - 8, 21, c if active else DIM)
        text(s, "POWER PELLET", 759, 238, 22, DIM, True)
        pulse = 1.0 + 0.25 * math.sin(self.anim_time * 6)
        circle(s, (255, 240, 180), (704, 276), int(5 * pulse))
        text(s, "50 PTS", 724, 264, 22, WHITE)
        text(s, "ARROWS / WASD", 759, 328, 21, WHITE, True)
        text(s, "MOVE", 759, 350, 21, DIM, True)

        # Maze, pellets, fruit, actors
        s.blit(self.wall_surface, (OX, OY))
        for (c, r), ch in self.pellets.items():
            cx, cy = OX + c * T + T // 2, OY + r * T + T // 2
            if ch == "o":
                rad = int(3.6 + 1.2 * math.sin(self.anim_time * 7))
                circle(s, (255, 238, 168), (cx, cy), max(2, rad))
            else:
                circle(s, (255, 203, 150), (cx, cy), 1.8)
        if self.fruit_active is not None:
            fx = OX + (FRUIT_TILE[0] + 0.5) * T
            fy = OY + (FRUIT_TILE[1] + 0.5) * T
            self._draw_fruit(s, fx, fy, self.fruit_active, 1.0)

        px, py = self._screen_pos(self.pac)
        if self.ready <= 0:
            mouth_phase = self.anim_time * 12 if self.pac.moving else None
            self._draw_pac(s, px, py, 6.4, (self.pac.dx, self.pac.dy), mouth_phase)
        else:
            self._draw_pac(s, px, py, 6.4, (self.pac.dx, self.pac.dy), 0.25)

        for g in self.ghosts:
            gx, gy = self._screen_pos(g)
            if g.state == "house":
                gy += math.sin(self.anim_time * 5 + g.index) * 1.6
            self._draw_ghost(s, gx, gy, g)

        for label, x, y, life, color in self.popups:
            text(s, label, x, y, 27, color, True)

        if self.ready > 0 and not self.result:
            text(s, "READY!", 440, OY + 17 * T + 7, 40, GOLD, True)
        if self.result:
            text(s, self.result, 440, 210, 64, GOLD if "CLEAR" in self.result else (255, 84, 84), True)
