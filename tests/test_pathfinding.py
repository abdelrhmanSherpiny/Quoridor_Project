
import pytest

from quoridor.game.state import (
    GameState,
    Wall,
    Orientation,
)

from quoridor.game.pathfinding import (
    shortest_path,
    shortest_path_length,
    has_path,
    is_wall_placement_valid,
)


def make_state(p0, p1, walls=(), remaining=(10, 10)):
    return GameState(
        positions=(p0, p1),
        remaining_walls=remaining,
        walls=frozenset(walls),
        current_player=0,
    )


def test_initial_shortest_path_player0():
    state = make_state((0, 4), (8, 4))

    assert shortest_path_length(state, 0) == 8


def test_initial_shortest_path_player1():
    state = make_state((0, 4), (8, 4))

    assert shortest_path_length(state, 1) == 8


def test_shortest_path_returns_valid_path():
    state = make_state((0, 4), (8, 4))

    path = shortest_path(state, 0)

    assert path is not None
    assert path[0] == (0, 4)
    assert path[-1][0] == 8
    assert len(path) - 1 == 8


def test_path_changes_when_wall_is_added():
    wall = Wall((0, 4), Orientation.HORIZONTAL)

    state = make_state(
        (0, 4), (8, 4), [wall]
    )

    assert shortest_path_length(state, 0) == 9


def test_valid_wall_preserves_both_paths():
    state = make_state((0, 4), (8, 4))

    wall = Wall((3, 3), Orientation.HORIZONTAL)

    assert is_wall_placement_valid(state, wall)


def test_invalid_player():
    state = make_state((0, 4), (8, 4))

    with pytest.raises(ValueError):
        shortest_path(state, 2)


def test_wall_that_closes_all_paths_is_rejected():

    existing_walls = [
        Wall((4, 0), Orientation.HORIZONTAL),
        Wall((4, 2), Orientation.HORIZONTAL),
        Wall((4, 4), Orientation.HORIZONTAL),
        Wall((4, 6), Orientation.HORIZONTAL),

        Wall((0, 7), Orientation.VERTICAL),
        Wall((2, 7), Orientation.VERTICAL),
        Wall((4, 7), Orientation.VERTICAL),
    ]

    state = make_state(
        (0, 4),
        (8, 4),
        existing_walls,
        remaining=(3, 10),
    )

    final_wall = Wall((6, 7), Orientation.VERTICAL)

    # It passes structural validation.
    from quoridor.game.rules import (
        is_wall_placement_structurally_valid,
    )

    assert is_wall_placement_structurally_valid(
        state, final_wall
    )

    # But it disconnects both players.
    assert not is_wall_placement_valid(
        state, final_wall
    )


def test_wall_validation_does_not_modify_original_state():
    state = make_state((0, 4), (8, 4))

    original_walls = state.walls

    wall = Wall((3, 3), Orientation.HORIZONTAL)

    is_wall_placement_valid(state, wall)

    assert state.walls == original_walls


def test_has_path():
    state = make_state((0, 4), (8, 4))

    assert has_path(state, 0)
    assert has_path(state, 1)
