"""Independent chess clock. All timestamps are monotonic seconds."""
from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class TimeControl:
    label: str
    seconds: float | None
    increment: float = 0.0


TIME_CONTROLS = {
    "unlimited": TimeControl("Unlimited", None),
    "3+0": TimeControl("3 min", 180),
    "5+0": TimeControl("5 min", 300),
    "10+0": TimeControl("10 min", 600),
    "15+0": TimeControl("15 min", 900),
    "5+2": TimeControl("5 min + 2 sec", 300, 2),
}


class MatchClock:
    def __init__(self, control: TimeControl):
        self.control = control
        self.remaining = [control.seconds, control.seconds]
        self.active: int | None = None
        self.started_at: float | None = None
        self.flagged: int | None = None

    def start(self, player: int, now: float):
        if self.flagged is None:
            self.active = player
            self.started_at = now

    def remaining_at(self, player: int, now: float) -> float | None:
        value = self.remaining[player]
        if value is None:
            return None
        if self.active == player and self.started_at is not None:
            value -= max(0.0, now - self.started_at)
        return max(0.0, value)

    def expire(self, now: float) -> int | None:
        """Return the flagged side, if any; freeze the clock on timeout."""
        if self.flagged is not None:
            return self.flagged
        if self.active is not None and self.remaining_at(self.active, now) == 0:
            self.flagged = self.active
            self.stop(now)
        return self.flagged

    def finish_turn(self, player: int, next_player: int, now: float) -> bool:
        """Commit a legal turn and add increment; return False if flagged."""
        if self.active != player:
            raise ValueError("Clock is not running for this player")
        if self.expire(now) is not None:
            return False
        value = self.remaining_at(player, now)
        if value is not None:
            self.remaining[player] = value + self.control.increment
        self.start(next_player, now)
        return True

    def stop(self, now: float):
        if self.active is not None:
            self.remaining[self.active] = self.remaining_at(self.active, now)
        self.active = None
        self.started_at = None


def format_clock(seconds: float | None) -> str:
    if seconds is None:
        return "--:--"
    total = ceil(max(0.0, seconds))
    return f"{total // 60:02d}:{total % 60:02d}"
