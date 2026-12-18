
import pytest

from quoridor.game.state import (
    GameState,
    initial_state,
)

from quoridor.game.engine import (
    is_legal_action,
    apply_action,
    get_legal_actions,
)

from quoridor.ai.minimax import minimax

from quoridor.ai.alpha_beta import (
    AlphaBetaPlayer,
    alpha_beta,
)

from quoridor.ai.move_ordering import order_actions

from quoridor.ai.alpha_beta import (
    ordered_candidates,
    candidate_is_legal,
    new_stats,
)

from quoridor.ai.minimax import MinimaxPlayer

from quoridor.game.actions import (
    MovePawn,
    PlaceWall,
)

from quoridor.game.state import (
    Wall,
    Orientation,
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


def test_alpha_beta_returns_legal_action():

    state = make_state()

    ai = AlphaBetaPlayer(depth=3)

    action = ai.choose_action(state)

    assert is_legal_action(state, action)


def test_alpha_beta_selects_immediate_win():

    state = make_state(
        p0=(7, 4),
        p1=(3, 4),
    )

    ai = AlphaBetaPlayer(depth=3)

    action = ai.choose_action(state)

    next_state = apply_action(state, action)

    assert next_state.positions[0][0] == 8


def test_alpha_beta_matches_minimax():

    state = make_state(
        p0=(2, 4),
        p1=(6, 4),
    )

    plain_score = minimax(
        state,
        depth=3,
        perspective=0,
        max_wall_actions=None,
    )

    stats = {
        "nodes": 0,
        "cutoffs": 0,
        "pruned_actions": 0,
    }

    pruned_score = alpha_beta(
        state,
        depth=3,
        perspective=0,
        max_wall_actions=None,
        stats=stats,
    )

    assert pruned_score == plain_score


def test_move_ordering_does_not_remove_actions():

    state = initial_state()

    actions = get_legal_actions(state)

    ordered = order_actions(
        state,
        actions,
    )

    assert len(ordered) == len(actions)

    assert all(
        action in ordered
        for action in actions
    )


def test_alpha_beta_counts_nodes():

    state = make_state()

    ai = AlphaBetaPlayer(depth=3)

    ai.choose_action(state)

    assert ai.last_nodes > 1


def test_alpha_beta_tracks_cutoffs():

    state = make_state()

    ai = AlphaBetaPlayer(depth=3)

    ai.choose_action(state)

    assert ai.last_cutoffs >= 0
    assert ai.last_pruned_actions >= 0


def test_alpha_beta_rejects_finished_game():

    state = make_state(
        p0=(8, 4),
        p1=(3, 4),
    )

    ai = AlphaBetaPlayer()

    with pytest.raises(ValueError):
        ai.choose_action(state)


def test_invalid_depth():

    with pytest.raises(ValueError):
        AlphaBetaPlayer(depth=0)



def test_lazy_candidates_preserve_all_legal_actions():

    state = initial_state()

    state = apply_action(
        state,
        PlaceWall(
            Wall((3, 3), Orientation.HORIZONTAL)
        ),
    )

    candidates = ordered_candidates(
        state,
        max_wall_actions=None,
    )

    stats = new_stats()

    legal_candidates = [
        action
        for action in candidates
        if candidate_is_legal(
            state,
            action,
            None,
            stats,
        )
    ]

    assert set(legal_candidates) == set(
        get_legal_actions(state)
    )


def test_lazy_alpha_beta_matches_full_minimax():

    state = initial_state()

    plain = MinimaxPlayer(
        depth=2,
        max_wall_actions=None,
    )

    pruned = AlphaBetaPlayer(
        depth=2,
        max_wall_actions=None,
    )

    plain.choose_action(state)
    action = pruned.choose_action(state)

    assert plain.last_score == pruned.last_score

    assert is_legal_action(state, action)

    assert pruned.last_nodes < plain.last_nodes


def test_lazy_alpha_beta_matches_midgame_minimax():

    state = initial_state()

    state = apply_action(
        state,
        MovePawn((1, 4)),
    )

    state = apply_action(
        state,
        PlaceWall(
            Wall((2, 4), Orientation.HORIZONTAL)
        ),
    )

    plain = MinimaxPlayer(
        depth=2,
        max_wall_actions=None,
    )

    pruned = AlphaBetaPlayer(
        depth=2,
        max_wall_actions=None,
    )

    plain.choose_action(state)
    action = pruned.choose_action(state)

    assert plain.last_score == pruned.last_score

    assert is_legal_action(state, action)


def test_lazy_search_records_wall_checks():

    state = initial_state()

    ai = AlphaBetaPlayer(
        depth=2,
        max_wall_actions=None,
    )

    ai.choose_action(state)

    assert ai.last_wall_checks > 0

    assert ai.last_skipped_candidates > 0
