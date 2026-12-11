"""Compare weight configurations with the same one-move heuristic agent."""

import argparse
import statistics
from functools import partial

from agents import heuristic_agent
from benchmark import benchmark_games
from heuristics import HUMAN_WEIGHTS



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
    parser.add_argument("experiment", choices=("ablation", "custom"))
    parser.add_argument("--games", type=int, default=20, help="games per configuration")
    parser.add_argument("--start-seed", type=int, default=0, help="first seed for every configuration")
    parser.add_argument("--output", help="new CSV path (default: results/EXPERIMENT.csv)")
    args = parser.parse_args()
    if args.games < 1:
        parser.error("games must be positive")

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
        for name, scores, max_tiles in benchmark_games(
            agents, seeds, output, name_column="configuration"
        ):
            reached_2048 = sum(tile >= 2048 for tile in max_tiles) / len(max_tiles)
            print(f"{name}: mean={statistics.mean(scores):.1f}, "
                  f"median={statistics.median(scores):.1f}, "
                  f"max={max(scores)}, reached 2048={reached_2048:.1%}")


if __name__ == "__main__":
    main()
