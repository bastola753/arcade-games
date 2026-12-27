"""Classic grid-based Snake."""

import random

import pygame as pg

from .common import CORAL, DIRS, GOLD, MINT, WHITE, Game, circle, rect, text

COLS, ROWS, CELL = 44, 22, 20


class Snake(Game):
    name = "SNAKE"
    color = MINT
    goal = "Eat the fruit. Avoid the walls and your growing tail."
    controls = "Arrows / WASD   Steer"

    def __init__(self):
        self.body = [(19 - i, 11) for i in range(7)]
        self.direction = self.next_direction = (1, 0)
        self.food = (30, 11)
        self.timer = 0.0
        self.score = 0
        self.best = 0
        self.result = ""
        self.anim = 0.0

    def key(self, k):
        if k in DIRS:
            dx, dy = self.direction
            if DIRS[k] != (-dx, -dy):
                self.next_direction = DIRS[k]

    def update(self, dt, keys):
        self.anim += dt
        if self.result:
            return
        self.timer += dt
        period = max(0.064, 0.14 - self.score * 0.0004)
        if self.timer < period:
            return
        self.timer -= period
        self.direction = self.next_direction
        x, y = self.body[0]
        x, y = x + self.direction[0], y + self.direction[1]
        if not (0 <= x < COLS and 0 <= y < ROWS) or (x, y) in self.body[:-1]:
            self.result = "GAME OVER"
            return
        self.body.insert(0, (x, y))
        if (x, y) == self.food:
            self.score += 10
            self.best = max(self.best, self.score)
            occupied = set(self.body)
            free = [
                (i, j)
                for i in range(COLS)
                for j in range(ROWS)
                if (i, j) not in occupied
            ]
            self.food = random.choice(free) if free else None
            if not free:
                self.result = "BOARD FULL"
        else:
            self.body.pop()

    def draw(self, s):
        s.fill((5, 8, 18))
        for x in range(10, COLS * CELL, CELL):
            for y in range(10, ROWS * CELL, CELL):
                circle(s, (26, 36, 54), (x, y), 1)
        pg.draw.rect(s, (38, 58, 86), (0, 0, COLS * CELL, ROWS * CELL), 4, border_radius=12)
        for index, (x, y) in enumerate(self.body):
            if index == 0:
                color = WHITE
            else:
                color = (78, 216, 137) if (index // 3) % 2 else (96, 235, 154)
            block = pg.Rect(x * CELL + 1, y * CELL + 1, CELL - 2, CELL - 2)
            rect(s, color, block, border_radius=6)
            if index == 0:
                dx, dy = self.direction
                ex = block.centerx + dx * 4
                ey = block.centery + dy * 4
                offset_x, offset_y = -dy * 4, dx * 4
                circle(s, (10, 20, 28), (ex + offset_x, ey + offset_y), 2)
                circle(s, (10, 20, 28), (ex - offset_x, ey - offset_y), 2)
        if self.food:
            x, y = self.food
            cx, cy = x * CELL + 10, y * CELL + 10
            pulse = 1 + 0.08 * (1 + int(self.anim * 5) % 2)
            circle(s, CORAL, (cx, cy), int(9 * pulse))
            circle(s, GOLD, (cx - 3, cy - 3), 3)
            pg.draw.line(s, MINT, (cx, cy - 9), (cx + 4, cy - 13), 2)
        if self.result:
            text(s, self.result, 440, 200, 64, CORAL, True)
