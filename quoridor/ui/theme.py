"""Visual tokens and shared board geometry."""
import pygame

from .viewport import LOGICAL_SIZE
from .input_handler import BOARD_X, BOARD_Y, CELL_SIZE, GAP, STEP, BOARD_WIDTH

WINDOW_WIDTH, WINDOW_HEIGHT = LOGICAL_SIZE
PANEL_X, PANEL_W = 678, 438

BG = (12, 19, 33)
SURFACE = (20, 31, 49)
SURFACE_HOVER = (31, 46, 68)
BORDER = (47, 63, 85)
TEXT = (235, 242, 252)
MUTED = (150, 166, 187)
ACCENT = (84, 211, 230)
PLAYER_COLORS = ((72, 212, 235), (255, 179, 83))
CELL_LIGHT = (45, 64, 85)
CELL_DARK = (39, 55, 75)
WALL_NEUTRAL = (145, 157, 177)
VALID = (86, 218, 156)
INVALID = (255, 104, 116)


def make_fonts():
    return {
        name: pygame.font.SysFont("dejavusans,arial", size, bold=bold)
        for name, size, bold in (
            ("hero", 54, True), ("title", 32, True),
            ("heading", 22, True), ("body", 17, False),
            ("small", 14, False), ("tiny", 12, False),
            ("clock", 32, True),
        )
    }
