"""Street Fighter II style one-on-one fighting game."""

import math
import random

import pygame as pg

from .common import BLUE, DIM, GOLD, WHITE, Game, circle, font, line, rect, text

W, H = 880, 440
GROUND = 364
LEFT_BOUND, RIGHT_BOUND = 68, 812
GRAVITY = 1250.0
ROUND_TIME = 60.0

ATTACKS = {
    "jab": {
        "startup": 0.065,
        "active": 0.07,
        "recover": 0.13,
        "damage": 6,
        "stun": 0.22,
        "push": 150.0,
    },
    "kick": {
        "startup": 0.15,
        "active": 0.10,
        "recover": 0.28,
        "damage": 13,
        "stun": 0.34,
        "push": 290.0,
    },
    "air": {
        "startup": 0.05,
        "active": 0.20,
        "recover": 0.08,
        "damage": 10,
        "stun": 0.28,
        "push": 180.0,
    },
    "special": {
        "startup": 0.23,
        "active": 0.02,
        "recover": 0.36,
        "projectile": True,
    },
}
PROJECTILE_SPEC = {"damage": 16, "stun": 0.40, "push": 280.0}
OUTLINE = (17, 14, 30)


def clamp(value, low, high):
    return max(low, min(high, value))


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


class Fighter:
    def __init__(self, x, facing, color, dark, light, headband, name):
        self.x = float(x)
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = facing
        self.hp = 100
        self.attack = None
        self.stun = 0.0
        self.knock = 0.0
        self.in_air = False
        self.air_attack_used = False
        self.blocking = False
        self.crouching = False
        self.special_cd = 0.0
        self.flash = 0.0
        self.walk_phase = 0.0
        self.move_dir = 0
        self.color = color
        self.dark = dark
        self.light = light
        self.headband = headband
        self.name = name


class Duel(Game):
    name = "STREET FIGHTER II"
    color = "#ff75ba"
    goal = "Win two rounds. Block, counter and land your special."
    controls = "Move Arrows/WASD   Space Block   Z Jab   X Kick   C Special"

    def __init__(self):
        self.rng = random.Random()
        self.score = 0
        self.best = 0
        self.result = ""
        self.time = 0.0
        self.shake = 0.0
        self.round_num = 1
        self.player_rounds = 0
        self.cpu_rounds = 0
        self.round_time = ROUND_TIME
        self.phase = "intro"
        self.phase_timer = 1.25
        self.round_winner = None
        self.announce = "ROUND 1"
        self.announce_timer = 1.25
        self.projectiles = []
        self.particles = []
        self.debug_cpu_passive = False
        self.ai_timer = 0.0
        self.ai_move = 0
        self.ai_block_timer = 0.0
        self.stage = self._build_stage()
        self.world = pg.Surface((W, H))
        self.hud_panel = pg.Surface((W, 72), pg.SRCALPHA)
        self.hud_panel.fill((7, 8, 24, 186))
        self._reset_fighters()

    # ---------- stage ----------
    def _build_stage(self):
        stage = pg.Surface((W, H))
        c_top, c_mid, c_bottom = (18, 15, 48), (119, 42, 94), (247, 130, 106)

        def sky_at(y):
            t = clamp(y / GROUND, 0, 1)
            if t < 0.55:
                return mix(c_top, c_mid, t / 0.55)
            return mix(c_mid, c_bottom, (t - 0.55) / 0.45)

        for y in range(GROUND):
            line(stage, sky_at(y), (0, y), (W, y), 1)
        # Retro striped sun
        sx, sy, sr = 656, 188, 86
        circle(stage, (255, 152, 112), (sx, sy), sr)
        circle(stage, (255, 196, 122), (sx, sy), sr - 12)
        circle(stage, (255, 226, 154), (sx, sy), sr - 27)
        for cut_y in range(sy + 6, sy + sr, 13):
            half = math.sqrt(max(0, sr * sr - (cut_y - sy) ** 2))
            line(stage, sky_at(cut_y), (sx - half, cut_y), (sx + half, cut_y), 5)
        # Soft clouds
        for cx, cy, w, h in ((120, 118, 120, 26), (196, 142, 80, 18), (760, 112, 110, 22), (84, 180, 70, 16)):
            pg.draw.ellipse(stage, (133, 69, 133), (cx - w // 2, cy - h // 2, w, h))
            pg.draw.ellipse(stage, (157, 82, 142), (cx - w // 2 + 16, cy - h // 2, w - 40, max(6, h - 8)))
        # Mountain layers
        far = [(0, 332), (82, 286), (152, 318), (250, 258), (350, 325), (455, 284), (550, 332), (640, 300), (748, 326), (840, 278), (880, 304), (880, GROUND), (0, GROUND)]
        pg.draw.polygon(stage, (60, 40, 95), far)
        near = [(0, 348), (118, 316), (226, 342), (336, 306), (452, 348), (582, 318), (694, 344), (806, 308), (880, 334), (880, GROUND), (0, GROUND)]
        pg.draw.polygon(stage, (38, 28, 72), near)

        def pagoda(cx, base_y, scale):
            dark, pillar, roof_hi = (25, 20, 52), (101, 43, 66), (236, 109, 112)
            def p(x, y):
                return (round(cx + x * scale), round(base_y + y * scale))
            rect(stage, dark, (*p(-48, -6), round(96 * scale), round(10 * scale)))
            for offset in (-32, 0, 32):
                rect(stage, pillar, (*p(offset - 5, -58), round(10 * scale), round(54 * scale)))
                rect(stage, (150, 66, 84), (*p(offset - 5, -58), max(1, round(2 * scale)), round(54 * scale)))
            for yy, half in ((-58, 62), (-88, 48), (-114, 34)):
                pg.draw.polygon(stage, (21, 17, 48), [p(-half, yy), p(0, yy - 24), p(half, yy), p(half - 7, yy + 7), p(-half + 7, yy + 7)])
                line(stage, roof_hi, p(-half + 4, yy + 1), p(half - 4, yy + 1), 2)
            rect(stage, dark, (*p(-18, -84), round(36 * scale), round(26 * scale)))
            line(stage, (255, 183, 95), p(0, -138), p(0, -122), max(2, round(3 * scale)))
            circle(stage, (255, 183, 95), p(0, -140), max(2, round(3 * scale)))

        pagoda(106, 362, 1.0)
        pagoda(780, 358, 0.82)
        # Hanging lanterns
        for lx, ly in ((58, 132), (824, 132)):
            line(stage, (35, 28, 56), (lx, 0), (lx, ly - 24), 2)
            pg.draw.ellipse(stage, (110, 28, 48), (lx - 19, ly - 25, 38, 50))
            pg.draw.ellipse(stage, (232, 73, 68), (lx - 16, ly - 22, 32, 44))
            pg.draw.ellipse(stage, (255, 142, 91), (lx - 8, ly - 12, 13, 20))
            for dy in (-18, 0, 18):
                line(stage, (142, 39, 48), (lx - 16, ly + dy), (lx + 16, ly + dy), 2)
            rect(stage, (255, 183, 95), (lx - 9, ly - 29, 18, 5))
            rect(stage, (255, 183, 95), (lx - 7, ly + 22, 14, 4))
            line(stage, (255, 183, 95), (lx, ly + 26), (lx, ly + 38), 2)

        # Fighting platform / wooden floor
        rect(stage, (52, 29, 48), (0, GROUND, W, H - GROUND))
        rect(stage, (75, 43, 61), (0, GROUND + 9, W, 2))
        for x in range(-40, W + 80, 56):
            line(stage, (41, 23, 42), (x, GROUND), (440 + (x - 440) * 0.42, GROUND + 12), 1)
            line(stage, (41, 23, 42), (x, H), (440 + (x - 440) * 0.55, GROUND + 16), 1)
        line(stage, (255, 187, 102), (0, GROUND), (W, GROUND), 4)
        line(stage, (130, 72, 73), (0, GROUND + 4), (W, GROUND + 4), 2)
        return stage

    # ---------- round management ----------
    def _reset_fighters(self):
        self.player = Fighter(300, 1, (48, 202, 224), (22, 109, 148), (166, 247, 250), (255, 207, 88), "PLAYER")
        self.cpu = Fighter(590, -1, (230, 80, 130), (128, 37, 86), (255, 168, 197), (255, 156, 79), "RIVAL")
        self.round_time = ROUND_TIME
        self.projectiles.clear()
        self.particles.clear()
        self.ai_timer = 0.35
        self.ai_move = 0
        self.ai_block_timer = 0.0

    def _start_round(self, number):
        self.round_num = number
        self._reset_fighters()
        self.phase = "intro"
        self.phase_timer = 1.25
        self.announce = f"ROUND {number}"
        self.announce_timer = 1.25

    def _end_round(self, winner, title):
        if self.phase != "fight":
            return
        self.phase = "ko" if title == "K.O." else "timeover"
        self.phase_timer = 1.75
        self.round_winner = winner
        self.announce = title
        self.announce_timer = 1.75
        self.projectiles.clear()
        self.ai_block_timer = 0.0
        self.ai_move = 0
        for f in (self.player, self.cpu):
            f.blocking = False
            f.crouching = False
            f.attack = None
        if title == "K.O." and winner in ("player", "cpu"):
            loser = self.cpu if winner == "player" else self.player
            winner_fighter = self.player if winner == "player" else self.cpu
            loser.knock = (280.0 if loser.x >= winner_fighter.x else -280.0)
            loser.stun = 2.0

    def _finish_round(self):
        if self.round_winner == "player":
            self.player_rounds += 1
        elif self.round_winner == "cpu":
            self.cpu_rounds += 1
        self.round_winner = None
        if self.player_rounds >= 2 or self.cpu_rounds >= 2 or self.round_num >= 5:
            if self.player_rounds > self.cpu_rounds:
                self.result = "YOU WIN"
                self.score += 1000
            elif self.cpu_rounds > self.player_rounds:
                self.result = "YOU LOSE"
            else:
                self.result = "DRAW"
            self.best = max(self.best, self.score)
            return
        self._start_round(self.round_num + 1)

    def _projectile_at(self, x):
        for p in self.projectiles:
            if abs(p["x"] - x) < 18 and abs(p["y"] - (GROUND - 62)) < 24:
                return p
        return None

    def _try_jump(self, f, direction):
        if self.phase != "fight" or f.in_air or f.attack or f.stun > 0 or f.blocking:
            return
        f.in_air = True
        f.y = 0.01
        f.vy = 430.0
        f.vx = direction * 175.0
        f.crouching = False

    def _try_attack(self, f, kind):
        if self.phase != "fight" or f.attack or f.stun > 0:
            return
        if f is self.player and f.blocking:
            return
        if kind == "special":
            if f.in_air or f.special_cd > 0:
                return
            f.special_cd = 1.45
        if kind == "air":
            if not f.in_air or f.air_attack_used:
                return
            f.air_attack_used = True
        elif f.in_air:
            return
        f.attack = {"kind": kind, "elapsed": 0.0, "hit": False, "spawned": False}
        f.blocking = False
        f.crouching = False

    def key(self, k):
        if self.phase != "fight" or self.result:
            return
        p = self.player
        if k in (pg.K_z, pg.K_j, pg.K_q):
            self._try_attack(p, "jab")
        elif k in (pg.K_x, pg.K_k):
            self._try_attack(p, "air" if p.in_air else "kick")
        elif k in (pg.K_c, pg.K_l):
            self._try_attack(p, "special")
        elif k in (pg.K_UP, pg.K_w):
            self._try_jump(p, p.move_dir)

    # ---------- simulation ----------
    def _hurtbox(self, f):
        if f.hp <= 0:
            height = 36
            return pg.Rect(round(f.x - 40), GROUND - height, 80, height)
        height = 78 if (f.crouching and not f.in_air) else 104
        top = GROUND - f.y - height
        return pg.Rect(round(f.x - 21), round(top), 42, height)

    def _hitbox(self, f):
        kind = f.attack["kind"]
        fy = GROUND - f.y
        if kind == "jab":
            front = f.x + f.facing * 12
            x = front if f.facing > 0 else front - 74
            return pg.Rect(round(x), round(fy - 104), 74, 26)
        if kind == "kick":
            front = f.x + f.facing * 14
            x = front if f.facing > 0 else front - 100
            return pg.Rect(round(x), round(fy - 82), 100, 46)
        front = f.x + f.facing * 8
        x = front if f.facing > 0 else front - 78
        return pg.Rect(round(x), round(fy - 46), 78, 52)

    def _spawn_projectile(self, f):
        owner = "player" if f is self.player else "cpu"
        self.projectiles.append(
            {
                "x": f.x + f.facing * 44,
                "y": GROUND - 62,
                "dir": f.facing,
                "owner": owner,
                "color": f.color,
                "light": f.light,
                "t": 0.0,
            }
        )

    def _burst(self, x, y, color, count=9, speed=180.0):
        for _ in range(count):
            angle = self.rng.uniform(0, 6.283)
            mag = self.rng.uniform(speed * 0.25, speed)
            self.particles.append([x, y, math.cos(angle) * mag, math.sin(angle) * mag - 30, 0.30, self.rng.uniform(0.22, 0.45), color, self.rng.choice((3, 4, 5))])

    def _resolve_hit(self, attacker, defender, spec, direction=None):
        if self.phase != "fight" or defender.hp <= 0:
            return
        blocked = defender.blocking and not defender.in_air and defender.attack is None and defender.stun <= 0
        damage = spec["damage"]
        if blocked:
            damage = max(1, round(damage * 0.15))
        else:
            defender.attack = None
            defender.stun = max(defender.stun, spec["stun"])
        defender.hp = max(0, defender.hp - damage)
        push_dir = direction if direction is not None else attacker.facing
        defender.knock = push_dir * spec["push"] * (0.35 if blocked else 1.0)
        if blocked:
            defender.stun = max(defender.stun, 0.10)
            defender.flash = 0.05
            self._burst(defender.x + (22 if push_dir < 0 else -22), GROUND - defender.y - 64, (170, 236, 255), 6, 130)
        else:
            defender.flash = 0.14
            self._burst(defender.x - push_dir * 8, GROUND - defender.y - 68, WHITE, 8, 190)
            self._burst(defender.x - push_dir * 8, GROUND - defender.y - 68, GOLD, 5, 140)
        if attacker is self.player:
            self.score += damage
            self.best = max(self.best, self.score)
        self.shake = max(self.shake, 0.10 if blocked else min(0.22, 0.08 + damage * 0.008))
        if defender.hp <= 0:
            winner = "player" if defender is self.cpu else "cpu"
            self._end_round(winner, "K.O.")

    def _auto_face(self):
        p, c = self.player, self.cpu
        if not p.in_air and not p.attack and p.stun <= 0:
            p.facing = 1 if c.x >= p.x else -1
        if not c.in_air and not c.attack and c.stun <= 0:
            c.facing = 1 if p.x >= c.x else -1

    def _control_player(self, dt, keys):
        p = self.player
        if p.stun > 0 or p.attack:
            if p.stun > 0:
                p.blocking = False
                p.crouching = False
            return
        if p.in_air:
            p.blocking = False
            p.crouching = False
            p.move_dir = 0
            return
        left = keys[pg.K_LEFT] or keys[pg.K_a]
        right = keys[pg.K_RIGHT] or keys[pg.K_d]
        crouch = keys[pg.K_DOWN] or keys[pg.K_s]
        block = keys[pg.K_SPACE]
        p.crouching = bool(crouch)
        p.blocking = bool(block)
        direction = int(right) - int(left)
        p.move_dir = direction
        if p.blocking or p.crouching:
            p.move_dir = 0
            return
        if direction:
            p.x += direction * 190.0 * dt
            p.walk_phase += dt * 11.0

    def _control_cpu(self, dt):
        c, p = self.cpu, self.player
        if self.debug_cpu_passive:
            return
        if c.stun > 0 or c.attack:
            c.blocking = False
            c.move_dir = 0
            return
        if c.in_air:
            c.blocking = False
            return
        self.ai_timer -= dt
        self.ai_block_timer = max(0.0, self.ai_block_timer - dt)
        distance = abs(p.x - c.x)
        toward = 1 if p.x > c.x else -1

        # read the player's attack startup and sometimes guard
        if self.ai_block_timer <= 0:
            if (
                p.attack
                and p.attack["kind"] in ("jab", "kick")
                and distance < 135
                and p.attack["elapsed"] < 0.10
                and self.rng.random() < 0.60
            ):
                self.ai_block_timer = 0.36
                self.ai_move = 0
                self.ai_timer = max(self.ai_timer, 0.40)
            for proj in self.projectiles:
                if proj["owner"] == "player" and 40 < (c.x - proj["x"]) * proj["dir"] < 190:
                    roll = self.rng.random()
                    if roll < 0.28 and c.special_cd <= 0 and not c.attack:
                        self._try_attack(c, "special")
                        self.ai_timer = 0.8
                    elif roll < 0.80:
                        self.ai_block_timer = 0.40
                    elif roll < 0.90:
                        self._try_jump(c, -proj["dir"])
                    else:
                        self._try_jump(c, 0)
                    break
        if self.ai_block_timer > 0:
            c.blocking = True
            c.crouching = False
            c.move_dir = 0
            return
        c.blocking = False
        c.crouching = False

        if self.ai_timer <= 0 and not c.attack and not c.in_air:
            roll = self.rng.random()
            if distance > 240:
                if c.special_cd <= 0 and roll < 0.36:
                    self._try_attack(c, "special")
                    self.ai_timer = 0.90
                else:
                    self.ai_move = toward
                    self.ai_timer = self.rng.uniform(0.28, 0.50)
            elif distance > 125:
                if c.special_cd <= 0 and roll < 0.23:
                    self._try_attack(c, "special")
                    self.ai_timer = 0.90
                else:
                    self.ai_move = toward
                    self.ai_timer = self.rng.uniform(0.22, 0.42)
            elif distance >= 64:
                if roll < 0.42:
                    self._try_attack(c, "jab")
                    self.ai_timer = self.rng.uniform(0.46, 0.72)
                elif roll < 0.72:
                    self._try_attack(c, "kick")
                    self.ai_timer = self.rng.uniform(0.68, 0.95)
                elif roll < 0.88:
                    self.ai_block_timer = 0.34
                    self.ai_timer = 0.55
                else:
                    self.ai_move = -toward
                    self.ai_timer = 0.34
            else:
                if roll < 0.36:
                    self._try_attack(c, "jab")
                    self.ai_timer = 0.52
                elif roll < 0.55:
                    self.ai_move = -toward
                    self.ai_timer = 0.32
                elif roll < 0.70 and c.special_cd <= 0:
                    self._try_attack(c, "special")
                    self.ai_timer = 0.9
                else:
                    self.ai_block_timer = 0.30
                    self.ai_timer = 0.42

        if not c.attack and not c.in_air and self.ai_move:
            c.x += self.ai_move * 176.0 * dt
            c.walk_phase += dt * 10.0

    def _advance_fighter(self, f, dt):
        f.flash = max(0.0, f.flash - dt)
        f.special_cd = max(0.0, f.special_cd - dt)
        if f.stun > 0:
            f.stun = max(0.0, f.stun - dt)
            f.x += f.knock * dt
            f.knock *= max(0.0, 1.0 - 6.0 * dt)
            f.attack = None
            if f.stun <= 0:
                f.knock = 0.0
        if f.attack:
            attack = f.attack
            spec = ATTACKS[attack["kind"]]
            attack["elapsed"] += dt
            if spec.get("projectile") and not attack["spawned"] and attack["elapsed"] >= spec["startup"]:
                attack["spawned"] = True
                self._spawn_projectile(f)
            if attack["elapsed"] >= spec["startup"] + spec["active"] + spec["recover"]:
                f.attack = None
        if f.in_air:
            f.y += f.vy * dt
            f.vy -= GRAVITY * dt
            f.x += f.vx * dt
            if f.y <= 0 and f.vy < 0:
                f.y = 0.0
                f.vy = 0.0
                f.vx = 0.0
                f.in_air = False
                f.air_attack_used = False
                if f.attack and f.attack["kind"] == "air":
                    f.attack = None
        f.x = clamp(f.x, LEFT_BOUND, RIGHT_BOUND)

    def _separate(self):
        p, c = self.player, self.cpu
        dx = c.x - p.x
        if abs(dx) >= 50:
            return
        sign = 1 if dx >= 0 else -1
        overlap = 50 - abs(dx)
        p.x = clamp(p.x - sign * overlap * 0.5, LEFT_BOUND, RIGHT_BOUND)
        c.x = clamp(c.x + sign * overlap * 0.5, LEFT_BOUND, RIGHT_BOUND)
        dx = c.x - p.x
        if abs(dx) < 50:
            sign = 1 if dx >= 0 else -1
            overlap = 50 - abs(dx)
            p.x = clamp(p.x - sign * overlap, LEFT_BOUND, RIGHT_BOUND)
            c.x = clamp(c.x + sign * overlap, LEFT_BOUND, RIGHT_BOUND)

    def _check_melee(self):
        for attacker, defender in ((self.player, self.cpu), (self.cpu, self.player)):
            if self.phase != "fight":
                break
            attack = attacker.attack
            if not attack or attack["hit"] or attack["kind"] == "special":
                continue
            spec = ATTACKS[attack["kind"]]
            if (
                spec["startup"] <= attack["elapsed"] <= spec["startup"] + spec["active"]
                and self._hitbox(attacker).colliderect(self._hurtbox(defender))
            ):
                attack["hit"] = True
                self._resolve_hit(attacker, defender, spec)

    def _update_projectiles(self, dt):
        for proj in self.projectiles[:]:
            proj["x"] += proj["dir"] * 405.0 * dt
            proj["t"] += dt
            if proj["x"] < -45 or proj["x"] > W + 45:
                self.projectiles.remove(proj)
        wiped = set()
        for i, a in enumerate(self.projectiles):
            if i in wiped:
                continue
            for j in range(i + 1, len(self.projectiles)):
                if j in wiped:
                    continue
                b = self.projectiles[j]
                if a["owner"] != b["owner"] and math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < 25:
                    self._burst((a["x"] + b["x"]) / 2, a["y"], WHITE, 12, 220)
                    wiped.update((i, j))
                    break
        if wiped:
            self.projectiles = [p for idx, p in enumerate(self.projectiles) if idx not in wiped]
        for proj in self.projectiles[:]:
            if self.phase != "fight":
                break
            defender = self.cpu if proj["owner"] == "player" else self.player
            attacker = self.player if proj["owner"] == "player" else self.cpu
            box = pg.Rect(round(proj["x"] - 12), round(proj["y"] - 12), 24, 24)
            if box.colliderect(self._hurtbox(defender)):
                self._burst(proj["x"], proj["y"], proj["color"], 10, 190)
                if proj in self.projectiles:
                    self.projectiles.remove(proj)
                self._resolve_hit(attacker, defender, PROJECTILE_SPEC, direction=proj["dir"])

    def _update_effects(self, dt):
        self.shake = max(0.0, self.shake - dt)
        if self.announce_timer > 0:
            self.announce_timer -= dt
        for p in self.particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 300 * dt
            p[5] -= dt
            if p[5] <= 0:
                self.particles.remove(p)

    def update(self, dt, keys):
        self.time += dt
        self._update_effects(dt)
        if self.result:
            return
        if self.phase == "intro":
            self.phase_timer -= dt
            if self.phase_timer <= 0:
                self.phase = "fight"
                self.announce = "FIGHT!"
                self.announce_timer = 0.70
            return
        if self.phase in ("ko", "timeover"):
            for f in (self.player, self.cpu):
                # let the loser stagger backwards and airborne fighters land
                if f.stun > 0:
                    f.stun = max(0.0, f.stun - dt)
                    f.x += f.knock * dt
                    f.knock *= max(0.0, 1.0 - 6.0 * dt)
                    f.x = clamp(f.x, LEFT_BOUND, RIGHT_BOUND)
                if f.in_air:
                    f.y += f.vy * dt
                    f.vy -= GRAVITY * dt
                    f.x = clamp(f.x + f.vx * dt, LEFT_BOUND, RIGHT_BOUND)
                    if f.y <= 0 and f.vy < 0:
                        f.y, f.vy, f.vx, f.in_air = 0.0, 0.0, 0.0, False
            self.phase_timer -= dt
            if self.phase_timer <= 0:
                self._finish_round()
            return

        self.round_time -= dt
        self._auto_face()
        self._control_player(dt, keys)
        self._control_cpu(dt)
        self._advance_fighter(self.player, dt)
        self._advance_fighter(self.cpu, dt)
        self._separate()
        self._check_melee()
        if self.phase == "fight":
            self._update_projectiles(dt)
        if self.phase == "fight" and self.round_time <= 0:
            self.round_time = 0.0
            if self.player.hp > self.cpu.hp:
                winner = "player"
            elif self.cpu.hp > self.player.hp:
                winner = "cpu"
            else:
                winner = None
            self._end_round(winner, "TIME UP")

    # ---------- drawing ----------
    def _limb(self, s, points, color, width):
        if len(points) > 1:
            pg.draw.lines(s, OUTLINE, False, points, width + 4)
            pg.draw.lines(s, color, False, points, width)
        for point in points:
            circle(s, OUTLINE, point, width // 2 + 2)
            circle(s, color, point, width // 2)

    def _joint(self, s, point, radius, color):
        circle(s, OUTLINE, point, radius + 2)
        circle(s, color, point, radius)

    def _draw_ko(self, s, f):
        x, y = f.x, GROUND
        gi = WHITE if f.flash > 0 else f.color
        pg.draw.ellipse(s, (16, 11, 28), pg.Rect(x - 55, y - 8, 110, 14))
        # body lying on the floor
        self._limb(s, [(x + 28 * f.facing, y - 14), (x - 14 * f.facing, y - 18)], gi, 25)
        self._limb(s, [(x - 10 * f.facing, y - 16), (x - 34 * f.facing, y - 8), (x - 48 * f.facing, y - 13)], f.dark, 10)
        self._limb(s, [(x - 10 * f.facing, y - 16), (x - 26 * f.facing, y - 23), (x - 44 * f.facing, y - 24)], f.dark, 10)
        self._joint(s, (x - 44 * f.facing, y - 22), 14, (250, 200, 156))
        pg.draw.ellipse(s, (35, 27, 47), pg.Rect(x - 58 * f.facing if f.facing > 0 else x + 30, y - 38, 28, 14))
        line(s, f.headband, (x - 55 * f.facing, y - 25), (x - 66 * f.facing, y - 12), 4)

    def _draw_fighter(self, s, f):
        if f.hp <= 0:
            self._draw_ko(s, f)
            return
        x = f.x
        feet_y = GROUND - f.y
        facing = f.facing
        crouch = f.crouching and not f.in_air
        attack_kind = f.attack["kind"] if f.attack else None
        spec = ATTACKS.get(attack_kind)
        if f.attack is not None and spec is not None:
            # ease out into the strike, hold, then ease back during recovery
            if f.attack["elapsed"] < spec["startup"]:
                strike = 0.25 * (f.attack["elapsed"] / max(0.001, spec["startup"]))
            elif f.attack["elapsed"] < spec["startup"] + spec["active"]:
                strike = 0.25 + 0.75 * clamp((f.attack["elapsed"] - spec["startup"]) / max(0.001, spec["active"]), 0, 1)
            else:
                tail = clamp((f.attack["elapsed"] - spec["startup"] - spec["active"]) / max(0.001, spec["recover"]), 0, 1)
                strike = 1.0 - 0.55 * tail
        else:
            strike = 0.0

        flash = f.flash > 0
        gi = WHITE if flash else f.color
        dark = (245, 245, 255) if flash else f.dark
        light = (245, 245, 255) if flash else f.light
        skin = (255, 235, 222) if flash else (250, 200, 154)
        skin_shadow = (255, 225, 210) if flash else (222, 164, 116)
        hair = (35, 27, 47) if not flash else (230, 230, 245)

        # ground shadow
        pg.draw.ellipse(s, (17, 12, 30), pg.Rect(round(x - 34), GROUND - 5, 68, 12))
        if f.in_air:
            # motion streak / landing ellipse shrinks while airborne
            pg.draw.ellipse(s, (24, 17, 39), pg.Rect(round(x - 24), GROUND - 3, 48, 7))

        bob = math.sin(self.time * 4.0 + (0.0 if f is self.player else 1.9)) * 1.6 if not f.in_air and not crouch and attack_kind is None else 0.0
        lean = -facing * 8.0 if f.stun > 0 else 0.0
        if attack_kind == "kick":
            lean = -facing * 6.0 * strike
        if attack_kind == "special":
            lean = -facing * 3.0 * strike
        if crouch:
            hip = (x + lean * 0.5, feet_y - 29)
            shoulder = (x + lean, feet_y - 57 + bob)
            head_c = (x + facing * 2 + lean, feet_y - 72 + bob)
            front_foot = (x + facing * 22, feet_y)
            back_foot = (x - facing * 20, feet_y)
            front_knee = (x + facing * 23, feet_y - 15)
            back_knee = (x - facing * 18, feet_y - 14)
        elif f.in_air:
            hip = (x, feet_y - 46)
            shoulder = (x + facing * 2, feet_y - 82)
            head_c = (x + facing * 4, feet_y - 99)
            front_foot = (x + facing * 20, feet_y - 8)
            back_foot = (x - facing * 16, feet_y - 2)
            front_knee = (x + facing * 22, feet_y - 26)
            back_knee = (x - facing * 16, feet_y - 23)
        else:
            hip = (x + lean * 0.5, feet_y - 46 + bob)
            shoulder = (x + lean, feet_y - 83 + bob)
            head_c = (x + facing * 3 + lean, feet_y - 100 + bob)
            front_foot = (x + facing * 18, feet_y)
            back_foot = (x - facing * 17, feet_y)
            front_knee = (x + facing * 18, feet_y - 23)
            back_knee = (x - facing * 15, feet_y - 23)

        # back arm and back leg in shade
        if f.blocking:
            self._limb(s, [shoulder, (x + facing * 18, shoulder[1] + 14), (x + facing * 24, head_c[1] + 6)], gi, 10)
            self._joint(s, (x + facing * 24, head_c[1] + 6), 7, light)
        else:
            back_elbow = (shoulder[0] - facing * 16, shoulder[1] + 20)
            back_fist = (head_c[0] - facing * 2, head_c[1] + 16)
            if attack_kind in ("jab", "kick"):
                back_elbow = (shoulder[0] - facing * 18, shoulder[1] + 17)
                back_fist = (shoulder[0] + facing * 3, shoulder[1] + 4)
            self._limb(s, [shoulder, back_elbow, back_fist], dark, 10)
            self._joint(s, back_fist, 7, skin_shadow)
        self._limb(s, [hip, back_knee, back_foot], dark, 13)
        self._joint(s, back_foot, 8, (48, 38, 66))

        # torso and belt
        self._limb(s, [hip, shoulder], gi, 27)
        if attack_kind == "special" and strike > 0.2:
            circle(s, (185, 250, 255), shoulder, 15)
        belt_y = hip[1] - 4
        line(s, OUTLINE, (hip[0] - 14, belt_y), (hip[0] + 14, belt_y), 8)
        line(s, (255, 207, 88) if f is self.player else (255, 156, 79), (hip[0] - 13, belt_y), (hip[0] + 13, belt_y), 4)
        # gi lapel
        line(s, OUTLINE, (shoulder[0] - facing * 5, shoulder[1] + 3), (hip[0] + facing * 2, hip[1] - 7), 5)
        line(s, light, (shoulder[0] - facing * 5, shoulder[1] + 3), (hip[0] + facing * 2, hip[1] - 7), 2)

        # front leg
        if attack_kind == "kick":
            kick_knee = (x + facing * (26 + 22 * strike), feet_y - 46 - 12 * strike)
            kick_foot = (x + facing * (30 + 78 * strike), feet_y - 38 - 16 * strike)
            self._limb(s, [hip, kick_knee, kick_foot], gi, 13)
            self._joint(s, kick_foot, 9, light)
        elif attack_kind == "air":
            air_knee = (x + facing * (24 + 8 * strike), feet_y - 28)
            air_foot = (x + facing * (34 + 34 * strike), feet_y - 12 - 8 * strike)
            self._limb(s, [hip, air_knee, air_foot], gi, 13)
            self._joint(s, air_foot, 9, (48, 38, 66))
        else:
            self._limb(s, [hip, front_knee, front_foot], gi, 13)
            self._joint(s, front_foot, 8, (48, 38, 66))

        # head
        hx, hy = head_c
        self._joint(s, (hx, hy), 14, skin)
        # hair / cap shape (upper dome)
        hair_pts = [(hx - facing * 16, hy - 2)]
        for step in range(9):
            angle = math.pi + math.pi * step / 8
            hair_pts.append((round(hx + math.cos(angle) * 16), round(hy - 2 + math.sin(angle) * 17)))
        hair_pts.append((hx + facing * 14, hy - 3))
        pg.draw.polygon(s, hair, hair_pts)
        # headband and trailing ribbon
        wave = math.sin(self.time * 8 + (0 if f is self.player else 1.4)) * 3
        line(s, OUTLINE, (hx - facing * 12, hy - 5), (hx - facing * 30, hy - 2 + wave), 6)
        line(s, f.headband, (hx - facing * 12, hy - 5), (hx - facing * 30, hy - 2 + wave), 3)
        line(s, f.headband, (hx - facing * 10, hy - 6), (hx + facing * 10, hy - 6), 4)
        # face
        circle(s, (32, 25, 45), (hx + facing * 4, hy - 1), 2)
        line(s, (32, 25, 45), (hx + facing * 0, hy - 5), (hx + facing * 8, hy - 4), 2)
        if f.stun > 0:
            line(s, (120, 40, 50), (hx + facing * 5, hy + 5), (hx + facing * 9, hy + 7), 2)
        else:
            line(s, (120, 40, 50), (hx + facing * 5, hy + 7), (hx + facing * 9, hy + 6), 2)

        # front arm / strike
        if f.blocking:
            self._limb(s, [shoulder, (x + facing * 20, shoulder[1] + 12), (x + facing * 30, shoulder[1] + 30)], light, 11)
            self._joint(s, (x + facing * 30, shoulder[1] + 30), 8, (215, 243, 255))
            pg.draw.arc(s, BLUE, pg.Rect(round(x + facing * 22 - 24), round(shoulder[1] - 12), 48, 68), -0.9 if facing > 0 else 1.1, 0.9 if facing > 0 else 2.9, 3)
        elif attack_kind == "jab":
            fist = (shoulder[0] + facing * (28 + 52 * strike), shoulder[1] + 5)
            self._limb(s, [shoulder, ((shoulder[0] + fist[0]) / 2, shoulder[1] + 10), fist], gi, 11)
            self._joint(s, fist, 9, light)
        elif attack_kind == "special":
            if strike < 0.25:
                hand = (shoulder[0] - facing * 14, shoulder[1] + 22)
            else:
                hand = (shoulder[0] + facing * (20 + 24 * strike), shoulder[1] + 10)
            self._limb(s, [shoulder, ((shoulder[0] + hand[0]) / 2, shoulder[1] + 16), hand], gi, 11)
            self._joint(s, hand, 9, light)
            glow = 6 + 4 * math.sin(self.time * 22) if strike > 0.25 else 0
            if glow > 0:
                circle(s, f.dark, hand, int(glow + 5))
                circle(s, f.light, hand, int(glow + 2))
                circle(s, WHITE, hand, int(glow * 0.55))
        else:
            if crouch:
                elbow = (shoulder[0] + facing * 8, shoulder[1] + 16)
                fist = (shoulder[0] + facing * 28, shoulder[1] + 12)
            else:
                elbow = (shoulder[0] + facing * 15, shoulder[1] + 19)
                fist = (head_c[0] + facing * 19, head_c[1] + 13 + bob)
            self._limb(s, [shoulder, elbow, fist], gi, 11)
            self._joint(s, fist, 8, light)

        if attack_kind in ("jab", "kick", "air") and strike > 0.5:
            # sharp impact streak in front of the strike
            if attack_kind == "jab":
                p1 = (shoulder[0] + facing * 86, shoulder[1] + 3)
                p2 = (shoulder[0] + facing * 96, shoulder[1] + 11)
            elif attack_kind == "kick":
                p1 = (x + facing * 118, feet_y - 60)
                p2 = (x + facing * 128, feet_y - 40)
            else:
                p1 = (x + facing * 96, feet_y - 32)
                p2 = (x + facing * 104, feet_y - 50)
            line(s, light, p1, p2, 4)

    def _draw_projectile(self, s, prog):
        x, y, direction = prog["x"], prog["y"], prog["dir"]
        for i in range(5, 0, -1):
            tx = x - direction * i * 10
            radius = max(2, 10 - i * 1.6)
            circle(s, prog["color"], (round(tx), round(y + math.sin(prog["t"] * 30 - i) * 2)), int(radius))
        pulse = 1 + 0.10 * math.sin(prog["t"] * 28)
        circle(s, (23, 27, 65), (round(x), round(y)), int(17 * pulse))
        circle(s, prog["color"], (round(x), round(y)), int(13 * pulse))
        circle(s, prog["light"], (round(x - direction * 2), round(y - 2)), int(8 * pulse))
        circle(s, WHITE, (round(x - direction * 3), round(y - 3)), int(4 * pulse))
        pg.draw.arc(s, WHITE, pg.Rect(round(x) - 15, round(y) - 15, 30, 30), prog["t"] * 10, prog["t"] * 10 + 1.7, 2)
        pg.draw.arc(s, prog["light"], pg.Rect(round(x) - 17, round(y) - 17, 34, 34), -prog["t"] * 8, -prog["t"] * 8 + 1.2, 2)

    def _draw_hud(self, s):
        s.blit(self.hud_panel, (0, 0))
        # health bars
        bar_w, bar_h = 384, 20
        for x, f, fill_color in ((28, self.player, (72, 220, 240)), (W - 28 - bar_w, self.cpu, (255, 108, 152))):
            rect(s, (15, 18, 35), (x - 3, 22 - 3, bar_w + 6, bar_h + 6), border_radius=7)
            rect(s, (42, 39, 74), (x, 22, bar_w, bar_h), border_radius=5)
            ratio = clamp(f.hp / 100, 0, 1)
            width = int((bar_w - 4) * ratio)
            color = (255, 92, 96) if f.hp <= 25 and int(self.time * 8) % 2 == 0 else fill_color
            if width > 0:
                if f is self.player:
                    rect(s, color, (x + 2, 24, width, bar_h - 4), border_radius=4)
                    rect(s, tuple(min(255, c + 55) for c in color), (x + 5, 26, max(0, width - 6), 4), border_radius=2)
                else:
                    rect(s, color, (x + bar_w - 2 - width, 24, width, bar_h - 4), border_radius=4)
                    rect(s, tuple(min(255, c + 55) for c in color), (x + bar_w - 2 - width + 3, 26, max(0, width - 6), 4), border_radius=2)
            pg.draw.rect(s, (232, 236, 255), (x, 22, bar_w, bar_h), 2, border_radius=5)
        # names, round pips, timer
        text(s, self.player.name, 32, 48, 22, WHITE)
        text(s, self.cpu.name, W - 32 - font(22).size(self.cpu.name)[0], 48, 22, WHITE)
        for i in range(2):
            color = GOLD if i < self.player_rounds else (72, 72, 102)
            cx, cy = 130 + i * 20, 55
            pg.draw.polygon(s, color, [(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)])
            color = GOLD if i < self.cpu_rounds else (72, 72, 102)
            cx = W - 130 - i * 20
            pg.draw.polygon(s, color, [(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)])
        timer_color = (255, 110, 110) if self.round_time <= 10 else WHITE
        label = f"{max(0, math.ceil(self.round_time)):02d}"
        text(s, label, 436, 11, 58, (10, 10, 26), True)
        text(s, label, 440, 9, 58, timer_color, True)
        text(s, "ROUND " + str(self.round_num), 440, 56, 20, DIM, True)

        # special meters on the floor
        for x, f, label_x, align in ((28, self.player, 28, "left"), (W - 28 - 138, self.cpu, W - 28, "right")):
            ready = f.special_cd <= 0
            rect(s, (25, 19, 43), (x, 414, 138, 10), border_radius=5)
            pct = 1.0 if ready else clamp(1.0 - f.special_cd / 1.45, 0, 1)
            width = int(136 * pct)
            color = f.color if ready else f.dark
            if ready and int(self.time * 8) % 2 == 0:
                color = f.light
            if width > 0:
                if align == "left":
                    rect(s, color, (x + 1, 415, width, 8), border_radius=4)
                else:
                    rect(s, color, (x + 137 - width, 415, width, 8), border_radius=4)
            label = "SPECIAL READY" if ready else "CHARGING"
            label_x = label_x if align == "left" else label_x - font(17).size(label)[0]
            text(s, label, label_x, 426, 17, DIM)

    def draw(self, s):
        w = self.world
        w.blit(self.stage, (0, 0))
        for proj in self.projectiles:
            self._draw_projectile(w, proj)
        self._draw_fighter(w, self.cpu)
        self._draw_fighter(w, self.player)
        for p in self.particles:
            radius = max(1, int(p[7] * min(1.0, p[5] / 0.25)))
            circle(w, p[6], (round(p[0]), round(p[1])), radius)
        # blit world with a tiny hit shake
        shake_x = int(self.shake * 85 * math.sin(self.time * 90)) if self.shake > 0 else 0
        shake_y = int(self.shake * 55 * math.cos(self.time * 77)) if self.shake > 0 else 0
        s.fill((5, 5, 14))
        s.blit(w, (shake_x, shake_y))
        self._draw_hud(s)

        if not self.result and self.announce and self.announce_timer > 0:
            size = 92 if self.announce in ("K.O.", "FIGHT!") else 78
            text(s, self.announce, 444, 186, size, (10, 8, 25), True)
            text(s, self.announce, 440, 182, size, WHITE if self.phase == "fight" else GOLD, True)
