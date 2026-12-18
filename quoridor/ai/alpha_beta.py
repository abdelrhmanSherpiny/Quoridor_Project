
from math import inf

from quoridor.game.state import GameState

from quoridor.game.actions import Action

from quoridor.game.engine import (
    apply_action,
    get_legal_actions,
    is_terminal,
)

from .minimax import get_search_actions

from .evaluation import (
    evaluate_state,
    EvaluationWeights,
    DEFAULT_WEIGHTS,
)

from .move_ordering import order_actions


def generate_actions(
    state: GameState,
    max_wall_actions: int | None,
) -> list[Action]:

    if max_wall_actions is None:
        return get_legal_actions(state)

    return get_search_actions(
        state,
        max_wall_actions,
    )


def alpha_beta(
    state: GameState,
    depth: int,
    perspective: int,
    alpha: float = -inf,
    beta: float = inf,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
    max_wall_actions: int | None = None,
    stats: dict | None = None,
) -> float:
    """
    Minimax with Alpha-Beta pruning.

    None means full-width legal action generation.
    An integer enables optional selective search.
    """

    if stats is None:
        stats = {
            "nodes": 0,
            "cutoffs": 0,
            "pruned_actions": 0,
        }

    stats["nodes"] += 1

    # Terminal state.
    if is_terminal(state):

        score = evaluate_state(
            state,
            perspective,
            weights,
        )

        if score > 0:
            return score + depth

        return score - depth

    # Search depth reached.
    if depth == 0:

        return evaluate_state(
            state,
            perspective,
            weights,
        )

    actions = generate_actions(
        state,
        max_wall_actions,
    )

    if not actions:
        return evaluate_state(
            state,
            perspective,
            weights,
        )

    # Improve pruning by searching promising moves first.
    actions = order_actions(state, actions)

    maximizing = (
        state.current_player == perspective
    )

    if maximizing:

        value = -inf

        for index, action in enumerate(actions):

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

            value = max(value, score)

            alpha = max(alpha, value)

            # Beta cutoff.
            if alpha >= beta:

                stats["cutoffs"] += 1

                stats["pruned_actions"] += (
                    len(actions) - index - 1
                )

                break

        return value

    else:

        value = inf

        for index, action in enumerate(actions):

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

            value = min(value, score)

            beta = min(beta, value)

            # Alpha cutoff.
            if alpha >= beta:

                stats["cutoffs"] += 1

                stats["pruned_actions"] += (
                    len(actions) - index - 1
                )

                break

        return value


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
        self.last_score = None

    def choose_action(
        self,
        state: GameState,
    ) -> Action:

        if is_terminal(state):
            raise ValueError("Game is already finished.")

        perspective = state.current_player

        actions = generate_actions(
            state,
            self.max_wall_actions,
        )

        if not actions:
            raise ValueError("No legal actions available.")

        actions = order_actions(state, actions)

        best_action = actions[0]
        best_score = -inf

        alpha = -inf
        beta = inf

        stats = {
            "nodes": 1,
            "cutoffs": 0,
            "pruned_actions": 0,
        }

        for action in actions:

            child = apply_action(state, action)

            score = alpha_beta(
                child,
                self.depth - 1,
                perspective,
                alpha,
                beta,
                self.weights,
                self.max_wall_actions,
                stats,
            )

            if score > best_score:

                best_score = score
                best_action = action

            alpha = max(alpha, best_score)

        self.last_nodes = stats["nodes"]
        self.last_cutoffs = stats["cutoffs"]
        self.last_pruned_actions = stats["pruned_actions"]
        self.last_score = best_score

        return best_action
