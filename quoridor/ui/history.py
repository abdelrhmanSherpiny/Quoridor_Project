"""Immutable snapshots of UI match state (not AI search state)."""
from dataclasses import dataclass
from quoridor.game.state import GameState, Wall


@dataclass(frozen=True)
class Snapshot:
    state: GameState
    owners: tuple[tuple[Wall, int], ...]
    remaining: tuple[float | None, float | None]
    flagged: int | None
    winner: int | None
    reason: str
    # Immutable copies of the last completed AI metrics for each side.
    ai_stats: tuple[tuple[int, tuple], ...] = ()
    last_ai_side: int | None = None
