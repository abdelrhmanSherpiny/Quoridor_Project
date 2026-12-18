"""Integration tests to run with the existing Quoridor repository and Pygame."""
from quoridor.game.actions import MovePawn, PlaceWall
from quoridor.game.state import Orientation, Wall
from quoridor.ui.menu import MatchConfig, change_setting
from quoridor.ui.session import MatchSession
from quoridor.ui.input_handler import mouse_to_cell, mouse_to_wall
from quoridor.ui.theme import BOARD_X, BOARD_Y, CELL_SIZE, STEP, GAP


def test_wall_ownership_and_reset():
    match = MatchSession(MatchConfig())
    match.start(0)
    first = Wall((3, 3), Orientation.HORIZONTAL)
    second = Wall((5, 5), Orientation.VERTICAL)
    assert match.play(PlaceWall(first), 1)
    assert match.play(PlaceWall(second), 2)
    assert match.wall_owners == {first: 0, second: 1}
    assert match.state.remaining_walls == (9, 9)
    assert not MatchSession(MatchConfig()).wall_owners


def test_illegal_move_does_not_switch_or_add_increment():
    match = MatchSession(MatchConfig(time_control="5+2"))
    match.start(0)
    assert not match.play(MovePawn((0, 4)), 3)
    assert match.state.current_player == 0
    assert match.clock.remaining_at(0, 3) == 297
    assert match.clock.remaining_at(1, 3) == 300
    assert match.play(MovePawn((1, 4)), 5)
    assert match.clock.remaining_at(0, 5) == 297
    assert match.state.current_player == 1


def test_clock_loss_ends_match_without_mutating_engine_state():
    match = MatchSession(MatchConfig(time_control="3+0"))
    match.start(0)
    original = match.state
    assert match.check_timeout(180)
    assert match.winner == 1
    assert match.result_reason == "Time expired"
    assert not match.play(MovePawn((1, 4)), 181)
    assert match.state == original


def test_spectator_mode_independent_agents(monkeypatch):
    import quoridor.ui.session as module
    created = []

    def fake_ai(difficulty):
        created.append(difficulty)
        return object()

    monkeypatch.setattr(module, "create_ai", fake_ai)
    config = MatchConfig(mode="spectate", p0_difficulty="medium", p1_difficulty="hard")
    match = MatchSession(config)
    match.start(0)
    assert created == ["medium", "hard"]
    assert match.ai_turn and not match.human_turn
    assert match.play(MovePawn((1, 4)), 1)
    assert match.ai_turn and not match.human_turn


def test_menu_human_vs_computer_config():
    config = MatchConfig()
    assert change_setting(config, "mode:computer")
    assert not change_setting(config, "p0:hard")
    assert change_setting(config, "p1:medium")
    assert config.difficulty(1) == "medium"
    assert not config.is_ai(0) and config.is_ai(1)


def test_mouse_geometry():
    assert mouse_to_cell((BOARD_X+CELL_SIZE//2, BOARD_Y+CELL_SIZE//2)) == (8,0)
    assert mouse_to_cell((BOARD_X+STEP+CELL_SIZE//2, BOARD_Y+STEP+CELL_SIZE//2)) == (7,1)
    assert mouse_to_cell((BOARD_X+CELL_SIZE, BOARD_Y)) is None
    center = (BOARD_X+3*STEP+CELL_SIZE+GAP//2, BOARD_Y+4*STEP+CELL_SIZE+GAP//2)
    assert mouse_to_wall(center, Orientation.HORIZONTAL) == Wall((3,3),Orientation.HORIZONTAL)


def test_live_position_score_updates_only_after_legal_action():
    match = MatchSession(MatchConfig())
    match.start(0)
    assert match.position_score == 0
    assert not match.play(MovePawn((0, 4)), 1)
    assert match.position_score == 0
    assert match.play(MovePawn((1, 4)), 2)
    assert match.position_score == 100
    assert match.play(MovePawn((7, 4)), 3)
    assert match.position_score == 0
