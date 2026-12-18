# Quoridor — Undo/Redo & Save/Load update

This update is based on the V2 UI in `Quoridor_Review.zip`. It changes only the UI package and adds two test modules. It does not replace AI/game modules, the cleanup patch, or experiment CSVs.

## Install

From the project root, after committing your existing changes:

```sh
unzip -o ~/Downloads/Quoridor_Bonus_Update.zip -d .
python -m pytest -q
python -m quoridor.main
```

## Controls

- **Undo**: restore the previous ply (one pawn move or wall placement). Previous turn-start clock values, ownership, inventory, evaluation and last AI insights are restored. Available after game over if there is move history.
- **Redo**: restore the next recorded ply, including its saved remaining clock time. Undo/Redo pause play for every mode. A new legal move after Resume discards redo history; a new clock timeout also discards it.
- **Resume**: unpause the selected position. An old in-flight AI computation is not forcibly cancelled, but its result is ignored; the clock resumes once the old worker is free.
- **Save**: overwrite one local JSON save slot (`~/.quoridor/save.json`). The match configuration, current position, wall owners, time, result, AI metrics and undo/redo history are stored. Saving does not pause a running match.
- **Load saved match**: main-menu button. Loads the saved match in a paused state, except a completed match stays completed. Time spent outside the match is not charged. Computer players are recreated; their RNG and search caches are not serialized.

The save uses a versioned JSON format, checks wall counts, ownership, geometry, path availability and legal transitions, and writes through a temporary file before atomic replacement. It is a local save, not an anti-cheat or authenticated file format; maximum size is 8 MiB.

## Acceptance checks

1. In Human vs Human, place a cyan wall then an amber wall; undo/redo each and verify ownership, score and inventory.
2. Start 5+2, make a move, undo/redo and wait; the clock must remain frozen until Resume.
3. In Human vs Hard, undo while the computer is thinking; the old result must not change the restored board. Resume only when ready.
4. Save after undo, go to the menu, load, redo and resume.
5. In Computer vs Computer, use Undo/Redo while a search is in flight and then Resume.
6. Save after game over, load and check result and undo/redo.
7. Check missing/corrupt save produces a friendly menu message and does not crash.

## Verification

333 headless tests passed (313 existing + 20 new). Pygame was unavailable in the review environment, so actual rendering and event-loop integration still need local verification.
