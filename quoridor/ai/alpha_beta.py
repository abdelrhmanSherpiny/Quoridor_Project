
from math import inf

from quoridor.game.state import (
    BOARD_SIZE,
    GameState,
    Wall,
    Orientation,
)

from quoridor.game.actions import (
    Action,
    MovePawn,
    PlaceWall,
)

from quoridor.game.engine import (
    apply_action,
    get_legal_actions,
    is_terminal,
)

from quoridor.game.rules import get_legal_pawn_moves

from quoridor.game.pathfinding import (
    is_wall_placement_valid,
)

from .minimax import get_search_actions

from .evaluation import (
    evaluate_state,
    EvaluationWeights,
    DEFAULT_WEIGHTS,
)

from .move_ordering import order_actions

from time import perf_counter

def new_stats() -> dict:

    return {
        "nodes": 0,
        "cutoffs": 0,
        "skipped_candidates": 0,
        "wall_checks": 0,
        "pruned_actions": 0,
    }


def generate_actions(
    state: GameState,
    max_wall_actions: int | None,
) -> list[Action]:
    """Generate fully validated actions."""

    if max_wall_actions is None:
        return get_legal_actions(state)

    return get_search_actions(
        state,
        max_wall_actions,
    )


def ordered_candidates(
    state: GameState,
    max_wall_actions: int | None = None,
) -> list[Action]:
    """
    Full-width mode generates unvalidated wall candidates.

    Selective mode preserves the existing candidate policy.
    """

    if is_terminal(state):
        return []

    if max_wall_actions is not None:

        return order_actions(
            state,
            get_search_actions(
                state,
                max_wall_actions,
            ),
        )

    player = state.current_player

    candidates: list[Action] = [
        MovePawn(destination)
        for destination in get_legal_pawn_moves(
            state, player
        )
    ]

    if state.remaining_walls[player] > 0:

        for row in range(BOARD_SIZE - 1):

            for col in range(BOARD_SIZE - 1):

                for orientation in Orientation:

                    candidates.append(
                        PlaceWall(
                            Wall(
                                (row, col),
                                orientation,
                            )
                        )
                    )

    return order_actions(state, candidates)


def candidate_is_legal(
    state: GameState,
    action: Action,
    max_wall_actions: int | None,
    stats: dict,
) -> bool:

    # Selective candidates are already validated.
    if max_wall_actions is not None:
        return True

    # Pawn moves are already legal.
    if isinstance(action, MovePawn):
        return True

    # Validate walls only when needed.
    if isinstance(action, PlaceWall):

        stats["wall_checks"] = (
            stats.get("wall_checks", 0) + 1
        )

        return is_wall_placement_valid(
            state,
            action.wall,
        )

    return False


def record_cutoff(
    stats: dict,
    remaining: int,
):

    stats["cutoffs"] = stats.get("cutoffs", 0) + 1

    stats["skipped_candidates"] = (
        stats.get("skipped_candidates", 0)
        + remaining
    )

    # Compatibility with previous benchmarks.
    stats["pruned_actions"] = stats["skipped_candidates"]



def alpha_beta(
    state: GameState,
    depth: int,
    perspective: int,
    alpha: float = -inf,
    beta: float = inf,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
    max_wall_actions: int | None = None,
    stats: dict | None = None,
    *,
    deadline: float | None = None,
) -> float:

    check_deadline(deadline)

    if stats is None:
        stats = new_stats()

    stats["nodes"] = stats.get("nodes", 0) + 1

    if is_terminal(state):

        score = evaluate_state(
            state, perspective, weights
        )

        return (
            score + depth
            if score > 0
            else score - depth
        )

    if depth <= 0:

        return evaluate_state(
            state, perspective, weights
        )

    candidates = ordered_candidates(
        state,
        max_wall_actions,
    )

    check_deadline(deadline)

    maximizing = (
        state.current_player == perspective
    )

    value = -inf if maximizing else inf

    found_legal_action = False

    for index, action in enumerate(candidates):

        check_deadline(deadline)

        if not candidate_is_legal(
            state,
            action,
            max_wall_actions,
            stats,
        ):
            continue

        found_legal_action = True

        check_deadline(deadline)

        child = apply_action(state, action)

        score = alpha_beta(
            child,
            depth - 1,
            perspective,
            alpha,
            beta,
            weights,
            max_wall_actions,
            stats,
            deadline=deadline,
        )

        if maximizing:

            value = max(value, score)
            alpha = max(alpha, value)

        else:

            value = min(value, score)
            beta = min(beta, value)

        if alpha >= beta:

            record_cutoff(
                stats,
                len(candidates) - index - 1,
            )

            break

    check_deadline(deadline)

    if not found_legal_action:

        return evaluate_state(
            state, perspective, weights
        )

    return value


def search_root(
    state: GameState,
    depth: int,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
    max_wall_actions: int | None = None,
    stats: dict | None = None,
) -> tuple[Action, float]:

    if depth < 1:
        raise ValueError("Depth must be positive.")

    if is_terminal(state):
        raise ValueError("Game is already finished.")

    if stats is None:
        stats = new_stats()

    stats["nodes"] = stats.get("nodes", 0) + 1

    perspective = state.current_player

    candidates = ordered_candidates(
        state,
        max_wall_actions,
    )

    best_action = None
    best_score = -inf

    alpha = -inf
    beta = inf

    for action in candidates:

        if not candidate_is_legal(
            state,
            action,
            max_wall_actions,
            stats,
        ):
            continue

        child = apply_action(state, action)

        score = alpha_beta(
            child,
            depth - 1,
            perspective,
            alpha,
            beta,
            weights,
            max_wall_actions,
            stats,
        )

        if best_action is None or score > best_score:

            best_action = action
            best_score = score

        alpha = max(alpha, best_score)

    if best_action is None:
        raise ValueError("No legal actions available.")

    return best_action, best_score


def search_root(
    state: GameState,
    depth: int,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
    max_wall_actions: int | None = None,
    stats: dict | None = None,
    *,
    deadline: float | None = None,
    preferred_action: Action | None = None,
) -> tuple[Action, float]:

    check_deadline(deadline)

    if depth < 1:
        raise ValueError("Depth must be positive.")

    if is_terminal(state):
        raise ValueError("Game is already finished.")

    if stats is None:
        stats = new_stats()

    stats["nodes"] = stats.get("nodes", 0) + 1

    perspective = state.current_player

    candidates = ordered_candidates(
        state,
        max_wall_actions,
    )

    # Search the previous iteration's best move first.
    if preferred_action in candidates:

        candidates.remove(preferred_action)
        candidates.insert(0, preferred_action)

    check_deadline(deadline)

    best_action = None
    best_score = -inf

    alpha = -inf
    beta = inf

    for action in candidates:

        check_deadline(deadline)

        if not candidate_is_legal(
            state,
            action,
            max_wall_actions,
            stats,
        ):
            continue

        check_deadline(deadline)

        child = apply_action(state, action)

        score = alpha_beta(
            child,
            depth - 1,
            perspective,
            alpha,
            beta,
            weights,
            max_wall_actions,
            stats,
            deadline=deadline,
        )

        if best_action is None or score > best_score:

            best_action = action
            best_score = score

        alpha = max(alpha, best_score)

    check_deadline(deadline)

    if best_action is None:
        raise ValueError("No legal actions available.")

    return best_action, best_score


class AlphaBetaPlayer:

    def __init__(
        self,
        depth: int = 3,
        weights: EvaluationWeights = DEFAULT_WEIGHTS,
        max_wall_actions: int | None = None,
    ):

        if depth < 1:
            raise ValueError("Depth must be positive.")

        self.depth = depth
        self.weights = weights
        self.max_wall_actions = max_wall_actions

        self.last_nodes = 0
        self.last_cutoffs = 0
        self.last_pruned_actions = 0
        self.last_skipped_candidates = 0
        self.last_wall_checks = 0
        self.last_score = None

    def choose_action(
        self,
        state: GameState,
    ) -> Action:

        stats = new_stats()

        action, score = search_root(
            state,
            self.depth,
            self.weights,
            self.max_wall_actions,
            stats,
        )

        self.last_nodes = stats["nodes"]
        self.last_cutoffs = stats["cutoffs"]
        self.last_score = score

        self.last_skipped_candidates = (
            stats["skipped_candidates"]
        )

        self.last_wall_checks = stats["wall_checks"]

        self.last_pruned_actions = (
            stats["pruned_actions"]
        )

        return action

class SearchTimeout(Exception):
    """Raised when the search reaches its deadline."""


def check_deadline(deadline: float | None) -> None:

    if deadline is not None:
        if perf_counter() >= deadline:
            raise SearchTimeout