"""Run seeded games, summarize their results, and write CSV records."""

import argparse
import csv
import random
import statistics
import time

from agents import AGENTS, DEFAULT_BENCHMARK_NAMES, SEARCH_AGENTS, TUNED_NAME
from game import Game


def play_game(agent, seed, *, time_decisions=False):
    """Return seed, score, maximum tile, moves, elapsed time, and agent time."""
    random.seed(seed)
    game = Game(seed)
    decision_seconds = 0.0
    start = time.perf_counter()
    while not game.over:
        if time_decisions:
            decision_start = time.perf_counter()
        direction = agent(game.board)
        if time_decisions:
            decision_seconds += time.perf_counter() - decision_start
        if not game.step(direction):
            raise ValueError(f"returned illegal move {direction!r}")
    max_tile = max(map(max, game.board))
    return seed, game.score, max_tile, game.moves, time.perf_counter() - start, decision_seconds


def benchmark_games(agents, seeds, output, *, name_column="agent", time_decisions=False,
                    decision_rate=False, progress=False):
    """Write games to an open CSV stream and yield each agent's game records."""
    columns = [name_column, "seed", "score", "max_tile", "moves", "seconds"]
    time_decisions = time_decisions or decision_rate
    if time_decisions:
        columns.append("decision_seconds")
    if decision_rate:
        columns.append("decision_ms_per_move")
    writer = csv.writer(output)
    writer.writerow(columns)
    output.flush()
    for name, agent in agents.items():
        records = []
        for seed in seeds:
            try:
                record = play_game(agent, seed, time_decisions=time_decisions)
            except ValueError as error:
                raise ValueError(f"{name} on seed {seed}: {error}") from error
            row = (name, *(record if time_decisions else record[:-1]))
            if decision_rate:
                row += (1000 * record[-1] / record[3],)
            writer.writerow(row)
            output.flush()
            records.append(record)
            if progress:
                print(f"{name} | seed {seed} | score {record[1]} | {record[4]:.2f} s", flush=True)
        yield name, records


def summarize(records, *, detailed=False, time_decisions=False):
    _, scores, max_tiles, moves, seconds, decision_seconds = zip(*records)
    summary = f"mean={statistics.mean(scores):.1f}, median={statistics.median(scores):.1f}"
    if detailed:
        reached_2048 = sum(tile >= 2048 for tile in max_tiles) / len(max_tiles)
        summary += f", max={max(scores)}, reached 2048={reached_2048:.1%}"
    if time_decisions:
        decision_ms = 1000 * sum(decision_seconds) / sum(moves)
        summary += f", mean game={statistics.mean(seconds):.2f} s, mean decision={decision_ms:.3f} ms/move"
    return summary


def add_run_arguments(parser):
    parser.add_argument("--games", type=int, default=20, help="games per configuration")
    parser.add_argument("--start-seed", type=int, default=0, help="first seed for every configuration")
    parser.add_argument("--output", help="new CSV path")
    parser.add_argument("--agents", nargs="+", metavar="NAME", help="select agents or configurations by name")


def run_benchmark(parser, args, agents, default_output, *, name_column="agent",
                  detailed=False, time_decisions=False, decision_rate=False, progress=False):
    if args.games < 1:
        parser.error("games must be positive")
    if args.agents:
        unknown = [name for name in args.agents if name not in agents]
        if unknown:
            parser.error(f"unknown selection {unknown!r}. Choose from: {', '.join(agents)}")
        agents = {name: agents[name] for name in args.agents}

    seeds = range(args.start_seed, args.start_seed + args.games)
    path = args.output or default_output
    try:
        output = open(path, "x", newline="")
    except OSError as error:
        parser.error(f"could not create {path!r}: {error.strerror}")
    with output:
        for name, records in benchmark_games(
            agents, seeds, output, name_column=name_column,
            time_decisions=time_decisions, decision_rate=decision_rate, progress=progress,
        ):
            summary = summarize(records, detailed=detailed,
                                time_decisions=time_decisions or decision_rate)
            print(f"{name}: {summary}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_run_arguments(parser)
    parser.add_argument("--all-agents", action="store_true", help="include all 11 strategies")
    parser.add_argument("--time-decisions", action="store_true", help="record total agent time per game")
    parser.add_argument("--progress", action="store_true", help="print progress after each game")
    args = parser.parse_args()
    if args.all_agents and args.agents:
        parser.error("choose either --all-agents or --agents")
    if args.agents:
        depth_one_name, depth_one_agent = SEARCH_AGENTS[1]
        agents = {**AGENTS, depth_one_name: depth_one_agent}
        args.agents = [TUNED_NAME if name == "Tuned" else name for name in args.agents]
    elif args.all_agents:
        agents = AGENTS
    else:
        agents = {name: AGENTS[name] for name in DEFAULT_BENCHMARK_NAMES}
    run_benchmark(parser, args, agents, "results.csv",
                  time_decisions=args.time_decisions, progress=args.progress)


if __name__ == "__main__":
    main()
