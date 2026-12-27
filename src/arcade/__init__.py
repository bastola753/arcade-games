"""Pixel Arcade launcher."""

import pygame as pg

if __package__:
    from .games import DIM, GAMES, INK, WHITE, font, text, text_fit
else:  # VS Code's Run Python File
    from games import DIM, GAMES, INK, WHITE, font, text, text_fit


class Arcade:
    def __init__(self):
        pg.display.init()
        pg.font.init()
        pg.display.set_caption("Pixel Arcade")
        self.screen = pg.display.set_mode((960, 660))
        self.board = pg.Surface((880, 440))
        self.clock = pg.time.Clock()
        self.records = [0] * len(GAMES)
        self.cards = [pg.Rect(40, 142 + i * 86, 318, 74) for i in range(len(GAMES))]
        self.play = pg.Rect(394, 492, 526, 68)
        self.select(0)

    def select(self, index):
        self.index = index % len(GAMES)
        self.game = GAMES[self.index]()
        self.state = "menu"

    def start(self):
        self.game = GAMES[self.index]()
        self.state = "playing"

    def event(self, e):
        if e.type == pg.QUIT:
            return False
        if e.type == pg.WINDOWFOCUSLOST and self.state == "playing":
            self.state = "paused"
        if self.state == "menu" and e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for i, card in enumerate(self.cards):
                if card.collidepoint(e.pos):
                    self.select(i)
            if self.play.collidepoint(e.pos):
                self.start()
        if e.type != pg.KEYDOWN:
            return True
        k = e.key
        if k == pg.K_ESCAPE:
            if self.state == "menu":
                return False
            self.select(self.index)
        elif self.state == "menu":
            if k in (pg.K_UP, pg.K_w):
                self.select(self.index - 1)
            elif k in (pg.K_DOWN, pg.K_s):
                self.select(self.index + 1)
            elif pg.K_1 <= k <= pg.K_5:
                self.select(k - pg.K_1)
            elif k in (pg.K_RETURN, pg.K_SPACE):
                self.start()
        elif k == pg.K_r or (self.state == "finished" and k == pg.K_RETURN):
            self.start()
        elif k == pg.K_p and self.state != "finished":
            self.state = "playing" if self.state == "paused" else "paused"
        elif self.state == "playing":
            self.game.key(k)
        return True

    def update(self, dt):
        if self.state == "playing":
            self.game.update(dt, pg.key.get_pressed())
            self.records[self.index] = max(self.records[self.index], self.game.score)
            if self.game.result:
                self.state = "finished"

    def draw(self):
        s, g = self.screen, self.game
        s.fill(INK)
        c = g.color
        for y in range(0, 660, 24):
            for x in range(0, 960, 24):
                s.set_at((x, y), (45, 50, 78))
        self.board.fill((15, 21, 42))
        g.draw(self.board)
        if self.state == "menu":
            text(s, "PIXEL", 40, 34, 74, WHITE)
            text(s, "ARCADE", 202, 34, 74, c)
            text(s, "GAME LIBRARY    /    05", 706, 64, 24, DIM)
            for i, (rect, mode) in enumerate(zip(self.cards, GAMES)):
                active = i == self.index
                pg.draw.rect(
                    s, mode.color if active else (29, 34, 57), rect, border_radius=10
                )
                text(s, f"0{i + 1}", 58, rect.y + 24, 28, INK if active else mode.color)
                text_fit(s, mode.name, 106, rect.y + 21, 34, INK if active else WHITE, 238)
            pg.draw.rect(s, c, (392, 140, 530, 267), 2, border_radius=3)
            s.blit(pg.transform.smoothscale(self.board, (526, 263)), (394, 142))
            text_fit(s, g.goal, 394, 428, 28, WHITE, 526)
            text_fit(s, g.controls, 394, 460, 21, DIM, 526)
            pg.draw.rect(s, c, self.play, border_radius=10)
            text(s, "PLAY   >", 657, 526, 36, INK, True)
            hint = "W / S   Select       1-5   Pick game       Enter   Play       Esc   Quit"
        else:
            text_fit(s, g.name, 40, 24, 49, c, 560)
            stats = f"SCORE {g.score:04d}   BEST {self.records[self.index]:04d}"
            text(s, stats, 900 - 40 - font(26).size(stats)[0], 39, 26, WHITE)
            text_fit(s, g.goal, 41, 78, 24, DIM, 822)
            pg.draw.rect(s, c, (38, 110, 884, 444), 2)
            s.blit(self.board, (40, 112))
            if self.state != "playing":
                pg.draw.rect(s, INK, (216, 259, 528, 146), border_radius=14)
                pg.draw.rect(s, c, (216, 259, 528, 146), 2, border_radius=14)
                text_fit(s, g.result or "PAUSED", 480, 311, 54, c, 480, True)
                text(
                    s,
                    "Enter to retry" if g.result else "P to resume",
                    480,
                    361,
                    27,
                    WHITE,
                    True,
                )
            text_fit(s, g.controls, 40, 574, 23, WHITE, 840)
            hint = "P   Pause       R   Restart       Esc   Library"
        text(s, hint, 40, 617, 22, DIM)

    def run(self):
        try:
            while True:
                dt = min(self.clock.tick(60) / 1000, 0.04)
                for e in pg.event.get():
                    if not self.event(e):
                        return
                self.update(dt)
                self.draw()
                pg.display.flip()
        finally:
            font.cache_clear()
            pg.quit()


def main():
    Arcade().run()


if __name__ == "__main__":
    main()
