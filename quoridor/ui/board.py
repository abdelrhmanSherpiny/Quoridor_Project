
import pygame

from quoridor.game.state import (
    BOARD_SIZE,
    GameState,
    Orientation,
)


# Window dimensions
WINDOW_WIDTH = 1050
WINDOW_HEIGHT = 800

# Board dimensions
BOARD_X = 65
BOARD_Y = 75

CELL_SIZE = 62
GAP = 10
STEP = CELL_SIZE + GAP

BOARD_WIDTH = BOARD_SIZE * CELL_SIZE + (BOARD_SIZE - 1) * GAP

# Colors
BACKGROUND = (31, 34, 40)
CELL_LIGHT = (225, 216, 194)
CELL_DARK = (211, 199, 174)

WALL_COLOR = (177, 119, 57)

PLAYER_COLORS = (
    (55, 135, 255),
    (230, 75, 75),
)

WHITE = (245, 245, 245)
MUTED = (175, 180, 190)
PANEL_COLOR = (43, 47, 55)


def draw_text(screen, font, text, position, color=WHITE):
    surface = font.render(text, True, color)
    screen.blit(surface, position)


def draw_cells(screen):
    """Draw the 9x9 board cells."""

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):

            x = BOARD_X + col * STEP
            y = BOARD_Y + row * STEP

            color = (
                CELL_LIGHT
                if (row + col) % 2 == 0
                else CELL_DARK
            )

            pygame.draw.rect(
                screen,
                color,
                (x, y, CELL_SIZE, CELL_SIZE),
                border_radius=5,
            )


def draw_walls(screen, state: GameState):
    """Render all placed walls."""

    for wall in state.walls:

        row, col = wall.position

        if wall.orientation == Orientation.HORIZONTAL:

            x = BOARD_X + col * STEP
            y = BOARD_Y + (row + 1) * STEP - GAP

            width = 2 * CELL_SIZE + GAP
            height = GAP

        else:

            x = BOARD_X + (col + 1) * STEP - GAP
            y = BOARD_Y + row * STEP

            width = GAP
            height = 2 * CELL_SIZE + GAP

        pygame.draw.rect(
            screen,
            WALL_COLOR,
            (x, y, width, height),
            border_radius=3,
        )


def draw_pawns(screen, state: GameState):
    """Render both player pawns."""

    for player, position in enumerate(state.positions):

        row, col = position

        center_x = BOARD_X + col * STEP + CELL_SIZE // 2
        center_y = BOARD_Y + row * STEP + CELL_SIZE // 2

        color = PLAYER_COLORS[player]

        # Pawn shadow
        pygame.draw.circle(
            screen,
            (35, 35, 35),
            (center_x + 2, center_y + 3),
            22,
        )

        # Pawn body
        pygame.draw.circle(
            screen,
            color,
            (center_x, center_y),
            21,
        )

        # Highlight
        pygame.draw.circle(
            screen,
            WHITE,
            (center_x - 6, center_y - 7),
            5,
        )


def draw_side_panel(screen, state, fonts):
    """Display game information."""

    panel_x = 755

    draw_text(
        screen,
        fonts["title"],
        "QUORIDOR",
        (panel_x, 90),
    )

    draw_text(
        screen,
        fonts["small"],
        "CLASSICAL AI PROJECT",
        (panel_x + 2, 130),
        MUTED,
    )

    # Current turn
    pygame.draw.rect(
        screen,
        PANEL_COLOR,
        (panel_x - 10, 175, 270, 95),
        border_radius=10,
    )

    current = state.current_player

    draw_text(
        screen,
        fonts["small"],
        "CURRENT TURN",
        (panel_x + 5, 190),
        MUTED,
    )

    draw_text(
        screen,
        fonts["heading"],
        f"Player {current + 1}",
        (panel_x + 5, 220),
        PLAYER_COLORS[current],
    )

    # Player information
    for player in range(2):

        y = 320 + player * 120

        pygame.draw.rect(
            screen,
            PANEL_COLOR,
            (panel_x - 10, y, 270, 95),
            border_radius=10,
        )

        draw_text(
            screen,
            fonts["heading"],
            f"Player {player + 1}",
            (panel_x + 5, y + 12),
            PLAYER_COLORS[player],
        )

        draw_text(
            screen,
            fonts["body"],
            f"Walls: {state.remaining_walls[player]}",
            (panel_x + 5, y + 52),
        )

    draw_text(
        screen,
        fonts["small"],
        "Human vs Human",
        (panel_x, 590),
        MUTED,
    )

    draw_text(
        screen,
        fonts["small"],
        "Input controls coming next...",
        (panel_x, 620),
        MUTED,
    )


def draw_board(screen, state, fonts):
    """Render the complete game screen."""

    screen.fill(BACKGROUND)

    draw_cells(screen)

    draw_walls(screen, state)

    draw_pawns(screen, state)

    draw_side_panel(screen, state, fonts)
