"""A polished, dependency-light Snake game built with pygame-ce."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

BOARD_SIZE = 24
CELL_SIZE = 24
BOARD_PX = BOARD_SIZE * CELL_SIZE
WINDOW_W, WINDOW_H = BOARD_PX + 36, 740
FPS = 60
START_SPEED = 8.0
MIN_SPEED = 14.0

BG = (10, 15, 23)
PANEL = (18, 27, 39)
BOARD = (13, 23, 33)
GRID = (19, 34, 46)
TEXT = (225, 235, 245)
MUTED = (119, 140, 160)
GREEN = (92, 224, 124)
BRIGHT_GREEN = (167, 255, 151)
RED = (255, 105, 105)
GOLD = (255, 206, 93)


@dataclass
class Particle:
    x: float
    y: float
    dx: float
    dy: float
    life: float


class SnakeGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Snake — Neon Garden")
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        self.clock = pygame.time.Clock()
        self.font_title = pygame.font.SysFont("segoeui", 34, bold=True)
        self.font_score = pygame.font.SysFont("segoeui", 20, bold=True)
        self.font_body = pygame.font.SysFont("segoeui", 16)
        self.font_small = pygame.font.SysFont("segoeui", 13)
        self.best = 0
        self.particles: list[Particle] = []
        self.reset()

    def reset(self) -> None:
        center = BOARD_SIZE // 2
        self.snake = [(center, center), (center - 1, center), (center - 2, center)]
        self.direction = (1, 0)
        self.next_direction = self.direction
        self.food = self.place_food()
        self.score = 0
        self.speed = START_SPEED
        self.move_timer = 0.0
        self.state = "playing"
        self.particles.clear()

    def place_food(self) -> tuple[int, int]:
        empty = [
            (x, y)
            for x in range(BOARD_SIZE)
            for y in range(BOARD_SIZE)
            if (x, y) not in self.snake
        ]
        return random.choice(empty)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type != pygame.KEYDOWN:
            return True
        if event.key in (pygame.K_ESCAPE,):
            return False
        if event.key == pygame.K_r:
            self.reset()
            return True
        if event.key == pygame.K_SPACE:
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"
            return True

        directions = {
            pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
            pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
            pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
            pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
        }
        if event.key in directions:
            candidate = directions[event.key]
            if candidate != (-self.direction[0], -self.direction[1]):
                self.next_direction = candidate
        return True

    def update(self, dt: float) -> None:
        for particle in self.particles[:]:
            particle.x += particle.dx * dt
            particle.y += particle.dy * dt
            particle.life -= dt
            if particle.life <= 0:
                self.particles.remove(particle)

        if self.state != "playing":
            return
        self.move_timer += dt
        if self.move_timer < 1 / self.speed:
            return
        self.move_timer = 0
        self.direction = self.next_direction
        hx, hy = self.snake[0]
        dx, dy = self.direction
        head = (hx + dx, hy + dy)
        eating = head == self.food
        body = self.snake if eating else self.snake[:-1]
        if (
            not 0 <= head[0] < BOARD_SIZE
            or not 0 <= head[1] < BOARD_SIZE
            or head in body
        ):
            self.state = "gameover"
            self.best = max(self.best, self.score)
            return

        self.snake.insert(0, head)
        if eating:
            self.score += 10
            self.best = max(self.best, self.score)
            self.speed = min(MIN_SPEED, START_SPEED + self.score / 30)
            self.spawn_particles(self.food)
            if len(self.snake) == BOARD_SIZE**2:
                self.state = "won"
                return
            self.food = self.place_food()
        else:
            self.snake.pop()

    def spawn_particles(self, cell: tuple[int, int]) -> None:
        cx = 18 + cell[0] * CELL_SIZE + CELL_SIZE / 2
        cy = 104 + cell[1] * CELL_SIZE + CELL_SIZE / 2
        for _ in range(12):
            self.particles.append(
                Particle(cx, cy, random.uniform(-55, 55), random.uniform(-55, 55), 0.45)
            )

    def rounded(self, rect: pygame.Rect, color: tuple[int, ...], radius: int = 12) -> None:
        pygame.draw.rect(self.screen, color, rect, border_radius=radius)

    def draw(self) -> None:
        self.screen.fill(BG)
        # Header
        title = self.font_title.render("SNAKE", True, BRIGHT_GREEN)
        self.screen.blit(title, (18, 18))
        subtitle = self.font_small.render("NEON GARDEN", True, MUTED)
        self.screen.blit(subtitle, (20, 59))
        score = self.font_score.render(f"{self.score:03d}", True, TEXT)
        best = self.font_small.render(f"BEST  {self.best:03d}", True, MUTED)
        self.screen.blit(best, (WINDOW_W - best.get_width() - 20, 25))
        self.screen.blit(score, (WINDOW_W - score.get_width() - 20, 47))

        board_rect = pygame.Rect(18, 104, BOARD_PX, BOARD_PX)
        self.rounded(board_rect, BOARD, 14)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(board_rect)
        for x in range(BOARD_SIZE + 1):
            pygame.draw.line(self.screen, GRID, (18 + x * CELL_SIZE, 104),
                             (18 + x * CELL_SIZE, 104 + BOARD_PX))
        for y in range(BOARD_SIZE + 1):
            pygame.draw.line(self.screen, GRID, (18, 104 + y * CELL_SIZE),
                             (18 + BOARD_PX, 104 + y * CELL_SIZE))

        pulse = (pygame.time.get_ticks() % 1100) / 1100
        fx, fy = self.food
        food_center = (18 + fx * CELL_SIZE + 12, 104 + fy * CELL_SIZE + 12)
        food_radius = int(6 + pulse * 2)
        pygame.draw.circle(self.screen, (95, 40, 58), food_center, food_radius + 5)
        pygame.draw.circle(self.screen, RED, food_center, food_radius)
        for index, (x, y) in enumerate(self.snake):
            rect = pygame.Rect(18 + x * CELL_SIZE + 2, 104 + y * CELL_SIZE + 2, 20, 20)
            color = BRIGHT_GREEN if index == 0 else GREEN
            self.rounded(rect, color, 7)
            if index == 0:
                eye_x = rect.x + (14 if self.direction[0] >= 0 else 6)
                eye_y = rect.y + (6 if self.direction[1] <= 0 else 14)
                pygame.draw.circle(self.screen, BOARD, (eye_x, eye_y), 2)
        for particle in self.particles:
            alpha = max(0, min(255, int(particle.life * 560)))
            dot = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*GOLD, alpha), (3, 3), 3)
            self.screen.blit(dot, (particle.x - 3, particle.y - 3))
        self.screen.set_clip(old_clip)

        hint = self.font_small.render(
            "ARROWS / WASD  MOVE     SPACE  PAUSE     R  RESTART     ESC  QUIT",
            True, MUTED,
        )
        self.screen.blit(hint, (18, 700))
        if self.state != "playing":
            overlay = pygame.Surface((BOARD_PX, BOARD_PX), pygame.SRCALPHA)
            overlay.fill((5, 10, 16, 185))
            self.screen.blit(overlay, board_rect.topleft)
            headline = {"paused": "PAUSED", "won": "YOU WIN", "gameover": "GAME OVER"}[self.state]
            color = TEXT if self.state == "paused" else RED
            label = self.font_title.render(headline, True, color)
            self.screen.blit(label, (18 + (BOARD_PX - label.get_width()) // 2, 330))
            prompt = "SPACE to continue" if self.state == "paused" else "R to play again"
            prompt_surface = self.font_body.render(prompt, True, TEXT)
            self.screen.blit(
                prompt_surface,
                (18 + (BOARD_PX - prompt_surface.get_width()) // 2, 375),
            )

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000
            for event in pygame.event.get():
                running = self.handle_event(event) and running
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()


def main() -> None:
    SnakeGame().run()


if __name__ == "__main__":
    main()
