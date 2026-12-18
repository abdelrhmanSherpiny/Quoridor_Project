
import csv
import random

from math import inf
from pathlib import Path
from statistics import mean
from time import perf_counter

from quoridor.game.state import initial_state

from quoridor.game.actions import (
    MovePawn,
    PlaceWall,
)

from quoridor.game.engine import (
    apply_action,
    get_legal_actions,
    is_terminal,
)

from quoridor.game.pathfinding import (
    clear_path_cache,
)

from quoridor.ai.evaluation import (
    evaluate_state,
    DEFAULT_WEIGHTS,
)

from quoridor.ai.alpha_beta import (
    alpha_beta,
    ordered_candidates,
    candidate_is_legal,
    new_stats,
)


# ========================================
# CONFIGURATION
# ========================================

POSITION_COUNT = 20
SEARCH_DEPTH = 2
SEED = 42

OUTPUT = Path(
    "experiments/results/pruning.csv"
)


# ========================================
# GENERATE REACHABLE GAME STATES
# ========================================

def generate_positions(count=20, seed=42):

    rng = random.Random(seed)

    state = initial_state()

    positions = []
    seen = set()

    ply = 0

    while len(positions) < count:

        if is_terminal(state) or ply >= 32:

            state = initial_state()
            ply = 0

        if ply % 4 == 0 and state not in seen:

            positions.append(state)
            seen.add(state)

            if len(positions) == count:
                break

        actions = get_legal_actions(state)

        pawn_actions = [
            action
            for action in actions
            if isinstance(action, MovePawn)
        ]

        wall_actions = [
            action
            for action in actions
            if isinstance(action, PlaceWall)
        ]

        # Mix pawn movements and wall placements
        # to obtain diverse board configurations.

        if pawn_actions and rng.random() < 0.55:

            action = rng.choice(pawn_actions)

        elif wall_actions:

            action = rng.choice(wall_actions)

        else:

            action = rng.choice(actions)

        state = apply_action(state, action)

        ply += 1

    return positions


# ========================================
# CONTROLLED MINIMAX BASELINE
# WITHOUT ALPHA-BETA PRUNING
# ========================================

def plain_search(
    state,
    depth,
    perspective,
    stats,
):

    stats["nodes"] += 1

    if is_terminal(state):

        score = evaluate_state(
            state,
            perspective,
            DEFAULT_WEIGHTS,
        )

        return (
            score + depth
            if score > 0
            else score - depth
        )

    if depth == 0:

        return evaluate_state(
            state,
            perspective,
            DEFAULT_WEIGHTS,
        )

    maximizing = (
        state.current_player == perspective
    )

    best = -inf if maximizing else inf

    found = False

    # Same ordering and lazy validation
    # used by Alpha-Beta.

    candidates = ordered_candidates(
        state,
        max_wall_actions=None,
    )

    for action in candidates:

        if not candidate_is_legal(
            state,
            action,
            None,
            stats,
        ):
            continue

        found = True

        child = apply_action(
            state,
            action,
        )

        score = plain_search(
            child,
            depth - 1,
            perspective,
            stats,
        )

        if maximizing:

            best = max(best, score)

        else:

            best = min(best, score)

        # No alpha-beta cutoff.

    if not found:

        return evaluate_state(
            state,
            perspective,
            DEFAULT_WEIGHTS,
        )

    return best


# ========================================
# BENCHMARK ONE POSITION
# ========================================

def benchmark_position(state, index):

    perspective = state.current_player

    # Plain Minimax.
    clear_path_cache()

    plain_stats = new_stats()

    start = perf_counter()

    plain_score = plain_search(
        state,
        SEARCH_DEPTH,
        perspective,
        plain_stats,
    )

    plain_time = perf_counter() - start

    # Alpha-Beta.
    clear_path_cache()

    ab_stats = new_stats()

    start = perf_counter()

    ab_score = alpha_beta(
        state,
        depth=SEARCH_DEPTH,
        perspective=perspective,
        weights=DEFAULT_WEIGHTS,
        max_wall_actions=None,
        stats=ab_stats,
    )

    ab_time = perf_counter() - start

    # Both searches must produce the same value.
    assert plain_score == ab_score, (
        f"Score mismatch at position {index}"
    )

    plain_nodes = plain_stats["nodes"]
    ab_nodes = ab_stats["nodes"]

    reduction = (
        1 - ab_nodes / plain_nodes
    ) * 100

    return {
        "position": index,
        "depth": SEARCH_DEPTH,
        "player": perspective,
        "walls_on_board": len(state.walls),
        "minimax_nodes": plain_nodes,
        "alpha_beta_nodes": ab_nodes,
        "node_reduction_pct": reduction,
        "minimax_time_sec": plain_time,
        "alpha_beta_time_sec": ab_time,
        "speedup": plain_time / ab_time,
        "cutoffs": ab_stats["cutoffs"],
        "minimax_score": plain_score,
        "alpha_beta_score": ab_score,
        "scores_match": plain_score == ab_score,
    }


# ========================================
# RUN EXPERIMENT
# ========================================

def main():

    positions = generate_positions(
        POSITION_COUNT,
        SEED,
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    results = []

    print(f"Positions: {len(positions)}")
    print(f"Depth: {SEARCH_DEPTH}")

    with OUTPUT.open(
        "w",
        newline="",
        encoding="utf-8",
        buffering=1,
    ) as file:

        writer = None

        for index, state in enumerate(
            positions,
            start=1,
        ):

            result = benchmark_position(
                state,
                index,
            )

            results.append(result)

            if writer is None:

                writer = csv.DictWriter(
                    file,
                    fieldnames=result.keys(),
                )

                writer.writeheader()

            writer.writerow(result)

            print(
                f"Position {index:02d} | "
                f"Minimax: {result['minimax_nodes']} | "
                f"Alpha-Beta: {result['alpha_beta_nodes']} | "
                f"Reduction: "
                f"{result['node_reduction_pct']:.2f}%"
            )

    avg_plain_nodes = mean(
        r["minimax_nodes"]
        for r in results
    )

    avg_ab_nodes = mean(
        r["alpha_beta_nodes"]
        for r in results
    )

    avg_plain_time = mean(
        r["minimax_time_sec"]
        for r in results
    )

    avg_ab_time = mean(
        r["alpha_beta_time_sec"]
        for r in results
    )

    overall_reduction = (
        1 - avg_ab_nodes / avg_plain_nodes
    ) * 100

    print("\n" + "=" * 55)
    print("FINAL PRUNING RESULTS")
    print("=" * 55)

    print(
        f"Positions tested: {len(results)}"
    )

    print(
        f"Average Minimax nodes: "
        f"{avg_plain_nodes:.2f}"
    )

    print(
        f"Average Alpha-Beta nodes: "
        f"{avg_ab_nodes:.2f}"
    )

    print(
        f"Overall node reduction: "
        f"{overall_reduction:.2f}%"
    )

    print(
        f"Average Minimax time: "
        f"{avg_plain_time:.6f}s"
    )

    print(
        f"Average Alpha-Beta time: "
        f"{avg_ab_time:.6f}s"
    )

    print(
        f"Overall speedup: "
        f"{avg_plain_time / avg_ab_time:.2f}x"
    )

    print("All scores matched: True")

    print(f"Results saved to: {OUTPUT}")


if __name__ == "__main__":
    main()
