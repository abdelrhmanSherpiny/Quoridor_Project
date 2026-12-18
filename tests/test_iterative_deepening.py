
import pytest

from time import perf_counter

from quoridor.game.state import (
    GameState,
    initial_state,
)

from quoridor.game.engine import (
    apply_action,
    is_legal_action,
    get_winner,
)

from quoridor.game.actions import MovePawn

from quoridor.ai.alpha_beta import (
    SearchTimeout,
    search_root,
)

from quoridor.ai.iterative_deepening import (
    HardPlayer,
    fallback_action,
)


def test_fallback_is_legal():

    state = initial_state()

    assert is_legal_action(
        state,
        fallback_action(state),
    )


def test_hard_returns_legal_action():

    state = initial_state()

    ai = HardPlayer(time_limit=0.2)

    action = ai.choose_action(state)

    assert is_legal_action(state, action)


def test_hard_works_for_player_one():

    state = apply_action(
        initial_state(),
        MovePawn((1, 4)),
    )

    ai = HardPlayer(time_limit=0.2)

    action = ai.choose_action(state)

    assert state.current_player == 1

    assert is_legal_action(state, action)


def test_hard_selects_immediate_win():

    state = GameState(
        positions=((7, 4), (3, 4)),
        remaining_walls=(0, 0),
        walls=frozenset(),
        current_player=0,
    )

    ai = HardPlayer(
        time_limit=0.2,
        max_depth=3,
    )

    action = ai.choose_action(state)

    assert get_winner(
        apply_action(state, action)
    ) == 0


def test_hard_respects_max_depth():

    state = initial_state()

    ai = HardPlayer(
        time_limit=2.0,
        max_depth=2,
    )

    ai.choose_action(state)

    assert ai.last_depth == 2

    assert len(ai.last_iterations) == 2


def test_expired_deadline():

    with pytest.raises(SearchTimeout):

        search_root(
            initial_state(),
            depth=3,
            deadline=perf_counter() - 1,
        )


def test_hard_returns_fallback_on_timeout(monkeypatch):

    state = initial_state()

    def interrupted_search(*args, **kwargs):
        raise SearchTimeout

    monkeypatch.setattr(
        "quoridor.ai.iterative_deepening.search_root",
        interrupted_search,
    )

    ai = HardPlayer()

    action = ai.choose_action(state)

    assert ai.last_depth == 0
    assert ai.last_timed_out
    assert is_legal_action(state, action)


def test_hard_keeps_last_completed_depth(monkeypatch):

    state = initial_state()

    expected_action = MovePawn((0, 3))

    def mock_search(state, depth, *args, **kwargs):

        if depth == 1:
            return expected_action, 100.0

        raise SearchTimeout

    monkeypatch.setattr(
        "quoridor.ai.iterative_deepening.search_root",
        mock_search,
    )

    ai = HardPlayer()

    action = ai.choose_action(state)

    assert ai.last_depth == 1
    assert ai.last_score == 100.0
    assert action == expected_action


@pytest.mark.parametrize(
    "time_limit",
    [-1, 0, 2.1],
)
def test_invalid_time_limit(time_limit):

    with pytest.raises(ValueError):
        HardPlayer(time_limit=time_limit)
