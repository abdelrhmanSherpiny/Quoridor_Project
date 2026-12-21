
from dataclasses import replace

from .state import (
    BOARD_SIZE,
    GameState,
    Orientation,
    Wall,
)

from .actions import (
    Action,
    MovePawn,
    PlaceWall,
)

from .rules import get_legal_pawn_moves

from .pathfinding import is_wall_placement_valid


def get_winner(state: GameState) -> int | None:
    """
    Return the winner's player index.
    Return None if the game is still running.
    """

    if state.positions[0][0] == BOARD_SIZE - 1:
        return 0

    if state.positions[1][0] == 0:
        return 1

    return None


def is_terminal(state: GameState) -> bool:
    """Check whether the game has ended."""

    return get_winner(state) is not None


def is_legal_action(
    state: GameState,
    action: Action,
) -> bool:
    """Validate a single action for the current player."""

    if is_terminal(state):
        return False

    player = state.current_player

    if isinstance(action, MovePawn):

        legal_moves = get_legal_pawn_moves(
            state, player
        )

        return action.destination in legal_moves

    if isinstance(action, PlaceWall):

        return is_wall_placement_valid(
            state,
            action.wall,
            player,
        )

    return False


def get_legal_actions(
    state: GameState,
) -> list[Action]:
    """
    Generate all legal actions for the current player.

    Includes:
    - Pawn movements
    - Wall placements
    """

    if is_terminal(state):
        return []

    player = state.current_player

    actions: list[Action] = []

    # 1. Generate legal pawn movements.
    pawn_moves = get_legal_pawn_moves(
        state, player
    )

    actions.extend(
        MovePawn(destination)
        for destination in pawn_moves
    )

    # 2. Generate legal wall placements.
    if state.remaining_walls[player] > 0:

        for row in range(BOARD_SIZE - 1):

            for col in range(BOARD_SIZE - 1):

                for orientation in (
                    Orientation.HORIZONTAL,
                    Orientation.VERTICAL,
                ):

                    wall = Wall(
                        position=(row, col),
                        orientation=orientation,
                    )

                    if is_wall_placement_valid(
                        state,
                        wall,
                        player,
                    ):
                        actions.append(
                            PlaceWall(wall)
                        )

    return actions


def apply_action(
    state: GameState,
    action: Action,
) -> GameState:
    """
    Apply a legal action and return a new GameState.

    The original state remains unchanged.
    """

    if not is_legal_action(state, action):
        raise ValueError(
            f"Illegal action: {action}"
        )

    player = state.current_player

    # Case 1: Move Pawn
    if isinstance(action, MovePawn):

        positions = list(state.positions)

        positions[player] = action.destination

        new_state = replace(
            state,
            positions=tuple(positions),
            current_player=1 - player,
        )

        return new_state

    # Case 2: Place Wall
    if isinstance(action, PlaceWall):

        remaining = list(state.remaining_walls)

        remaining[player] -= 1

        new_state = replace(
            state,
            walls=state.walls | {action.wall},
            remaining_walls=tuple(remaining),
            current_player=1 - player,
        )

        return new_state

    raise ValueError("Unsupported action type.")
