"""Game registry for Pixel Arcade."""

from .common import DIM, INK, WHITE, font, text, text_fit
from .fighter import Duel
from .invaders import Invaders
from .kong import DonkeyKong
from .pacman import Pacman
from .snake import Snake

GAMES = (Pacman, Invaders, DonkeyKong, Duel, Snake)

__all__ = [
    "DIM",
    "GAMES",
    "INK",
    "WHITE",
    "DonkeyKong",
    "Duel",
    "Invaders",
    "Pacman",
    "Snake",
    "font",
    "text",
    "text_fit",
]
