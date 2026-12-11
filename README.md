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
uv run --locked python benchmark.py --games 100 --output results/baseline-rerun.csv
```

Use the arrow keys in Manual mode. Select an agent and use **Step** for one move
or **Run** for automatic play. **Pause** finishes the current animation and
stops automatic moves. The delay slider controls the time between AI moves,
subject to the time needed to finish the current animation. Turn off
**Animations** for faster playback. Switching agents pauses playback. **New
game** resets the board and score.

The benchmark runs seeds starting at 0 for each registered agent. It prints
mean and median scores and writes per-game records. Give each saved run a new
filename under `results/` to preserve earlier results. The benchmark's default
output is the ignored scratch file `results.csv` in the project root.

## Compare heuristic weights

`heuristic_agent` is the decision-making algorithm. It simulates each legal move
and picks the one with the highest evaluation score. `heuristics.py` defines how
that score is calculated. `evaluate_board` scores the snake formation, snake
disorder, empty cells, and adjacent matching pairs. `evaluate_move` uses the
board before the random spawn and adjusts its score with normalized merge
points and a penalty for moving up. The penalty weights are positive and their
contributions are subtracted.

Human Strategy uses `HUMAN_WEIGHTS`. To compare another set of weights, add an
entry to `CUSTOM_WEIGHTS` in `experiments.py`. Start with a copy of the control
and override the weights you want to study.

```python
"More weight on pairs": {**HUMAN_WEIGHTS, "pairs": 0.16},
```

```sh
uv run --locked python experiments.py ablation --games 100 --start-seed 100 --output results/ablation-tuning.csv
uv run --locked python experiments.py custom --games 100 --start-seed 100 --output results/custom-tuning.csv
```

Ablation runs the control and six variants, each with one component's weight
set to zero. Custom runs every entry in `CUSTOM_WEIGHTS`. Both report mean,
median, and maximum score, plus the percentage of games reaching a tile of
2048 or higher. Each configuration uses the same consecutive seeds, and the
experiment runner requires a fresh output path.

Use seeds 100–199 for tuning with the commands above. Once you settle on
weights, use `--start-seed 1000` and a new output filename to evaluate them on
seeds 1000–1099. Keep that final range held out while choosing weights.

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
| `heuristics.py` | Snake and board features, action features, and Human Strategy weights |
| `benchmark.py` | Headless seeded games, score summaries, and CSV output |
| `experiments.py` | Ablation and custom weight comparisons |
| `test_game.py` | Tests for moves, scoring, seeds, and tile paths |
| `test_heuristics.py` | Tests for feature values, ablations, and move choices |

## Student tasks

Compare heuristic weights, then compare one-step heuristic greedy against
expectimax with the same evaluator.
Enumerate each empty cell with tile probabilities 0.9 and 0.1. Add tests, tune on
separate seeds, and benchmark held-out seeds. Keep a record of actual time and
AI assistance.

References [Original 2048](https://github.com/gabrielecirulli/2048) and
[2048 AI search ideas](https://github.com/nneonneo/2048-ai). The starter code was
generated for this project.
