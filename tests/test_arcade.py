import os
import unittest
from collections import defaultdict

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame as pg

from arcade import Arcade
from arcade.games import DonkeyKong, Duel, Invaders, Pacman, Snake, font
from arcade.kong import FLOORS, GOAL_X, LADDERS, PL, Barrel
from arcade.pacman import COLS, ROWS

EMPTY = defaultdict(bool)


def advance(game, seconds, dt=0.02, keys=None):
    keys = keys if keys is not None else EMPTY
    for _ in range(max(1, round(seconds / dt))):
        game.update(dt, keys)


def enter_fight(game):
    game.update(1.3, EMPTY)
    return game.phase == "fight"


class ArcadeTestCase(unittest.TestCase):
    def setUp(self):
        pg.display.init()
        pg.font.init()


class ArcadeTests(ArcadeTestCase):
    def test_library(self):
        app = Arcade()
        self.addCleanup(pg.quit)
        self.addCleanup(font.cache_clear)

        expected = [
            "PAC-MAN",
            "SPACE INVADERS",
            "DONKEY KONG",
            "STREET FIGHTER II",
            "SNAKE",
        ]

        def press(k):
            app.event(pg.event.Event(pg.KEYDOWN, key=k))

        for i, name in enumerate(expected):
            press(pg.K_1 + i)
            self.assertEqual(app.index, i)
            self.assertEqual(app.game.name, name)
            app.draw()
            press(pg.K_RETURN)
            self.assertEqual(app.state, "playing")
            app.update(0.02)
            app.draw()
            press(pg.K_p)
            self.assertEqual(app.state, "paused")
            press(pg.K_p)
            app.game.result = "END"
            app.update(0.02)
            self.assertEqual(app.state, "finished")
            app.draw()
            press(pg.K_r)
            self.assertEqual(app.state, "playing")
            self.assertFalse(app.game.result)
            press(pg.K_ESCAPE)
            self.assertEqual(app.state, "menu")

    def test_menu_navigation_and_focus_pause(self):
        app = Arcade()
        self.addCleanup(pg.quit)
        self.addCleanup(font.cache_clear)

        def press(k):
            app.event(pg.event.Event(pg.KEYDOWN, key=k))

        press(pg.K_DOWN)
        self.assertEqual(app.index, 1)
        press(pg.K_w)
        self.assertEqual(app.index, 0)
        press(pg.K_UP)
        self.assertEqual(app.index, 4)
        press(pg.K_RETURN)
        self.assertEqual(app.state, "playing")
        app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.assertEqual(app.state, "paused")
        app.draw()


class PacmanTests(ArcadeTestCase):
    def frozen_game(self):
        g = Pacman()
        g.ready = 0.0
        for ghost in g.ghosts:
            ghost.state = "house"
            ghost.house_timer = 999.0
        return g

    def test_maze_pellets_reachable(self):
        g = Pacman()
        start = (g.pac.col, g.pac.row)
        seen = {start}
        stack = [start]
        while stack:
            c, r = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nc, nr = (c + dx) % COLS, r + dy
                if not (0 <= nr < ROWS):
                    continue
                if g.maze[nr][nc] in "#-" or (nc, nr) in seen:
                    continue
                seen.add((nc, nr))
                stack.append((nc, nr))
        self.assertEqual(len(g.pellets), 410)
        self.assertTrue(all(tile in seen for tile in g.pellets))

    def test_eating_pellet_scores(self):
        g = self.frozen_game()
        g.pac.col, g.pac.row = 11, 23
        g.pac.dx, g.pac.dy = 1, 0
        g.pac.progress = 0.95
        g.desired = (1, 0)
        g.update(0.02, EMPTY)
        self.assertEqual(g.score, 10)
        self.assertNotIn((12, 23), g.pellets)
        self.assertEqual((g.pac.col, g.pac.row), (12, 23))
        g.draw(pg.Surface((880, 440)))

    def test_power_pellet_frightens_ghosts(self):
        g = self.frozen_game()
        for ghost in g.ghosts:
            ghost.state = "normal" if ghost.index == 0 else "house"
        g.pac.col, g.pac.row = 2, 23
        g.pac.dx, g.pac.dy = -1, 0
        g.pac.progress = 0.95
        g.desired = (-1, 0)
        g.update(0.02, EMPTY)
        self.assertEqual((g.pac.col, g.pac.row), (1, 23))
        self.assertEqual(g.score, 50)
        self.assertEqual(g.frightened, 7.0)
        self.assertEqual(g.ghosts[0].state, "frightened")
        self.assertEqual((g.ghosts[0].dx, g.ghosts[0].dy), (1, 0))

    def test_eat_frightened_ghost_then_lose_lives(self):
        g = self.frozen_game()
        ghost = g.ghosts[0]
        ghost.state = "frightened"
        ghost.col, ghost.row = 12, 23
        ghost.dx, ghost.dy = 1, 0
        ghost.progress = 0.0
        g.pac.col, g.pac.row = 12, 23
        g.pac.dx = g.pac.dy = 0
        g.pac.progress = 0.0
        g.pac.moving = False
        g.desired = (0, 0)
        g.update(0.01, EMPTY)
        self.assertEqual(ghost.state, "eaten")
        self.assertEqual(g.score, 200)
        self.assertEqual(g.chain, 1)

        g.ready = 0.0
        ghost = g.ghosts[0]
        ghost.state = "normal"
        ghost.col, ghost.row = 12, 23
        ghost.dx, ghost.dy = 1, 0
        ghost.progress = 0.0
        ghost.reverse_now = False
        g.pac.col, g.pac.row = 12, 23
        g.pac.dx = g.pac.dy = 0
        g.pac.progress = 0.0
        g.pac.moving = False
        g.desired = (0, 0)
        g.update(0.01, EMPTY)
        self.assertEqual(g.lives, 2)
        self.assertEqual((g.pac.col, g.pac.row), (13, 23))
        self.assertEqual(g.ready, 1.25)
        self.assertEqual(g.result, "")

        g.ready = 0.0
        g.lives = 1
        ghost = g.ghosts[0]
        ghost.state = "normal"
        ghost.col, ghost.row = 12, 23
        ghost.dx, ghost.dy = 1, 0
        ghost.progress = 0.0
        g.pac.col, g.pac.row = 12, 23
        g.pac.dx = g.pac.dy = 0
        g.pac.progress = 0.0
        g.pac.moving = False
        g.desired = (0, 0)
        g.update(0.01, EMPTY)
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.result, "GAME OVER")

    def test_fruit_appears_after_pellet_threshold(self):
        g = self.frozen_game()
        g.eaten = 69
        g.pellets = {(12, 23): ".", (12, 22): "."}
        g.pac.col, g.pac.row = 11, 23
        g.pac.dx, g.pac.dy = 1, 0
        g.pac.progress = 0.95
        g.desired = (1, 0)
        g.update(0.02, EMPTY)
        self.assertEqual(g.eaten, 70)
        self.assertEqual(g.fruit_active, 0)
        self.assertEqual(g.fruit_timer, 9.0)
        self.assertEqual(g.next_fruit, 1)
        self.assertEqual(g.score, 10)

    def test_extra_life_at_ten_thousand(self):
        g = self.frozen_game()
        g.score = 9990
        g.lives = 3
        g.pellets = {(12, 23): ".", (12, 22): "."}
        g.pac.col, g.pac.row = 11, 23
        g.pac.dx, g.pac.dy = 1, 0
        g.pac.progress = 0.95
        g.desired = (1, 0)
        g.update(0.02, EMPTY)
        self.assertEqual(g.score, 10000)
        self.assertEqual(g.lives, 4)
        self.assertTrue(g.extra_life_awarded)
        self.assertTrue(any(popup[0] == "EXTRA LIFE" for popup in g.popups))

    def test_last_pellet_clears_maze(self):
        g = self.frozen_game()
        g.pellets = {(12, 23): "."}
        g.pac.col, g.pac.row = 11, 23
        g.pac.dx, g.pac.dy = 1, 0
        g.pac.progress = 0.95
        g.desired = (1, 0)
        g.update(0.02, EMPTY)
        self.assertEqual(g.result, "MAZE CLEARED")
        self.assertEqual(g.score, 10)
        self.assertFalse(g.pellets)

    def test_reversal_and_tunnel(self):
        g = self.frozen_game()
        g.pac.col, g.pac.row = 13, 23
        g.pac.dx, g.pac.dy = -1, 0
        g.pac.progress = 0.5
        g.desired = (1, 0)
        g._update_pac(0.0001)
        self.assertEqual((g.pac.col, g.pac.row), (12, 23))
        self.assertEqual((g.pac.dx, g.pac.dy), (1, 0))
        self.assertAlmostEqual(g.pac.progress, 0.5, places=2)
        self.assertTrue(g._can_go(0, 14, -1, 0))
        self.assertEqual(g._next(0, 14, -1, 0), (COLS - 1, 14))


class InvadersTests(ArcadeTestCase):
    def make_game(self):
        g = Invaders()
        g.debug_disable_spawn = True
        g._start_wave(1)
        g.debug_disable_spawn = True
        return g

    def test_laser_kills_alien_and_clears_wave(self):
        g = self.make_game()
        full_bunker = len(g.bunkers[0].blocks)
        g.alive = {(0, 0)}
        g.fx = 440.0 - 16.5
        g.step_timer = -1e9
        g.ship_x = 440.0
        g.fire()
        self.assertIsNotNone(g.bullet)
        for _ in range(150):
            g.update(0.01, EMPTY)
            if not g.alive:
                break
        self.assertNotIn((0, 0), g.alive)
        self.assertEqual(g.score, 30)
        self.assertGreater(g.wave_break, 0.0)
        self.assertEqual(g.banner, "WAVE CLEAR")
        self.assertIsNone(g.bullet)

        for _ in range(120):
            g.update(0.02, EMPTY)
            if g.wave == 2:
                break
        self.assertEqual(g.wave, 2)
        self.assertEqual(len(g.alive), 55)
        self.assertEqual(g.score, 30)
        self.assertTrue(all(len(b.blocks) == full_bunker for b in g.bunkers))
        g.draw(pg.Surface((880, 440)))

    def test_bunker_takes_damage(self):
        g = self.make_game()
        bunker = g.bunkers[0]
        before = len(bunker.blocks)
        self.assertTrue(g._hit_bunker(bunker.x + 30, bunker.y + 20, 7.0))
        self.assertLess(len(bunker.blocks), before)
        self.assertFalse(g._hit_bunker(bunker.x - 20, bunker.y + 20, 7.0))

    def test_bomb_costs_life_and_can_end_game(self):
        g = self.make_game()
        self.assertEqual(g.lives, 3)
        g.bombs = [[g.ship_x, 395.0, 100.0, 0]]
        g.update(0.05, EMPTY)
        self.assertEqual(g.lives, 2)
        self.assertGreater(g.player_dead, 0.0)
        self.assertFalse(g.bombs)
        for _ in range(40):
            g.update(0.04, EMPTY)
        self.assertLessEqual(g.player_dead, 0.0)
        self.assertEqual(g.result, "")
        self.assertEqual(g.lives, 2)

        g.lives = 1
        g.bombs = [[g.ship_x, 395.0, 100.0, 0]]
        g.update(0.05, EMPTY)
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.result, "GAME OVER")

    def test_ship_movement_and_bullet_limit(self):
        g = self.make_game()
        keys = defaultdict(bool)
        keys[pg.K_RIGHT] = True
        start = g.ship_x
        g.update(0.1, keys)
        self.assertGreater(g.ship_x, start)
        g.fire()
        self.assertIsNotNone(g.bullet)
        first = g.bullet
        g.fire()
        self.assertIs(g.bullet, first)
        g.ship_x = 5.0
        keys[pg.K_LEFT] = True
        keys[pg.K_RIGHT] = False
        g.update(0.1, keys)
        self.assertGreaterEqual(g.ship_x, 26.0)


class KongTests(ArcadeTestCase):
    def make_game(self):
        g = DonkeyKong()
        g.debug_disable_spawn = True
        g.barrels.clear()
        return g

    def climb(self, g, keys):
        keys[pg.K_UP] = True
        for _ in range(300):
            g.update(0.01, keys)
            if g.on_ground and g.climbing is None:
                break
        keys[pg.K_UP] = False

    def test_climb_up_and_down_ladder(self):
        g = self.make_game()
        keys = defaultdict(bool)
        g.px = LADDERS[0]["x"]
        self.climb(g, keys)
        self.assertEqual(g.plat, 1)
        self.assertEqual(g.py, FLOORS[1])
        self.assertTrue(g.on_ground)
        keys[pg.K_DOWN] = True
        for _ in range(300):
            g.update(0.01, keys)
            if g.on_ground and g.climbing is None:
                break
        keys[pg.K_DOWN] = False
        self.assertEqual(g.plat, 0)
        self.assertEqual(g.py, FLOORS[0])

    def test_climb_all_ladders_and_rescue(self):
        g = self.make_game()
        keys = defaultdict(bool)
        for ladder in LADDERS:
            g.px = ladder["x"]
            self.climb(g, keys)
            self.assertEqual(g.plat, ladder["top"])
            self.assertTrue(g.on_ground)
        self.assertEqual(g.plat, 4)
        keys[pg.K_RIGHT] = True
        for _ in range(300):
            g.update(0.01, keys)
            if g.result or g.px >= GOAL_X:
                break
        self.assertEqual(g.result, "STAGE CLEAR!")
        self.assertGreaterEqual(g.score, 1000)
        g.draw(pg.Surface((880, 440)))

    def test_barrel_collisions_and_game_over(self):
        g = self.make_game()
        for expected_lives in (2, 1):
            g.barrels = [Barrel(g.px, FLOORS[0] - 10, 0, -1, 100.0)]
            g.update(0.01, EMPTY)
            self.assertEqual(g.lives, expected_lives)
            self.assertGreater(g.invuln, 0.0)
            self.assertEqual(g.px, 72.0)
            self.assertFalse(g.barrels)
            g.invuln = 0.0
        g.barrels = [Barrel(g.px, FLOORS[0] - 10, 0, -1, 100.0)]
        g.update(0.01, EMPTY)
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.result, "GAME OVER")
        g.draw(pg.Surface((880, 440)))

    def test_jump_land_and_barrel_bonus(self):
        g = self.make_game()
        g.key(pg.K_SPACE)
        self.assertLess(g.pvy, 0.0)
        self.assertFalse(g.on_ground)
        self.assertTrue(g.jumping)
        lowest = g.py
        for _ in range(200):
            g.update(0.01, EMPTY)
            lowest = min(lowest, g.py)
            if g.on_ground:
                break
        self.assertLess(lowest, FLOORS[0] - 40)
        self.assertEqual(g.py, FLOORS[0])
        self.assertEqual(g.plat, 0)
        self.assertTrue(g.on_ground)
        self.assertFalse(g.jumping)

        g = self.make_game()
        g.on_ground = False
        g.jumping = True
        g.jump_from = 0
        g.px = 400.0
        g.py = 350.0
        g.pvy = -100.0
        g.barrels = [Barrel(400.0, FLOORS[0] - 10, 0, -1, 100.0)]
        g.update(0.01, EMPTY)
        self.assertEqual(g.score, 100)
        self.assertTrue(g.barrels[0].jumped)

    def test_hammer_pickup_and_smash(self):
        g = self.make_game()
        g.px, g.py, g.plat = 560.0, FLOORS[2], 2
        g.update(0.01, EMPTY)
        self.assertFalse(g.hammer_available)
        self.assertGreater(g.hammer_timer, 0.0)
        self.assertEqual(g.score, 50)

        g.px, g.py, g.plat = 400.0, FLOORS[0], 0
        g.facing = 1
        g.barrels = [Barrel(424.0, FLOORS[0] - 10, 0, -1, 100.0)]
        g.key(pg.K_SPACE)
        self.assertGreater(g.swing_timer, 0.0)
        g.update(0.01, EMPTY)
        self.assertFalse(g.barrels)
        self.assertEqual(g.score, 350)
        self.assertGreater(g.swing_timer, 0.0)

    def test_hammer_does_not_jump(self):
        g = self.make_game()
        g.px, g.py, g.plat = 560.0, FLOORS[2], 2
        g.update(0.01, EMPTY)
        g.key(pg.K_SPACE)
        self.assertTrue(g.on_ground)
        self.assertEqual(g.pvy, 0.0)
        self.assertFalse(g.jumping)

    def test_barrel_falls_and_reverses(self):
        g = self.make_game()
        barrel = Barrel(PL + 9.0, FLOORS[4] - 10.0, 4, -1, 120.0)
        g.barrels = [barrel]
        for _ in range(300):
            g.update(0.01, EMPTY)
            if barrel.platform == 3 and not barrel.falling:
                break
        self.assertEqual(barrel.platform, 3)
        self.assertFalse(barrel.falling)
        self.assertEqual(barrel.y, FLOORS[3] - 10.0)
        self.assertEqual(barrel.direction, 1)

    def test_barrels_exit_bottom(self):
        g = self.make_game()
        barrel = Barrel(PL + 9.0, FLOORS[0] - 10.0, 0, -1, 120.0)
        g.barrels = [barrel]
        for _ in range(150):
            g.update(0.01, EMPTY)
            if not g.barrels:
                break
        self.assertFalse(g.barrels)


class FighterTests(ArcadeTestCase):
    def make_fight(self):
        g = Duel()
        g.debug_cpu_passive = True
        self.assertTrue(enter_fight(g))
        return g

    def test_jab_hits_and_scores(self):
        g = self.make_fight()
        g.player.x, g.cpu.x = 560.0, 610.0
        g.key(pg.K_z)
        advance(g, 0.35, dt=0.01)
        self.assertEqual(g.cpu.hp, 94)
        self.assertEqual(g.score, 6)
        self.assertIsNone(g.player.attack)
        g.draw(pg.Surface((880, 440)))

    def test_blocking_reduces_damage_to_chip(self):
        g = self.make_fight()
        g.player.x, g.cpu.x = 560.0, 610.0
        keys = defaultdict(bool)
        keys[pg.K_SPACE] = True
        g._try_attack(g.cpu, "jab")
        advance(g, 0.30, dt=0.01, keys=keys)
        self.assertEqual(g.player.hp, 99)
        self.assertEqual(g.cpu.hp, 100)
        self.assertEqual(g.score, 0)

    def test_special_projectile_hits(self):
        g = self.make_fight()
        g.player.x, g.cpu.x = 300.0, 500.0
        g.key(pg.K_c)
        advance(g, 1.2, dt=0.01)
        self.assertEqual(g.cpu.hp, 84)
        self.assertEqual(g.score, 16)
        self.assertFalse(g.projectiles)

    def test_ko_and_best_of_three(self):
        g = self.make_fight()
        g.player.x, g.cpu.x = 560.0, 610.0
        g.cpu.hp = 5
        g.key(pg.K_z)
        advance(g, 0.30, dt=0.01)
        self.assertEqual(g.cpu.hp, 0)
        self.assertEqual(g.phase, "ko")
        self.assertEqual(g.round_winner, "player")
        self.assertEqual(g.announce, "K.O.")
        for _ in range(80):
            g.update(0.05, EMPTY)
            if g.phase == "intro":
                break
        self.assertEqual(g.phase, "intro")
        self.assertEqual(g.player_rounds, 1)
        self.assertEqual(g.round_num, 2)
        self.assertEqual(g.result, "")
        g.draw(pg.Surface((880, 440)))

        self.assertTrue(enter_fight(g))
        g.player.x, g.cpu.x = 560.0, 610.0
        g.cpu.hp = 5
        g.key(pg.K_z)
        advance(g, 0.30, dt=0.01)
        self.assertEqual(g.phase, "ko")
        for _ in range(80):
            g.update(0.05, EMPTY)
            if g.result:
                break
        self.assertEqual(g.result, "YOU WIN")
        self.assertEqual(g.player_rounds, 2)
        self.assertEqual(g.score, 1012)

    def test_time_up_advances_round(self):
        g = self.make_fight()
        g.player.hp, g.cpu.hp = 80, 50
        g.round_time = 0.005
        g.update(0.01, EMPTY)
        self.assertEqual(g.phase, "timeover")
        self.assertEqual(g.round_winner, "player")
        self.assertEqual(g.announce, "TIME UP")
        for _ in range(80):
            g.update(0.05, EMPTY)
            if g.phase == "intro":
                break
        self.assertEqual(g.player_rounds, 1)
        self.assertEqual(g.round_num, 2)
        self.assertEqual(g.result, "")

    def test_player_wins_by_cpu_double_ko(self):
        g = self.make_fight()
        for round_index in range(2):
            if round_index:
                self.assertTrue(enter_fight(g))
            g.player.x, g.cpu.x = 560.0, 610.0
            g.cpu.hp = 1
            g.key(pg.K_z)
            advance(g, 0.30, dt=0.01)
            for _ in range(80):
                g.update(0.05, EMPTY)
                if g.result or g.phase == "intro":
                    break
            self.assertEqual(g.cpu_rounds, 0)
            self.assertEqual(g.player_rounds, round_index + 1)
        self.assertEqual(g.result, "YOU WIN")

    def test_cpu_ai_match_smoke(self):
        g = Duel()
        self.assertTrue(enter_fight(g))
        keys = defaultdict(bool)
        for _ in range(500):
            g.update(0.02, keys)
            if g.result:
                break
        g.draw(pg.Surface((880, 440)))
        self.assertGreaterEqual(g.player.hp, 0)
        self.assertGreaterEqual(g.cpu.hp, 0)


class SnakeTests(ArcadeTestCase):
    def test_eating_food_grows_scores_and_respawns(self):
        g = Snake()
        start_len = len(g.body)
        g.food = (20, 11)
        g.update(0.15, EMPTY)
        self.assertEqual(g.body[0], (20, 11))
        self.assertEqual(g.score, 10)
        self.assertEqual(len(g.body), start_len + 1)
        self.assertIsNotNone(g.food)
        self.assertNotIn(g.food, g.body)
        self.assertNotEqual(g.food, (20, 11))
        g.food = (21, 11)
        g.update(0.15, EMPTY)
        self.assertEqual(g.body[0], (21, 11))
        self.assertEqual(g.score, 20)
        self.assertEqual(len(g.body), start_len + 2)
        g.draw(pg.Surface((880, 440)))

    def test_wall_collision(self):
        g = Snake()
        g.body = [(43, 11), (42, 11), (41, 11)]
        g.direction = g.next_direction = (1, 0)
        g.update(0.15, EMPTY)
        self.assertEqual(g.result, "GAME OVER")

    def test_self_collision(self):
        g = Snake()
        g.body = [(11, 10), (11, 11), (10, 11), (10, 10), (10, 9)]
        g.direction = g.next_direction = (-1, 0)
        g.update(0.15, EMPTY)
        self.assertEqual(g.result, "GAME OVER")
        self.assertEqual(g.score, 0)

    def test_reverse_is_ignored(self):
        g = Snake()
        g.key(pg.K_LEFT)
        self.assertEqual(g.next_direction, (1, 0))
        g.key(pg.K_UP)
        self.assertEqual(g.next_direction, (0, -1))
        g.direction = (0, -1)
        g.key(pg.K_DOWN)
        self.assertEqual(g.next_direction, (0, -1))
        g.key(pg.K_a)
        self.assertEqual(g.next_direction, (-1, 0))

    def test_moving_into_vacating_tail_is_allowed(self):
        g = Snake()
        g.body = [(11, 10), (11, 11), (10, 11), (10, 10)]
        g.direction = g.next_direction = (-1, 0)
        g.update(0.15, EMPTY)
        self.assertEqual(g.result, "")
        self.assertEqual(g.body[0], (10, 10))


if __name__ == "__main__":
    unittest.main()
