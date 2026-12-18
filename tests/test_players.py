import pytest

from quoridor.game.state import GameState
from quoridor.game.actions import MovePawn
from quoridor.game.engine import is_legal_action, apply_action
from quoridor.game.pathfinding import shortest_path_length
from quoridor.ai.players import RandomPlayer, GreedyPlayer


def make_state():

    return GameState(
        positions=((0, 4), (8, 4)),
        remaining_walls=(10, 10),
        walls=frozenset(),
        current_player=0,
    )


def test_random_player_returns_legal_action():

    state = make_state()

    ai = RandomPlayer(seed=42)

    action = ai.choose_action(state)

    assert is_legal_action(state, action)


def test_greedy_player_returns_legal_action():

    state = make_state()

    ai = GreedyPlayer(seed=42)

    action = ai.choose_action(state)

    assert is_legal_action(state, action)


def test_greedy_player_moves_toward_goal():

    state = make_state()

    ai = GreedyPlayer(seed=42)

    action = ai.choose_action(state)

    assert isinstance(action, MovePawn)

    next_state = apply_action(state, action)

    assert shortest_path_length(next_state, 0) == 7


def test_random_player_rejects_finished_game():

    state = GameState(
        positions=((8, 4), (0, 4)),
        remaining_walls=(10, 10),
        walls=frozenset(),
        current_player=0,
    )

    ai = RandomPlayer()

    with pytest.raises(ValueError):
        ai.choose_action(state)


def test_greedy_player_rejects_finished_game():

    state = GameState(
        positions=((8, 4), (0, 4)),
        remaining_walls=(10, 10),
        walls=frozenset(),
        current_player=0,
    )

    ai = GreedyPlayer()

    with pytest.raises(ValueError):
        ai.choose_action(state)
