"""Match configuration independent of Pygame."""
from dataclasses import dataclass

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

