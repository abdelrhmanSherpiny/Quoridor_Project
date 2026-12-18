# Report-ready figure guide

Use the SVGs for vector-capable layouts or the 240 DPI PNGs in Word. All files are under `assets/statistics/`. These are plots of the measured results, not illustrations.

| File stem | Suggested caption |
|---|---|
| `01_win_rates` | Final tournament outcomes across 200 games (50 per matchup, balanced sides). The dashed marks denote the required Hard–Greedy and Hard–Random targets. |
| `02_match_length` | Distribution of individual player turns (plies) per match. Each point represents one game; boxes show the interquartile range and median. |
| `03_search_depth` | Hard AI completed search depth by opponent. Bars are move-weighted averages and points are per-game means; the dashed line denotes the overall weighted average. |
| `04_deadline_compliance` | Maximum Hard move time recorded in each game. All 2,767 recorded Hard moves were within the two-second budget. The plotted points are per-game maxima, not individual move durations. |
| `05_pruning_by_position` | Nodes visited by full-width Minimax and alpha-beta across 20 reachable positions at depth 2. Both searches returned identical scores in all tested positions. |
| `06_pruning_average_nodes` | Mean searched nodes fell from 10,706.20 to 529.00, a 95.06% aggregate reduction. |
| `07_pruning_average_time` | Mean search time decreased from 655.19 ms to 77.55 ms, corresponding to an 8.45× speedup. |

## Suggested results discussion

The final tournament comprised 200 games with alternating sides, including 50 games for each of four matchups. Medium won all 50 games against Easy (Greedy); Hard won all 150 games against Greedy, Medium and Random. These observed win rates exceeded both strength targets. The longest games occurred in the Hard–Medium series (mean 62.26 plies, compared with 22.42 against Greedy and 24.50 against Random). The Hard agent completed an average depth of 6.456 plies over 2,767 moves, weighted by the number of moves rather than by the number of games. Mean depth was highest against Medium (8.432), consistent with the hypothesis that longer games and declining wall inventories can reduce the branching factor; that mechanism was not measured directly. The maximum recorded move time was 1.9583 seconds, with no observed deadline violations. The 2,717 interrupted-search moves reflect iterative deepening's deadline mechanism, not time-limit violations.

The controlled pruning experiment at depth 2 found an aggregate node reduction of 95.06% and an 8.45× reduction in elapsed time expressed as a speedup ratio. Minimax and alpha-beta returned matching scores at all 20 positions, supporting the correctness of pruning under the tested conditions. Both searches used full-width candidate generation, the same evaluation and move ordering, and lazy wall validation. This experiment's depth is distinct from the Medium level's fixed depth of 3 and its selective eight-wall candidate configuration.

The repeated lengths in several matchups and deterministic search policies limit statistical independence. No inferential significance or universal playing-strength claim is justified from these results. The pruning sample was also limited to player index 0 to move. All timing observations are hardware- and workload-specific. The separate pathfinding development benchmark was recorded in console output rather than the tournament CSVs, so it is not included in the generated charts.

## Recommended selection for a 6–10 page report

Include `01_win_rates`, `03_search_depth`, and `05_pruning_by_position` or `06_pruning_average_nodes`. Present the other quantitative results in a compact table to preserve space for the architecture, algorithm explanations, evaluation function, and actual gameplay screenshots. Add the remaining figures if the page budget permits.
