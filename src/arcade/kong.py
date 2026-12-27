"""Donkey Kong style girder-climbing platform game."""

import math
import random
from dataclasses import dataclass

import pygame as pg

from .common import CORAL, DIM, GOLD, WHITE, Game, circle, line, rect, text

W, H = 880, 440
PL, PR = 24, 856
FLOORS = (404.0, 331.0, 258.0, 185.0, 112.0)
LADDERS = (
    {"x": 150.0, "bottom": 0, "top": 1},
    {"x": 690.0, "bottom": 1, "top": 2},
    {"x": 230.0, "bottom": 2, "top": 3},
    {"x": 670.0, "bottom": 3, "top": 4},
)
GORILLA_X = 420.0
CAPTIVE_X = 800.0
GOAL_X = 788.0
HAMMER_X = 560.0
HAMMER_FLOOR = 2
START_X = 72.0
GRAVITY = 1050.0


@dataclass
class Barrel:
    x: float
    y: float
    platform: int
    direction: int
    speed: float
    falling: bool = False
    vy: float = 0.0
    spin: float = 0.0
    jumped: bool = False


class DonkeyKong(Game):
    name = "DONKEY KONG"
    color = CORAL
    goal = "Climb the girders, dodge or smash barrels, reach the top!"
    controls = "Arrows / WASD   Move & climb       Space   Jump / Swing hammer"

    def __init__(self):
        self.rng = random.Random()
        self.best = 0
        self.score = 0
        self.result = ""
        self.lives = 3
        self.px = START_X
        self.py = FLOORS[0]
        self.pvy = 0.0
        self.plat = 0
        self.on_ground = True
        self.climbing = None
        self.climb_dir = -1
        self.facing = 1
        self.jumping = False
        self.jump_from = 0
        self.invuln = 0.0
        self.hammer_available = True
        self.hammer_timer = 0.0
        self.swing_timer = 0.0
        self.swing_cd = 0.0
        self.barrels = []
        self.spawn_timer = 1.5
        self.spawned = 0
        self.time = 0.0
        self.walk_time = 0.0
        self.popups = []
        self.particles = []
        self.debug_disable_spawn = False
        self.rescued = False

    def key(self, k):
        if k != pg.K_SPACE or self.result:
            return
        if self.hammer_timer > 0:
            if self.swing_cd <= 0:
                self.swing_timer = 0.25
                self.swing_cd = 0.34
        elif self.on_ground and self.climbing is None:
            self.pvy = -370.0
            self.on_ground = False
            self.jumping = True
            self.jump_from = self.plat

    def _player_rect(self):
        return pg.Rect(round(self.px - 9), round(self.py - 30), 18, 30)

    def _barrel_rect(self, barrel):
        return pg.Rect(round(barrel.x - 10), round(barrel.y - 10), 20, 20)

    def _add_popup(self, label, x, y, color=WHITE):
        self.popups.append([label, x, y, 1.05, color])

    def _start_climb(self, keys):
        up = keys[pg.K_UP] or keys[pg.K_w]
        down = keys[pg.K_DOWN] or keys[pg.K_s]
        if not (up or down):
            return False
        for index, ladder in enumerate(LADDERS):
            if abs(self.px - ladder["x"]) > 13:
                continue
            if up and self.plat == ladder["bottom"]:
                self._begin_climb(index, -1)
                return True
            if down and self.plat == ladder["top"]:
                self._begin_climb(index, 1)
                return True
        return False

    def _begin_climb(self, index, direction):
        self.climbing = index
        self.climb_dir = direction
        self.px = LADDERS[index]["x"]
        self.py = FLOORS[self.plat]
        self.on_ground = False
        self.pvy = 0.0
        self.jumping = False

    def _update_climb(self, dt, keys):
        ladder = LADDERS[self.climbing]
        if keys[pg.K_UP] or keys[pg.K_w]:
            self.climb_dir = -1
        elif keys[pg.K_DOWN] or keys[pg.K_s]:
            self.climb_dir = 1
        self.py += self.climb_dir * 108.0 * dt
        top_y, bottom_y = FLOORS[ladder["top"]], FLOORS[ladder["bottom"]]
        self.walk_time += dt * 5
        if self.py <= top_y:
            self.py = top_y
            self.plat = ladder["top"]
            self.on_ground = True
            self.climbing = None
        elif self.py >= bottom_y:
            self.py = bottom_y
            self.plat = ladder["bottom"]
            self.on_ground = True
            self.climbing = None

    def _update_player(self, dt, keys):
        self.swing_cd = max(0.0, self.swing_cd - dt)
        self.swing_timer = max(0.0, self.swing_timer - dt)
        self.invuln = max(0.0, self.invuln - dt)
        if self.hammer_timer > 0:
            self.hammer_timer = max(0.0, self.hammer_timer - dt)

        if self.climbing is not None:
            self._update_climb(dt, keys)
            return
        if self.on_ground and self._start_climb(keys):
            return

        dx = int(keys[pg.K_RIGHT] or keys[pg.K_d]) - int(keys[pg.K_LEFT] or keys[pg.K_a])
        if dx:
            self.px = max(PL + 10, min(PR - 10, self.px + dx * 156.0 * dt))
            self.facing = dx
            self.walk_time += dt * 12
        if not self.on_ground:
            previous_y = self.py
            self.pvy += GRAVITY * dt
            self.py += self.pvy * dt
            if self.pvy > 0:
                for index, floor_y in enumerate(FLOORS):
                    if previous_y <= floor_y <= self.py and PL <= self.px <= PR:
                        self.py = floor_y
                        self.plat = index
                        self.on_ground = True
                        self.jumping = False
                        self.pvy = 0.0
                        break
            if self.py > H + 60:
                self.py = FLOORS[0]
                self.plat = 0
                self.on_ground = True
                self.pvy = 0.0
                self.jumping = False

        # Hammer pickup
        if self.hammer_available and self.hammer_timer <= 0:
            box = pg.Rect(round(HAMMER_X - 12), round(FLOORS[HAMMER_FLOOR] - 30), 24, 30)
            if self._player_rect().colliderect(box):
                self.hammer_available = False
                self.hammer_timer = 6.5
                self.score += 50
                self.best = max(self.best, self.score)
                self._add_popup("HAMMER!", self.px, self.py - 48, GOLD)

        # Reaching the captive
        if self.plat == 4 and self.on_ground and self.px >= GOAL_X and not self.rescued:
            self.rescued = True
            self.score += 1000
            self.best = max(self.best, self.score)
            self.result = "STAGE CLEAR!"
            self._add_popup("+1000", self.px, self.py - 48, GOLD)

    def _spawn_barrel(self):
        self.spawned += 1
        speed = 106.0 + min(24.0, self.spawned * 0.55)
        self.barrels.append(
            Barrel(
                GORILLA_X - 30.0,
                FLOORS[4] - 10.0,
                4,
                -1,
                speed,
            )
        )
        interval = max(1.25, 2.25 - self.spawned * 0.035)
        self.spawn_timer = interval + self.rng.uniform(-0.15, 0.25)

    def _update_barrels(self, dt):
        if not self.debug_disable_spawn:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0 and len(self.barrels) < 6:
                self._spawn_barrel()
        for barrel in self.barrels[:]:
            if barrel.falling:
                barrel.vy += 980.0 * dt
                barrel.y += barrel.vy * dt
                barrel.spin += dt * 3
                if barrel.platform < 0:
                    if barrel.y > H + 30:
                        self.barrels.remove(barrel)
                    continue
                land_y = FLOORS[barrel.platform] - 10.0
                if barrel.y >= land_y:
                    barrel.y = land_y
                    barrel.falling = False
                    barrel.vy = 0.0
                    barrel.direction = -barrel.direction
                continue
            barrel.x += barrel.direction * barrel.speed * dt
            barrel.y = FLOORS[barrel.platform] - 10.0
            barrel.spin += barrel.direction * barrel.speed * dt / 10.0
            if barrel.direction < 0 and barrel.x <= PL + 8:
                barrel.x = PL + 8
                barrel.falling = True
                barrel.vy = 0.0
                barrel.platform = barrel.platform - 1 if barrel.platform > 0 else -1
            elif barrel.direction > 0 and barrel.x >= PR - 8:
                barrel.x = PR - 8
                barrel.falling = True
                barrel.vy = 0.0
                barrel.platform = barrel.platform - 1 if barrel.platform > 0 else -1

    def _smash_barrels(self):
        if self.swing_timer <= 0:
            return
        hx = self.px + self.facing * 24
        hy = self.py - 34
        for barrel in self.barrels[:]:
            if math.hypot(barrel.x - hx, barrel.y - hy) < 42:
                self.barrels.remove(barrel)
                self.score += 300
                self.best = max(self.best, self.score)
                self._add_popup("+300", barrel.x, barrel.y - 16, GOLD)
                for _ in range(7):
                    angle = self.rng.uniform(0, 6.283)
                    self.particles.append([barrel.x, barrel.y, math.cos(angle) * 90, math.sin(angle) * 90, 0.35, CORAL])

    def _lose_life(self):
        self.lives -= 1
        self.hammer_timer = 0.0
        self.swing_timer = 0.0
        self.swing_cd = 0.0
        if self.lives <= 0:
            self.result = "GAME OVER"
            return
        self.px = START_X
        self.py = FLOORS[0]
        self.plat = 0
        self.on_ground = True
        self.pvy = 0.0
        self.climbing = None
        self.jumping = False
        self.facing = 1
        self.invuln = 2.0
        self.hammer_available = True
        self.barrels.clear()
        self.spawn_timer = 1.4
        self._add_popup("WATCH OUT!", self.px, self.py - 48, CORAL)

    def update(self, dt, keys):
        self.time += dt
        for popup in self.popups[:]:
            popup[2] -= 18 * dt
            popup[3] -= dt
            if popup[3] <= 0:
                self.popups.remove(popup)
        for p in self.particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 160 * dt
            p[4] -= dt
            if p[4] <= 0:
                self.particles.remove(p)
        if self.result:
            return
        self._update_player(dt, keys)
        if self.result:
            return
        self._update_barrels(dt)
        self._smash_barrels()

        # award a bonus for cleanly jumping over a rolling barrel
        if self.jumping and not self.on_ground and self.climbing is None:
            for barrel in self.barrels:
                if (
                    not barrel.jumped
                    and not barrel.falling
                    and barrel.platform == self.jump_from
                    and abs(barrel.x - self.px) < 19
                    and self.py <= barrel.y - 6
                ):
                    barrel.jumped = True
                    self.score += 100
                    self.best = max(self.best, self.score)
                    self._add_popup("+100", self.px, self.py - 42, GOLD)

        if self.invuln <= 0:
            player_rect = self._player_rect()
            for barrel in self.barrels:
                if player_rect.colliderect(self._barrel_rect(barrel)):
                    self._lose_life()
                    break

    def _draw_background(self, s):
        s.fill((8, 10, 25))
        # subtle support beams and girder shadows
        for x in (52, 828):
            rect(s, (20, 18, 40), (x - 5, int(FLOORS[4]), 10, int(FLOORS[0] - FLOORS[4])))
        for i in range(4):
            top_y, bottom_y = int(FLOORS[i + 1]), int(FLOORS[i])
            if i % 2 == 0:
                line(s, (47, 29, 52), (PL + 18, top_y + 10), (PL + 18 + 140, bottom_y - 4), 3)
                line(s, (47, 29, 52), (PR - 18, top_y + 10), (PR - 18 - 140, bottom_y - 4), 3)
            else:
                line(s, (47, 29, 52), (PL + 18, top_y + 10), (PL + 18 + 140, bottom_y - 4), 3)
                line(s, (47, 29, 52), (PR - 18, top_y + 10), (PR - 18 - 140, bottom_y - 4), 3)

    def _draw_ladders(self, s):
        for ladder in LADDERS:
            x = int(ladder["x"])
            top_y, bottom_y = int(FLOORS[ladder["top"]]), int(FLOORS[ladder["bottom"]])
            for offset in (-11, 11):
                line(s, (42, 91, 150), (x + offset, top_y + 1), (x + offset, bottom_y), 4)
                line(s, (100, 184, 255), (x + offset - 1, top_y + 2), (x + offset - 1, bottom_y), 1)
            for y in range(top_y + 7, bottom_y, 11):
                line(s, (80, 157, 229), (x - 11, y), (x + 11, y), 3)
            # little up chevron to make the ladder route obvious
            ay = int(FLOORS[ladder["bottom"]]) - 14
            pg.draw.lines(s, (126, 210, 255), False, [(x - 6, ay + 4), (x, ay), (x + 6, ay + 4)], 2)

    def _draw_girders(self, s):
        for y in FLOORS:
            top = int(y)
            rect(s, (148, 43, 45), (PL - 8, top + 8, PR - PL + 16, 4))
            rect(s, (224, 69, 49), (PL - 8, top, PR - PL + 16, 9), border_radius=3)
            rect(s, (255, 124, 70), (PL - 8, top, PR - PL + 16, 3), border_radius=2)
            for x in range(30, 856, 34):
                circle(s, (255, 186, 96), (x, top + 6), 1)

    def _draw_hammer_item(self, s):
        if not self.hammer_available or self.hammer_timer > 0:
            return
        x = int(HAMMER_X)
        y = int(FLOORS[HAMMER_FLOOR])
        bob = math.sin(self.time * 4) * 2
        line(s, (155, 98, 55), (x, y - 4), (x, y - 26 + bob), 4)
        rect(s, (255, 204, 80), (x - 12, y - 34 + bob, 24, 11), border_radius=3)
        rect(s, (255, 238, 155), (x - 9, y - 33 + bob, 14, 3))
        rect(s, (139, 72, 46), (x - 12, y - 25 + bob, 24, 2))

    def _draw_barrel(self, s, barrel):
        x, y = round(barrel.x), round(barrel.y)
        circle(s, (107, 52, 35), (x, y), 11)
        circle(s, (236, 126, 48), (x, y), 9)
        circle(s, (255, 180, 85), (x - 2, y - 2), 5)
        for offset in (0, math.pi / 2):
            a = barrel.spin + offset
            dx, dy = math.cos(a) * 9, math.sin(a) * 9
            line(s, (119, 58, 35), (x - dx, y - dy), (x + dx, y + dy), 2)
        circle(s, (255, 214, 138), (x - 4, y - 4), 1)

    def _draw_gorilla(self, s):
        x = int(GORILLA_X)
        y = int(FLOORS[4])
        beat = math.sin(self.time * 3.2) * 2.5
        dark, mid, light = (66, 43, 43), (113, 73, 57), (205, 151, 104)
        # shadow, feet and torso
        pg.draw.ellipse(s, (4, 5, 14), pg.Rect(x - 40, y - 7, 80, 12))
        for sx in (-23, 19):
            pg.draw.ellipse(s, dark, pg.Rect(x + sx, y - 19, 20, 15))
            rect(s, mid, (x + sx + 5, y - 24, 15, 14), border_radius=5)
        pg.draw.ellipse(s, dark, pg.Rect(x - 33, y - 58, 66, 49))
        pg.draw.ellipse(s, mid, pg.Rect(x - 28, y - 54, 56, 42))
        pg.draw.ellipse(s, light, pg.Rect(x - 17, y - 42, 34, 28))
        # arms (bobbing slightly)
        line(s, mid, (x - 26, y - 45), (x - 38, y - 23 + beat), 12)
        line(s, mid, (x + 26, y - 45), (x + 38, y - 23 - beat), 12)
        circle(s, dark, (x - 39, y - 20 + beat), 8)
        circle(s, dark, (x + 39, y - 20 - beat), 8)
        # head and face
        circle(s, dark, (x, y - 64), 21)
        pg.draw.ellipse(s, mid, pg.Rect(x - 20, y - 68, 40, 24))
        pg.draw.ellipse(s, light, pg.Rect(x - 10, y - 58, 20, 15))
        circle(s, WHITE, (x - 8, y - 66), 4)
        circle(s, WHITE, (x + 8, y - 66), 4)
        circle(s, (22, 18, 30), (x - 7, y - 65), 2)
        circle(s, (22, 18, 30), (x + 7, y - 65), 2)
        line(s, dark, (x - 14, y - 73), (x - 3, y - 70), 2)
        line(s, dark, (x + 14, y - 73), (x + 3, y - 70), 2)
        circle(s, dark, (x - 3, y - 53), 1)
        circle(s, dark, (x + 3, y - 53), 1)
        line(s, dark, (x - 7, y - 46), (x + 7, y - 46), 2)
        # little tuft
        pg.draw.polygon(s, dark, [(x - 6, y - 84), (x, y - 91), (x + 6, y - 84)])

    def _draw_captive(self, s):
        x = int(CAPTIVE_X)
        y = int(FLOORS[4])
        wave = math.sin(self.time * 5) * 4
        pg.draw.ellipse(s, (4, 5, 14), pg.Rect(x - 22, y - 5, 44, 9))
        # platform post / small shelter
        line(s, (90, 155, 220), (x - 30, y), (x - 30, y - 52), 3)
        line(s, (90, 155, 220), (x + 30, y), (x + 30, y - 52), 3)
        line(s, (90, 155, 220), (x - 32, y - 52), (x + 32, y - 52), 3)
        # dress, head and hair
        pg.draw.polygon(s, (255, 116, 188), [(x, y - 32), (x - 13, y - 5), (x + 13, y - 5)])
        rect(s, (255, 164, 214), (x - 3, y - 35, 6, 6))
        circle(s, (255, 210, 170), (x, y - 39), 8)
        pg.draw.ellipse(s, (255, 207, 87), pg.Rect(x - 9, y - 49, 18, 11))
        circle(s, (255, 207, 87), (x - 8, y - 37), 4)
        circle(s, (255, 207, 87), (x + 8, y - 37), 4)
        line(s, (255, 210, 170), (x + 8, y - 26), (x + 17, y - 35 + wave), 3)
        # heart bubble
        hx, hy = x, y - 66 + math.sin(self.time * 4) * 2
        circle(s, (255, 96, 142), (hx - 3, hy), 4)
        circle(s, (255, 96, 142), (hx + 3, hy), 4)
        pg.draw.polygon(s, (255, 96, 142), [(hx - 7, hy + 1), (hx + 7, hy + 1), (hx, hy + 9)])

    def _draw_player(self, s):
        if self.invuln > 0 and int(self.invuln * 14) % 2 == 0:
            return
        x, y = round(self.px), round(self.py)
        facing = self.facing
        teal, teal_light = (38, 170, 191), (93, 226, 226)
        blue, boot = (35, 60, 133), (255, 192, 72)
        skin, cap = (255, 205, 157), (255, 143, 62)
        if self.on_ground and not self.climbing:
            pg.draw.ellipse(s, (4, 5, 14), pg.Rect(x - 12, y - 4, 24, 7))
        if self.climbing is not None:
            step = math.sin(self.walk_time * 2) * 4
            for offset, phase in ((-5, 1), (5, -1)):
                line(s, blue, (x + offset, y - 14), (x + offset + 2, y - 3 + step * phase * 0.25), 6)
                rect(s, boot, (x + offset - 2, y - 4 + step * phase * 0.25, 8, 4))
            rect(s, teal, (x - 8, y - 29, 16, 16), border_radius=4)
            circle(s, skin, (x, y - 35), 7)
            pg.draw.ellipse(s, cap, pg.Rect(x - 8, y - 44, 16, 8))
            line(s, skin, (x - 7, y - 29), (x - 10, y - 40 + step * 0.5), 4)
            line(s, skin, (x + 7, y - 29), (x + 10, y - 40 - step * 0.5), 4)
        else:
            stride = math.sin(self.walk_time) * 4 if self.on_ground else 0
            lift = 4 if not self.on_ground else 0
            # legs and boots
            line(s, blue, (x - 4, y - 15), (x - 5 - stride, y - 5), 6)
            line(s, blue, (x + 4, y - 15), (x + 5 + stride, y - 5 - lift), 6)
            rect(s, boot, (x - 10 - stride, y - 5, 10, 5), border_radius=2)
            rect(s, boot, (x + stride, y - 5 - lift, 10, 5), border_radius=2)
            # body
            rect(s, teal, (x - 8, y - 29, 16, 17), border_radius=4)
            rect(s, teal_light, (x - 5, y - 26, 4, 10), border_radius=2)
            rect(s, (255, 150, 62), (x - 10, y - 25, 5, 10), border_radius=2)  # small backpack
            # arms
            if self.swing_timer > 0:
                line(s, teal, (x, y - 27), (x + facing * 20, y - 36), 5)
                line(s, skin, (x + facing * 20, y - 36), (x + facing * 28, y - 34), 4)
            elif self.hammer_timer > 0:
                line(s, teal, (x + facing * 4, y - 26), (x + facing * 13, y - 22), 5)
                circle(s, skin, (x + facing * 14, y - 22), 3)
            else:
                arm_swing = math.sin(self.walk_time) * 3 if self.on_ground else 0
                line(s, teal, (x - 3, y - 26), (x - 10 - arm_swing, y - 18), 4)
                line(s, teal, (x + 3, y - 26), (x + 10 + arm_swing, y - 18), 4)
                circle(s, skin, (x - 10 - arm_swing, y - 18), 2)
                circle(s, skin, (x + 10 + arm_swing, y - 18), 2)
            # head and cap
            circle(s, skin, (x, y - 36), 7)
            pg.draw.ellipse(s, cap, pg.Rect(x - 8, y - 46, 16, 9))
            rect(s, cap, (x + (2 if facing > 0 else -13), y - 41, 11, 3), border_radius=2)
            circle(s, (30, 25, 35), (x + facing * 3, y - 35), 1)
        # carried hammer
        if self.hammer_timer > 0:
            swinging = self.swing_timer > 0
            hx = x + facing * (27 if swinging else 12)
            hy = y - (38 if swinging else 22)
            line(s, (166, 103, 55), (x + facing * 8, y - 26), (hx, hy), 4)
            rect(s, (255, 204, 80), (hx - 9, hy - 12, 18, 11), border_radius=3)
            rect(s, (255, 239, 165), (hx - 6, hy - 11, 10, 3))
            if swinging:
                pg.draw.arc(s, (255, 224, 130), pg.Rect(x + facing * 8 - 24, y - 57, 48, 40), 0.2, 2.6, 2)

    def _draw_hud(self, s):
        text(s, f"SCORE {self.score:06d}", 24, 6, 30, WHITE)
        text(s, "LIVES", 244, 10, 24, DIM, True)
        for i in range(max(0, self.lives - 1)):
            x = 284 + i * 24
            circle(s, (38, 170, 191), (x, 20), 6)
            rect(s, (38, 170, 191), (x - 6, 23, 12, 7), border_radius=3)
            rect(s, (255, 143, 62), (x - 6, 13, 12, 4), border_radius=2)
        if self.hammer_timer > 0:
            text(s, f"HAMMER {self.hammer_timer:0.1f}", PR - 198, 8, 27, GOLD)
        else:
            text(s, "SPACE  JUMP", PR - 202, 8, 27, DIM)

    def draw(self, s):
        self._draw_background(s)
        self._draw_ladders(s)
        self._draw_girders(s)
        self._draw_hammer_item(s)
        self._draw_gorilla(s)
        self._draw_captive(s)
        for barrel in self.barrels:
            self._draw_barrel(s, barrel)
        self._draw_player(s)
        for x, y, dx, dy, life, color in self.particles:
            rect(s, color, (round(x) - 2, round(y) - 2, 4, 4))
        for label, x, y, life, color in self.popups:
            text(s, label, x, y, 28, color, True)
        self._draw_hud(s)
        if self.result:
            text(s, self.result, 440, 205, 64, GOLD if "CLEAR" in self.result else CORAL, True)
