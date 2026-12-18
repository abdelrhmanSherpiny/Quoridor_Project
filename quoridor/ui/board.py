"""Modern Strategy match renderer. No game-rule changes."""
import pygame
from quoridor.game.state import BOARD_SIZE, Orientation
from quoridor.game.actions import PlaceWall
from quoridor.game.engine import is_legal_action
from quoridor.game.rules import get_legal_pawn_moves
from . import theme as t
from .theme import BOARD_X, BOARD_Y, BOARD_WIDTH, CELL_SIZE, GAP, STEP, WINDOW_WIDTH, WINDOW_HEIGHT
from .components import button, label, panel
from .input_handler import display_cell, display_wall_anchor
from .match_clock import format_clock
from .menu import MODES


def cell_rect(position):
    r, c = display_cell(position)
    return pygame.Rect(BOARD_X+c*STEP, BOARD_Y+r*STEP, CELL_SIZE, CELL_SIZE)


def wall_rect(wall):
    r, c = display_wall_anchor(wall.position)
    if wall.orientation == Orientation.HORIZONTAL:
        return pygame.Rect(BOARD_X+c*STEP, BOARD_Y+r*STEP+CELL_SIZE, 2*CELL_SIZE+GAP, GAP)
    return pygame.Rect(BOARD_X+c*STEP+CELL_SIZE, BOARD_Y+r*STEP, GAP, 2*CELL_SIZE+GAP)


def history_buttons(session):
    x = t.PANEL_X + 15
    return [button("undo", "Undo", (x, 425, 96, 34), enabled=bool(session.past)),
            button("redo", "Redo", (x+104, 425, 96, 34), enabled=bool(session.future)),
            button("resume", "Resume", (x+208, 425, 96, 34), enabled=session.paused, primary=session.paused),
            button("save", "Save", (x+312, 425, 96, 34))]


def navigation_buttons(session):
    if session.winner is not None:
        return [button("restart", "Play again", (BOARD_X+65, BOARD_Y+337, 226, 46), primary=True),
                button("menu", "Main menu", (BOARD_X+313, BOARD_Y+337, 226, 46))]
    return [button("menu", "Main menu", (872, 27, 132, 42)),
            button("restart", "Restart", (1014, 27, 102, 42))]


def game_buttons(session):
    return navigation_buttons(session) + history_buttons(session)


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
    pygame.draw.line(screen, t.PLAYER_COLORS[0], (BOARD_X,BOARD_Y-4), (BOARD_X+BOARD_WIDTH,BOARD_Y-4), 2)
    pygame.draw.line(screen, t.PLAYER_COLORS[1], (BOARD_X,BOARD_Y+BOARD_WIDTH+4), (BOARD_X+BOARD_WIDTH,BOARD_Y+BOARD_WIDTH+4), 2)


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
    x,y,w,h = t.PANEL_X, 101+(1-side)*116, t.PANEL_W, 106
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
    score = session.position_score if side == 0 else -session.position_score
    score = 0 if score == 0 else score
    label(screen, fonts["small"], f"Eval {score:+,.0f}", (x+w-17,y+48), color, "right")
    walls = session.state.remaining_walls[side]
    for i in range(10):
        pygame.draw.rect(screen, color if i<walls else t.BORDER, (x+19+i*17,y+76,12,12), border_radius=3)
    label(screen, fonts["small"], f"{walls}/10 walls", (x+w-17,y+73), t.MUTED, "right")


def draw_game_over(screen, fonts, session, now, mouse):
    dim = pygame.Surface((BOARD_WIDTH,BOARD_WIDTH), pygame.SRCALPHA)
    dim.fill((7,13,25,185))
    screen.blit(dim, (BOARD_X,BOARD_Y))
    x,y = BOARD_X+38, BOARD_Y+174
    panel(screen, (x,y,BOARD_WIDTH-76,242), t.SURFACE, t.PLAYER_COLORS[session.winner], 18)
    label(screen, fonts["small"], "MATCH COMPLETE", (BOARD_X+BOARD_WIDTH//2,y+23), t.MUTED, "center")
    label(screen, fonts["title"], f"{session.config.player_name(session.winner)} wins!", (BOARD_X+BOARD_WIDTH//2,y+55), t.PLAYER_COLORS[session.winner], "center")
    label(screen, fonts["body"], session.result_reason, (BOARD_X+BOARD_WIDTH//2,y+108), t.TEXT, "center")
    for item in navigation_buttons(session):
        item.draw(screen, fonts, mouse)


def draw_board(screen, session, fonts, now, mouse=(-1, -1), hovered_cell=None, hovered_wall=None, wall_valid=False):
    screen.fill(t.BG)
    label(screen, fonts["title"], "QUORIDOR", (44,26))
    label(screen, fonts["small"], MODES[session.config.mode], (253,43), t.MUTED)
    if session.winner is None:
        for item in navigation_buttons(session):
            item.draw(screen,fonts,mouse)
    draw_cells(screen, fonts)
    if session.human_turn:
        moves = get_legal_pawn_moves(session.state,session.state.current_player)
        for dest in moves:
            rect = cell_rect(dest)
            if dest == hovered_cell:
                pygame.draw.rect(screen,t.VALID,rect,width=3,border_radius=7)
            pygame.draw.circle(screen,t.VALID,rect.center,8)
    draw_walls(screen,session)
    if session.human_turn and hovered_wall is not None:
        rect = wall_rect(hovered_wall)
        color = t.PLAYER_COLORS[session.state.current_player] if wall_valid else t.INVALID
        # A high-contrast outline distinguishes the live preview from placed walls.
        pygame.draw.rect(screen,t.VALID if wall_valid else t.INVALID,rect.inflate(4,4),border_radius=4)
        pygame.draw.rect(screen,color,rect,border_radius=3)
    draw_pawns(screen,session.state)
    for side in (0,1):
        draw_player_card(screen,fonts,session,side,now)
    x=t.PANEL_X
    panel(screen,(x,333,t.PANEL_W,137))
    label(screen,fonts["small"],"DIRECT BOARD CONTROLS",(x+15,345),t.MUTED)
    if session.human_turn:
        if hovered_wall is not None:
            action = hovered_wall.orientation.value.title()+" wall"
            detail = "Click to place" if wall_valid else "Blocked or illegal placement"
            color = t.VALID if wall_valid else t.INVALID
        elif hovered_cell is not None:
            action = "Move pawn"
            legal = hovered_cell in moves
            detail = "Click to move" if legal else "Choose a highlighted cell"
            color = t.VALID if legal else t.MUTED
        else:
            action, detail, color = "Your turn", "Hover over a cell or wall groove.", t.TEXT
    elif session.paused:
        action, detail, color = "History paused", "Undo, redo or resume the match.", t.ACCENT
    else:
        action, detail, color = "Spectating" if session.ai_turn else "Match inactive", "Board input is disabled.", t.MUTED
    label(screen,fonts["heading"],action,(x+15,371),color)
    label(screen,fonts["body"],detail,(x+15,404),t.TEXT)
    for item in history_buttons(session):
        item.draw(screen, fonts, mouse)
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
    if session.active and session.ai_turn and not message.startswith("Match saved"):
        message="Computer thinking"+"."*(int(now*4)%3+1)
    ink=t.INVALID if session.failed or message.startswith("Illegal") else t.TEXT
    font=fonts["small"] if fonts["body"].size(message)[0] > t.PANEL_W-30 else fonts["body"]
    label(screen,font,message,(x+15,662),ink)
    # label(screen,fonts["tiny"],"Cyan / Player 1 walls   •   Amber / Player 2 walls",(BOARD_X,727),t.MUTED)
    # label(screen,fonts["tiny"],"Click cells to move  /  Click grooves to place walls",(x+t.PANEL_W,727),t.MUTED,"right")
    if session.winner is not None:
        draw_game_over(screen,fonts,session,now,mouse)
