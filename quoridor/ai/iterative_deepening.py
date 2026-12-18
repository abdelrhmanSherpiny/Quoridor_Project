
from time import perf_counter

from quoridor.game.state import (
    BOARD_SIZE,
    GameState,
)

from quoridor.game.actions import (
    Action,
    MovePawn,
)

from quoridor.game.engine import is_terminal

from quoridor.game.rules import get_legal_pawn_moves

from .evaluation import (
    EvaluationWeights,
    DEFAULT_WEIGHTS,
)

from .alpha_beta import (
    search_root,
    SearchTimeout,
    new_stats,
)


def fallback_action(state: GameState) -> Action:
    """
    Quickly obtain a legal pawn move.

    Prefer movement toward the goal row.
    """

    player = state.current_player

    destinations = get_legal_pawn_moves(
        state,
        player,
    )

    if not destinations:
        raise RuntimeError("No legal pawn moves available.")

    goal_row = BOARD_SIZE - 1 if player == 0 else 0

    destination = min(
        destinations,
        key=lambda pos: abs(pos[0] - goal_row),
    )

    return MovePawn(destination)


class HardPlayer:

    def __init__(
        self,
        time_limit: float = 2.0,
        max_depth: int = 64,
        weights: EvaluationWeights = DEFAULT_WEIGHTS,
        max_wall_actions: int | None = None,
    ):

        if not 0 < time_limit <= 2.0:
            raise ValueError(
                "Time limit must be between 0 and 2 seconds."
            )

        if max_depth < 1:
            raise ValueError("Max depth must be positive.")

        self.time_limit = time_limit
        self.max_depth = max_depth
        self.weights = weights
        self.max_wall_actions = max_wall_actions

        self.last_depth = 0
        self.last_nodes = 0
        self.last_cutoffs = 0
        self.last_wall_checks = 0
        self.last_time = 0.0
        self.last_score = None
        self.last_iterations = []
        self.last_timed_out = False

    def choose_action(
        self,
        state: GameState,
    ) -> Action:

        start = perf_counter()

        if is_terminal(state):
            raise ValueError("Game is already finished.")

        # Reserve a small safety margin.
        safety_margin = min(
            0.05,
            self.time_limit * 0.1,
        )

        deadline = (
            start
            + self.time_limit
            - safety_margin
        )

        # Always have a legal action ready.
        best_action = fallback_action(state)
        best_score = None

        self.last_depth = 0
        self.last_iterations = []
        self.last_timed_out = False

        stats = new_stats()

        for depth in range(1, self.max_depth + 1):

            iteration_start = perf_counter()
            nodes_before = stats["nodes"]

            if iteration_start >= deadline:
                self.last_timed_out = True
                break

            try:

                action, score = search_root(
                    state,
                    depth,
                    self.weights,
                    self.max_wall_actions,
                    stats,
                    deadline=deadline,
                    preferred_action=best_action,
                )

            except SearchTimeout:

                self.last_timed_out = True
                break

            if perf_counter() >= deadline:

                self.last_timed_out = True
                break

            # Only save fully completed iterations.
            best_action = action
            best_score = score

            self.last_depth = depth

            self.last_iterations.append({
                "depth": depth,
                "score": score,
                "nodes": (
                    stats["nodes"] - nodes_before
                ),
                "time": (
                    perf_counter() - iteration_start
                ),
            })

        self.last_nodes = stats["nodes"]
        self.last_cutoffs = stats["cutoffs"]
        self.last_wall_checks = stats["wall_checks"]
        self.last_score = best_score

        self.last_time = perf_counter() - start

        return best_action
