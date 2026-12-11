"""Run seeded games and record per-game metrics."""

import argparse
import csv
import random
import statistics
import time

from agents import AGENTS
from game import Game


def benchmark_games(agents, seeds, output, *, name_column="agent", time_decisions=False):
    """Write games to an open CSV stream and yield each agent's game records."""
    writer = csv.writer(output)
    columns = [name_column, "seed", "score", "max_tile", "moves", "seconds"]
    if time_decisions:
        columns.append("decision_seconds")
    writer.writerow(columns)
    for name, agent in agents.items():
        records = []
        for seed in seeds:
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
                    raise ValueError(f"{name} returned illegal move")
            max_tile = max(map(max, game.board))
            record = (seed, game.score, max_tile, game.moves,
                      time.perf_counter() - start, decision_seconds)
            writer.writerow((name, *(record if time_decisions else record[:-1])))
            records.append(record)
        yield name, records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--output", default="results.csv")
    args = parser.parse_args()
    if args.games < 1:
        parser.error("games must be positive")

    with open(args.output, "w", newline="") as output:
        for name, records in benchmark_games(AGENTS, range(args.games), output):
            scores = [record[1] for record in records]
            print(f"{name}: mean={statistics.mean(scores):.1f}, "
                  f"median={statistics.median(scores):.1f}")


if __name__ == "__main__":
    main()
