
from dataclasses import dataclass

from quoridor.game.state import GameState

from quoridor.game.engine import get_winner

from quoridor.game.pathfinding import (
    shortest_path_length,
)


WIN_SCORE = 100_000


@dataclass(frozen=True)
class EvaluationWeights:
    distance: float = 100.0
    walls: float = 10.0


DEFAULT_WEIGHTS = EvaluationWeights()


def evaluate_state(
    state: GameState,
    perspective: int,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
) -> float:
    """
    Evaluate a game state from one player's perspective.

    Positive score: favorable to perspective.
    Negative score: favorable to the opponent.
    """

    if perspective not in (0, 1):
        raise ValueError("Perspective must be 0 or 1.")

    # Handle terminal states first.
    winner = get_winner(state)

    if winner is not None:

        if winner == perspective:
            return WIN_SCORE

        return -WIN_SCORE

    opponent = 1 - perspective

    # Feature 1: Shortest path distances.
    my_distance = shortest_path_length(
        state,
        perspective,
    )

    opponent_distance = shortest_path_length(
        state,
        opponent,
    )

    if my_distance is None:
        return -WIN_SCORE

    if opponent_distance is None:
        return WIN_SCORE

    distance_score = (
        opponent_distance - my_distance
    ) * weights.distance

    # Feature 2: Remaining walls.
    my_walls = state.remaining_walls[perspective]

    opponent_walls = state.remaining_walls[opponent]

    walls_score = (
        my_walls - opponent_walls
    ) * weights.walls

    return distance_score + walls_score
