"""Pygame entry point. Only the main thread owns the match state and display."""
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import pygame
from quoridor.game.actions import MovePawn, PlaceWall
from . import theme as t
from .components import hit
from .menu import MatchConfig, change_setting, draw_menu, menu_buttons
from .session import MatchSession
from .board import draw_board, game_buttons
from .input_handler import mouse_to_cell, mouse_to_wall


def compute_ai_move(agent, state):
    start = perf_counter()
    action = agent.choose_action(state)
    finished = perf_counter()
    metrics = {
        "depth": getattr(agent, "last_depth", getattr(agent,"depth",None)),
        "nodes": getattr(agent,"last_nodes",None),
        "score": getattr(agent,"last_score",None),
        "time": finished-start,
    }
    return action, finished, metrics


def run():
    pygame.init()
    screen = pygame.display.set_mode((t.WINDOW_WIDTH,t.WINDOW_HEIGHT))
    pygame.display.set_caption("Quoridor | Modern Strategy")
    fonts = t.make_fonts()
    fps = pygame.time.Clock()
    config = MatchConfig()
    session = None
    generation = 0
    pending = None
    executor = ThreadPoolExecutor(max_workers=1)
    running = True

    def new_match():
        nonlocal session, generation
        generation += 1
        session = MatchSession(config)
        if pending is None:
            session.start(perf_counter())
        else:
            session.message = "Waiting for previous AI search to finish..."

    def go_menu():
        nonlocal session, generation
        generation += 1
        if session is not None:
            session.clock.stop(perf_counter())
        session = None

    def handle_game_command(command):
        if command == "menu":
            go_menu()
        elif command == "restart":
            new_match()
        elif session.human_turn:
            if command == "move" or command == "wall":
                session.mode = command
                session.message = "Choose a destination." if command=="move" else "Choose a wall position."
            elif command == "rotate":
                session.rotate()

    try:
        while running:
            # Collect completed jobs before updating the timeout display.
            # Each result carries the match generation and side that submitted it.
            frame_time = perf_counter()
            if pending is not None and pending[0].done():
                future, job_generation, side = pending
                pending = None
                try:
                    action, finished, stats = future.result()
                    if session is not None and generation == job_generation and session.active:
                        if session.state.current_player != side or not session.ai_turn:
                            session.fail("Unexpected AI turn. Restart match.",perf_counter())
                        elif session.play(action,finished):
                            session.ai_stats[side] = stats
                            session.last_ai_side = side
                        elif session.winner is None:
                            session.fail("Invalid AI action. Restart match.",perf_counter())
                except Exception as exc:
                    print("AI error:",exc)
                    if session is not None and generation == job_generation and session.active:
                        session.fail("AI error. Restart match.",perf_counter())

            if session is not None:
                if pending is None and not session.ready:
                    session.start(perf_counter())
                session.check_timeout(max(frame_time, session.clock.started_at or frame_time))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running=False
                    break
                if session is None:
                    if event.type==pygame.KEYDOWN:
                        if event.key==pygame.K_ESCAPE:
                            running=False
                            break
                        if event.key==pygame.K_RETURN:
                            new_match()
                    elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                        key=hit(menu_buttons(config),event.pos)
                        if key=="exit":
                            running=False
                            break
                        elif key=="start":
                            new_match()
                        elif key is not None:
                            change_setting(config,key)
                    continue

                if event.type==pygame.KEYDOWN:
                    key={pygame.K_ESCAPE:"menu",pygame.K_n:"restart",pygame.K_m:"move",pygame.K_w:"wall",pygame.K_r:"rotate"}.get(event.key)
                    if key is not None:
                        handle_game_command(key)
                elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                    key=hit(game_buttons(session),event.pos)
                    if key is not None:
                        handle_game_command(key)
                    elif session.human_turn:
                        action=None
                        if session.mode=="move":
                            cell=mouse_to_cell(event.pos)
                            if cell is not None:
                                action=MovePawn(cell)
                        else:
                            wall=mouse_to_wall(event.pos,session.orientation)
                            if wall is not None:
                                action=PlaceWall(wall)
                        if action is not None:
                            session.play(action,perf_counter())

            if not running:
                break

            if session is None:
                draw_menu(screen,fonts,config)
            else:
                if pending is None or not session.ai_turn:
                    session.check_timeout(perf_counter())
                if session.active and session.ai_turn and pending is None:
                    side=session.state.current_player
                    future=executor.submit(compute_ai_move,session.agents[side],session.state)
                    pending=(future,generation,side)
                draw_board(screen,session,fonts,perf_counter())
            pygame.display.flip()
            fps.tick(60)
    finally:
        pygame.quit()
        # Running Python searches cannot be force-cancelled by Future.cancel().
        executor.shutdown(wait=False,cancel_futures=True)
