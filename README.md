# 2048 AI Playground

Play 2048, watch AI agents, and compare strategies on matched random seeds. The
project uses Python 3.12 and the standard library. Tkinter is required for the GUI.

![2048 AI Playground demo](docs/demo.png)

## Setup and play

Install uv and run these commands from the repository root.

```sh
uv sync --locked
uv run --locked python play.py
uv run --locked python -m unittest -v
```

On macOS with Homebrew, install Tkinter for Homebrew's Python and point uv at
that interpreter. [Homebrew Tkinter formula](https://formulae.brew.sh/formula/python-tk%403.12)

```sh
brew install uv python@3.12 python-tk@3.12
uv sync --locked --python "$(brew --prefix python@3.12)/bin/python3.12"
```

Use arrow keys in **Manual** mode. Select an agent and click **Step** or **Run**.
Use **Pause**, **New game**, the delay slider, and the **Animations** checkbox to
control playback. Search runs on the Tkinter thread, so depth 3 and adaptive
agents can make controls wait for the current decision.

## Agents

| Agent | Strategy |
| --- | --- |
| Random | Chooses uniformly among legal directions |
| Simple Corner | Prefers left, down, right, then up |
| Greedy | Maximizes immediate merge points |
| Smart Corner | Ranks moves using corner safety, tile placement, and secondary rules |
| Human Strategy | Scores each immediate move with the original snake-based weights |
| Tuned Heuristic | Uses the validated weights with the same one-move algorithm |
| Expectimax Depth 2 | Searches two moves under the tuned objective |
| Expectimax Depth 3 | Searches three moves under the tuned objective |
| Expert Expectimax Depth 2 | Searches two moves with Robert Xiao’s rank-based board evaluator |
| Adaptive Expectimax | Chooses depth 2 or 3 under the tuned objective |
| Adaptive Expert Expectimax | Uses the same adaptive rule with the expert evaluator |

## Modify or add an agent

Start in `agents.py`. Add a function that takes an immutable board and returns
a legal direction from `game.legal_moves(board)`. Register it by name in
`AGENTS` so the GUI and `benchmark.py --agents` can find it.

`heuristics.py` contains `HUMAN_WEIGHTS`, `TUNED_WEIGHTS`, and both evaluators.
Try different weights by adding a copy with overrides to `CUSTOM_WEIGHTS` in
`experiments.py`, for example `{**HUMAN_WEIGHTS, "pairs": 0.16}`.

`expectimax_agent(board, weights, depth=2)` counts player moves. It maximizes
over legal moves and averages each intervening spawn over empty positions
with 90% twos and 10% fours. Depth 1 matches Tuned Heuristic with the tuned
weights. Tuned search evaluates the final board and accumulates action
rewards. Expert search uses board scores alone and gives terminal boards a
value of zero. See `expectimax.py` for evaluator, action reward, and terminal
score options. Adaptive agents use depth 3 at four or fewer empty cells and
depth 2 otherwise. Set `empty_threshold` on the adaptive wrapper to experiment
with a different threshold.

## Run experiments

```sh
uv run --locked python benchmark.py --agents Random "Tuned Heuristic" --games 5 --start-seed 2000 --output results/baseline/selected.csv
uv run --locked python experiments.py ablation --games 5 --start-seed 100 --output results/heuristics/ablation-demo.csv
uv run --locked python experiments.py custom --agents "Original Human" "No Shape" --games 5 --output results/heuristics/custom-demo.csv
uv run --locked python experiments.py search --depths 1 2 --games 5 --output results/search/search-demo.csv
uv run --locked python experiments.py expert --agents "Expert Expectimax Depth 2" --games 5 --output results/expert/expert-demo.csv
```

Use a fresh output filename. Every configuration gets the same consecutive
seeds. The standard benchmark defaults to the six baseline agents and
tuned depth 2. Search experiments default to depths 1 and 2 plus the tuned
control. Request depth 3 explicitly with `--depths 3` or
`--agents "Expectimax Depth 3"`. Expert mode runs all three expert/adaptive
configurations unless you select specific names with `--agents`.

## Repository guide

- `game.py` contains the rules and seeded engine. `play.py` runs the GUI.
- `agents.py`, `heuristics.py`, and `expectimax.py` contain the AI strategies,
  evaluation functions, and shared search.
- `benchmark.py` runs seeded games and writes CSVs. `experiments.py` defines the comparisons.
- `tests/` contains standard-library unittest tests.
- `results/` groups the historical CSVs by purpose. The [experiment log](docs/experiments.md)
  records seeds, configurations, and the available provenance.

References [Gabriele Cirulli’s original 2048](https://github.com/gabrielecirulli/2048)
and [Robert Xiao’s 2048-ai](https://github.com/nneonneo/2048-ai). The expert
evaluator retains the upstream [MIT notice](LICENSE-2048-ai).

## Final independent benchmark

The completed independent evaluation includes 825 comprehensive games and
4,000 fast-agent games. The optional expert follow-up was skipped because
the remaining time budget was too short. [Final findings and figures](results/final/independent/findings.md)
· [Comprehensive CSV](results/final/independent/comprehensive.csv)
· [Fast-agent CSV](results/final/independent/fast.csv)

Regenerate the tables and figures from the saved CSVs:

```sh
uv run --locked --with matplotlib==3.11.2 python run_final.py --analysis-only
```

The [unattended run instructions](docs/experiments.md#independent-unattended-evaluation)
cover the macOS launch command, progress log, and resumption. Matplotlib is
installed only in the optional uv environment used for analysis.
