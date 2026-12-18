
from quoridor.game.state import (
    BOARD_SIZE,
    Position,
    Wall,
    Orientation,
)

from .board import (
    BOARD_X,
    BOARD_Y,
    BOARD_WIDTH,
    CELL_SIZE,
    GAP,
    STEP,
)


def mouse_to_cell(
    mouse_position: tuple[int, int],
) -> Position | None:

    x, y = mouse_position

    local_x = x - BOARD_X
    local_y = y - BOARD_Y

    if not (
        0 <= local_x < BOARD_WIDTH
        and 0 <= local_y < BOARD_WIDTH
    ):
        return None

    col, offset_x = divmod(local_x, STEP)
    row, offset_y = divmod(local_y, STEP)

    # Ignore clicks between cells.
    if offset_x >= CELL_SIZE or offset_y >= CELL_SIZE:
        return None

    return row, col


def mouse_to_wall(
    mouse_position: tuple[int, int],
    orientation: Orientation,
) -> Wall | None:

    x, y = mouse_position

    local_x = x - BOARD_X
    local_y = y - BOARD_Y

    if not (
        0 <= local_x < BOARD_WIDTH
        and 0 <= local_y < BOARD_WIDTH
    ):
        return None

    # Snap to the nearest wall anchor.
    anchor_offset = CELL_SIZE + GAP / 2

    col = round((local_x - anchor_offset) / STEP)
    row = round((local_y - anchor_offset) / STEP)

    row = max(0, min(row, BOARD_SIZE - 2))
    col = max(0, min(col, BOARD_SIZE - 2))

    return Wall(
        position=(row, col),
        orientation=orientation,
    )
