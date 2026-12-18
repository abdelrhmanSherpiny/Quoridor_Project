"""Main menu and match configuration."""
from dataclasses import dataclass
import pygame
from . import theme as t
from .components import button, label, panel
from .match_clock import TIME_CONTROLS

DIFFICULTIES = ("easy", "medium", "hard")
MODES = {
    "human": "Human vs Human",
    "computer": "Human vs Computer",
    "spectate": "Computer vs Computer",
}


@dataclass
class MatchConfig:
    mode: str = "human"
    p0_difficulty: str = "easy"
    p1_difficulty: str = "hard"
    time_control: str = "unlimited"

    def is_ai(self, player: int) -> bool:
        return self.mode == "spectate" or (self.mode == "computer" and player == 1)

    def difficulty(self, player: int) -> str:
        return self.p0_difficulty if player == 0 else self.p1_difficulty

    def player_name(self, player: int) -> str:
        if self.is_ai(player):
            return f"Computer {player + 1} / {self.difficulty(player).title()}"
        return "You" if self.mode == "computer" else f"Player {player + 1}"


def menu_buttons(config):
    buttons = []
    for i, (mode, title) in enumerate(MODES.items()):
        buttons.append(button(f"mode:{mode}", title, (86+i*329, 225, 316, 50), selected=config.mode == mode))
    for player in (0, 1):
        x = 86 + player * 494
        for i, difficulty in enumerate(DIFFICULTIES):
            buttons.append(button(f"p{player}:{difficulty}", difficulty.title(),
                (x+i*153, 346, 143, 42), selected=config.is_ai(player) and config.difficulty(player) == difficulty,
                enabled=config.is_ai(player)))
    for i, (key, control) in enumerate(TIME_CONTROLS.items()):
        buttons.append(button(f"clock:{key}", control.label,
            (86+(i%3)*329, 467+(i//3)*53, 316, 43), selected=config.time_control == key))
    buttons.append(button("start", "START MATCH", (86, 619, 790, 54), primary=True))
    buttons.append(button("exit", "Exit", (892, 619, 168, 54)))
    return buttons


def change_setting(config, key):
    """Apply only configuration buttons; return whether a setting changed."""
    if ":" not in key:
        return False
    field, value = key.split(":", 1)
    if field == "mode" and value in MODES:
        config.mode = value
    elif field == "p0" and value in DIFFICULTIES and config.is_ai(0):
        config.p0_difficulty = value
    elif field == "p1" and value in DIFFICULTIES and config.is_ai(1):
        config.p1_difficulty = value
    elif field == "clock" and value in TIME_CONTROLS:
        config.time_control = value
    else:
        return False
    return True


def draw_menu(screen, fonts, config, mouse=(-1, -1)):
    screen.fill(t.BG)
    pygame.draw.rect(screen, t.ACCENT, (44, 46, 5, 66), border_radius=2)
    label(screen, fonts["small"], "CLASSICAL AI  /  STRATEGY GAME", (64, 38), t.ACCENT)
    label(screen, fonts["hero"], "QUORIDOR", (60, 55))
    label(screen, fonts["body"], "Plan a route. Block your rival. Reach the opposite side.", (66, 126), t.MUTED)
    label(screen, fonts["small"], "9 x 9 BOARD   /   20 WALLS   /   2 PLAYERS", (1098, 80), t.MUTED, "right")
    panel(screen, (64, 180, 1032, 521))
    label(screen, fonts["heading"], "01  Game mode", (86, 192))
    for player in (0, 1):
        x = 86 + player*494
        color = t.PLAYER_COLORS[player]
        label(screen, fonts["heading"], f"02  Player {player+1}" if player == 0 else "Player 2", (x, 301), color)
        role = "AI difficulty" if config.is_ai(player) else "Human player"
        label(screen, fonts["small"], role, (x+450, 307), t.MUTED, "right")
    label(screen, fonts["heading"], "03  Time control", (86, 426))
    for item in menu_buttons(config):
        item.draw(screen, fonts, mouse)
    label(screen, fonts["small"], "Choose your settings and click Start Match", (580, 721), t.MUTED, "center")
