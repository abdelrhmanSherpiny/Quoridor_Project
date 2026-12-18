"""Match-local state: ownership, clocks, controllers and result.

The underlying engine and AI strategies remain unchanged.
"""
from dataclasses import replace
from quoridor.game.state import initial_state
from quoridor.game.actions import PlaceWall
from quoridor.game.engine import apply_action, get_winner, is_legal_action
from quoridor.ai.factory import create_ai
from quoridor.ai.evaluation import evaluate_state
from .history import Snapshot
from .match_clock import MatchClock, TIME_CONTROLS


class MatchSession:
    def __init__(self, config):
        self.config = replace(config)
        self.state = initial_state()
        self.agents = tuple(
            create_ai(config.difficulty(p)) if config.is_ai(p) else None
            for p in (0, 1)
        )
        self.clock = MatchClock(TIME_CONTROLS[config.time_control])
        self.wall_owners = {}
        self.position_score = evaluate_state(self.state, 0)
        self.winner: int | None = None
        self.result_reason = ""
        self.message = "Choose a legal move or place a wall."
        self.ai_stats = {}
        self.last_ai_side = None
        self.failed = False
        self.ready = False
        self.paused = False
        self.past = []
        self.future = []
        self._turn_start = self.snapshot(0)

    @property
    def ai_turn(self):
        return self.agents[self.state.current_player] is not None

    @property
    def active(self):
        return self.ready and not self.paused and self.winner is None and not self.failed

    @property
    def human_turn(self):
        return self.active and not self.ai_turn

    def start(self, now):
        if not self.ready and not self.paused and self.winner is None and not self.failed:
            self.ready = True
            self.clock.start(self.state.current_player, now)
            self.message = "Choose a legal move or place a wall."
            self._turn_start = self.snapshot(now)

    def check_timeout(self, now):
        if self.active:
            loser = self.clock.expire(now)
            if loser is not None:
                self.winner = 1 - loser
                self.future.clear()
                self.result_reason = "Time expired"
                self.message = f"{self.config.player_name(loser)} ran out of time."
        return self.winner is not None

    def play(self, action, now, metrics=None):
        """Return False on illegal/late actions. Never mutate the old state."""
        if not self.active or self.check_timeout(now):
            return False
        if not is_legal_action(self.state, action):
            self.message = "Illegal wall placement." if isinstance(action, PlaceWall) else "Illegal move."
            return False
        player = self.state.current_player
        next_state = apply_action(self.state, action)
        if not self.clock.finish_turn(player, next_state.current_player, now):
            self.winner = 1 - player
            self.result_reason = "Time expired"
            return False
        self.past.append(self._turn_start)
        self.future.clear()
        if isinstance(action, PlaceWall):
            self.wall_owners[action.wall] = player
        self.state = next_state
        if metrics is not None:
            self.ai_stats[player] = dict(metrics)
            self.last_ai_side = player
        self.position_score = evaluate_state(next_state, 0)
        self.message = "Wall placed." if isinstance(action, PlaceWall) else "Pawn moved."
        self.winner = get_winner(next_state)
        if self.winner is not None:
            self.result_reason = "Goal reached"
            self.clock.stop(now)
        self._turn_start = self.snapshot(now)
        return True

    def fail(self, message, now):
        self.failed = True
        self.message = message
        self.clock.stop(now)

    def snapshot(self, now):
        return Snapshot(
            self.state, tuple(sorted(self.wall_owners.items(), key=lambda pair: (pair[0].position, pair[0].orientation.value))),
            tuple(self.clock.remaining_at(p, now) for p in (0, 1)),
            self.clock.flagged, self.winner, self.result_reason,
            tuple((p, tuple(stats.items())) for p, stats in self.ai_stats.items()),
            self.last_ai_side,
        )

    def restore(self, snapshot):
        """Restore frozen position, including ownership and clock; pause play."""
        self.state = snapshot.state
        self.wall_owners = dict(snapshot.owners)
        self.clock = MatchClock(TIME_CONTROLS[self.config.time_control])
        self.clock.remaining = list(snapshot.remaining)
        self.clock.flagged = snapshot.flagged
        self.winner = snapshot.winner
        self.result_reason = snapshot.reason
        self.position_score = evaluate_state(self.state, 0)
        self.ai_stats = {p: dict(stats) for p, stats in snapshot.ai_stats}
        self.last_ai_side = snapshot.last_ai_side
        self.failed = False
        self.ready = False
        self.paused = self.winner is None
        self._turn_start = snapshot
        self.message = "History paused. Resume to play."

    def undo(self, now):
        if not self.past:
            return False
        self.check_timeout(now)
        self.future.append(self.snapshot(now))
        self.restore(self.past.pop())
        return True

    def redo(self, now):
        self.check_timeout(now)
        if not self.future:
            return False
        self.past.append(self.snapshot(now))
        self.restore(self.future.pop())
        return True

    def resume(self, now, worker_busy=False):
        if not self.paused or self.winner is not None:
            return False
        self.paused = False
        if worker_busy:
            self.message = "Waiting for previous AI search..."
        else:
            self.start(now)
        return True
