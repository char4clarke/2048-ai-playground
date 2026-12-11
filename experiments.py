"""Compare heuristic weights, expectimax depths, and the expert evaluator."""

import argparse
from functools import partial

from agents import EXPERT_AGENTS, SEARCH_AGENTS, TUNED_NAME, heuristic_agent, tuned_agent
from benchmark import add_run_arguments, run_benchmark
from heuristics import HUMAN_WEIGHTS, TUNED_WEIGHTS


NO_SHAPE = {**HUMAN_WEIGHTS, "shape": 0.0}
CUSTOM_WEIGHTS = {
    "Original Human": HUMAN_WEIGHTS,
    "No Shape": NO_SHAPE,
    "No Shape + Less Empty": {**NO_SHAPE, "empty": 0.08},
    "No Shape + More Disorder": TUNED_WEIGHTS.copy(),
}


def ablation_weights():
    """Keep the control and zero one component at a time."""
    return {
        "Human Strategy": HUMAN_WEIGHTS,
        **{f"Without {key}": {**HUMAN_WEIGHTS, key: 0.0} for key in HUMAN_WEIGHTS},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=("ablation", "custom", "search", "expert"))
    add_run_arguments(parser)
    parser.add_argument("--depths", nargs="+", type=int, choices=SEARCH_AGENTS,
                        help="search depths to compare (default: 1 2)")
    args = parser.parse_args()

    search = args.experiment == "search"
    expert = args.experiment == "expert"
    if args.depths and not search:
        parser.error("--depths is only available for search experiments")
    if search:
        # Named selections may explicitly request depth 3 without --depths.
        depths = args.depths or (tuple(SEARCH_AGENTS) if args.agents else (1, 2))
        agents = {TUNED_NAME: tuned_agent, **dict(SEARCH_AGENTS[depth] for depth in depths)}
    elif expert:
        agents = EXPERT_AGENTS
    else:
        configurations = ablation_weights() if args.experiment == "ablation" else CUSTOM_WEIGHTS
        agents = {name: partial(heuristic_agent, weights=weights)
                  for name, weights in configurations.items()}

    run_benchmark(parser, args, agents, f"results/{args.experiment}.csv",
                  name_column="configuration", detailed=True,
                  time_decisions=search, decision_rate=expert)


if __name__ == "__main__":
    main()
