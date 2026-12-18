
import pygame

from quoridor.game.state import initial_state

from quoridor.ui.board import (
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    draw_board,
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

    # Initialize the game
    state = initial_state()

    running = True

    while running:

        # Handle events
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

        # Render
        draw_board(screen, state, fonts)

        pygame.display.flip()

        clock.tick(60)

    pygame.quit()
