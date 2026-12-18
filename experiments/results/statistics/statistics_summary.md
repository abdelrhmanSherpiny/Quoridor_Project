# Statistical summary — final experiments

Source: four final 50-game tournament CSVs and pruning.csv. Pilot and smoke-test data excluded.

| Matchup | Focal AI wins | Losses | Draws | Mean plies | Median plies | SD plies | Min–max plies |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy vs Medium | 50/50 | 0 | 0 | 19.38 | 14.5 | 7.09 | 14–31 |
| Hard vs Greedy | 50/50 | 0 | 0 | 22.42 | 17.5 | 10.00 | 14–39 |
| Hard vs Medium | 50/50 | 0 | 0 | 62.26 | 62.5 | 2.43 | 49–64 |
| Hard vs Random | 50/50 | 0 | 0 | 24.50 | 20.0 | 9.39 | 14–42 |

| Hard opponent | Moves | Move-weighted mean depth | Max recorded move (s) | Over 2s |
|---|---:|---:|---:|---:|
| Greedy | 573 | 3.520 | 1.9583 | 0 |
| Medium | 1,569 | 8.432 | 1.9554 | 0 |
| Random | 625 | 4.186 | 1.9508 | 0 |
| Overall | 2,767 | 6.456 | 1.9583 | 0 |

Pruning: 20 positions at depth 2; average nodes 10,706.20 → 529.00; aggregate node reduction 95.06%; mean search times 0.655188 s → 0.077546 s; speedup 8.45×; 20/20 matching scores.

## Interpretation and limitations

- Win rates include all games; capped draws, if present, remain in the denominator. Side-specific counts are in matchup_summary.csv.
- Hard depth is weighted by the number of Hard moves, not by game or series. The deadline chart uses per-game maxima, because per-move times are not logged.
- Pruning reduction is computed from total nodes (equivalent to the ratio of mean nodes), and speedup from total times; these are not the arithmetic means of per-position ratios.
- Repeated game lengths and deterministic strategies limit independence. No inferential tests, confidence intervals or claims of universal strength are made.
- All recorded pruning positions have player index 0 to move in the submitted dataset; this limits generalization.
- Pathfinding timing was a separate console-only development benchmark and is not included in these CSV-derived figures. The README records it separately.
