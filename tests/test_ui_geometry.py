"""Pure geometry checks: no Pygame display required."""
import pytest
from quoridor.game.state import Wall, Orientation
from quoridor.ui.input_handler import (
    BOARD_X, BOARD_Y, BOARD_WIDTH, CELL_SIZE, GAP, STEP,
    display_cell, display_wall_anchor, mouse_to_cell, mouse_to_wall,
)
from quoridor.ui.viewport import Viewport, LOGICAL_SIZE


@pytest.mark.parametrize('row', range(9))
@pytest.mark.parametrize('col', range(9))
def test_all_cells_round_trip(row, col):
    dr, dc = display_cell((row,col))
    pos = (BOARD_X+dc*STEP+CELL_SIZE/2, BOARD_Y+dr*STEP+CELL_SIZE/2)
    assert mouse_to_cell(pos) == (row,col)
    assert mouse_to_wall(pos) is None


@pytest.mark.parametrize('row', range(8))
@pytest.mark.parametrize('col', range(8))
@pytest.mark.parametrize('orientation', list(Orientation))
def test_wall_grooves_round_trip(row,col,orientation):
    dr,dc = display_wall_anchor((row,col))
    x = BOARD_X+dc*STEP+CELL_SIZE+GAP/2
    y = BOARD_Y+dr*STEP+CELL_SIZE+GAP/2
    # Hover on either side of the crossing within the same wall.
    for delta in (-15,15):
        pos = (x+delta,y) if orientation == Orientation.HORIZONTAL else (x,y+delta)
        assert mouse_to_cell(pos) is None
        assert mouse_to_wall(pos) == Wall((row,col),orientation)
    assert mouse_to_wall((x,y),orientation) == Wall((row,col),orientation)


def test_board_edges_and_outside():
    assert display_cell((0,4)) == (8,4)
    assert display_cell((8,4)) == (0,4)
    for p in [(BOARD_X-1,BOARD_Y),(BOARD_X+BOARD_WIDTH,BOARD_Y),(-1,-1)]:
        assert mouse_to_cell(p) is None
        assert mouse_to_wall(p) is None


@pytest.mark.parametrize('size', [(1160,760),(800,600),(1920,1080),(600,900),(3840,2160),(580,380)])
def test_resized_mouse_mapping(size):
    v = Viewport.fit(size)
    lw,lh = LOGICAL_SIZE
    for pos in [(BOARD_X+4*STEP+CELL_SIZE/2, BOARD_Y+8*STEP+CELL_SIZE/2), (BOARD_X+3*STEP+CELL_SIZE+GAP/2,BOARD_Y+2*STEP+20)]:
        real = (v.x+pos[0]*v.width/lw,v.y+pos[1]*v.height/lh)
        assert v.to_logical(real) == pytest.approx(pos)
        assert mouse_to_cell(v.to_logical(real)) == mouse_to_cell(pos)
        assert mouse_to_wall(v.to_logical(real)) == mouse_to_wall(pos)
    assert v.to_logical((v.x-1,v.y)) == (-1,-1)
    assert v.to_logical((v.x+v.width,v.y)) == (-1,-1)
