"""Space Invaders style fixed-shooter with marching rows, bunkers, and UFOs."""

import math
import random
from dataclasses import dataclass

import pygame as pg

from .common import (
    BLUE,
    CORAL,
    DIM,
    GOLD,
    GREEN,
    MINT,
    WHITE,
    Game,
    circle,
    font,
    line,
    rect,
    text,
)

W, H = 880, 440
ALIEN_W, ALIEN_H = 33, 24
CELL = 3
COLS, ROWS = 11, 5
SPACING_X, SPACING_Y = 48, 34
LEFT_LIMIT, RIGHT_LIMIT = 22, 858
GROUND_Y = 431
BUNKER_CELL = 5
BUNKER_SHAPE = (
    "..########..",
    ".##########.",
    "############",
    "############",
    "############",
    "####....####",
    "###......###",
    "##........##",
)

SCOUT = (
    (
        ".....#.....",
        "....###....",
        "...#####...",
        "..##.#.##..",
        ".#########.",
        "#.##.#.##.#",
        "#.#.....#.#",
        "...##.##...",
    ),
    (
        ".....#.....",
        "....###....",
        "...#####...",
        "..##.#.##..",
        ".#########.",
        "#.##.#.##.#",
        ".#.#...#.#.",
        "..#.....#..",
    ),
)
DRONE = (
    (
        "..#.....#..",
        "...#...#...",
        "..#######..",
        ".##.###.##.",
        "###########",
        "#.#######.#",
        "#.#.....#.#",
        "...##.##...",
    ),
    (
        "..#.....#..",
        "...#...#...",
        "..#######..",
        ".##.###.##.",
        "###########",
        "#.#######.#",
        ".#.#...#.#.",
        "..#.....#..",
    ),
)
BRUTE = (
    (
        "....###....",
        ".########.",
        "###########",
        "##..###..##",
        "###########",
        ".####.####.",
        "..#.....#..",
        ".##.....##.",
    ),
    (
        "....###....",
        ".########.",
        "###########",
        "##..###..##",
        "###########",
        "..###.###..",
        ".#.......#.",
        "#.........#",
    ),
)
SPRITES = {"scout": SCOUT, "drone": DRONE, "brute": BRUTE}
ROW_KINDS = ("scout", "drone", "drone", "brute", "brute")
ROW_POINTS = (30, 20, 20, 10, 10)
ROW_COLORS = (BLUE, (115, 238, 195), MINT, GOLD, CORAL)
UFO_BONUSES = (50, 100, 150, 300)


@dataclass
class Bunker:
    x: int
    y: int
    blocks: set


class Invaders(Game):
    name = "SPACE INVADERS"
    color = BLUE
    goal = "Clear the marching fleet. Use the bunkers for cover."
    controls = "Left / Right   Move       Space   Fire"

    def __init__(self):
        self.rng = random.Random()
        self.best = 0
        self.score = 0
        self.result = ""
        self.particles = []
        self.popups = []
        self.ship_x = 440.0
        self.last_shot = None
        self.lives = 3
        self.wave = 1
        self.wave_break = 0.0
        self.debug_disable_spawn = False
        self._build_stars()
        self._start_wave(1)

    def _build_stars(self):
        rng = random.Random(8)
        self.stars = [
            (rng.randrange(8, 872), rng.randrange(16, 420), rng.choice((1, 1, 2)), rng.choice(((39, 52, 82), (66, 82, 118), (112, 128, 164))))
            for _ in range(85)
        ]

    def _make_bunkers(self):
        self.bunkers = []
        for i in range(4):
            x = 128 + i * (60 + 128)
            blocks = {
                (c, r)
                for r, row in enumerate(BUNKER_SHAPE)
                for c, ch in enumerate(row)
                if ch == "#"
            }
            self.bunkers.append(Bunker(x, 326, blocks))

    def _start_wave(self, wave):
        self.wave = wave
        self.alive = {(r, c) for r in range(ROWS) for c in range(COLS)}
        self.fx = 182.0
        self.fy = 48.0 + min(wave - 1, 4) * 8
        self.fleet_dir = 1
        self.anim_frame = 0
        self.step_timer = 0.0
        self.shoot_timer = random.Random(12 + wave).choice((0.0, 0.25, 0.5))
        self.bombs = []
        self.bullet = None
        self.ufo = None
        self.ufo_timer = random.Random(21 + wave).uniform(9.0, 14.0)
        self.ufo_index = 0
        self.player_dead = 0.0
        self.banner = f"WAVE {wave}"
        self.banner_timer = 1.25
        self.wave_break = 0.0
        self._make_bunkers()

    def key(self, k):
        if k == pg.K_SPACE:
            self.fire()

    def fire(self):
        if (
            self.bullet is None
            and self.lives > 0
            and not self.result
            and self.wave_break <= 0
            and self.player_dead <= 0
        ):
            self.bullet = [self.ship_x, 397.0]
            self.last_shot = "fire"

    def _alien_rect(self, r, c):
        return pg.Rect(round(self.fx + c * SPACING_X), round(self.fy + r * SPACING_Y), ALIEN_W, ALIEN_H)

    def _step_interval(self):
        count = max(1, len(self.alive))
        base = 0.16 * (0.92 ** (self.wave - 1))
        return max(0.035, base * (count / 55) ** 0.9)

    def _add_particles(self, x, y, color, count=8, speed=110):
        for _ in range(count):
            angle = self.rng.uniform(0, 6.283)
            mag = self.rng.uniform(speed * 0.25, speed)
            self.particles.append([x, y, math.cos(angle) * mag, math.sin(angle) * mag, self.rng.uniform(0.25, 0.55), color])

    def _hit_bunker(self, x, y, radius):
        for bunker in self.bunkers:
            lx, ly = x - bunker.x, y - bunker.y
            if not (0 <= lx < 60 and 0 <= ly < 40):
                continue
            c, r = int(lx // BUNKER_CELL), int(ly // BUNKER_CELL)
            hit = False
            for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                cc, rr = c + dc, r + dr
                if (cc, rr) in bunker.blocks and (cc * BUNKER_CELL <= lx < (cc + 1) * BUNKER_CELL) and (rr * BUNKER_CELL <= ly < (rr + 1) * BUNKER_CELL):
                    hit = True
                    break
            if not hit:
                return False
            cx, cy = lx, ly
            r2 = radius * radius
            removable = [
                (cc, rr)
                for (cc, rr) in bunker.blocks
                if (cc * BUNKER_CELL + 2.5 - cx) ** 2 + (rr * BUNKER_CELL + 2.5 - cy) ** 2 <= r2
            ]
            for cell in removable:
                bunker.blocks.discard(cell)
            if not removable:
                bunker.blocks.discard((c, r))
            return True
        return False

    def _spawn_bomb(self):
        if not self.alive or len(self.bombs) >= 4:
            return
        by_col = {}
        for r, c in self.alive:
            if c not in by_col or r > by_col[c]:
                by_col[c] = r
        c = self.rng.choice(list(by_col))
        r = by_col[c]
        a = self._alien_rect(r, c)
        self.bombs.append([float(a.centerx), float(a.bottom), self.rng.uniform(11, 16) + self.wave * 8, self.rng.randrange(2)])

    def _kill_alien(self, r, c):
        self.alive.discard((r, c))
        a = self._alien_rect(r, c)
        self.score += ROW_POINTS[r]
        self.best = max(self.best, self.score)
        self._add_particles(a.centerx, a.centery, ROW_COLORS[r], 9, 120)
        if not self.alive and self.wave_break <= 0:
            self.wave_break = 1.35
            self.banner = "WAVE CLEAR"
            self.banner_timer = 1.35
            self.bombs.clear()
            self.bullet = None

    def _lose_life(self):
        self.lives -= 1
        self._add_particles(self.ship_x, 408, CORAL, 18, 170)
        self.bullet = None
        self.bombs.clear()
        if self.lives <= 0:
            self.result = "GAME OVER"
        else:
            self.player_dead = 1.05

    def _update_fleet(self, dt):
        if not self.alive:
            return
        self.step_timer += dt
        interval = self._step_interval()
        while self.step_timer >= interval and self.alive:
            self.step_timer -= interval
            interval = self._step_interval()
            cols = [c for _, c in self.alive]
            min_x = self.fx + min(cols) * SPACING_X
            max_x = self.fx + max(cols) * SPACING_X + ALIEN_W
            step = 4.0
            if (self.fleet_dir > 0 and max_x + step > RIGHT_LIMIT) or (self.fleet_dir < 0 and min_x - step < LEFT_LIMIT):
                self.fy += 10.0
                self.fleet_dir *= -1
            else:
                self.fx += self.fleet_dir * step
            self.anim_frame ^= 1
            for r, c in self.alive:
                a = self._alien_rect(r, c)
                if a.bottom >= 394:
                    self.lives = 0
                    self.result = "INVADERS WIN"
                    return

    def _update_ufo(self, dt):
        if self.ufo is not None:
            self.ufo[0] += self.ufo[1] * dt
            if self.ufo[0] < -60 or self.ufo[0] > W + 60:
                self.ufo = None
        else:
            self.ufo_timer -= dt
            if self.ufo_timer <= 0 and self.alive and self.wave_break <= 0:
                direction = self.rng.choice((-1, 1))
                self.ufo = [(-50.0 if direction > 0 else W + 50.0), direction * 105.0, UFO_BONUSES[self.ufo_index % len(UFO_BONUSES)]]
                self.ufo_index += 1
                self.ufo_timer = self.rng.uniform(14.0, 22.0)

    def _ufo_rect(self):
        if self.ufo is None:
            return None
        return pg.Rect(round(self.ufo[0] - 26), 17, 52, 20)

    def _update_shot(self, dt):
        if self.bullet is None:
            return
        remaining = 560.0 * dt
        while remaining > 0 and self.bullet is not None:
            step = min(4.0, remaining)
            remaining -= step
            self.bullet[1] -= step
            x, y = self.bullet
            if y < 8:
                self.bullet = None
                break
            if self._hit_bunker(x, y, 6.5):
                self.bullet = None
                self._add_particles(x, y, GREEN, 4, 70)
                break
            ufo_rect = self._ufo_rect()
            if ufo_rect is not None and ufo_rect.collidepoint(x, y):
                bonus = self.ufo[2]
                self.score += bonus
                self.best = max(self.best, self.score)
                self.popups.append([f"+{bonus}", self.ufo[0], 16.0, 1.1, GOLD])
                self._add_particles(self.ufo[0], 27, GOLD, 16, 160)
                self.ufo = None
                self.bullet = None
                break
            shot_rect = pg.Rect(round(x - 2), round(y - 8), 4, 14)
            hit = None
            for r, c in self.alive:
                if self._alien_rect(r, c).colliderect(shot_rect):
                    hit = (r, c)
                    break
            if hit is not None:
                self._kill_alien(*hit)
                self.bullet = None
                break

    def _update_bombs(self, dt):
        for bomb in self.bombs[:]:
            remaining = bomb[2] * dt
            removed = False
            while remaining > 0 and not removed:
                step = min(4.0, remaining)
                remaining -= step
                bomb[1] += step
                x, y = bomb[0], bomb[1]
                if y > GROUND_Y:
                    self.bombs.remove(bomb)
                    removed = True
                    break
                if self._hit_bunker(x, y, 5.5):
                    self._add_particles(x, y, GREEN, 4, 65)
                    self.bombs.remove(bomb)
                    removed = True
                    break
                if self.player_dead <= 0 and abs(x - self.ship_x) < 24 and y > 397:
                    self._lose_life()
                    return

    def _update_effects(self, dt):
        for p in self.particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.98
            p[3] += 90 * dt
            p[4] -= dt
            if p[4] <= 0:
                self.particles.remove(p)
        for popup in self.popups[:]:
            popup[2] -= 16 * dt
            popup[3] -= dt
            if popup[3] <= 0:
                self.popups.remove(popup)

    def update(self, dt, keys):
        self._update_effects(dt)
        if self.banner_timer > 0:
            self.banner_timer -= dt
        if self.result:
            return
        if self.wave_break > 0:
            self.wave_break -= dt
            if self.wave_break <= 0:
                self._start_wave(self.wave + 1)
                self.banner_timer = 1.25
            return
        if self.player_dead > 0:
            self.player_dead -= dt
            if self.player_dead <= 0:
                self.ship_x = 440.0
            return

        step_keys = 0
        if keys[pg.K_LEFT] or keys[pg.K_a]:
            step_keys -= 1
        if keys[pg.K_RIGHT] or keys[pg.K_d]:
            step_keys += 1
        self.ship_x = max(26.0, min(W - 26.0, self.ship_x + step_keys * 300.0 * dt))

        self._update_fleet(dt)
        if self.result:
            return
        self._update_ufo(dt)
        self._update_shot(dt)
        if self.result:
            return

        if not self.debug_disable_spawn and self.alive and self.player_dead <= 0:
            self.shoot_timer -= dt
            if self.shoot_timer <= 0:
                self._spawn_bomb()
                base = max(0.36, 1.25 - self.wave * 0.10)
                self.shoot_timer = self.rng.uniform(base * 0.65, base * 1.35)
        self._update_bombs(dt)
        if not self.alive and self.wave_break <= 0 and not self.result:
            self.wave_break = 1.35
            self.banner = "WAVE CLEAR"
            self.banner_timer = 1.35

    def _draw_alien(self, s, r, c):
        a = self._alien_rect(r, c)
        kind = ROW_KINDS[r]
        sprite = SPRITES[kind][self.anim_frame]
        color = ROW_COLORS[r]
        for row, pattern in enumerate(sprite):
            for col, ch in enumerate(pattern):
                if ch == "#":
                    rect(s, color, (a.x + col * CELL, a.y + row * CELL, CELL, CELL))

    def _draw_bunker(self, s, bunker):
        for c, r in bunker.blocks:
            x, y = bunker.x + c * BUNKER_CELL, bunker.y + r * BUNKER_CELL
            rect(s, (64, 196, 121), (x, y, BUNKER_CELL, BUNKER_CELL))
            if r == 0 or (c, r - 1) not in bunker.blocks:
                rect(s, (156, 255, 178), (x, y, BUNKER_CELL, 1))
            if c == 0 or (c - 1, r) not in bunker.blocks:
                rect(s, (116, 236, 150), (x, y, 1, BUNKER_CELL))

    def _draw_ship(self, s, x, y, scale=1.0, color=GREEN):
        w = 42 * scale
        rect(s, color, (x - w / 2, y, w, 12 * scale), border_radius=max(1, int(3 * scale)))
        rect(s, (140, 250, 180), (x - 7 * scale, y - 6 * scale, 14 * scale, 9 * scale))
        rect(s, WHITE, (x - 3 * scale, y - 10 * scale, 6 * scale, 8 * scale))
        rect(s, (26, 94, 83), (x - w / 2 + 3 * scale, y + 7 * scale, w - 6 * scale, 3 * scale))

    def _draw_ufo(self, s):
        if self.ufo is None:
            return
        x = round(self.ufo[0])
        rect(s, (172, 63, 203), (x - 26, 28, 52, 8), border_radius=4)
        rect(s, (255, 102, 196), (x - 13, 21, 26, 9), border_radius=7)
        for i, col in enumerate(((255, 224, 100), (96, 230, 255), (255, 224, 100))):
            circle(s, col, (x - 14 + i * 14, 32), 3)
        line(s, (172, 63, 203), (x - 22, 36), (x - 28, 40), 2)
        line(s, (172, 63, 203), (x + 22, 36), (x + 28, 40), 2)

    def draw(self, s):
        s.fill((3, 5, 14))
        for x, y, size, color in self.stars:
            rect(s, color, (x, y, size, size))
        # ground
        rect(s, (38, 78, 66), (0, GROUND_Y, W, H - GROUND_Y))
        line(s, GREEN, (0, GROUND_Y), (W, GROUND_Y), 2)

        # top HUD
        text(s, f"SCORE {self.score:05d}", 22, 6, 28, WHITE)
        hi = f"HI {max(self.best, self.score):05d}"
        text(s, hi, 440, 6, 28, GOLD, True)
        wave = f"WAVE {self.wave:02d}"
        text(s, wave, W - 22 - font(28).size(wave)[0], 6, 28, WHITE)

        self._draw_ufo(s)
        for r, c in sorted(self.alive):
            self._draw_alien(s, r, c)
        for bunker in self.bunkers:
            self._draw_bunker(s, bunker)

        # player
        if self.wave_break <= 0 and (self.player_dead <= 0 or int(self.player_dead * 14) % 2 == 0):
            self._draw_ship(s, round(self.ship_x), 404, 1.0)
        if self.bullet is not None:
            x, y = self.bullet
            rect(s, WHITE, (round(x) - 2, round(y) - 8, 4, 14))
            rect(s, BLUE, (round(x) - 1, round(y) - 5, 2, 8))

        for bomb in self.bombs:
            x, y, _, kind = bomb
            x, y = round(x), round(y)
            if kind == 0:
                for i in range(4):
                    rect(s, (255, 116, 116), (x - 3 + (i % 2) * 4, y + i * 4, 3, 4))
            else:
                circle(s, (255, 200, 110), (x, y + 3), 4)
                rect(s, (255, 116, 116), (x - 1, y - 5, 2, 6))

        for x, y, _, _, life, color in self.particles:
            rect(s, color, (round(x) - 2, round(y) - 2, 4, 4))

        for label, x, y, life, color in self.popups:
            text(s, label, x, y, 28, color, True)

        # bottom HUD
        for i in range(max(0, self.lives - 1)):
            self._draw_ship(s, 26 + i * 32, 421, 0.55, GREEN)
        text(s, "SPACE  FIRE", W - 158, 424, 22, DIM)

        if self.banner_timer > 0 and self.banner and self.wave_break <= 0:
            text(s, self.banner, 440, 230, 58, WHITE, True)
        elif self.wave_break > 0:
            text(s, self.banner, 440, 230, 58, GOLD, True)
            text(s, f"NEXT WAVE IN {max(0.0, self.wave_break):.1f}", 440, 264, 24, DIM, True)
        if self.result:
            text(s, self.result, 440, 205, 64, CORAL, True)
        if self.last_shot == "fire":
            self.last_shot = None
