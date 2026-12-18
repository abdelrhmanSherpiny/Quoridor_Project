"""Modern Strategy match renderer. No game-rule changes."""
import pygame
from quoridor.game.state import BOARD_SIZE, Orientation
from quoridor.game.actions import PlaceWall
from quoridor.game.engine import is_legal_action
from quoridor.game.rules import get_legal_pawn_moves
from . import theme as t
from .theme import BOARD_X, BOARD_Y, BOARD_WIDTH, CELL_SIZE, GAP, STEP, WINDOW_WIDTH, WINDOW_HEIGHT
from .components import button, label, panel
from .input_handler import mouse_to_cell, mouse_to_wall
from .match_clock import format_clock
from .menu import MODES


def cell_rect(position):
    r, c = position
    return pygame.Rect(BOARD_X+c*STEP, BOARD_Y+r*STEP, CELL_SIZE, CELL_SIZE)


def wall_rect(wall):
    r, c = wall.position
    if wall.orientation == Orientation.HORIZONTAL:
        return pygame.Rect(BOARD_X+c*STEP, BOARD_Y+r*STEP+CELL_SIZE, 2*CELL_SIZE+GAP, GAP)
    return pygame.Rect(BOARD_X+c*STEP+CELL_SIZE, BOARD_Y+r*STEP, GAP, 2*CELL_SIZE+GAP)


def game_buttons(session):
    buttons = [button("menu", "Main menu", (872, 27, 132, 42)),
               button("restart", "Restart", (1014, 27, 102, 42))]
    can_play = session.human_turn
    x = t.PANEL_X+15
    buttons += [
        button("move", "Move pawn [M]", (x, 365, 196, 39), selected=session.mode=="move", enabled=can_play),
        button("wall", "Place wall [W]", (x+208, 365, 196, 39), selected=session.mode=="wall", enabled=can_play),
        button("rotate", "Rotate [R]", (x, 414, 196, 39), enabled=can_play),
    ]
    if session.winner is not None:
        # Only the overlay's buttons should accept input while it is visible.
        return [button("restart", "Play again", (BOARD_X+65, BOARD_Y+337, 226, 46), primary=True),
                button("menu", "Main menu", (BOARD_X+313, BOARD_Y+337, 226, 46))]
    return buttons


def draw_cells(screen, fonts):
    panel(screen, (BOARD_X-12, BOARD_Y-12, BOARD_WIDTH+24, BOARD_WIDTH+24), t.SURFACE, t.BORDER, 14)
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            rect = cell_rect((r,c))
            color = t.CELL_LIGHT if (r+c)%2 == 0 else t.CELL_DARK
            if r == 0:
                color = (54, 63, 68)  # Player 2's goal row
            elif r == BOARD_SIZE-1:
                color = (34, 70, 83)  # Player 1's goal row
            pygame.draw.rect(screen, color, rect, border_radius=7)
    for c in range(BOARD_SIZE):
        label(screen, fonts["tiny"], chr(65+c), (cell_rect((0,c)).centerx, BOARD_Y-28), t.MUTED, "center")
    for r in range(BOARD_SIZE):
        label(screen, fonts["tiny"], r+1, (BOARD_X-24, cell_rect((r,0)).centery-7), t.MUTED, "center")
    pygame.draw.line(screen, t.PLAYER_COLORS[1], (BOARD_X,BOARD_Y-4), (BOARD_X+BOARD_WIDTH,BOARD_Y-4), 2)
    pygame.draw.line(screen, t.PLAYER_COLORS[0], (BOARD_X,BOARD_Y+BOARD_WIDTH+4), (BOARD_X+BOARD_WIDTH,BOARD_Y+BOARD_WIDTH+4), 2)


def draw_pawns(screen, state):
    for side, pos in enumerate(state.positions):
        x,y = cell_rect(pos).center
        color = t.PLAYER_COLORS[side]
        pygame.draw.circle(screen, t.BG, (x,y+3), 23)
        pygame.draw.circle(screen, color, (x,y), 21)
        pygame.draw.circle(screen, t.SURFACE, (x,y), 13)
        pygame.draw.circle(screen, color, (x,y), 9)
        pygame.draw.circle(screen, t.TEXT, (x-7,y-8), 3)


def draw_walls(screen, session):
    for wall in session.state.walls:
        owner = session.wall_owners.get(wall)
        color = t.WALL_NEUTRAL if owner is None else t.PLAYER_COLORS[owner]
        rect = wall_rect(wall)
        pygame.draw.rect(screen, t.BG, rect.inflate(2,2), border_radius=4)
        pygame.draw.rect(screen, color, rect, border_radius=3)


def draw_player_card(screen, fonts, session, side, now):
    x,y,w,h = t.PANEL_X, 101+side*116, t.PANEL_W, 106
    color = t.PLAYER_COLORS[side]
    current = session.active and session.state.current_player == side
    panel(screen, (x,y,w,h), t.SURFACE, color if current else t.BORDER)
    pygame.draw.rect(screen, color, (x+1,y+15,4,h-30), border_radius=2)
    pygame.draw.circle(screen, color, (x+27,y+28), 8)
    label(screen, fonts["heading"], session.config.player_name(side), (x+43,y+14))
    subtitle = "ACTIVE TURN" if current else ("COMPUTER" if session.config.is_ai(side) else "HUMAN")
    label(screen, fonts["tiny"], subtitle, (x+19,y+44), color if current else t.MUTED)
    clock_color = color if current else t.TEXT
    time_left = session.clock.remaining_at(side, now)
    if time_left is not None and time_left < 15:
        clock_color = t.INVALID
    label(screen, fonts["clock"], format_clock(time_left), (x+w-17,y+12), clock_color, "right")
    walls = session.state.remaining_walls[side]
    for i in range(10):
        pygame.draw.rect(screen, color if i<walls else t.BORDER, (x+19+i*17,y+76,12,12), border_radius=3)
    label(screen, fonts["small"], f"{walls}/10 walls", (x+w-17,y+73), t.MUTED, "right")


def draw_game_over(screen, fonts, session, now):
    dim = pygame.Surface((BOARD_WIDTH,BOARD_WIDTH), pygame.SRCALPHA)
    dim.fill((7,13,25,185))
    screen.blit(dim, (BOARD_X,BOARD_Y))
    x,y = BOARD_X+38, BOARD_Y+174
    panel(screen, (x,y,BOARD_WIDTH-76,242), t.SURFACE, t.PLAYER_COLORS[session.winner], 18)
    label(screen, fonts["small"], "MATCH COMPLETE", (BOARD_X+BOARD_WIDTH//2,y+23), t.MUTED, "center")
    label(screen, fonts["title"], f"{session.config.player_name(session.winner)} wins!", (BOARD_X+BOARD_WIDTH//2,y+55), t.PLAYER_COLORS[session.winner], "center")
    label(screen, fonts["body"], session.result_reason, (BOARD_X+BOARD_WIDTH//2,y+108), t.TEXT, "center")
    for item in game_buttons(session):
        item.draw(screen, fonts, pygame.mouse.get_pos())


def draw_board(screen, session, fonts, now):
    screen.fill(t.BG)
    mouse = pygame.mouse.get_pos()
    label(screen, fonts["title"], "QUORIDOR", (44,26))
    label(screen, fonts["small"], MODES[session.config.mode], (253,43), t.MUTED)
    if session.winner is None:
        for item in game_buttons(session)[:2]:
            item.draw(screen,fonts,mouse)
    draw_cells(screen, fonts)
    if session.human_turn and session.mode == "move":
        hovered = mouse_to_cell(mouse)
        for dest in get_legal_pawn_moves(session.state,session.state.current_player):
            rect = cell_rect(dest)
            if dest == hovered:
                pygame.draw.rect(screen,t.VALID,rect,width=2,border_radius=7)
            pygame.draw.circle(screen,t.VALID,rect.center,8)
    draw_walls(screen,session)
    if session.human_turn and session.mode == "wall":
        wall = mouse_to_wall(mouse,session.orientation)
        if wall is not None:
            color = t.VALID if is_legal_action(session.state,PlaceWall(wall)) else t.INVALID
            pygame.draw.rect(screen,color,wall_rect(wall),border_radius=3)
    draw_pawns(screen,session.state)
    for side in (0,1):
        draw_player_card(screen,fonts,session,side,now)
    x=t.PANEL_X
    panel(screen,(x,333,t.PANEL_W,137))
    label(screen,fonts["small"],"TURN CONTROLS",(x+15,341),t.MUTED)
    if session.winner is None:
        for item in game_buttons(session)[2:]:
            item.draw(screen,fonts,mouse)
    label(screen,fonts["small"],session.orientation.value.title()+" wall",(x+223,426),t.MUTED)
    panel(screen,(x,483,t.PANEL_W,151))
    label(screen,fonts["small"],"AI INSIGHTS  /  LAST COMPLETED MOVE",(x+15,495),t.MUTED)
    if session.last_ai_side is None:
        label(screen,fonts["body"],"No computer move recorded yet.",(x+15,530),t.TEXT)
    else:
        s=session.ai_stats[session.last_ai_side]
        label(screen,fonts["small"],session.config.player_name(session.last_ai_side),(x+15,521),t.PLAYER_COLORS[session.last_ai_side])
        metrics=[("Depth",s["depth"]),("Nodes",s["nodes"]),("Time",f'{s["time"]:.3f}s'),("Score",s["score"])]
        for i,(name,value) in enumerate(metrics):
            col=x+15+(i%2)*210; row=550+(i//2)*37
            label(screen,fonts["small"],name,(col,row),t.MUTED)
            val="—" if value is None else (f"{value:,}" if isinstance(value,int) else str(value))
            label(screen,fonts["body"],val,(col+75,row-2))
    panel(screen,(x,647,t.PANEL_W,61))
    message=session.message
    if session.active and session.ai_turn:
        # Animated dots are cheap and do not touch the search worker.
        message="Computer thinking"+"."*(int(now*4)%3+1)
    ink=t.INVALID if session.failed or message.startswith("Illegal") else t.TEXT
    if fonts["body"].size(message)[0] > t.PANEL_W-30:
        font=fonts["small"]
    else:
        font=fonts["body"]
    label(screen,font,message,(x+15,662),ink)
    label(screen,fonts["tiny"],"Cyan / Player 1 walls   •   Amber / Player 2 walls",(BOARD_X,727),t.MUTED)
    label(screen,fonts["tiny"],"N restart  /  Esc main menu",(x+t.PANEL_W,727),t.MUTED,"right")
    if session.winner is not None:
        draw_game_over(screen,fonts,session,now)
