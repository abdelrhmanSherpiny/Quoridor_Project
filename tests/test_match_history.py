import pytest
from quoridor.game.actions import MovePawn, PlaceWall
from quoridor.game.state import Wall, Orientation, initial_state
from quoridor.ui.config import MatchConfig
from quoridor.ui.session import MatchSession


def match(control="5+2", mode="human"):
    session = MatchSession(MatchConfig(mode=mode, time_control=control))
    session.start(0)
    return session


def test_undo_redo_wall_and_clock():
    s = match()
    w = Wall((3, 3), Orientation.HORIZONTAL)
    assert s.play(PlaceWall(w), 5)
    after = s.state
    assert s.undo(8)
    assert s.state == initial_state() and not s.wall_owners
    assert s.paused and not s.active
    assert s.clock.remaining_at(0, 100) == 300
    assert s.redo(100)
    assert s.state == after and s.wall_owners == {w: 0}
    assert s.clock.remaining_at(0, 200) == 297
    assert s.clock.remaining_at(1, 200) == 297
    assert s.resume(200)
    assert s.clock.remaining_at(1, 202) == 295


def test_new_move_clears_redo_but_invalid_move_does_not():
    s = match()
    s.play(MovePawn((1,4)), 1)
    assert s.undo(2) and s.resume(3)
    assert not s.play(MovePawn((0,4)), 4)
    assert len(s.future) == 1
    assert s.play(MovePawn((0,3)), 5)
    assert not s.future and not s.redo(6)
    assert s.position_score == 0


def test_undo_redo_multiple_moves_and_score():
    s = match("unlimited")
    s.play(MovePawn((1,4)), 1)
    s.play(MovePawn((7,4)), 2)
    assert s.undo(3) and s.position_score == 100
    assert s.undo(4) and s.position_score == 0
    assert not s.undo(5)
    assert s.redo(6) and s.position_score == 100
    assert s.redo(7) and s.position_score == 0
    assert not s.redo(8)


def test_undo_and_redo_goal_win():
    s = match("unlimited")
    for r in range(1,9):
        assert s.play(MovePawn((r,4)), 2*r-1)
        if r < 8:
            assert s.play(MovePawn((8,3 if r%2 else 4)), 2*r)
    assert s.winner == 0
    assert s.undo(16) and s.winner is None and s.paused
    assert s.redo(17) and s.winner == 0 and not s.active


def test_timeout_undo_redo():
    s = match("3+0")
    s.play(MovePawn((1,4)), 1)
    assert s.check_timeout(181) and s.winner == 0
    assert s.undo(182) and s.winner is None
    assert s.redo(183) and s.winner == 0 and s.clock.flagged == 1


def test_resume_waits_for_stale_worker():
    s = match(mode="spectate")
    s.play(MovePawn((1,4)), 1)
    assert s.undo(2)
    assert s.ai_turn and not s.active
    assert s.resume(3, worker_busy=True)
    assert not s.active and s.clock.active is None
    s.start(10)
    assert s.active and s.clock.active == 0
    assert s.clock.remaining_at(0,10) == 300


def test_timeout_after_resume_invalidates_redo():
    s = match("3+0")
    s.play(MovePawn((1,4)), 1)
    assert s.undo(2) and s.resume(3)
    assert not s.redo(183)
    assert s.winner == 1 and not s.future


def test_ai_metrics_restored():
    s = match("unlimited", "spectate")
    stats = {"depth": 3, "nodes": 100, "time": .02, "score": 10.0}
    s.play(MovePawn((1,4)), 1, metrics=stats)
    stats["nodes"] = 999
    assert s.undo(2) and not s.ai_stats
    assert s.redo(3) and s.ai_stats[0]["nodes"] == 100
