import json
import pytest
from quoridor.game.actions import MovePawn, PlaceWall
from quoridor.game.state import Wall, Orientation
from quoridor.ui.config import MatchConfig
from quoridor.ui.session import MatchSession
from quoridor.ui.persistence import save_match, load_match


def sample():
    s = MatchSession(MatchConfig(mode="spectate", p0_difficulty="medium", p1_difficulty="hard", time_control="5+2"))
    s.start(0)
    s.play(PlaceWall(Wall((3,3), Orientation.HORIZONTAL)), 5,
           metrics={"depth":3,"nodes":10,"time":.02,"score":100.0})
    s.play(MovePawn((7,4)), 7)
    return s


def test_save_load_full_history(tmp_path):
    s = sample()
    assert s.undo(9)
    path = tmp_path / "save.json"
    save_match(s, 10, path)
    loaded = load_match(path)
    assert loaded.config == s.config and loaded.state == s.state
    assert loaded.wall_owners == s.wall_owners
    assert loaded.ai_stats == s.ai_stats
    assert loaded.past == s.past and loaded.future == s.future
    assert loaded.paused and not loaded.active
    assert loaded.clock.remaining == s.clock.remaining
    assert loaded.redo(100)
    assert loaded.state.positions[1] == (7,4)


def test_save_active_clock_excludes_offline_time(tmp_path):
    s = sample()
    path = tmp_path / "save.json"
    save_match(s, 10, path)
    loaded = load_match(path)
    assert loaded.clock.remaining_at(0, 1000) == 294
    assert loaded.resume(1000)
    assert loaded.clock.remaining_at(0, 1001) == 293


def test_save_completed_timeout(tmp_path):
    s = MatchSession(MatchConfig(time_control="3+0"))
    s.start(0)
    path = tmp_path / "save.json"
    save_match(s, 180, path)
    loaded = load_match(path)
    assert loaded.winner == 1 and loaded.result_reason == "Time expired"
    assert not loaded.active and not loaded.resume(1000)


@pytest.mark.parametrize("kind", ["version", "owner", "pawn", "clock", "history", "orientation"])
def test_reject_corrupt_save(tmp_path, kind):
    s = sample()
    path = tmp_path / "save.json"
    save_match(s, 10, path)
    data = json.loads(path.read_text())
    if kind == "version": data["version"] = 99
    elif kind == "owner": data["current"]["walls"][0]["owner"] = 1
    elif kind == "pawn": data["current"]["positions"][0] = [9,4]
    elif kind == "clock": data["current"]["remaining"][0] = -1
    elif kind == "history": data["past"] = []
    elif kind == "orientation": data["current"]["walls"][0]["orientation"] = "other"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError): load_match(path)


def test_bad_json_and_missing_save(tmp_path):
    path = tmp_path / "save.json"
    with pytest.raises(FileNotFoundError): load_match(path)
    path.write_text("{broken")
    with pytest.raises(ValueError): load_match(path)


def test_overwrite_slot(tmp_path):
    s = sample()
    path = tmp_path / "save.json"
    save_match(s, 10, path)
    s.undo(11)
    save_match(s, 12, path)
    assert load_match(path).state == s.state


def test_roundtrip_multiple_wall_owners(tmp_path):
    s = MatchSession(MatchConfig(time_control="unlimited"))
    s.start(0)
    assert s.play(PlaceWall(Wall((6,6), Orientation.HORIZONTAL)),1)
    assert s.play(PlaceWall(Wall((1,1), Orientation.VERTICAL)),2)
    assert s.play(MovePawn((1,4)),3)
    assert s.undo(4)
    path = tmp_path / "save.json"
    save_match(s, 5, path)
    loaded = load_match(path)
    assert loaded.past == s.past and loaded.future == s.future
    assert loaded.wall_owners == s.wall_owners
    assert loaded.redo(6)
    assert loaded.state.positions[0] == (1,4)
