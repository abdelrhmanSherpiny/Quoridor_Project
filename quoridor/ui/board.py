
import pygame

from quoridor.game.state import (
    BOARD_SIZE,
    GameState,
    Orientation,
)
from quoridor.game.state import Wall
from quoridor.game.actions import PlaceWall
from quoridor.game.engine import get_winner, is_legal_action
from quoridor.game.rules import get_legal_pawn_moves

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



def wall_rect(wall: Wall) -> pygame.Rect:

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

    return pygame.Rect(x, y, width, height)


def draw_walls(screen, state: GameState):

    for wall in state.walls:

        pygame.draw.rect(
            screen,
            WALL_COLOR,
            wall_rect(wall),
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



def draw_side_panel(
    screen,
    state,
    fonts,
    mode,
    orientation,
    message,
    game_label="Human vs Human",
):

    panel_x = 755

    draw_text(
        screen, fonts["title"],
        "QUORIDOR", (panel_x, 90)
    )

    draw_text(
        screen, fonts["small"],
        game_label,
        (panel_x, 135), MUTED
    )

    winner = get_winner(state)

    if winner is None:

        draw_text(
            screen,
            fonts["heading"],
            f"Player {state.current_player + 1}'s turn",
            (panel_x, 190),
            PLAYER_COLORS[state.current_player],
        )

    else:

        draw_text(
            screen,
            fonts["heading"],
            f"Player {winner + 1} wins!",
            (panel_x, 190),
            PLAYER_COLORS[winner],
        )

    for player in range(2):

        y = 260 + player * 90

        pygame.draw.rect(
            screen,
            PANEL_COLOR,
            (panel_x - 10, y, 270, 75),
            border_radius=8,
        )

        draw_text(
            screen, fonts["heading"],
            f"Player {player + 1}",
            (panel_x + 5, y + 8),
            PLAYER_COLORS[player],
        )

        draw_text(
            screen, fonts["body"],
            f"Walls: {state.remaining_walls[player]}",
            (panel_x + 5, y + 42),
        )

    draw_text(
        screen, fonts["body"],
        f"Mode: {mode.upper()}",
        (panel_x, 450),
    )

    if mode == "wall":

        draw_text(
            screen, fonts["body"],
            f"Wall: {orientation.value}",
            (panel_x, 480),
        )

    controls = [
        "1 - Human vs Human",
        "2 / 3 / 4 - Easy / Medium / Hard",
        "M - Move pawn",
        "W - Place wall",
        "R - Rotate wall",
        "N - Restart",
        "ESC - Exit",
    ]
    for index, control in enumerate(controls):

        draw_text(
            screen,
            fonts["small"],
            control,
            (panel_x, 515 + index * 23),
            MUTED,
        )

    draw_text(
        screen,
        fonts["body"],
        message,
        (panel_x, 685),
        (235, 180, 80),
    )




def draw_board(
    screen,
    state,
    fonts,
    mode,
    orientation,
    preview=None,
    message="",
    game_label="Human vs Human",
    human_turn=True,
):

    screen.fill(BACKGROUND)

    draw_cells(screen)

    game_active = get_winner(state) is None

    if game_active and human_turn and mode == "move":
        draw_legal_moves(screen, state)

    draw_walls(screen, state)

    if (
        preview is not None
        and game_active
        and human_turn
    ):
        draw_wall_preview(
            screen, state, preview
        )

    draw_pawns(screen, state)

    draw_side_panel(
        screen,
        state,
        fonts,
        mode,
        orientation,
        message,
        game_label,
    )

def draw_legal_moves(screen, state: GameState):

    moves = get_legal_pawn_moves(
        state,
        state.current_player,
    )

    for row, col in moves:

        center_x = BOARD_X + col * STEP + CELL_SIZE // 2
        center_y = BOARD_Y + row * STEP + CELL_SIZE // 2

        pygame.draw.circle(
            screen,
            (70, 170, 110),
            (center_x, center_y),
            10,
        )


def draw_wall_preview(
    screen,
    state: GameState,
    wall: Wall,
):

    valid = is_legal_action(
        state,
        PlaceWall(wall),
    )

    color = (
        (60, 200, 110)
        if valid
        else (235, 65, 65)
    )

    rect = wall_rect(wall)

    pygame.draw.rect(
        screen,
        color,
        rect,
        border_radius=3,
    )
