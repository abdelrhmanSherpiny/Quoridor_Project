"""Pygame entry point; a scalable logical canvas and direct board input."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from time import perf_counter
import pygame
from quoridor.game.actions import MovePawn, PlaceWall
from quoridor.game.engine import is_legal_action
from . import theme as t
from .components import button, hit
from .menu import MatchConfig, change_setting, draw_menu, menu_buttons
from .session import MatchSession
from .persistence import save_match, load_match
from .board import draw_board, game_buttons
from .input_handler import mouse_to_cell, mouse_to_wall
from .viewport import Viewport, LOGICAL_SIZE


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
    pygame.display.set_mode(LOGICAL_SIZE, pygame.RESIZABLE)
    pygame.display.set_caption("Quoridor | Modern Strategy")
    canvas = pygame.Surface(LOGICAL_SIZE).convert()
    fonts = t.make_fonts()
    fps = pygame.time.Clock()
    config = MatchConfig()
    menu_message = ""
    session = None
    generation = 0
    pending = None
    executor = ThreadPoolExecutor(max_workers=1)
    running = True
    fullscreen = False
    windowed_size = LOGICAL_SIZE
    hover_orientation = None
    preview_key = None
    preview_valid = False

    def viewport():
        return Viewport.fit(pygame.display.get_surface().get_size())

    def logical_mouse(pos):
        return Viewport.fit(pygame.display.get_window_size()).to_logical(pos)

    def screen_button():
        rect = (710,27,148,42) if session is not None else (950,24,148,42)
        return button("fullscreen", "Windowed" if fullscreen else "Fullscreen", rect)

    def toggle_fullscreen():
        nonlocal fullscreen, windowed_size, hover_orientation
        if fullscreen:
            pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
        else:
            windowed_size = pygame.display.get_surface().get_size()
            pygame.display.set_mode((0,0), pygame.FULLSCREEN)
        fullscreen = not fullscreen
        hover_orientation = None

    def new_match():
        nonlocal session, generation, hover_orientation, preview_key
        generation += 1
        session = MatchSession(config)
        hover_orientation = None
        preview_key = None
        if pending is None:
            session.start(perf_counter())
        else:
            session.message = "Waiting for previous AI search to finish..."

    def go_menu():
        nonlocal session, generation, hover_orientation, preview_key
        generation += 1
        if session is not None:
            session.clock.stop(perf_counter())
        session = None
        hover_orientation = None
        preview_key = None

    try:
        while running:
            frame_time = perf_counter()
            if pending is not None and pending[0].done():
                future, job_generation, side = pending
                pending = None
                try:
                    action, finished, stats = future.result()
                    if session is not None and generation == job_generation and session.active:
                        if session.state.current_player != side or not session.ai_turn:
                            session.fail("Unexpected AI turn. Restart match.",perf_counter())
                        elif session.play(action,finished,metrics=stats):
                            pass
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
                    running = False
                    break
                # Pygame 2 automatically resizes the display surface on window resize.
                if event.type == pygame.MOUSEMOTION and session is not None and session.human_turn:
                    wall = mouse_to_wall(logical_mouse(event.pos), hover_orientation)
                    if wall is not None:
                        hover_orientation = wall.orientation
                if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
                    continue
                pos = logical_mouse(event.pos)
                if hit([screen_button()], pos) == "fullscreen":
                    toggle_fullscreen()
                    continue
                if session is None:
                    key = hit(menu_buttons(config), pos)
                    if key == "exit":
                        running = False
                        break
                    elif key == "start":
                        menu_message = ""
                        new_match()
                    elif key == "load":
                        try:
                            loaded = load_match()
                        except (OSError, ValueError) as exc:
                            print("Load error:", exc)
                            menu_message = "No valid saved match found."
                        else:
                            generation += 1
                            session = loaded
                            config = replace(loaded.config)
                            hover_orientation = None
                            preview_key = None
                            menu_message = ""
                    elif key is not None:
                        change_setting(config, key)
                    continue

                key = hit(game_buttons(session), pos)
                if key == "menu":
                    go_menu()
                elif key == "restart":
                    new_match()
                elif key in ("undo", "redo"):
                    changed = getattr(session, key)(perf_counter())
                    if changed:
                        # Ignore any result computed for the previous history position.
                        generation += 1
                        hover_orientation = None
                        preview_key = None
                elif key == "resume":
                    session.resume(perf_counter(), worker_busy=pending is not None)
                elif key == "save":
                    try:
                        save_match(session, perf_counter())
                        session.message = "Match saved."
                    except (OSError, ValueError) as exc:
                        print("Save error:", exc)
                        session.message = "Could not save match."
                elif session.human_turn:
                    cell = mouse_to_cell(pos)
                    wall = mouse_to_wall(pos, hover_orientation)
                    if cell is not None:
                        session.play(MovePawn(cell), perf_counter())
                    elif wall is not None:
                        hover_orientation = wall.orientation
                        session.play(PlaceWall(wall), perf_counter())

            if not running:
                break
            screen = pygame.display.get_surface()
            view = viewport()
            mouse = logical_mouse(pygame.mouse.get_pos())
            if session is None:
                draw_menu(canvas,fonts,config,mouse,menu_message)
            else:
                if pending is None or not session.ai_turn:
                    session.check_timeout(perf_counter())
                if session.active and session.ai_turn and pending is None:
                    side = session.state.current_player
                    future = executor.submit(compute_ai_move,session.agents[side],session.state)
                    pending = (future,generation,side)
                cell = wall = None
                if session.human_turn:
                    cell = mouse_to_cell(mouse)
                    wall = mouse_to_wall(mouse, hover_orientation)
                    if wall is not None:
                        hover_orientation = wall.orientation
                key = (session.state, wall) if wall is not None else None
                if key != preview_key:
                    preview_key = key
                    preview_valid = wall is not None and is_legal_action(session.state, PlaceWall(wall))
                draw_board(canvas,session,fonts,perf_counter(),mouse,cell,wall,preview_valid)
            screen_button().draw(canvas, fonts, mouse)
            screen.fill(t.BG)
            if (view.width, view.height) == LOGICAL_SIZE:
                screen.blit(canvas, (view.x,view.y))
            else:
                scaled = pygame.transform.smoothscale(canvas, (view.width, view.height))
                screen.blit(scaled, (view.x,view.y))
            pygame.display.flip()
            fps.tick(60)
    finally:
        pygame.quit()
        executor.shutdown(wait=False,cancel_futures=True)
