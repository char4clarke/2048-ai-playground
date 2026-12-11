"""Agents for the 2048 AI Playground."""

import random
from functools import partial

from expectimax import adaptive_expectimax_agent, expectimax_agent
from game import legal_moves, move
from heuristics import (
    EXPERT_TERMINAL_SCORE,
    HUMAN_WEIGHTS,
    TUNED_WEIGHTS,
    evaluate_expert_board,
    evaluate_move,
)


# Simple baselines


def random_agent(board):
    return random.choice(legal_moves(board))


def corner_agent_simple(board):
    """Always prefer left, down, right, then up."""
    moves = legal_moves(board)

    for direction in ("left", "down", "right", "up"):
        if direction in moves:
            return direction


def greedy_agent(board):
    return max(
        legal_moves(board),
        key=lambda d: move(board, d)[1]
    )


# Rule-based agent


def corner_agent_smart(board):
    """Use simple rules to build toward the bottom-left corner."""

    def rank_move(direction):
        next_board, points = move(board, direction)

        # Is the largest tile in our target corner?
        largest = max(map(max, next_board))
        corner_safe = next_board[3][0] == largest

        # How close is the largest tile to the target corner?
        distance = min(
            abs(3 - r) + c
            for r in range(4)
            for c in range(4)
            if next_board[r][c] == largest
        )

        # Favor moves toward the bottom-left.
        preferred = direction in ("left", "down")

        # Preserve descending order along the bottom row.
        bottom = next_board[3]
        ordered = sum(
            bottom[i] >= bottom[i + 1]
            for i in range(3)
        )

        # Keep space available for future moves.
        empty = sum(row.count(0) for row in next_board)

        return (
            corner_safe,
            -distance,
            preferred,
            points,
            ordered,
            empty,
        )

    return max(legal_moves(board), key=rank_move)


# Weighted heuristic agents


def heuristic_agent(board, weights):
    """Pick the highest-scoring legal move using the supplied weights."""

    def rank_move(direction):
        next_board, points = move(board, direction)
        return evaluate_move(next_board, points, direction, weights)

    # max keeps the first move on ties, using the engine's direction order.
    return max(legal_moves(board), key=rank_move)


def human_agent(board):
    """Human-inspired snake strategy with bottom-left anchoring."""
    return heuristic_agent(board, HUMAN_WEIGHTS)


def tuned_agent(board):
    """Heuristic agent with experimentally tuned weights."""
    return heuristic_agent(board, TUNED_WEIGHTS)


# Probabilistic search agents

TUNED_NAME = "Tuned Heuristic"
SEARCH_AGENTS = {
    depth: (f"Expectimax Depth {depth}", partial(expectimax_agent, weights=TUNED_WEIGHTS, depth=depth))
    for depth in (1, 2, 3)
}


# Expert and adaptive search agents

EXPERT_OPTIONS = {
    "weights": None,
    "board_evaluator": evaluate_expert_board,
    "terminal_score": EXPERT_TERMINAL_SCORE,
}
EXPERT_AGENTS = {
    "Expert Expectimax Depth 2": partial(expectimax_agent, depth=2, **EXPERT_OPTIONS),
    "Adaptive Expectimax": partial(adaptive_expectimax_agent, weights=TUNED_WEIGHTS),
    "Adaptive Expert Expectimax": partial(adaptive_expectimax_agent, **EXPERT_OPTIONS),
}


# The GUI shows every distinct strategy. Depth 1 is the tuned agent's control.
BASELINE_AGENTS = {
    "Random": random_agent,
    "Simple Corner": corner_agent_simple,
    "Smart Corner": corner_agent_smart,
    "Greedy": greedy_agent,
    "Human Strategy": human_agent,
    TUNED_NAME: tuned_agent,
}
AGENTS = {
    **BASELINE_AGENTS,
    **dict(SEARCH_AGENTS[depth] for depth in (2, 3)),
    **EXPERT_AGENTS,
}
DEFAULT_BENCHMARK_NAMES = (*BASELINE_AGENTS, SEARCH_AGENTS[2][0])
