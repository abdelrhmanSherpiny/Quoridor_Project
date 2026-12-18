
from dataclasses import dataclass
from typing import TypeAlias

from .state import Position, Wall


@dataclass(frozen=True, slots=True)
class MovePawn:
    destination: Position


@dataclass(frozen=True, slots=True)
class PlaceWall:
    wall: Wall


Action: TypeAlias = MovePawn | PlaceWall


