
import pytest

from quoridor.game.state import (
    GameState,
    Wall,
    Orientation,
)

from quoridor.game.actions import (
    MovePawn,
    PlaceWall,
)

from quoridor.game.engine import (
    get_legal_actions,
    is_legal_action,
    apply_action,
    is_terminal,
    get_winner,
)


def make_state(
    p0=(0, 4),
    p1=(8, 4),
    walls=(),
    remaining=(10, 10),
    current_player=0,
):
    return GameState(
        positions=(p0, p1),
        remaining_walls=remaining,
        walls=frozenset(walls),
        current_player=current_player,
    )


def test_initial_state_is_not_terminal():

    state = make_state()

    assert not is_terminal(state)
    assert get_winner(state) is None


def test_initial_legal_actions():

    state = make_state()

    actions = get_legal_actions(state)

    # 3 pawn moves + 128 possible wall placements.
    assert len(actions) == 131


def test_legal_pawn_action():

    state = make_state()

    action = MovePawn((1, 4))

    assert is_legal_action(state, action)


def test_apply_pawn_action():

    state = make_state()

    action = MovePawn((1, 4))

    new_state = apply_action(state, action)

    assert new_state.positions[0] == (1, 4)
    assert new_state.current_player == 1

    # Original state remains unchanged.
    assert state.positions[0] == (0, 4)
    assert state.current_player == 0


def test_illegal_pawn_action():

    state = make_state()

    action = MovePawn((0, 4))

    assert not is_legal_action(state, action)

    with pytest.raises(ValueError):
        apply_action(state, action)


def test_apply_wall_action():

    state = make_state()

    wall = Wall(
        (3, 3),
        Orientation.HORIZONTAL,
    )

    action = PlaceWall(wall)

    new_state = apply_action(state, action)

    assert wall in new_state.walls
    assert new_state.remaining_walls == (9, 10)
    assert new_state.current_player == 1

    # Original state remains unchanged.
    assert wall not in state.walls
    assert state.remaining_walls == (10, 10)


def test_illegal_wall_action():

    existing_wall = Wall(
        (3, 3),
        Orientation.HORIZONTAL,
    )

    state = make_state(
        walls=[existing_wall]
    )

    overlapping_wall = Wall(
        (3, 4),
        Orientation.HORIZONTAL,
    )

    action = PlaceWall(overlapping_wall)

    assert not is_legal_action(state, action)

    with pytest.raises(ValueError):
        apply_action(state, action)


def test_no_walls_remaining():

    state = make_state(remaining=(0, 10))

    wall = Wall(
        (3, 3),
        Orientation.HORIZONTAL,
    )

    action = PlaceWall(wall)

    assert not is_legal_action(state, action)


def test_player_zero_wins():

    state = make_state(
        p0=(8, 4),
        p1=(7, 4),
    )

    assert is_terminal(state)
    assert get_winner(state) == 0


def test_player_one_wins():

    state = make_state(
        p0=(1, 4),
        p1=(0, 4),
    )

    assert is_terminal(state)
    assert get_winner(state) == 1


def test_no_actions_after_game_over():

    state = make_state(
        p0=(8, 4),
        p1=(7, 4),
        current_player=1,
    )

    assert get_legal_actions(state) == []
