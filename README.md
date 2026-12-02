# Deterministic Maze Seed

**Share a seed, not a saved level.** Generate a small uniquely solvable maze, pin its exact bytes semantically, and reproduce it offline. Python 3.10+ standard library, no analytics, ad tracking or network.

```sh
python maze.py start-fresh --rows 7 --cols 9
python maze.py start-fresh --rows 7 --cols 9 --include-solution
python -m unittest -v
```

The second command reproduces [example.json](example.json) and its 14-move shortest solution. The default report omits moves, includes length, and gives the puzzle contract needed by a separate replay checker. This is an original deterministic implementation of standard graph techniques, not a game security or difficulty-rating claim.

## Stable v1 contract
- Seed: 1–80 ASCII characters, alphanumeric first with optional dot/underscore/hyphen. Dimensions each odd from 5 through 61 including the outer walls.
- Generation: iterative depth-first spanning tree over interior odd-grid cells. Candidates appear up/down/left/right. Pick with rejection from the first 64 bits of SHA-256 of ASCII domain `maze-dfs/v1`, NUL, seed, NUL and an eight-byte big-endian counter starting at zero; every accepted or rejected draw advances the counter. It doesn't use the host random generator.
- Coordinates are zero-based row, column. Walls are `#`, traversable squares `.`. Start `[1,1]`, goal `[rows-2,cols-2]`. A carved connector joins each newly visited cell; the product is a connected acyclic walkable graph, hence one simple route. A breadth-first reference search reports shortest moves.
- Hash: SHA-256 over ASCII `puzzle-grid/v1` plus one NUL byte and compact sorted-key ASCII JSON of exactly `grid`, `start` and `goal`. This pins the puzzle, not the player, edits or completion. Seeds aren't secrets; regenerate exactly or preserve the version with the puzzle.

Tests cross-check connectivity and V−1 undirected edges with an independent flood oracle across 60 fixed-seed samples. Generic [shortest path algorithms](https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html) are adjacent building blocks; that package isn't used or benchmarked. No competition or performance claims.

`generate(seed, rows, cols)`, `fingerprint(puzzle)` and `shortest_moves(puzzle)` are callable locally; use the last on a generated puzzle. Invalid CLI seed/dimensions exits 2. MIT · walker512. Independent project, no gambling, promises of rewards or ad partners.
