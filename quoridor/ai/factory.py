
from .players import (
    PlayerStrategy,
    GreedyPlayer,
)

from .minimax import MinimaxPlayer

from .iterative_deepening import HardPlayer


MEDIUM_WALL_LIMIT = 8


def create_ai(
    difficulty: str,
) -> PlayerStrategy:

    if difficulty == "easy":
        return GreedyPlayer()

    if difficulty == "medium":
        return MinimaxPlayer(
            depth=3,
            max_wall_actions=MEDIUM_WALL_LIMIT,
        )

    if difficulty == "hard":
        return HardPlayer(
            time_limit=2.0,
        )

    raise ValueError(
        f"Unknown difficulty: {difficulty}"
    )
