"""Versioned JSON save slot, with validation and atomic replacement."""
import json
import math
import os
import tempfile
from dataclasses import asdict
from itertools import combinations
from pathlib import Path

from quoridor.game.actions import MovePawn, PlaceWall
from quoridor.game.engine import apply_action, get_winner
from quoridor.game.pathfinding import has_path
from quoridor.game.rules import walls_overlap, walls_cross
from quoridor.game.state import BOARD_SIZE, INITIAL_WALLS, GameState, Wall, Orientation, initial_state
from .config import MatchConfig, MODES, DIFFICULTIES
from .history import Snapshot
from .match_clock import TIME_CONTROLS
from .session import MatchSession

SAVE_PATH = Path.home() / ".quoridor" / "save.json"
VERSION = 1
MAX_BYTES = 8 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "Invalid integer in save")
    return value


def side(value):
    return None if value is None else integer(value, 0, 1)


def position(value, limit):
    require(isinstance(value, list) and len(value) == 2, "Invalid coordinates")
    return tuple(integer(v, 0, limit - 1) for v in value)


def encode(snapshot):
    state = snapshot.state
    return {
        "positions": state.positions,
        "remaining_walls": state.remaining_walls,
        "walls": [
            {"position": w.position, "orientation": w.orientation.value, "owner": owner}
            for w, owner in sorted(snapshot.owners, key=lambda pair: (pair[0].position, pair[0].orientation.value))
        ],
        "current_player": state.current_player,
        "remaining": snapshot.remaining,
        "flagged": snapshot.flagged,
        "winner": snapshot.winner,
        "reason": snapshot.reason,
        "ai_stats": {str(p): dict(stats) for p, stats in snapshot.ai_stats},
        "last_ai_side": snapshot.last_ai_side,
    }


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def decode(data, config):
    require(isinstance(data, dict), "Invalid snapshot")
    positions = tuple(position(p, BOARD_SIZE) for p in data["positions"])
    require(len(positions) == 2 and positions[0] != positions[1], "Invalid pawns")
    counts = tuple(integer(v, 0, INITIAL_WALLS) for v in data["remaining_walls"])
    require(len(counts) == 2, "Invalid wall counts")
    owners = {}
    for item in data["walls"]:
        wall = Wall(position(item["position"], BOARD_SIZE-1), Orientation(item["orientation"]))
        require(wall not in owners, "Duplicate wall")
        owners[wall] = integer(item["owner"], 0, 1)
    require(all(counts[p] + list(owners.values()).count(p) == INITIAL_WALLS for p in (0, 1)), "Wall inventory mismatch")
    require(not any(walls_overlap(a,b) or walls_cross(a,b) for a,b in combinations(owners,2)), "Conflicting walls")
    state = GameState(positions, counts, frozenset(owners), integer(data["current_player"],0,1))
    require(all(has_path(state,p) for p in (0,1)), "Blocked goal path")
    remaining = tuple(data["remaining"])
    require(len(remaining) == 2, "Invalid clock")
    control = TIME_CONTROLS[config.time_control]
    if control.seconds is None:
        require(remaining == (None,None), "Invalid unlimited clock")
    else:
        require(all(finite_number(v) and v >= 0 for v in remaining), "Invalid clock time")
    flagged, winner = side(data["flagged"]), side(data["winner"])
    reason = data["reason"]
    goal = get_winner(state)
    require(not (positions[0][0] == BOARD_SIZE-1 and positions[1][0] == 0), "Both pawns at goal")
    if flagged is not None:
        require(goal is None and flagged == state.current_player and remaining[flagged] == 0 and winner == 1-flagged and reason == "Time expired", "Invalid timeout result")
    elif goal is not None:
        require(winner == goal and reason == "Goal reached", "Invalid goal result")
    else:
        require(winner is None and reason == "", "Invalid unfinished match result")
        require(control.seconds is None or all(v > 0 for v in remaining), "Expired clock without result")
    stats = []
    for p, values in data["ai_stats"].items():
        require(p in ("0","1") and config.is_ai(int(p)), "Invalid AI side")
        require(set(values) == {"depth","nodes","score","time"}, "Invalid AI metrics")
        for k,v in values.items():
            if k == "time":
                require(finite_number(v) and v >= 0, "Invalid AI time")
            elif k in ("depth","nodes"):
                require(v is None or (type(v) is int and v >= 0), "Invalid AI count")
            else:
                require(v is None or finite_number(v), "Invalid AI score")
        stats.append((int(p),tuple(values.items())))
    last = side(data["last_ai_side"])
    require((last is None and not stats) or last in dict(stats), "Invalid last AI side")
    return Snapshot(state,tuple(owners.items()),remaining,flagged,winner,reason,tuple(stats),last)


def validate_history(timeline):
    require(timeline[0].state == initial_state(), "History must start at the initial board")
    for before, after in zip(timeline, timeline[1:]):
        require(before.winner is None, "Moves after match ended")
        state, target = before.state, after.state
        added = target.walls - state.walls
        if added:
            require(len(added) == 1, "Invalid history wall move")
            action = PlaceWall(next(iter(added)))
        else:
            action = MovePawn(target.positions[state.current_player])
        require(apply_action(state,action) == target, "Invalid history move")
        expected = dict(before.owners)
        if added:
            expected[action.wall] = state.current_player
        require(expected == dict(after.owners), "Invalid history wall owner")


def save_match(session, now, path=SAVE_PATH):
    path = Path(path)
    session.check_timeout(now)
    payload = {
        "version": VERSION,
        "config": asdict(session.config),
        "current": encode(session.snapshot(now)),
        "past": [encode(s) for s in session.past],
        "future": [encode(s) for s in session.future],
    }
    content = json.dumps(payload, indent=2, allow_nan=False).encode("utf-8")
    require(len(content) <= MAX_BYTES, "Match history exceeds save size limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def load_match(path=SAVE_PATH):
    path = Path(path)
    require(path.stat().st_size <= MAX_BYTES, "Save file too large")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        require(type(data["version"]) is int and data["version"] == VERSION, "Unsupported save version")
        config = MatchConfig(**data["config"])
        require(config.mode in MODES and config.p0_difficulty in DIFFICULTIES and config.p1_difficulty in DIFFICULTIES and config.time_control in TIME_CONTROLS, "Invalid match settings")
        past = [decode(s,config) for s in data["past"]]
        current = decode(data["current"],config)
        future = [decode(s,config) for s in data["future"]]
        validate_history(past + [current] + list(reversed(future)))
    except (KeyError, TypeError, IndexError, OverflowError, AttributeError, RecursionError) as exc:
        raise ValueError("Invalid save format") from exc
    session = MatchSession(config)
    session.past, session.future = past, future
    session.restore(current)
    session.message = "Match loaded. Resume to play." if session.paused else "Completed match loaded."
    return session
