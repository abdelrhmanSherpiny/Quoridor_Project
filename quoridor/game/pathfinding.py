
from dataclasses import replace
from functools import lru_cache

from .state import (
    BOARD_SIZE,
    GameState,
    Position,
    Wall,
    Orientation,
)

from .rules import (
    DIRECTIONS,
    is_wall_placement_structurally_valid,
)


SIZE = BOARD_SIZE

# Bitboard constants.
FULL_MASK = (1 << (SIZE * SIZE)) - 1
ROW_MASK = (1 << SIZE) - 1

TOP_ROW = ROW_MASK
BOTTOM_ROW = ROW_MASK << (SIZE * (SIZE - 1))

LEFT_COL = sum(
    1 << (row * SIZE)
    for row in range(SIZE)
)

RIGHT_COL = LEFT_COL << (SIZE - 1)

CACHE_SIZE = 4096


def position_to_bit(position: Position) -> int:

    row, col = position

    return 1 << (row * SIZE + col)


def get_goal_row(player: int) -> int:

    if player not in (0, 1):
        raise ValueError("Player must be 0 or 1.")

    return SIZE - 1 if player == 0 else 0


@lru_cache(maxsize=CACHE_SIZE)
def get_movement_masks(
    walls: frozenset[Wall],
) -> tuple[int, int, int, int]:
    """
    Generate masks of cells from which movement
    is allowed in each direction.

    Order: Up, Down, Left, Right.
    """

    # Prevent movement outside the board.
    up = FULL_MASK ^ TOP_ROW
    down = FULL_MASK ^ BOTTOM_ROW
    left = FULL_MASK ^ LEFT_COL
    right = FULL_MASK ^ RIGHT_COL

    for wall in walls:

        row, col = wall.position

        bit = position_to_bit((row, col))

        if wall.orientation == Orientation.HORIZONTAL:

            blocked = bit | (bit << 1)

            down &= ~blocked
            up &= ~(blocked << SIZE)

        else:

            blocked = bit | (bit << SIZE)

            right &= ~blocked
            left &= ~(blocked << 1)

    return up, down, left, right


@lru_cache(maxsize=CACHE_SIZE)
def get_distance_layers(
    walls: frozenset[Wall],
    goal_row: int,
) -> tuple[int, ...]:
    """
    Reverse multi-source BFS using bitboards.

    layers[d] contains all cells exactly
    d steps away from the goal row.
    """

    up, down, left, right = get_movement_masks(walls)

    # All cells in the goal row are starting nodes.
    frontier = ROW_MASK << (goal_row * SIZE)

    visited = frontier

    layers = [frontier]

    while frontier:

        next_frontier = (
            ((frontier & up) >> SIZE)
            | ((frontier & down) << SIZE)
            | ((frontier & left) >> 1)
            | ((frontier & right) << 1)
        )

        # Remove previously visited cells.
        next_frontier &= ~visited

        if not next_frontier:
            break

        visited |= next_frontier

        layers.append(next_frontier)

        frontier = next_frontier

    return tuple(layers)


def shortest_path_length(
    state: GameState,
    player: int,
) -> int | None:

    goal_row = get_goal_row(player)

    start_bit = position_to_bit(
        state.positions[player]
    )

    layers = get_distance_layers(
        state.walls,
        goal_row,
    )

    for distance, layer in enumerate(layers):

        if layer & start_bit:
            return distance

    return None


def shortest_path(
    state: GameState,
    player: int,
) -> list[Position] | None:
    """
    Reconstruct a shortest path from the distance layers.
    """

    distance = shortest_path_length(state, player)

    if distance is None:
        return None

    layers = get_distance_layers(
        state.walls,
        get_goal_row(player),
    )

    masks = get_movement_masks(state.walls)

    current = state.positions[player]

    path = [current]

    while distance > 0:

        current_bit = position_to_bit(current)

        for (dr, dc), mask in zip(DIRECTIONS, masks):

            # Movement is not allowed in this direction.
            if not (current_bit & mask):
                continue

            neighbor = (
                current[0] + dr,
                current[1] + dc,
            )

            neighbor_bit = position_to_bit(neighbor)

            # Move one layer closer to the goal.
            if layers[distance - 1] & neighbor_bit:

                path.append(neighbor)
                current = neighbor
                distance -= 1

                break

        else:
            raise RuntimeError(
                "Path reconstruction failed."
            )

    return path


def has_path(
    state: GameState,
    player: int,
) -> bool:

    return shortest_path_length(
        state, player
    ) is not None


def is_wall_placement_valid(
    state: GameState,
    wall: Wall,
    player: int | None = None,
) -> bool:

    if player is None:
        player = state.current_player

    if not is_wall_placement_structurally_valid(
        state, wall, player
    ):
        return False

    new_state = replace(
        state,
        walls=state.walls | {wall},
    )

    return (
        has_path(new_state, 0)
        and has_path(new_state, 1)
    )


def clear_path_cache():

    get_movement_masks.cache_clear()
    get_distance_layers.cache_clear()
