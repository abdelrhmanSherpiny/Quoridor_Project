
import random
from typing import Protocol

from quoridor.game.state import GameState

from quoridor.game.actions import (
    Action,
    MovePawn,
)

from quoridor.game.engine import (
    get_legal_actions,
    apply_action,
    is_terminal,
)

from quoridor.game.rules import (
    get_legal_pawn_moves,
)

from quoridor.game.pathfinding import (
    shortest_path_length,
)


class PlayerStrategy(Protocol):
    """Common interface for all AI players."""

    def choose_action(self, state: GameState) -> Action:
        ...


class RandomPlayer:
    """Choose a random legal action."""

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def choose_action(self, state: GameState) -> Action:

        actions = get_legal_actions(state)

        if not actions:
            raise ValueError("No legal actions available.")

        return self.rng.choice(actions)


class GreedyPlayer:
    """
    Choose a pawn move that minimizes
    the player's shortest path to the goal.
    """

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def choose_action(self, state: GameState) -> Action:

        if is_terminal(state):
            raise ValueError("Game is already finished.")

        player = state.current_player

        # Generate legal pawn destinations.
        destinations = get_legal_pawn_moves(
            state,
            player,
        )

        # Fallback if no pawn movement is available.
        if not destinations:

            actions = get_legal_actions(state)

            if not actions:
                raise ValueError("No legal actions available.")

            return self.rng.choice(actions)

        scored_actions = []

        for destination in destinations:

            action = MovePawn(destination)

            # Simulate the move.
            next_state = apply_action(
                state,
                action,
            )

            # Calculate the remaining shortest path.
            distance = shortest_path_length(
                next_state,
                player,
            )

            if distance is not None:

                scored_actions.append(
                    (distance, action)
                )

        if not scored_actions:
            raise RuntimeError("Could not evaluate legal moves.")

        # Find the minimum path distance.
        best_distance = min(
            distance
            for distance, action in scored_actions
        )

        # Randomly break ties.
        best_actions = [
            action
            for distance, action in scored_actions
            if distance == best_distance
        ]

        return self.rng.choice(best_actions)
