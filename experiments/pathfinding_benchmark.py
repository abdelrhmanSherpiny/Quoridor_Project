
import random

from heapq import heappush, heappop
from time import perf_counter

from quoridor.game.state import (
    BOARD_SIZE,
    initial_state,
)

from quoridor.game.rules import (
    DIRECTIONS,
    is_inside_board,
    is_edge_blocked,
)

from quoridor.game.engine import (
    get_legal_actions,
    apply_action,
    is_terminal,
)

from quoridor.game.pathfinding import (
    shortest_path_length,
    clear_path_cache,
)


def astar_distance(state, player):

    start = state.positions[player]

    goal = BOARD_SIZE - 1 if player == 0 else 0

    def heuristic(position):
        return abs(position[0] - goal)

    queue = [(heuristic(start), 0, start)]

    costs = {start: 0}

    while queue:

        _, distance, current = heappop(queue)

        if distance != costs[current]:
            continue

        if current[0] == goal:
            return distance

        for dr, dc in DIRECTIONS:

            neighbor = (
                current[0] + dr,
                current[1] + dc,
            )

            if not is_inside_board(neighbor):
                continue

            if is_edge_blocked(state, current, neighbor):
                continue

            new_cost = distance + 1

            if new_cost < costs.get(neighbor, float("inf")):

                costs[neighbor] = new_cost

                heappush(
                    queue,
                    (
                        new_cost + heuristic(neighbor),
                        new_cost,
                        neighbor,
                    ),
                )

    return None


def generate_positions(count=50):

    rng = random.Random(42)

    state = initial_state()

    positions = []

    while len(positions) < count:

        if is_terminal(state):
            state = initial_state()

        positions.append(state)

        action = rng.choice(get_legal_actions(state))

        state = apply_action(state, action)

    return positions


def benchmark():

    states = generate_positions(50)

    bfs_time = 0
    astar_time = 0

    for state in states:

        clear_path_cache()

        start = perf_counter()

        bfs_results = [
            shortest_path_length(state, p)
            for p in (0, 1)
        ]

        bfs_time += perf_counter() - start

        start = perf_counter()

        astar_results = [
            astar_distance(state, p)
            for p in (0, 1)
        ]

        astar_time += perf_counter() - start

        assert bfs_results == astar_results

    print("Correctness: All 100 distances matched")

    print(f"Bitboard BFS: {bfs_time:.6f}s")
    print(f"A* Search:    {astar_time:.6f}s")

    print(
        f"BFS speedup over A*: "
        f"{astar_time / bfs_time:.2f}x"
    )

    clear_path_cache()

    # Populate the cache.
    for state in states:
        for p in (0, 1):
            shortest_path_length(state, p)

    start = perf_counter()

    for state in states:
        for p in (0, 1):
            shortest_path_length(state, p)

    print(
        f"Cached BFS: "
        f"{perf_counter() - start:.6f}s"
    )


if __name__ == "__main__":
    benchmark()
