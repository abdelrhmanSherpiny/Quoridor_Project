
import argparse
import csv
import random
import time

from pathlib import Path

from quoridor.game.state import initial_state

from quoridor.game.engine import (
    apply_action,
    is_legal_action,
    is_terminal,
    get_winner,
)

from quoridor.ai.players import (
    RandomPlayer,
    GreedyPlayer,
)

from quoridor.ai.minimax import MinimaxPlayer

from quoridor.ai.iterative_deepening import HardPlayer


# =========================================
# EXPERIMENT CONFIGURATION
# =========================================

SERIES = {
    "easy_vs_medium": ("easy", "medium"),
    "easy_vs_hard": ("easy", "hard"),
    "medium_vs_hard": ("medium", "hard"),
    "hard_vs_random": ("hard", "random"),
}

FIELDNAMES = [
    "series",
    "game",
    "seed",
    "p0_agent",
    "p1_agent",
    "winner_side",
    "winner_agent",
    "plies",
    "draw",
    "draw_reason",
    "duration_sec",
    "hard_moves",
    "hard_depth_sum",
    "hard_avg_depth",
    "hard_timeout_moves",
    "hard_max_move_sec",
    "hard_over_2s_moves",
]


# =========================================
# PLAYER FACTORY
# =========================================

def create_agent(
    name,
    hard_time_limit=2.0,
    medium_wall_limit=8,
    seed=None,
):
    if name == "random":
        return RandomPlayer(seed=seed)

    if name == "easy":
        return GreedyPlayer(seed=seed)

    if name == "medium":
        return MinimaxPlayer(
            depth=3,
            max_wall_actions=medium_wall_limit,
        )

    if name == "hard":
        return HardPlayer(
            time_limit=hard_time_limit,
        )

    raise ValueError(f"Unknown agent: {name}")


# =========================================
# SIDE ALTERNATION
# =========================================

def assign_sides(
    left,
    right,
    game_index,
):

    if game_index % 2 == 0:
        return left, right

    return right, left


# =========================================
# SINGLE GAME
# =========================================

def play_game(
    p0_name,
    p1_name,
    seed,
    max_plies=300,
    hard_time_limit=2,
    medium_wall_limit=8,
):

    random.seed(seed)

    agents = {
        0: create_agent(
            p0_name,
            hard_time_limit,
            medium_wall_limit,
            seed=seed * 2,
        ),
        1: create_agent(
            p1_name,
            hard_time_limit,
            medium_wall_limit,
            seed=seed * 2 + 1,
        ),
    }

    names = {
        0: p0_name,
        1: p1_name,
    }

    state = initial_state()

    hard_moves = 0
    hard_depth_sum = 0
    hard_timeout_moves = 0
    hard_max_move_sec = 0.0
    hard_over_2s_moves = 0

    start_time = time.perf_counter()

    plies = 0

    for _ in range(max_plies):

        if is_terminal(state):
            break

        player = state.current_player
        agent = agents[player]
        agent_name = names[player]

        move_start = time.perf_counter()

        action = agent.choose_action(state)

        move_time = (
            time.perf_counter() - move_start
        )

        # Validate every AI action.
        if not is_legal_action(state, action):

            raise RuntimeError(
                f"{agent_name} returned illegal action: {action}"
            )

        # Collect Hard AI statistics.
        if agent_name == "hard":

            hard_moves += 1

            hard_depth_sum += getattr(
                agent,
                "last_depth",
                0,
            )

            hard_timeout_moves += int(
                getattr(
                    agent,
                    "last_timed_out",
                    False,
                )
            )

            hard_max_move_sec = max(
                hard_max_move_sec,
                move_time,
            )

            hard_over_2s_moves += int(
                move_time > 2.0
            )

        state = apply_action(
            state,
            action,
        )

        plies += 1

        if is_terminal(state):
            break

    duration = (
        time.perf_counter() - start_time
    )

    winner_side = (
        get_winner(state)
        if is_terminal(state)
        else None
    )

    winner_agent = (
        names[winner_side]
        if winner_side is not None
        else None
    )

    return {
        "p0_agent": p0_name,
        "p1_agent": p1_name,
        "winner_side": winner_side,
        "winner_agent": winner_agent,
        "plies": plies,
        "draw": winner_side is None,
        "draw_reason": (
            "max_plies"
            if winner_side is None
            else ""
        ),
        "duration_sec": round(duration, 4),
        "hard_moves": hard_moves,
        "hard_depth_sum": hard_depth_sum,
        "hard_avg_depth": (
            round(hard_depth_sum / hard_moves, 3)
            if hard_moves
            else ""
        ),
        "hard_timeout_moves": hard_timeout_moves,
        "hard_max_move_sec": round(
            hard_max_move_sec, 4
        ),
        "hard_over_2s_moves": hard_over_2s_moves,
    }


# =========================================
# TOURNAMENT SERIES
# =========================================

def run_series(
    writer,
    series_name,
    left,
    right,
    games,
    seed,
    max_plies,
    hard_time_limit,
    medium_wall_limit,
):

    left_wins = 0
    right_wins = 0
    draws = 0

    hard_moves = 0
    hard_depth_sum = 0
    hard_timeouts = 0
    hard_over_2s = 0

    print(f"\n{'=' * 55}")
    print(f"SERIES: {series_name}")
    print(f"{left} vs {right}")
    print(f"Games: {games}")
    print(f"{'=' * 55}")

    for game_index in range(games):

        p0, p1 = assign_sides(
            left,
            right,
            game_index,
        )

        game_seed = seed + game_index

        result = play_game(
            p0,
            p1,
            game_seed,
            max_plies,
            hard_time_limit,
            medium_wall_limit,
        )

        winner = result["winner_agent"]

        if winner == left:
            left_wins += 1

        elif winner == right:
            right_wins += 1

        else:
            draws += 1

        hard_moves += result["hard_moves"]

        hard_depth_sum += result["hard_depth_sum"]

        hard_timeouts += result["hard_timeout_moves"]

        hard_over_2s += result["hard_over_2s_moves"]

        row = {
            "series": series_name,
            "game": game_index + 1,
            "seed": game_seed,
            **result,
        }

        writer.writerow(row)

        print(
            f"Game {game_index + 1:02d}/{games} | "
            f"P0={p0} | P1={p1} | "
            f"Winner={winner or 'DRAW'} | "
            f"Plies={result['plies']} | "
            f"Time={result['duration_sec']}s"
        )

    total = games

    print(f"\nResults: {left} vs {right}")

    print(
        f"{left} wins: "
        f"{left_wins} ({left_wins / total * 100:.1f}%)"
    )

    print(
        f"{right} wins: "
        f"{right_wins} ({right_wins / total * 100:.1f}%)"
    )

    print(
        f"Draws: {draws} ({draws / total * 100:.1f}%)"
    )

    if hard_moves:

        print(
            f"Hard average depth: "
            f"{hard_depth_sum / hard_moves:.3f}"
        )

        print(
            f"Hard timeout moves: {hard_timeouts}"
        )

        print(
            f"Hard over 2 seconds: {hard_over_2s}"
        )


# =========================================
# MAIN
# =========================================

def main():

    parser = argparse.ArgumentParser(
        description="Quoridor AI Tournament"
    )

    parser.add_argument(
        "--games",
        type=int,
        default=50,
    )

    parser.add_argument(
        "--hard-time-limit",
        type=float,
        default=2,
    )

    parser.add_argument(
        "--max-plies",
        type=int,
        default=300,
    )

    parser.add_argument(
        "--medium-wall-limit",
        type=int,
        default=8,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--series",
        nargs="+",
        choices=list(SERIES),
        default=list(SERIES),
    )

    parser.add_argument(
        "--output",
        default="experiments/results/tournament.csv",
    )

    args = parser.parse_args()

    if args.games < 1:
        parser.error("--games must be positive")

    if args.hard_time_limit <= 0 or args.hard_time_limit > 2:
        parser.error("Hard time limit must be > 0 and <= 2")

    output = Path(args.output)

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output.open(
        "w",
        newline="",
        encoding="utf-8",
        buffering=1,
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDNAMES,
        )

        writer.writeheader()

        for series_index, series_name in enumerate(args.series):

            left, right = SERIES[series_name]

            run_series(
                writer=writer,
                series_name=series_name,
                left=left,
                right=right,
                games=args.games,
                seed=args.seed + series_index * 10000,
                max_plies=args.max_plies,
                hard_time_limit=args.hard_time_limit,
                medium_wall_limit=args.medium_wall_limit,
            )

            file.flush()

    print(f"\nResults saved to: {output}")


if __name__ == "__main__":
    main()
