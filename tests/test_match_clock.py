import pytest
from quoridor.ui.match_clock import MatchClock, TimeControl, format_clock


def test_only_active_clock_runs():
    c=MatchClock(TimeControl("test",10))
    c.start(0,100)
    assert c.remaining_at(0,103)==7
    assert c.remaining_at(1,103)==10
    assert c.finish_turn(0,1,103)
    assert c.remaining_at(0,105)==7
    assert c.remaining_at(1,105)==8


def test_increment_only_after_turn():
    c=MatchClock(TimeControl("test",10,2))
    c.start(0,0)
    assert c.remaining_at(0,3)==7
    assert c.finish_turn(0,1,3)
    assert c.remaining_at(0,4)==9
    assert c.remaining_at(1,4)==9


def test_timeout_blocks_move():
    c=MatchClock(TimeControl("test",5,2))
    c.start(1,0)
    assert not c.finish_turn(1,0,5)
    assert c.flagged==1
    assert c.remaining_at(1,20)==0
    assert c.remaining_at(0,20)==5


def test_unlimited():
    c=MatchClock(TimeControl("unlimited",None))
    c.start(0,0)
    assert c.expire(1000) is None
    assert c.finish_turn(0,1,1000)
    assert c.remaining_at(1,2000) is None


def test_stop_freezes():
    c=MatchClock(TimeControl("test",10))
    c.start(0,0)
    c.stop(3)
    assert c.remaining_at(0,99)==7


@pytest.mark.parametrize("seconds,expected",[(None,"--:--"),(0,"00:00"),(5.1,"00:06"),(300,"05:00")])
def test_format_clock(seconds,expected):
    assert format_clock(seconds)==expected
