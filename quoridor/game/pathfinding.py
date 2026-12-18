
from collections import deque
from dataclasses import replace

from .state import BOARD_SIZE, GameState, Position, Wall
from .rules import (
    DIRECTIONS,
    is_edge_blocked,
    is_wall_placement_structurally_valid,
)


def shortest_path(
    state: GameState,
    player: int,
) -> list[Position] | None:
    """
    Find the shortest path from the player's
    current position to any cell in their goal row.

    Returns:
        A list of positions representing the path,
        or None if no path exists.
    """

    if player not in (0, 1):
        raise ValueError("Player must be 0 or 1.")

    start = state.positions[player]
    goal_row = BOARD_SIZE - 1 if player == 0 else 0

    queue = deque([start])

    # Store each visited node's parent.
    parents: dict[Position, Position | None] = {
        start: None
    }

    goal = None

    while queue:

        current = queue.popleft()

        # Check whether we reached the goal row.
        if current[0] == goal_row:
            goal = current
            break

        # Explore neighboring cells.
        for dr, dc in DIRECTIONS:

            neighbor = (
                current[0] + dr,
                current[1] + dc,
            )

            row, col = neighbor

            # Check board boundaries.
            if not (
                0 <= row < BOARD_SIZE
                and 0 <= col < BOARD_SIZE
            ):
                continue

            # Avoid revisiting nodes.
            if neighbor in parents:
                continue

            # Check whether a wall blocks this edge.
            if is_edge_blocked(state, current, neighbor):
                continue

            parents[neighbor] = current
            queue.append(neighbor)

    # No reachable goal.
    if goal is None:
        return None

    # Reconstruct the shortest path.
    path = []
    current = goal

    while current is not None:
        path.append(current)
        current = parents[current]

    return path[::-1]


def shortest_path_length(
    state: GameState,
    player: int,
) -> int | None:
    """Return the shortest path length in moves."""

    path = shortest_path(state, player)

    if path is None:
        return None

    return len(path) - 1


def has_path(
    state: GameState,
    player: int,
) -> bool:
    """Check whether a player can reach their goal."""

    return shortest_path(state, player) is not None


def is_wall_placement_valid(
    state: GameState,
    wall: Wall,
    player: int | None = None,
) -> bool:
    """
    Check complete wall placement legality.

    A wall is valid only if:
    1. Structural validation passes.
    2. Both players still have a path to their goals.
    """

    if player is None:
        player = state.current_player

    if not is_wall_placement_structurally_valid(
        state, wall, player
    ):
        return False

    # Create a new state without modifying the original.
    new_state = replace(
        state,
        walls=state.walls.union({wall}),
    )

    # Both players must retain a path.
    return (
        has_path(new_state, 0)
        and has_path(new_state, 1)
    )
