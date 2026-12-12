# Experiment log

Seeds are inclusive. All configurations in a run get the same seeds. Paths
below are relative to the repository's `results/` directory. Historical CSV
filenames and contents are preserved, including the original `Tuned` label
in the baseline data.

| CSV | Purpose | Seeds | Games per configuration | Configurations |
| --- | --- | --- | ---: | --- |
| `baseline/results.csv` | Initial agent comparison | 0–99 | 100 | Random, Simple Corner, Smart Corner, Greedy, Human Strategy |
| `baseline/tuned-baseline.csv` | Baseline rerun with the validated heuristic | 0–99 | 100 | Same five agents plus Tuned |
| `heuristics/ablation-tuning.csv` | Exploratory single-feature ablations | 100–199 | 100 | Human Strategy and one variant for each of shape, disorder, empty, pairs, points, and up_penalty set to zero |
| `heuristics/custom-tuning-v1.csv` | Exploratory tuning round 1 | 100–199 | 100 | Original Human, No Shape, Weak Shape, Double Pairs, Quadruple Pairs, Double Empty, Simplified Human, Survival First |
| `heuristics/custom-tuning-v2.csv` | Exploratory tuning round 2 | 100–199 | 100 | Original Human, No Shape, No Shape + Pairs 0.12/0.16/0.20, No Shape + Less Empty, No Shape + Less Disorder, No Shape + More Disorder, No Shape + No Up Penalty |
| `heuristics/heuristic-validation.csv` | Held-out validation after tuning | 1000–1499 | 500 | Original Human, No Shape, No Shape + Less Empty, No Shape + More Disorder |
| `search/search-smoke-1000.csv` | Search correctness and runtime smoke test | 1000 | 1 | Tuned Heuristic, tuned expectimax depths 1, 2, and 3 |
| `search/search-depth-2-final.csv` | Post-tuning matched search comparison | 2000–2099 | 100 | Tuned Heuristic and tuned depth 2 |
| `search/search-depth-3-final.csv` | Matched search comparison on a subset of that range | 2000–2019 | 20 | Tuned Heuristic and tuned depths 2 and 3 |
| `expert/expert-adaptive-pilot-2000-2004.csv` | Exploratory expert and adaptive pilot | 2000–2004 | 5 | Expert depth 2, adaptive tuned, adaptive expert |
| `expert/expert-adaptive-2005-2019.csv` | Expert and adaptive follow-up on the remaining matched seeds | 2005–2019 | 15 | Same three configurations as the pilot |

Seeds 1000–1499 were unseen during heuristic tuning. The search comparisons
used seeds outside the heuristic tuning and validation ranges. The depth-3
comparison reused the first 20 depth-2 comparison seeds. Both expert runs
reuse those search comparison seeds for matching. The 15 follow-up seeds
were new to the expert pilot.

## Weight configurations

Every human-style configuration uses the same greedy one-move algorithm.
The original weights are shown below. Override only the named keys.

| Configuration | Shape | Disorder | Empty | Pairs | Points | Up penalty |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Human / Human Strategy | 3.0 | 2.0 | 0.12 | 0.08 | 0.15 | 0.25 |
| No Shape | 0.0 | 2.0 | 0.12 | 0.08 | 0.15 | 0.25 |
| No Shape + Less Empty | 0.0 | 2.0 | 0.08 | 0.08 | 0.15 | 0.25 |
| No Shape + More Disorder / Tuned Heuristic | 0.0 | 3.0 | 0.12 | 0.08 | 0.15 | 0.25 |

The four validation configurations are recorded in Git commit `1e2f682`.
The round-1 and round-2 configuration files were absent from the available
Git history. The following recipes each reproduced score, maximum tile,
and move count on all 100 saved seeds for their variant.

| Round | Variant | Overrides to Original Human |
| --- | --- | --- |
| 1 | Weak Shape | `shape=1.0` |
| 1 | Double Pairs | `pairs=0.16` |
| 1 | Quadruple Pairs | `pairs=0.32` |
| 1 | Double Empty | `empty=0.24` |
| 2 | No Shape + Pairs 0.12 | `shape=0.0, pairs=0.12` |
| 2 | No Shape + Pairs 0.16 | `shape=0.0, pairs=0.16` |
| 2 | No Shape + Pairs 0.20 | `shape=0.0, pairs=0.20` |
| 2 | No Shape + Less Disorder | `shape=0.0, disorder=1.0` |
| 2 | No Shape + No Up Penalty | `shape=0.0, up_penalty=0.0` |

The exact round-1 settings for **Simplified Human** and **Survival First**
could not be recovered. Their CSV records are available.

## Search and timing

Tuned expectimax uses the validated weights, accumulates normalized merge
points and the upward penalty along each path, and evaluates board quality
at the leaf. Expert expectimax uses Xiao's row-and-column evaluator alone.
Each line starts at 200,000, adds 270 per empty cell and 700 per tile in a
matching run, and subtracts 47 times the smaller monotonicity cost and 11
times the rank sum. Monotonicity uses rank to the fourth power; the rank sum
uses exponent 3.5. A terminal expert board scores zero. Adaptive variants use
depth 3 at four or fewer empty cells at the start of a turn, and depth 2 above
that threshold.

`seconds` measures elapsed game time after initialization. Where present,
`decision_seconds` measures time inside the agent calls. Expert CSVs also
include `decision_ms_per_move`. For a configuration's mean decision time,
divide total decision time by total moves across games. Timing is machine
and run dependent.

Use a new output path for each separate run. The submission's independent
results are in [results/final/independent](../results/final/independent/findings.md).

## Independent unattended evaluation

The submitted run completed 825 comprehensive games and 4,000 fast-agent
games. The optional expert phase was skipped because the remaining budget
was too short. To reproduce the submitted tables and figures, use the
analysis-only command below.

The launch command below documents how the original run was started. With
the submitted CSVs present, it resumes that plan and can start the optional
expert phase if the budget allows. Use analysis-only to reproduce the
submission. For a separate experiment with different seeds, use
`benchmark.py --start-seed` and a fresh output path. For long runs on macOS,
keep the Mac plugged in with the lid open.

```sh
uv run --locked --with matplotlib==3.11.2 python -c 'import matplotlib'
caffeinate -i uv run --locked --with matplotlib==3.11.2 python run_final.py
```

The workflow runs all eleven agents on seeds 3000–3074 (825 games), then
the eight fast agents on seeds 4000–4499 (4,000 games). It considers the
three expert variants on seeds 5000–5049 only after both earlier phases finish
and when the remaining budget covers a conservative estimate plus ten
minutes. The default game budget is 7 hours 40 minutes per invocation.
Historical mean game runtimes imply about 5 h 57 min for the comprehensive
phase, another 1 h 24 min for the fast phase, and roughly 1 h 39 min for all
50 optional seeds. The optional phase will likely be skipped in the default
session. Actual duration depends on how long the new games last.

The runner checks the budget before starting each game. A game already in
progress can finish after the deadline, and analysis runs afterward. A single
Ctrl+C or SIGTERM requests a stop after the current game. A forced termination
may interrupt that game. The runner writes, flushes, and synchronizes each
completed row, then resumes by agent and seed. Rows from a partial seed stay
in the raw data and enter the matched analysis once every agent has a result.

Raw data, progress, provenance, and regenerated reports live under
`results/final/independent/`:

- `comprehensive.csv`, `fast.csv`, and `expert.csv` are created as phases start.
- `benchmark.log` records local progress across invocations and is ignored by Git.
- `run.json` records the frozen source hashes, Git status, Python, host, and plan.
- `findings.md`, phase-specific tables, and `figures/` use only fully matched
  seeds within each phase. Existing exploratory and historical results keep
  their separate paths.

**Resume** with the same command, and use `--budget-hours` to set the new
session's budget. The saved game counts are picked up automatically. For a
new run, `--games-a`, `--games-b`, and `--games-c` set the target seed counts.
Use `--games-c 0` to disable the optional phase. A resume rejects changed
counts, source/environment mismatches, and malformed or duplicate rows.
Avoid launching another runner or editing the CSVs while the workflow is
active.

```sh
# Resume the same plan with two more hours.
caffeinate -i uv run --locked --with matplotlib==3.11.2 python run_final.py --budget-hours 2

# Read existing rows and regenerate the reports without playing any games.
uv run --locked --with matplotlib==3.11.2 python run_final.py --analysis-only
```
