
import pygame

from concurrent.futures import ThreadPoolExecutor

from quoridor.game.state import (
    initial_state,
    Orientation,
)

from quoridor.game.actions import (
    MovePawn,
    PlaceWall,
)

from quoridor.game.engine import (
    apply_action,
    is_terminal,
    is_legal_action,
    get_winner,
)

from quoridor.ai.factory import create_ai

from .board import (
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    draw_board,
)

from .input_handler import (
    mouse_to_cell,
    mouse_to_wall,
)


GAME_KEYS = {
    pygame.K_1: "human",
    pygame.K_2: "easy",
    pygame.K_3: "medium",
    pygame.K_4: "hard",
}


GAME_LABELS = {
    "human": "Human vs Human",
    "easy": "Human vs Easy",
    "medium": "Human vs Medium",
    "hard": "Human vs Hard",
}


def run():

    pygame.init()

    screen = pygame.display.set_mode(
        (WINDOW_WIDTH, WINDOW_HEIGHT)
    )

    pygame.display.set_caption("Quoridor")

    clock = pygame.time.Clock()

    fonts = {
        "title": pygame.font.SysFont(None, 44),
        "heading": pygame.font.SysFont(None, 30),
        "body": pygame.font.SysFont(None, 24),
        "small": pygame.font.SysFont(None, 20),
    }

    # Game configuration.
    game_mode = "human"
    state = initial_state()

    ai = None

    mode = "move"
    orientation = Orientation.HORIZONTAL

    message = ""

    # Background AI execution.
    executor = ThreadPoolExecutor(
        max_workers=1
    )

    pending = None

    generation = 0
    ai_failed = False

    running = True

    try:

        while running:

            # ==============================
            # 1. HANDLE EVENTS
            # ==============================

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    running = False
                    break

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:
                        running = False
                        break

                    # Change difficulty or restart.
                    if (
                        event.key in GAME_KEYS
                        or event.key == pygame.K_n
                    ):

                        if event.key in GAME_KEYS:
                            game_mode = GAME_KEYS[
                                event.key
                            ]

                        state = initial_state()

                        ai = (
                            None
                            if game_mode == "human"
                            else create_ai(game_mode)
                        )

                        generation += 1
                        ai_failed = False

                        mode = "move"

                        orientation = (
                            Orientation.HORIZONTAL
                        )

                        message = "New game started"

                        continue

                    # Block gameplay input on AI turns.
                    if (
                        is_terminal(state)
                        or (
                            ai is not None
                            and state.current_player == 1
                        )
                    ):
                        continue

                    if event.key == pygame.K_m:

                        mode = "move"
                        message = ""

                    elif event.key == pygame.K_w:

                        mode = "wall"
                        message = ""

                    elif event.key == pygame.K_r:

                        orientation = (
                            Orientation.VERTICAL
                            if orientation
                            == Orientation.HORIZONTAL
                            else Orientation.HORIZONTAL
                        )

                # Human mouse input.
                elif (
                    event.type
                    == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                ):

                    if is_terminal(state):
                        continue

                    if (
                        ai is not None
                        and state.current_player == 1
                    ):
                        continue

                    action = None

                    if mode == "move":

                        destination = mouse_to_cell(
                            event.pos
                        )

                        if destination is not None:
                            action = MovePawn(
                                destination
                            )

                    elif mode == "wall":

                        wall = mouse_to_wall(
                            event.pos,
                            orientation,
                        )

                        if wall is not None:
                            action = PlaceWall(wall)

                    if action is None:
                        continue

                    if is_legal_action(state, action):

                        state = apply_action(
                            state, action
                        )

                        mode = "move"
                        message = ""

                    else:

                        message = (
                            "Illegal move"
                            if mode == "move"
                            else "Illegal wall"
                        )

            if not running:
                break

            # ==============================
            # 2. COLLECT AI RESULT
            # ==============================

            if pending is not None:

                future, job_generation = pending

                if future.done():

                    pending = None

                    try:

                        action = future.result()

                        # Ignore results from an old game.
                        if job_generation == generation:

                            if not (
                                ai is not None
                                and state.current_player == 1
                                and is_legal_action(
                                    state, action
                                )
                            ):
                                raise ValueError(
                                    "Invalid AI action"
                                )

                            state = apply_action(
                                state, action
                            )

                            mode = "move"
                            message = ""

                    except Exception as error:

                        print("AI error:", error)

                        if job_generation == generation:

                            ai_failed = True
                            message = "AI error - Press N"

            # ==============================
            # 3. START AI TURN
            # ==============================

            ai_turn = (
                ai is not None
                and state.current_player == 1
                and not is_terminal(state)
            )

            if (
                ai_turn
                and pending is None
                and not ai_failed
            ):

                message = "Computer thinking..."

                future = executor.submit(
                    ai.choose_action,
                    state,
                )

                pending = (
                    future,
                    generation,
                )

            # ==============================
            # 4. CHECK WINNER
            # ==============================

            winner = get_winner(state)

            if winner is not None:

                if ai is None:

                    message = (
                        f"Player {winner + 1} wins!"
                    )

                elif winner == 0:

                    message = "You win!"

                else:

                    message = "Computer wins!"

            # ==============================
            # 5. WALL PREVIEW
            # ==============================

            human_turn = not ai_turn

            preview = None

            if (
                human_turn
                and mode == "wall"
                and not is_terminal(state)
            ):

                preview = mouse_to_wall(
                    pygame.mouse.get_pos(),
                    orientation,
                )

            # ==============================
            # 6. RENDER
            # ==============================

            draw_board(
                screen,
                state,
                fonts,
                mode,
                orientation,
                preview,
                message,
                game_label=GAME_LABELS[game_mode],
                human_turn=human_turn,
            )

            pygame.display.flip()

            clock.tick(60)

    finally:

        pygame.quit()

        executor.shutdown(
            wait=False,
            cancel_futures=True,
        )
