from dataclasses import dataclass
from enum import Enum

BOARD_SIZE = 9
INITIAL_WALLS = 10

Position = tuple[int, int]


class Orientation(Enum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


@dataclass(frozen=True, slots=True)
class Wall:
    position: Position
    orientation: Orientation


@dataclass(frozen=True, slots=True)
class GameState:
    positions: tuple[Position, Position]
    remaining_walls: tuple[int, int]
    walls: frozenset[Wall]
    current_player: int


def initial_state() -> GameState:
    return GameState(
        positions=((0, 4), (8, 4)),
        remaining_walls=(10, 10),
        walls=frozenset(),
        current_player=0,
    )