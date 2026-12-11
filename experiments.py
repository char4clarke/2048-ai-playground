"""Compare heuristic weights and expectimax search depths."""

import argparse
import statistics
from functools import partial

from agents import heuristic_agent, tuned_agent
from benchmark import benchmark_games
from expectimax import expectimax_agent
from heuristics import HUMAN_WEIGHTS, TUNED_WEIGHTS



NO_SHAPE = {
    **HUMAN_WEIGHTS,
    "shape": 0.0,
}


CUSTOM_WEIGHTS = {
    "Original Human": HUMAN_WEIGHTS,

    "No Shape": {
        **HUMAN_WEIGHTS,
        "shape": 0.0,
    },

    "No Shape + Less Empty": {
        **HUMAN_WEIGHTS,
        "shape": 0.0,
        "empty": 0.08,
    },

    "No Shape + More Disorder": {
        **HUMAN_WEIGHTS,
        "shape": 0.0,
        "disorder": 3.0,
    },
}





def ablation_weights():
    """Keep the control and zero one component at a time."""
    return {
        "Human Strategy": HUMAN_WEIGHTS,
        **{f"Without {key}": {**HUMAN_WEIGHTS, key: 0.0} for key in HUMAN_WEIGHTS},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=("ablation", "custom", "search"))
    parser.add_argument("--games", type=int, default=20, help="games per configuration")
    parser.add_argument("--start-seed", type=int, default=0, help="first seed for every configuration")
    parser.add_argument("--output", help="new CSV path (default: results/EXPERIMENT.csv)")
    parser.add_argument("--depths", nargs="+", type=int, choices=(1, 2, 3),
                        help="search depths to compare (search only, default: 1 2 3)")
    args = parser.parse_args()
    if args.games < 1:
        parser.error("games must be positive")

    search = args.experiment == "search"
    if args.depths and not search:
        parser.error("--depths is only available for search experiments")
    if search:
        agents = {"Tuned Heuristic": tuned_agent}
        for depth in args.depths or (1, 2, 3):
            agents[f"Expectimax Depth {depth}"] = partial(
                expectimax_agent, weights=TUNED_WEIGHTS, depth=depth
            )
    else:
        configurations = ablation_weights() if args.experiment == "ablation" else CUSTOM_WEIGHTS
        agents = {
            name: partial(heuristic_agent, weights=weights)
            for name, weights in configurations.items()
        }
    seeds = range(args.start_seed, args.start_seed + args.games)
    path = args.output or f"results/{args.experiment}.csv"
    try:
        output = open(path, "x", newline="")
    except OSError as error:
        parser.error(f"could not create {path!r}: {error.strerror}")

    with output:
        for name, records in benchmark_games(
            agents, seeds, output, name_column="configuration", time_decisions=search
        ):
            _, scores, max_tiles, moves, seconds, decision_seconds = zip(*records)
            reached_2048 = sum(tile >= 2048 for tile in max_tiles) / len(max_tiles)
            summary = (f"{name}: mean={statistics.mean(scores):.1f}, "
                       f"median={statistics.median(scores):.1f}, "
                       f"max={max(scores)}, reached 2048={reached_2048:.1%}")
            if search:
                decision_ms = 1000 * sum(decision_seconds) / sum(moves)
                summary += (f", mean game={statistics.mean(seconds):.2f} s, "
                            f"mean decision={decision_ms:.3f} ms/move")
            output.flush()
            print(summary, flush=True)


if __name__ == "__main__":
    main()
