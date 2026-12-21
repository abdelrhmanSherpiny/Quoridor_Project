
from .state import (
    BOARD_SIZE,
    GameState,
    Orientation,
    Position,
)

from .state import Wall


DIRECTIONS = (
    (-1, 0),  # Up
    (1, 0),   # Down
    (0, -1),  # Left
    (0, 1),   # Right
)


WALL_GRID_SIZE = BOARD_SIZE - 1


def is_inside_board(position: Position) -> bool:
    row, col = position

    return (
        0 <= row < BOARD_SIZE
        and 0 <= col < BOARD_SIZE
    )


def is_edge_blocked(
    state: GameState,
    start: Position,
    end: Position,
) -> bool:
    """
    Check whether a wall blocks movement
    between two orthogonally adjacent cells.
    """

    # if not is_inside_board(start) or not is_inside_board(end):
    #     raise ValueError("Positions must be inside the board.")

    row1, col1 = start
    row2, col2 = end

    # if abs(row1 - row2) + abs(col1 - col2) != 1:
    #     raise ValueError("Positions must be orthogonally adjacent.")

    # Vertical movement: Up or Down
    if col1 == col2:
        boundary_row = min(row1, row2)
        col = col1

        for wall in state.walls:
            wr, wc = wall.position

            if (
                wall.orientation == Orientation.HORIZONTAL
                and wr == boundary_row
                and col in (wc, wc + 1)
            ):
                return True

    # Horizontal movement: Left or Right
    else:
        boundary_col = min(col1, col2)
        row = row1

        for wall in state.walls:
            wr, wc = wall.position

            if (
                wall.orientation == Orientation.VERTICAL
                and wc == boundary_col
                and row in (wr, wr + 1)
            ):
                return True

    return False


def get_legal_pawn_moves(
    state: GameState,
    player: int,
) -> list[Position]:
    """
    Return all legal pawn destinations for a player.

    Handles:
    - Normal movement
    - Straight jumping
    - Diagonal jumping
    """

    if player not in (0, 1):
        raise ValueError("Player must be 0 or 1.")

    current = state.positions[player]
    opponent = state.positions[1 - player]

    legal_moves = set()

    for dr, dc in DIRECTIONS:

        adjacent = (
            current[0] + dr,
            current[1] + dc,
        )

        # Check board boundaries
        if not is_inside_board(adjacent):
            continue

        # Check wall between current and adjacent
        if is_edge_blocked(state, current, adjacent):
            continue

        # Case 1: Normal movement
        if adjacent != opponent:
            legal_moves.add(adjacent)
            continue

        # Case 2: Opponent is adjacent
        # Try jumping straight over the opponent

        landing = (
            opponent[0] + dr,
            opponent[1] + dc,
        )

        if (
            is_inside_board(landing)
            and not is_edge_blocked(state, opponent, landing)
        ):
            legal_moves.add(landing)
            continue

        # Case 3: Straight jump is blocked
        # Try diagonal movement around the opponent

        if dr != 0:
            side_directions = (
                (0, -1),
                (0, 1),
            )
        else:
            side_directions = (
                (-1, 0),
                (1, 0),
            )

        for side_dr, side_dc in side_directions:

            diagonal = (
                opponent[0] + side_dr,
                opponent[1] + side_dc,
            )

            if not is_inside_board(diagonal):
                continue

            if not is_edge_blocked(state, opponent, diagonal):
                legal_moves.add(diagonal)

    return sorted(legal_moves)


def is_wall_inside_board(wall: Wall) -> bool:
    """Check whether the wall anchor is inside the 8x8 grid."""

    row, col = wall.position

    return (
        0 <= row < WALL_GRID_SIZE
        and 0 <= col < WALL_GRID_SIZE
    )


def walls_overlap(wall1: Wall, wall2: Wall) -> bool:
    """Check whether two parallel walls share a segment."""

    if wall1.orientation != wall2.orientation:
        return False

    r1, c1 = wall1.position
    r2, c2 = wall2.position

    if wall1.orientation == Orientation.HORIZONTAL:
        return (
            r1 == r2
            and abs(c1 - c2) < 2
        )

    if wall1.orientation == Orientation.VERTICAL:
        return (
            c1 == c2
            and abs(r1 - r2) < 2
        )

    return False


def walls_cross(wall1: Wall, wall2: Wall) -> bool:
    """Check whether perpendicular walls cross."""

    return (
        wall1.orientation != wall2.orientation
        and wall1.position == wall2.position
    )


def is_wall_placement_structurally_valid(
    state: GameState,
    wall: Wall,
    player: int | None = None,
) -> bool:
    """
    Validate wall placement excluding path availability.

    Checks:
    - Valid player
    - Remaining walls
    - Wall boundaries
    - Overlapping walls
    - Crossing walls
    """

    if player is None:
        player = state.current_player

    if player not in (0, 1):
        return False

    if not isinstance(wall.orientation, Orientation):
        return False

    if state.remaining_walls[player] <= 0:
        return False

    if not is_wall_inside_board(wall):
        return False

    for existing_wall in state.walls:

        if walls_overlap(wall, existing_wall):
            return False

        if walls_cross(wall, existing_wall):
            return False

    return True
