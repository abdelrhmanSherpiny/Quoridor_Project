
import pytest

from quoridor.game.state import GameState

from quoridor.ai.evaluation import (
    evaluate_state,
    EvaluationWeights,
    WIN_SCORE,
)


def make_state(
    p0=(0, 4),
    p1=(8, 4),
    remaining=(10, 10),
):
    return GameState(
        positions=(p0, p1),
        remaining_walls=remaining,
        walls=frozenset(),
        current_player=0,
    )


def test_initial_state_has_zero_score():

    state = make_state()

    assert evaluate_state(state, 0) == 0
    assert evaluate_state(state, 1) == 0


def test_evaluation_is_zero_sum():

    state = make_state(
        p0=(2, 4),
        p1=(7, 4),
        remaining=(8, 10),
    )

    score0 = evaluate_state(state, 0)
    score1 = evaluate_state(state, 1)

    assert score0 == -score1


def test_shorter_path_improves_evaluation():

    initial = make_state()

    advanced = make_state(
        p0=(1, 4),
    )

    assert (
        evaluate_state(advanced, 0)
        >
        evaluate_state(initial, 0)
    )


def test_more_remaining_walls_improves_evaluation():

    balanced = make_state()

    more_walls = make_state(
        remaining=(10, 8),
    )

    assert (
        evaluate_state(more_walls, 0)
        >
        evaluate_state(balanced, 0)
    )


def test_terminal_win_has_maximum_score():

    state = make_state(
        p0=(8, 4),
        p1=(7, 4),
    )

    assert evaluate_state(state, 0) == WIN_SCORE

    assert evaluate_state(state, 1) == -WIN_SCORE


def test_terminal_loss_has_minimum_score():

    state = make_state(
        p0=(1, 4),
        p1=(0, 4),
    )

    assert evaluate_state(state, 0) == -WIN_SCORE

    assert evaluate_state(state, 1) == WIN_SCORE


def test_invalid_perspective():

    state = make_state()

    with pytest.raises(ValueError):
        evaluate_state(state, 2)


def test_changing_weights_changes_preferred_state():

    # Candidate A: one step closer, but two fewer walls.
    progress_state = make_state(
        p0=(1, 4),
        p1=(8, 4),
        remaining=(8, 10),
    )

    # Candidate B: equal distances, but more walls.
    resource_state = make_state(
        p0=(0, 4),
        p1=(8, 4),
        remaining=(10, 10),
    )

    progress_priority = EvaluationWeights(
        distance=100,
        walls=10,
    )

    resource_priority = EvaluationWeights(
        distance=10,
        walls=10,
    )

    score_a_high = evaluate_state(
        progress_state, 0, progress_priority
    )

    score_b_high = evaluate_state(
        resource_state, 0, progress_priority
    )

    score_a_low = evaluate_state(
        progress_state, 0, resource_priority
    )

    score_b_low = evaluate_state(
        resource_state, 0, resource_priority
    )

    # Higher distance weight prefers progress.
    assert score_a_high > score_b_high

    # Lower distance weight prefers wall conservation.
    assert score_a_low < score_b_low
