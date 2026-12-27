"""Shared helpers and palette for the arcade games."""

from functools import lru_cache

import pygame as pg

W, H = 880, 440
INK, WHITE, DIM = "#090d1d", "#f4f6ff", "#a9b5d3"
MINT, GREEN, GOLD, CORAL, BLUE, PINK = (
    "#54f5ad",
    "#54f5ad",
    "#ffcf57",
    "#ff744f",
    "#55dcff",
    "#ff75ba",
)
RED, ORANGE = "#ff5252", "#ff9f43"

rect, circle, line = pg.draw.rect, pg.draw.circle, pg.draw.line
DIRS = {
    pg.K_UP: (0, -1),
    pg.K_DOWN: (0, 1),
    pg.K_LEFT: (-1, 0),
    pg.K_RIGHT: (1, 0),
}
DIRS.update(dict(zip((pg.K_w, pg.K_s, pg.K_a, pg.K_d), DIRS.values())))


@lru_cache(None)
def font(size):
    return pg.font.Font(None, size)


def text(s, label, x, y, size, color, center=False):
    img = font(size).render(label, True, color)
    s.blit(img, img.get_rect(center=(x, y)) if center else (x, y))


def text_fit(s, label, x, y, size, color, max_width=None, center=False):
    """Draw text, reducing the font size until it fits inside max_width."""
    if max_width is not None:
        while size > 10 and font(size).size(label)[0] > max_width:
            size -= 1
    text(s, label, x, y, size, color, center)


def horizontal(keys):
    return int(keys[pg.K_RIGHT] or keys[pg.K_d]) - int(
        keys[pg.K_LEFT] or keys[pg.K_a]
    )


def vertical(keys):
    return int(keys[pg.K_DOWN] or keys[pg.K_s]) - int(
        keys[pg.K_UP] or keys[pg.K_w]
    )


def rgb(color):
    """Convert a palette hex string to an RGB tuple."""
    if isinstance(color, str):
        return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
    return tuple(color)


class Game:
    score = 0
    result = ""

    def key(self, k):
        pass

    def update(self, dt, keys):
        pass

    def draw(self, s):
        pass
