# Quoridor | Modern Strategy

A desktop implementation of the two-player strategy game Quoridor, featuring classical adversarial search, a responsive graphical interface, and reproducible AI experiments.

**CSE472s — Artificial Intelligence · Fall 2026 · Ain Shams University**

[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Pygame CE](https://img.shields.io/badge/Pygame%20CE-2.5.8-16834B)](https://pyga.me/) ![Board](https://img.shields.io/badge/Board-9%C3%979-334155) ![Experiments](https://img.shields.io/badge/Tournament-200%20games-16834B)

## Overview

Each player starts with a pawn and ten walls. The objective is to reach any square on the opposite baseline before the opponent. On each turn, a player either moves their pawn or places a wall to redirect the opponent. Every wall placement must preserve a path to the goal for both players.

The game combines a rule-based engine, three difficulty levels, and a modern dark interface. It also supports computer-versus-computer matches for observing the AI strategies.

## Screenshots and demo

### Main Menu
![Main menu with mode, difficulty and time controls](assets/screenshots/main-menu.png) 

### Human vs Computer
![Human versus Hard AI with colored walls and search insights](assets/screenshots/gameplay.png) 

### Computer vs Computer
![Computer versus Computer spectator mode](assets/screenshots/spectator.png) 

**Demo video:** Pending — replace this line with a public or accessible link to the 3–5 minute demonstration before submission.

## Features

- **Three match modes:** Human vs Human, Human vs Computer, and Computer vs Computer with independently selected difficulty levels.
- **Complete two-player rules:** orthogonal movement, pawn jumps, conditional diagonal jumps, wall overlap and crossing checks, and mandatory path preservation.
- **Direct mouse controls:** click a legal destination or a wall groove; orientation is inferred from the pointer position. Legal moves and wall previews provide visual feedback.
- **Responsive interface:** resizable window, fullscreen mode, color-coded pawns and wall ownership, remaining wall inventory, and live position evaluation for both sides.
- **Optional chess clocks:** countdown, increment, and victory on opponent timeout.
- **AI insights:** completed depth, explored nodes, search score and elapsed time when available from the selected strategy.
- **Undo/redo and save/load:** navigate match history, pause and resume, and persist the match locally.

## Installation

The project was developed using Python 3.14 and Pygame Community Edition. Run the following commands from the repository root. A graphical desktop is needed to play the game.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the virtual environment with `.venv\Scripts\Activate.ps1` instead. If using an existing Conda environment, activate it and install the requirements without creating another environment.

Dependencies are pinned in [`requirements.txt`](requirements.txt): `pygame-ce==2.5.8` and `pytest==9.2.0`.

## Run the game

```bash
python -m quoridor.main
```

Choose a match mode, select the difficulty of each computer-controlled player, select a time control, and click **Start Match**.

### Game controls

| Control | Action |
| --- | --- |
| Click a highlighted cell | Move the current human pawn |
| Hover over a wall groove | Preview horizontal or vertical placement |
| Click a legal wall preview | Place the wall |
| Undo / Redo | Navigate one ply at a time; pause the match |
| Resume | Continue from the selected history position |
| Save | Save the current match and history |
| Load saved match | Restore a match from the main menu |
| Restart / Play again | Start a new match with the same configuration |
| Main menu | Return to match configuration |
| Fullscreen / Windowed | Toggle display mode |
| Drag the window edges | Resize the interface |

Player 1 (cyan) begins at the bottom of the displayed board and Player 2 (amber) at the top. The engine's coordinate system is unchanged; the display maps logical coordinates to the player's viewpoint. No keyboard mode-switching is required.

### Time controls

| Preset | Initial time per player | Increment per completed move |
| --- | ---: | ---: |
| Unlimited | None | None |
| 3+0 | 3 min | 0 s |
| 5+0 | 5 min | 0 s |
| 10+0 | 10 min | 0 s |
| 15+0 | 15 min | 0 s |
| 5+2 | 5 min | 2 s |

Only the active player's clock counts down. The match clock is independent of the Hard AI's two-second search budget.

## AI difficulty levels

| Level | Algorithm | Search configuration |
| --- | --- | --- |
| Easy | Greedy shortest-path strategy | Chooses a legal pawn move that minimizes remaining path length |
| Medium | Fixed-depth Minimax | Depth 3; all legal pawn moves and up to 8 ranked legal wall candidates per node |
| Hard | Minimax with alpha-beta pruning and iterative deepening | Full-width legal search, move ordering, 2-second budget and legal fallback |
| Random (benchmark only) | Uniform random legal action | Samples the complete legal action list |

**Medium search assumption:** Medium uses selective wall generation to keep a depth-three search responsive. It does not perform exhaustive full-width minimax by default. The `MinimaxPlayer` also supports full-width search with `max_wall_actions=None`. The reported tournament uses the eight-wall configuration. Acceptance of the selective configuration should be confirmed with the course staff.

Hard searches increasingly deep trees, retaining the action from the most recent completed iteration. It checks an internal deadline with a safety margin and returns a legal fallback if needed. The observed time-limit compliance is empirical, not a hard real-time operating-system guarantee.

### Evaluation function

For a non-terminal legal state, the evaluation from player `p`'s perspective is:

```text
E(s, p) = 100 * (d_opponent - d_player)
        +  10 * (w_player - w_opponent)
```

Here `d` is the shortest path length in the wall-constrained board graph (ignoring pawn occupancy), and `w` is the number of walls remaining. A positive value favors the evaluated player. Goal-reaching terminal states receive +100,000 or -100,000, with a depth adjustment inside the search to favor earlier wins and delayed losses. The GUI displays positional evaluations rather than cumulative match wins.

The distance term prioritizes progress; the wall term rewards conserving a limited strategic resource. In the weight-sensitivity test, changing the distance/wall weights from 100/10 to 10/20 changes the chosen action from placing a wall to moving the pawn. See [`tests/test_minimax.py`](tests/test_minimax.py).

### Performance optimizations

- **Bitboard BFS:** 81 board cells are represented as bits in an integer. Directional masks prevent traversal through walls and across board boundaries.
- **Reverse multi-source BFS:** distance layers are computed from the complete goal row, allowing reuse across different pawn positions.
- **Bounded LRU caches:** reuse movement masks and distance layers for repeated wall layouts.
- **Move ordering:** prioritizes promising pawn moves and wall candidates to improve alpha-beta cutoffs.
- **Lazy wall validation:** defers legality checks until a candidate is actually visited, without dropping legal actions in full-width search.
- **Background AI worker:** keeps rendering and input handling separate from search. Old search results are discarded when a match is restarted or its history is changed.

## Architecture

```mermaid
flowchart TD
    UI[Presentation: menu, board, input, viewport] --> SESSION[Match session: clock, history, persistence]
    SESSION --> ENGINE[Game engine: state, actions, rules]
    SESSION --> AI[AI factory and strategies]
    AI --> SEARCH[Minimax / Alpha-beta / Iterative deepening]
    SEARCH --> EVAL[Evaluation function]
    SEARCH --> ENGINE
    EVAL --> BFS[Bitboard BFS and bounded caches]
    ENGINE --> BFS
    EXP[Headless tournaments and benchmarks] --> AI
    EXP --> ENGINE
```

```text
quoridor/
  game/       Immutable state, actions, rules, engine, pathfinding
  ai/         Player strategies, evaluation, minimax, alpha-beta, iterative deepening
  ui/         Menu, board, input, viewport, clock, session, history, persistence
  main.py     Application entry point
experiments/  Headless tournaments and performance benchmarks
  results/    Raw CSV experiment outputs
tests/        Unit and UI integration tests
assets/      Project assets and screenshots
```

## Experimental results

The final tournament contains 200 games, with 50 per matchup and 25 games on each side. Easy is the Greedy strategy, so the Easy–Hard series also evaluates the Hard–Greedy strength target.

| Matchup | Games | Winner | Wins | Losses | Draws | Win rate |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Easy vs Medium | 50 | Medium | 50 | 0 | 0 | 100% |
| Easy vs Hard | 50 | Hard | 50 | 0 | 0 | 100% |
| Medium vs Hard | 50 | Hard | 50 | 0 | 0 | 100% |
| Hard vs Random | 50 | Hard | 50 | 0 | 0 | 100% |

Both required strength targets were met in these experiments: at least 90% against Random and at least 70% against Greedy.

### Iterative deepening and deadline compliance

| Opponent | Hard moves | Average completed depth | Maximum recorded move time | Over 2 s |
| --- | ---: | ---: | ---: | ---: |
| Greedy | 573 | 3.520 | 1.9583 s | 0 |
| Medium | 1,569 | 8.432 | 1.9554 s | 0 |
| Random | 625 | 4.186 | 1.9508 s | 0 |
| **All Hard games** | **2,767** | **6.456** | **1.9583 s** | **0** |

The overall average is weighted by the number of Hard moves, using the recorded depth sums. A search timeout means that the current iteration is interrupted; it is not a violation of the external two-second limit.

### Alpha-beta pruning

A controlled full-width comparison at depth 2 used 20 distinct reachable board positions, identical evaluation, candidate ordering and lazy validation, with caches cleared before each search.

| Metric | Plain Minimax | Alpha-beta |
| --- | ---: | ---: |
| Average nodes | 10,706.20 | 529.00 |
| Average elapsed time | 0.655188 s | 0.077546 s |
| Evaluation agreement | 20/20 | 20/20 |

**Node reduction: 95.06%. Search speedup: 8.45×.**

### Pathfinding comparison

In the development benchmark of 100 distance queries, the tested Bitboard BFS implementation took 3.254 ms with cold-cache measurements versus 16.091 ms for the tested A* implementation (4.94× faster). All returned distances matched. These figures are implementation- and hardware-specific.

<!-- BEGIN GENERATED EXPERIMENT FIGURES -->
### Experiment visualizations

Generated directly from the final CSV results using Pandas, NumPy and Matplotlib. Pilot and smoke-test data are excluded.


![Tournament win rates across four matchups](assets/statistics/01_win_rates.png)

![Hard AI weighted search depth by opponent](assets/statistics/03_search_depth.png)

![Average minimax and alpha-beta node counts](assets/statistics/06_pruning_average_nodes.png)

![Average minimax and alpha-beta search times](assets/statistics/07_pruning_average_time.png)

<details>
<summary>Additional statistical plots: match length, deadline compliance and per-position pruning</summary>
### Match Length Distribution
![Game length distribution](assets/statistics/02_match_length.png)

![Hard AI maximum move time per game](assets/statistics/04_deadline_compliance.png)

![Nodes searched on each pruning position](assets/statistics/05_pruning_by_position.png)

</details>

[Statistical summary](experiments/results/statistics/statistics_summary.md) · [Matchup CSV](experiments/results/statistics/matchup_summary.csv) · [Hard CSV](experiments/results/statistics/hard_summary.csv) · [Pruning CSV](experiments/results/statistics/pruning_summary.csv)

### Key Findings

- Hard AI won 100% of games against Random, Greedy, and Medium in the recorded tournament.
- Medium AI won 100% of games against Easy.
- Across 2,767 Hard AI moves, no recorded move exceeded the 2.0-second deadline.
- The move-weighted average completed search depth of Hard AI was 6.456 plies.
- Alpha-beta pruning reduced the average number of explored nodes from 10,706.2 to 529.0.
- This corresponds to a 95.06% reduction in search work and an 8.45× speedup in execution time.


Regenerate the figures and tables without rerunning any AI games:

```bash
python -m pip install -r requirements-analysis.txt
python -m experiments.analyze_results --update-readme
```

<!-- END GENERATED EXPERIMENT FIGURES -->

### Reproduce the experiments

From the repository root:

```bash
python -m experiments.pathfinding_benchmark
python -m experiments.pruning_benchmark
```

To repeat the four tournament series, write new results to a separate directory so the submitted data is not overwritten:

```bash
for series in easy_vs_medium easy_vs_hard medium_vs_hard hard_vs_random; do
    python -m experiments.tournament \
        --series "$series" \
        --games 50 \
        --seed 42 \
        --hard-time-limit 2.0 \
        --medium-wall-limit 8 \
        --max-plies 300 \
        --output "experiments/reproduced/${series}.csv"
done
```

The pruning benchmark writes `experiments/results/pruning.csv`; preserve a copy of the submitted file before rerunning it. Avoid competing CPU-heavy workloads when measuring elapsed time or time-limited AI strength.

Raw final results: [Easy–Medium](experiments/results/easy_vs_medium.csv) · [Easy–Hard](experiments/results/easy_vs_hard.csv) · [Medium–Hard](experiments/results/medium_vs_hard.csv) · [Hard–Random](experiments/results/hard_vs_random.csv) · [Pruning](experiments/results/pruning.csv).

### Experimental limitations

- Several deterministic matchups repeat similar trajectories, so 50 games do not necessarily represent 50 statistically independent outcomes.
- The pruning sample contains Player 1-to-move positions; broader sampling would strengthen the evaluation.
- The 300-ply experiment cap would classify unfinished matches as draws; none reached that cap in the final tournament.
- Actual Hard search depth and timing depend on hardware and system load, and seeded randomness does not make wall-clock-limited search fully deterministic.
- The 100% win rates describe the tested opponents and configuration, not optimal play or a guarantee against human or other AI opponents.

## Save, load and history

The application stores one versioned JSON save slot at `~/.quoridor/save.json`. Saving preserves the match configuration, board, wall ownership, clocks, turn, result, AI insights and undo/redo history. Loading an unfinished match pauses it until **Resume** is selected. Time spent outside the game is not charged.

Undo and redo restore snapshots; making a new move from an earlier position discards the redo branch. The save file uses validation and atomic replacement. Computer agents are recreated on load, so their internal random-generator state and search caches are not serialized.

## Testing

```bash
python -m pytest -q
```

The test suite covers movement, jumps, wall legality, pathfinding, evaluation, search equivalence, deadline handling, coordinate mapping, match clocks, history and persistence. For a headless Linux environment with Pygame installed, use `SDL_VIDEODRIVER=dummy python -m pytest -q` if needed. Actual GUI usability should also be checked in a desktop session.

## References

- CSE472s, *Quoridor with Classical AI — Fall 2026 Term Project*, course specification, Sections 2–5.
- [Pygame Community Edition documentation](https://pyga.me/docs/)
- [Python standard library documentation](https://docs.python.org/3/)

