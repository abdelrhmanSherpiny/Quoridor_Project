"""Match-local state: ownership, clocks, controllers and result.

The underlying engine and AI strategies remain unchanged.
"""
from dataclasses import replace
from quoridor.game.state import initial_state, Orientation
from quoridor.game.actions import PlaceWall
from quoridor.game.engine import apply_action, get_winner, is_legal_action
from quoridor.ai.factory import create_ai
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
        self.mode = "move"
        self.orientation = Orientation.HORIZONTAL
        self.winner: int | None = None
        self.result_reason = ""
        self.message = "Choose a legal move or place a wall."
        self.ai_stats = {}
        self.last_ai_side = None
        self.failed = False
        self.ready = False

    @property
    def ai_turn(self):
        return self.agents[self.state.current_player] is not None

    @property
    def active(self):
        return self.ready and self.winner is None and not self.failed

    @property
    def human_turn(self):
        return self.active and not self.ai_turn

    def start(self, now):
        if not self.ready and self.winner is None and not self.failed:
            self.ready = True
            self.clock.start(self.state.current_player, now)
            self.message = "Choose a legal move or place a wall."

    def check_timeout(self, now):
        if self.active:
            loser = self.clock.expire(now)
            if loser is not None:
                self.winner = 1 - loser
                self.result_reason = "Time expired"
                self.message = f"{self.config.player_name(loser)} ran out of time."
        return self.winner is not None

    def rotate(self):
        self.orientation = (Orientation.VERTICAL
            if self.orientation == Orientation.HORIZONTAL else Orientation.HORIZONTAL)

    def play(self, action, now):
        """Return False on illegal/late actions. Never mutate the old state."""
        if not self.active or self.check_timeout(now):
            return False
        if not is_legal_action(self.state, action):
            self.message = "Illegal move." if self.mode == "move" else "Illegal wall placement."
            return False
        player = self.state.current_player
        next_state = apply_action(self.state, action)
        if not self.clock.finish_turn(player, next_state.current_player, now):
            self.winner = 1 - player
            self.result_reason = "Time expired"
            return False
        if isinstance(action, PlaceWall):
            self.wall_owners[action.wall] = player
        self.state = next_state
        self.mode = "move"
        self.message = "Wall placed." if isinstance(action, PlaceWall) else "Pawn moved."
        self.winner = get_winner(next_state)
        if self.winner is not None:
            self.result_reason = "Goal reached"
            self.clock.stop(now)
        return True

    def fail(self, message, now):
        self.failed = True
        self.message = message
        self.clock.stop(now)
