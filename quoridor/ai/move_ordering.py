
from quoridor.game.state import (
    BOARD_SIZE,
    GameState,
)

from quoridor.game.actions import (
    Action,
    MovePawn,
    PlaceWall,
)

from quoridor.game.pathfinding import shortest_path

from .minimax import (
    wall_edges,
    path_edges,
)


def order_actions(
    state: GameState,
    actions: list[Action],
) -> list[Action]:
    """
    Order all legal actions from most promising
    to least promising.

    Important: No action is removed.
    """

    player = state.current_player
    opponent = 1 - player

    goal_row = (
        BOARD_SIZE - 1
        if player == 0
        else 0
    )

    current_position = state.positions[player]
    opponent_position = state.positions[opponent]

    # Calculate current shortest paths.
    my_path = path_edges(
        shortest_path(state, player)
    )

    opponent_path = path_edges(
        shortest_path(state, opponent)
    )

    def score_action(action: Action) -> float:

        if isinstance(action, MovePawn):

            destination = action.destination

            # Immediate winning move.
            if destination[0] == goal_row:
                return 1_000_000

            current_distance = abs(
                goal_row - current_position[0]
            )

            next_distance = abs(
                goal_row - destination[0]
            )

            progress = current_distance - next_distance

            return 100 + 20 * progress

        if isinstance(action, PlaceWall):

            edges = wall_edges(action.wall)

            opponent_hits = len(
                edges & opponent_path
            )

            own_hits = len(
                edges & my_path
            )

            row, col = action.wall.position

            proximity = (
                abs(row - opponent_position[0])
                + abs(col - opponent_position[1])
            )

            return (
                100
                + 40 * opponent_hits
                - 60 * own_hits
                - 0.1 * proximity
            )

        return float("-inf")

    return sorted(
        actions,
        key=score_action,
        reverse=True,
    )
