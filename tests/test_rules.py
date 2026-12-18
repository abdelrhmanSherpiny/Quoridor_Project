
import pytest

from quoridor.game.state import (
    GameState,
    Wall,
    Orientation,
)
from quoridor.game.rules import (
    get_legal_pawn_moves,
    is_edge_blocked,
)
from quoridor.game.rules import (
    is_wall_inside_board,
    walls_overlap,
    walls_cross,
    is_wall_placement_structurally_valid,
)

def make_state(p0, p1, walls=()):
    return GameState(
        positions=(p0, p1),
        remaining_walls=(10, 10),
        walls=frozenset(walls),
        current_player=0,
    )


def test_normal_movement():
    state = make_state((0, 4), (8, 4))

    moves = get_legal_pawn_moves(state, 0)

    assert set(moves) == {
        (1, 4),
        (0, 3),
        (0, 5),
    }


def test_horizontal_wall_blocks_vertical_movement():
    wall = Wall((1, 4), Orientation.HORIZONTAL)

    state = make_state(
        (1, 4), (8, 4), [wall]
    )

    moves = get_legal_pawn_moves(state, 0)

    assert (2, 4) not in moves
    assert (0, 4) in moves


def test_vertical_wall_blocks_horizontal_movement():
    wall = Wall((1, 4), Orientation.VERTICAL)

    state = make_state(
        (1, 4), (8, 4), [wall]
    )

    moves = get_legal_pawn_moves(state, 0)

    assert (1, 5) not in moves
    assert (1, 3) in moves


def test_straight_jump():
    state = make_state((3, 4), (4, 4))

    moves = get_legal_pawn_moves(state, 0)

    assert (5, 4) in moves
    assert (4, 4) not in moves


def test_diagonal_jump_when_wall_blocks_straight_jump():
    wall = Wall((4, 4), Orientation.HORIZONTAL)

    state = make_state(
        (3, 4), (4, 4), [wall]
    )

    moves = get_legal_pawn_moves(state, 0)

    assert (5, 4) not in moves
    assert (4, 3) in moves
    assert (4, 5) in moves


def test_diagonal_jump_at_board_edge():
    state = make_state((7, 4), (8, 4))

    moves = get_legal_pawn_moves(state, 0)

    assert (8, 4) not in moves
    assert (8, 3) in moves
    assert (8, 5) in moves


def test_blocked_diagonal_side():
    wall = Wall((7, 3), Orientation.VERTICAL)

    state = make_state(
        (7, 4), (8, 4), [wall]
    )

    moves = get_legal_pawn_moves(state, 0)

    assert (8, 3) not in moves
    assert (8, 5) in moves


def test_wall_between_adjacent_pawns_prevents_jump():
    wall = Wall((3, 4), Orientation.HORIZONTAL)

    state = make_state(
        (3, 4), (4, 4), [wall]
    )

    moves = get_legal_pawn_moves(state, 0)

    assert (4, 4) not in moves
    assert (5, 4) not in moves


def test_invalid_player():
    state = make_state((0, 4), (8, 4))

    with pytest.raises(ValueError):
        get_legal_pawn_moves(state, 2)



def test_wall_inside_board():
    assert is_wall_inside_board(
        Wall((0, 0), Orientation.HORIZONTAL)
    )

    assert is_wall_inside_board(
        Wall((7, 7), Orientation.VERTICAL)
    )


@pytest.mark.parametrize(
    "position",
    [
        (-1, 0),
        (0, -1),
        (8, 0),
        (0, 8),
    ],
)
def test_wall_outside_board(position):
    wall = Wall(position, Orientation.HORIZONTAL)

    assert not is_wall_inside_board(wall)


def test_horizontal_walls_overlap():
    w1 = Wall((2, 3), Orientation.HORIZONTAL)
    w2 = Wall((2, 4), Orientation.HORIZONTAL)

    assert walls_overlap(w1, w2)


def test_vertical_walls_overlap():
    w1 = Wall((2, 3), Orientation.VERTICAL)
    w2 = Wall((3, 3), Orientation.VERTICAL)

    assert walls_overlap(w1, w2)


def test_non_overlapping_walls():
    w1 = Wall((2, 3), Orientation.HORIZONTAL)
    w2 = Wall((2, 5), Orientation.HORIZONTAL)

    assert not walls_overlap(w1, w2)


def test_crossing_walls():
    w1 = Wall((3, 4), Orientation.HORIZONTAL)
    w2 = Wall((3, 4), Orientation.VERTICAL)

    assert walls_cross(w1, w2)


def test_walls_not_crossing():
    w1 = Wall((3, 4), Orientation.HORIZONTAL)
    w2 = Wall((3, 5), Orientation.VERTICAL)

    assert not walls_cross(w1, w2)


def test_valid_wall_placement():
    state = make_state((0, 4), (8, 4))

    wall = Wall((3, 3), Orientation.HORIZONTAL)

    assert is_wall_placement_structurally_valid(
        state, wall
    )


def test_overlapping_wall_placement():
    existing = Wall((3, 3), Orientation.HORIZONTAL)

    state = make_state(
        (0, 4), (8, 4), [existing]
    )

    new_wall = Wall((3, 4), Orientation.HORIZONTAL)

    assert not is_wall_placement_structurally_valid(
        state, new_wall
    )


def test_crossing_wall_placement():
    existing = Wall((3, 3), Orientation.HORIZONTAL)

    state = make_state(
        (0, 4), (8, 4), [existing]
    )

    new_wall = Wall((3, 3), Orientation.VERTICAL)

    assert not is_wall_placement_structurally_valid(
        state, new_wall
    )


def test_no_remaining_walls():
    state = GameState(
        positions=((0, 4), (8, 4)),
        remaining_walls=(0, 10),
        walls=frozenset(),
        current_player=0,
    )

    wall = Wall((3, 3), Orientation.HORIZONTAL)

    assert not is_wall_placement_structurally_valid(
        state, wall
    )
