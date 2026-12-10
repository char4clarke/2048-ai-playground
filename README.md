# 2048 AI Playground

Play 2048 manually, watch starter agents, or benchmark your own strategies. The
project uses Python 3.12 and the standard library. Tkinter is only required for
the GUI.

## Set up with uv

With uv installed, run this from the project directory to set up the environment
for tests and headless benchmarks.

```sh
uv sync --locked
```

On macOS, if you're using Homebrew for the GUI, install its Python 3.12 and
matching Tkinter package. Point uv at the Homebrew interpreter so it can load
that package. [Homebrew Tkinter formula](https://formulae.brew.sh/formula/python-tk%403.12)

```sh
brew install uv python@3.12 python-tk@3.12
uv sync --locked --python "$(brew --prefix python@3.12)/bin/python3.12"
```

## Play, test, and benchmark

```sh
uv run --locked python play.py
uv run --locked python -m unittest -v
uv run --locked python benchmark.py --games 20
```

Use the arrow keys in Manual mode. Select an agent and use **Step** for one move
or **Run** for automatic play. **Pause** finishes the current animation and
stops automatic moves. The delay slider controls the time between AI moves,
subject to the time needed to finish the current animation. Turn off
**Animations** for faster playback. Switching agents pauses playback. **New
game** resets the board and score.

The benchmark runs the same sequence of seeds for each registered agent. It
prints score summaries and writes per-game records to `results.csv`. The default
file is ignored by Git. To keep a run for comparison, give it a descriptive
name with `--output baseline-20-games.csv`.

## Add a custom agent

Add a function in `agents.py` that accepts the immutable board (a tuple of rows
with zero for an empty cell) and returns a legal direction. You can use
`legal_moves(board)` to list legal directions and `move(board, direction)` to
evaluate a move before any random tile spawn. Add your function to the
`AGENTS` dictionary with a display name. Both the GUI and benchmark pick up the
entry automatically.

## Source files

| File | Responsibility |
| --- | --- |
| `game.py` | Rules, scoring, seeded tile spawns, and optional tile paths for rendering |
| `play.py` | Tkinter Canvas, keyboard controls, and AI playback |
| `agents.py` | Starter agents and the registry for custom agents |
| `benchmark.py` | Headless seeded games, score summaries, and CSV output |
| `test_game.py` | Tests for moves, scoring, seeds, and tile paths |

## Student tasks

Implement a heuristic using empty cells, corner placement, and monotonicity.
Compare one-step heuristic greedy against expectimax with the same evaluator.
Enumerate each empty cell with tile probabilities 0.9 and 0.1. Add tests, tune on
separate seeds, and benchmark held-out seeds. Keep a record of actual time and
AI assistance.

References [Original 2048](https://github.com/gabrielecirulli/2048) and
[2048 AI search ideas](https://github.com/nneonneo/2048-ai). The starter code was
generated for this project.
