"""Map screen pixels to the existing engine's board/wall coordinates."""
from quoridor.game.state import BOARD_SIZE, Position, Wall, Orientation
from .theme import BOARD_X, BOARD_Y, BOARD_WIDTH, CELL_SIZE, GAP, STEP


def mouse_to_cell(mouse_position: tuple[int, int]) -> Position | None:
    x, y = mouse_position[0] - BOARD_X, mouse_position[1] - BOARD_Y
    if not (0 <= x < BOARD_WIDTH and 0 <= y < BOARD_WIDTH):
        return None
    col, dx = divmod(x, STEP)
    row, dy = divmod(y, STEP)
    return (row, col) if dx < CELL_SIZE and dy < CELL_SIZE else None


def mouse_to_wall(mouse_position: tuple[int, int], orientation: Orientation) -> Wall | None:
    x, y = mouse_position[0] - BOARD_X, mouse_position[1] - BOARD_Y
    if not (0 <= x < BOARD_WIDTH and 0 <= y < BOARD_WIDTH):
        return None
    offset = CELL_SIZE + GAP / 2
    col = max(0, min(BOARD_SIZE - 2, round((x - offset) / STEP)))
    row = max(0, min(BOARD_SIZE - 2, round((y - offset) / STEP)))
    return Wall((row, col), orientation)
