"""Run seeded games and record per-game metrics."""

import argparse
import csv
import random
import statistics
import time

from agents import AGENTS
from game import Game


def benchmark_games(agents, seeds, output, *, name_column="agent"):
    """Write games to an open CSV stream and yield scores and tiles by agent."""
    writer = csv.writer(output)
    writer.writerow([name_column, "seed", "score", "max_tile", "moves", "seconds"])
    for name, agent in agents.items():
        scores, max_tiles = [], []
        for seed in seeds:
            random.seed(seed)
            game = Game(seed)
            start = time.perf_counter()
            while not game.over:
                if not game.step(agent(game.board)):
                    raise ValueError(f"{name} returned illegal move")
            max_tile = max(map(max, game.board))
            writer.writerow([
                name, seed, game.score, max_tile, game.moves, time.perf_counter() - start,
            ])
            scores.append(game.score)
            max_tiles.append(max_tile)
        yield name, scores, max_tiles


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--output", default="results.csv")
    args = parser.parse_args()
    if args.games < 1:
        parser.error("games must be positive")

    with open(args.output, "w", newline="") as output:
        for name, scores, _ in benchmark_games(AGENTS, range(args.games), output):
            print(f"{name}: mean={statistics.mean(scores):.1f}, "
                  f"median={statistics.median(scores):.1f}")


if __name__ == "__main__":
    main()
