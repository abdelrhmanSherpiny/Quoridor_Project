"""Logical board geometry. Player 0 is displayed at the bottom."""
from quoridor.game.state import BOARD_SIZE, Position, Wall, Orientation

# Shared with the renderer; intentionally independent of Pygame.
BOARD_X, BOARD_Y = 44, 100
CELL_SIZE, GAP = 56, 12
STEP = CELL_SIZE + GAP
BOARD_WIDTH = BOARD_SIZE * CELL_SIZE + (BOARD_SIZE - 1) * GAP


def display_cell(position: Position) -> Position:
    row, col = position
    return BOARD_SIZE - 1 - row, col


def display_wall_anchor(position: Position) -> Position:
    row, col = position
    return BOARD_SIZE - 2 - row, col


def local_position(mouse):
    x, y = mouse[0] - BOARD_X, mouse[1] - BOARD_Y
    if 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_WIDTH:
        return x, y
    return None


def mouse_to_cell(mouse_position) -> Position | None:
    local = local_position(mouse_position)
    if local is None:
        return None
    x, y = local
    col, dx = divmod(x, STEP)
    row, dy = divmod(y, STEP)
    if dx < CELL_SIZE and dy < CELL_SIZE:
        return display_cell((int(row), int(col)))
    return None


def mouse_to_wall(mouse_position, previous_orientation=None) -> Wall | None:
    """A groove selects orientation automatically; a cell never selects a wall.

    At a crossing, choose the closest centerline, with the previous hover
    orientation breaking exact ties. Snap to the nearest two-cell wall center.
    """
    local = local_position(mouse_position)
    if local is None:
        return None
    x, y = local
    col, dx = divmod(x, STEP)
    row, dy = divmod(y, STEP)
    x_gap, y_gap = dx >= CELL_SIZE, dy >= CELL_SIZE
    if not (x_gap or y_gap):
        return None
    if x_gap and y_gap:
        center = CELL_SIZE + GAP / 2
        vertical_distance = abs(dx - center)
        horizontal_distance = abs(dy - center)
        if vertical_distance == horizontal_distance:
            orientation = previous_orientation or Orientation.HORIZONTAL
        else:
            orientation = (Orientation.VERTICAL if vertical_distance < horizontal_distance
                           else Orientation.HORIZONTAL)
    else:
        orientation = Orientation.VERTICAL if x_gap else Orientation.HORIZONTAL
    offset = CELL_SIZE + GAP / 2
    # The nearest crossing is the center of a two-cell wall.
    snap = lambda value: max(0, min(BOARD_SIZE-2, int((value-offset)/STEP + 0.5)))
    if orientation == Orientation.HORIZONTAL:
        anchor = (int(row), snap(x))
    else:
        anchor = (snap(y), int(col))
    return Wall(display_wall_anchor(anchor), orientation)
