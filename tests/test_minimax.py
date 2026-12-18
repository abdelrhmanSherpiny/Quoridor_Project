
import pytest

from quoridor.game.state import (
    GameState,
    initial_state,
)

from quoridor.game.actions import (
    MovePawn,
    PlaceWall,
)

from quoridor.game.engine import (
    is_legal_action,
    apply_action,
    get_winner,
    get_legal_actions,
)

from quoridor.ai.minimax import (
    MinimaxPlayer,
    get_search_actions,
)


def make_state(
    p0=(0, 4),
    p1=(8, 4),
    remaining=(0, 0),
    current_player=0,
):

    return GameState(
        positions=(p0, p1),
        remaining_walls=remaining,
        walls=frozenset(),
        current_player=current_player,
    )


def test_minimax_returns_legal_action():

    state = make_state()

    ai = MinimaxPlayer(depth=3)

    action = ai.choose_action(state)

    assert is_legal_action(state, action)


def test_minimax_selects_immediate_win():

    state = make_state(
        p0=(7, 4),
        p1=(3, 4),
    )

    ai = MinimaxPlayer(depth=3)

    action = ai.choose_action(state)

    next_state = apply_action(state, action)

    assert get_winner(next_state) == 0


def test_minimax_works_for_player_one():

    state = make_state(
        p0=(5, 4),
        p1=(1, 4),
        current_player=1,
    )

    ai = MinimaxPlayer(depth=3)

    action = ai.choose_action(state)

    next_state = apply_action(state, action)

    assert get_winner(next_state) == 1


def test_minimax_counts_searched_nodes():

    state = make_state()

    ai = MinimaxPlayer(depth=3)

    ai.choose_action(state)

    assert ai.last_nodes > 1


def test_search_action_limit():

    state = initial_state()

    actions = get_search_actions(
        state,
        max_wall_actions=8,
    )

    pawn_moves = [
        a for a in actions
        if isinstance(a, MovePawn)
    ]

    wall_moves = [
        a for a in actions
        if isinstance(a, PlaceWall)
    ]

    assert len(pawn_moves) == 3
    assert len(wall_moves) == 8

    assert all(
        is_legal_action(state, action)
        for action in actions
    )


def test_full_width_search():

    state = initial_state()

    actions = get_search_actions(
        state,
        max_wall_actions=None,
    )

    assert actions == get_legal_actions(state)


def test_minimax_rejects_terminal_state():

    state = make_state(
        p0=(8, 4),
        p1=(3, 4),
    )

    ai = MinimaxPlayer()

    with pytest.raises(ValueError):
        ai.choose_action(state)


def test_invalid_depth():

    with pytest.raises(ValueError):
        MinimaxPlayer(depth=0)

from quoridor.ai.evaluation import EvaluationWeights


def test_weights_change_ai_decision():

    state = make_state(
        p0=(0, 4),
        p1=(1, 0),
        remaining=(10, 10),
    )

    distance_ai = MinimaxPlayer(
        depth=1,
        weights=EvaluationWeights(
            distance=100,
            walls=10,
        ),
    )

    conservation_ai = MinimaxPlayer(
        depth=1,
        weights=EvaluationWeights(
            distance=10,
            walls=20,
        ),
    )

    assert isinstance(
        distance_ai.choose_action(state),
        PlaceWall,
    )

    assert isinstance(
        conservation_ai.choose_action(state),
        MovePawn,
    )