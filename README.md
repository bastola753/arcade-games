# Pixel Arcade

Five classic arcade games rebuilt as playable, self-contained games with
original pixel art, sound-free presentation, and faithful core mechanics:
**Pac-Man**, **Space Invaders**, **Donkey Kong**, **Street Fighter II**, and
**Snake**.

Run the launcher with:

```powershell
uv run arcade
```

In VS Code, run `uv sync`, choose `.venv` as the Python interpreter, and use
**Run Python File** on `main.py`.

## Game library

Click a game card and press **Play**, or choose with **1-5**, **W/S**, or
**Up/Down** and press **Enter**. Each card shows a preview, the goal, and the
controls. Best scores are kept for the current session.

| Game | Why it feels like the original | Controls |
| --- | --- | --- |
| **Pac-Man** | 28x31 maze, 410 pellets, 4 personality-driven ghosts, scatter/chase modes, power pellets, ghost combo scores (200-1600), fruit bonuses, tunnel wrap, 3 lives | Arrows / WASD to move |
| **Space Invaders** | 11x5 fleet with three two-frame alien types, speed-up as aliens fall, four destructible bunkers, single player shot, alien bombs, bonus UFO, 3 lives, endless faster waves | Left / Right or A/D to move, Space to fire |
| **Donkey Kong** | Five girder platforms, zigzag ladders, rolling barrels that fall between floors, jump bonuses (+100), hammer pickup (+50, +300 per smash), 3 lives, rescue the captive at the top (+1000) | Arrows / WASD to move and climb ladders, Space to jump or swing the hammer |
| **Street Fighter II** | Best-of-three rounds, 60-second timer, health bars, round pips, hitstun, knockback, blocking with chip damage, jump/crouch attacks, cooldown energy projectile, reactive CPU rival | Arrows / WASD to move, jump, crouch; Space blocks; Z jabs; X kicks (air kick in the air); C fires the special |
| **Snake** | 44x22 grid, growing tail, +10 fruit, speed-up as you grow, wall and self collisions, reverse-turn guard | Arrows / WASD to steer |

### Controls in every game

- **P** pauses or resumes.
- **R** restarts.
- **Esc** returns to the game library (or quits from the library).
- Losing window focus automatically pauses play.
- On the results or pause panel, **Enter** retries or **P** resumes.

### Notes on the remakes

- **Pac-Man**: Power pellets turn normal ghosts blue and edible. The ghost
  combo doubles from 200 to 400, 800, then 1600. Eyes return to the ghost
  house and rejoin the chase. Fruit appears after 70, 170, and 270 pellets
  eaten. An extra life is awarded at 10,000 points.
- **Space Invaders**: The fleet marches faster as its numbers shrink and
  drops lower at each edge. Aliens reaching the bottom line end the game.
  Clearing all 55 aliens starts a faster wave.
- **Donkey Kong**: Barrels roll across each floor, drop at the edge, and
  reverse direction on the floor below, eventually rolling across the bottom
  and exiting. Carry the hammer for 6.5 seconds and press Space to smash
  barrels.
- **Street Fighter II**: Win two rounds to win the match. Land a hit to add
  its damage to your score; winning the match adds 1000. Blocked attacks deal
  only chip damage. A timeout is decided by remaining health.
- **Snake**: Steering directly into your own neck is ignored so you cannot
  accidentally reverse.

All artwork and audio-free presentation here are original; no original arcade
sprites, artwork, or audio are copied.

The standalone **Neon Garden** Snake game is still available:

```powershell
uv run snake
```

It uses Space to pause and Esc to exit.

## Development

```powershell
uv sync
uv run python -m unittest discover -s tests -v
uvx ruff check src tests main.py
```
