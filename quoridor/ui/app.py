
import pygame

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

from .board import (
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    draw_board,
)

from .input_handler import (
    mouse_to_cell,
    mouse_to_wall,
)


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

    state = initial_state()

    mode = "move"
    orientation = Orientation.HORIZONTAL
    message = ""

    running = True

    while running:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            # Keyboard controls
            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_n:

                    state = initial_state()
                    mode = "move"
                    orientation = Orientation.HORIZONTAL
                    message = "New game started"

                elif event.key == pygame.K_m:

                    mode = "move"
                    message = ""

                elif event.key == pygame.K_w:

                    mode = "wall"
                    message = ""

                elif event.key == pygame.K_r:

                    orientation = (
                        Orientation.VERTICAL
                        if orientation == Orientation.HORIZONTAL
                        else Orientation.HORIZONTAL
                    )

            # Mouse controls
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
            ):

                if is_terminal(state):
                    message = "Press N to restart"
                    continue

                action = None

                if mode == "move":

                    destination = mouse_to_cell(event.pos)

                    if destination is not None:
                        action = MovePawn(destination)

                elif mode == "wall":

                    wall = mouse_to_wall(
                        event.pos,
                        orientation,
                    )

                    if wall is not None:
                        action = PlaceWall(wall)

                if action is None:
                    continue

                # Validate and execute action
                if is_legal_action(state, action):

                    state = apply_action(state, action)

                    mode = "move"
                    message = ""

                    if is_terminal(state):

                        winner = get_winner(state)

                        message = (
                            f"Player {winner + 1} wins!"
                        )

                else:

                    message = (
                        "Illegal move"
                        if mode == "move"
                        else "Illegal wall placement"
                    )

        # Wall preview follows the mouse.
        preview = None

        if mode == "wall" and not is_terminal(state):

            preview = mouse_to_wall(
                pygame.mouse.get_pos(),
                orientation,
            )

        # Render current game state.
        draw_board(
            screen,
            state,
            fonts,
            mode,
            orientation,
            preview,
            message,
        )

        pygame.display.flip()

        clock.tick(60)

    pygame.quit()
