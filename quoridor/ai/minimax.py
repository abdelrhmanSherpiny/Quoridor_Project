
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

from quoridor.game.rules import (
    get_legal_pawn_moves,
)

from quoridor.game.pathfinding import (
    shortest_path,
    is_wall_placement_valid,
)

from .evaluation import (
    evaluate_state,
    EvaluationWeights,
    DEFAULT_WEIGHTS,
    WIN_SCORE,
)


def wall_edges(wall: Wall) -> set:
    """Return the two board edges blocked by a wall."""

    r, c = wall.position

    if wall.orientation == Orientation.HORIZONTAL:
        return {
            frozenset(((r, c), (r + 1, c))),
            frozenset(((r, c + 1), (r + 1, c + 1))),
        }

    return {
        frozenset(((r, c), (r, c + 1))),
        frozenset(((r + 1, c), (r + 1, c + 1))),
    }


def path_edges(path) -> set:
    """Convert a path into a set of undirected edges."""

    if path is None:
        return set()

    return {
        frozenset((start, end))
        for start, end in zip(path, path[1:])
    }


def get_search_actions(
    state: GameState,
    max_wall_actions: int | None = 8,
) -> list[Action]:

    if is_terminal(state):
        return []

    # Full-width search.
    if max_wall_actions is None:
        return get_legal_actions(state)

    if max_wall_actions < 1:
        raise ValueError("Wall limit must be positive.")

    player = state.current_player
    opponent = 1 - player

    # Keep all legal pawn moves.
    actions: list[Action] = [
        MovePawn(destination)
        for destination in get_legal_pawn_moves(
            state, player
        )
    ]

    if state.remaining_walls[player] <= 0:
        return actions

    # Obtain both shortest paths.
    my_path = path_edges(
        shortest_path(state, player)
    )

    opponent_path = path_edges(
        shortest_path(state, opponent)
    )

    opponent_row, opponent_col = (
        state.positions[opponent]
    )

    candidates = []

    for row in range(BOARD_SIZE - 1):
        for col in range(BOARD_SIZE - 1):
            for orientation in Orientation:

                wall = Wall(
                    (row, col),
                    orientation,
                )

                edges = wall_edges(wall)

                opponent_hits = len(
                    edges & opponent_path
                )

                own_hits = len(
                    edges & my_path
                )

                proximity = (
                    abs(row - opponent_row)
                    + abs(col - opponent_col)
                )

                # Higher scores have higher priority.
                score = (
                    3 * opponent_hits
                    - 2 * own_hits
                    - 0.1 * proximity
                )

                candidates.append((score, wall))

    candidates.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    added_walls = 0

    for _, wall in candidates:

        if is_wall_placement_valid(state, wall):

            actions.append(PlaceWall(wall))
            added_walls += 1

            if added_walls >= max_wall_actions:
                break

    return actions


def minimax(
    state: GameState,
    depth: int,
    perspective: int,
    weights: EvaluationWeights = DEFAULT_WEIGHTS,
    max_wall_actions: int | None = 8,
    stats: dict | None = None,
) -> float:

    if stats is not None:
        stats["nodes"] += 1

    # Base case 1: Terminal state.
    if is_terminal(state):

        score = evaluate_state(
            state, perspective, weights
        )

        # Prefer faster wins and slower losses.
        if score > 0:
            return score + depth

        return score - depth

    # Base case 2: Depth limit reached.
    if depth == 0:

        return evaluate_state(
            state, perspective, weights
        )

    actions = get_search_actions(
        state,
        max_wall_actions,
    )

    if not actions:
        return evaluate_state(
            state, perspective, weights
        )

    maximizing = (
        state.current_player == perspective
    )

    # Maximizing player.
    if maximizing:

        best_score = -inf

        for action in actions:

            child = apply_action(state, action)

            score = minimax(
                child,
                depth - 1,
                perspective,
                weights,
                max_wall_actions,
                stats,
            )

            best_score = max(best_score, score)

        return best_score

    # Minimizing player.
    best_score = inf

    for action in actions:

        child = apply_action(state, action)

        score = minimax(
            child,
            depth - 1,
            perspective,
            weights,
            max_wall_actions,
            stats,
        )

        best_score = min(best_score, score)

    return best_score


class MinimaxPlayer:

    def __init__(
        self,
        depth: int = 3,
        weights: EvaluationWeights = DEFAULT_WEIGHTS,
        max_wall_actions: int | None = 8,
    ):

        if depth < 1:
            raise ValueError("Depth must be positive.")

        self.depth = depth
        self.weights = weights
        self.max_wall_actions = max_wall_actions

        self.last_nodes = 0
        self.last_score = None

    def choose_action(
        self,
        state: GameState,
    ) -> Action:

        perspective = state.current_player

        actions = get_search_actions(
            state,
            self.max_wall_actions,
        )

        if not actions:
            raise ValueError("No legal actions available.")

        best_action = actions[0]
        best_score = -inf

        # Include the root node.
        stats = {"nodes": 1}

        for action in actions:

            child = apply_action(state, action)

            score = minimax(
                child,
                self.depth - 1,
                perspective,
                self.weights,
                self.max_wall_actions,
                stats,
            )

            if score > best_score:

                best_score = score
                best_action = action

        self.last_nodes = stats["nodes"]
        self.last_score = best_score

        return best_action
