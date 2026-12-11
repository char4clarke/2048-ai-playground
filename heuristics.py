"""Human-inspired and expert board evaluation."""

from functools import lru_cache
from itertools import groupby

# Human-inspired bottom-left snake evaluator.

HUMAN_WEIGHTS = {
    "shape": 3.0,
    "disorder": 2.0,
    "empty": 0.12,
    "pairs": 0.08,
    "points": 0.15,
    "up_penalty": 0.25,
}

TUNED_WEIGHTS = {
    **HUMAN_WEIGHTS,
    "shape": 0.0,
    "disorder": 3.0,
}

SNAKE_PATH = tuple(
    (row, col)
    for row in range(3, -1, -1)
    for col in (range(4) if row % 2 else range(3, -1, -1))
)


def snake_formation(chain, largest):
    """Reward placement of large tiles near the start of the snake."""
    return sum(value / largest * (0.75 ** i) for i, value in enumerate(chain))


def snake_disorder(chain, largest):
    """Sum the increases between successive tiles along the snake."""
    return sum(max(0, b - a) / largest for a, b in zip(chain, chain[1:]))


def empty_spaces(board):
    """Count empty board cells."""
    return sum(row.count(0) for row in board)


def merge_potential(board):
    """Count matching nonzero neighbors, once per horizontal or vertical pair."""
    return sum(
        1
        for row in range(4)
        for col in range(4)
        if board[row][col]
        for dr, dc in ((1, 0), (0, 1))
        if row + dr < 4 and col + dc < 4
        and board[row][col] == board[row + dr][col + dc]
    )


def immediate_merge_reward(points, largest, weight):
    """Weight merge points before dividing by the largest resulting tile."""
    return weight * points / largest


def upward_move_penalty(direction):
    """Return one for an upward move and zero otherwise."""
    return int(direction == "up")


def evaluate_board(board, weights):
    """Score a board using only its tile arrangement."""
    chain = [board[row][col] for row, col in SNAKE_PATH]
    largest = max(chain) or 1
    return (
        weights["shape"] * snake_formation(chain, largest)
        - weights["disorder"] * snake_disorder(chain, largest)
        + weights["empty"] * empty_spaces(board)
        + weights["pairs"] * merge_potential(board)
    )


def evaluate_move(board, points, direction, weights):
    """Score the post-move board before spawning, then apply action features."""
    return add_action_rewards(evaluate_board(board, weights), board, points, direction, weights)


def add_action_rewards(value, board, points, direction, weights):
    """Add this move's rewards to a leaf score or expected continuation value."""
    largest = max(map(max, board)) or 1
    return (
        value
        + immediate_merge_reward(points, largest, weights["points"])
        - weights["up_penalty"] * upward_move_penalty(direction)
    )


# Expert evaluator adapted from Robert Xiao’s 2048-ai init_tables().
# https://github.com/nneonneo/2048-ai/blob/master/2048.cpp
# Distributed under the upstream MIT license in LICENSE-2048-ai.
# Upstream gives each line a positive offset and values a lost board at zero.
LINE_OFFSET = 200_000
EXPERT_TERMINAL_SCORE = 0.0


@lru_cache(maxsize=65_536)
def evaluate_line(tiles):
    """Score four tile values with the upstream weights and exponents."""
    ranks = tuple(tile.bit_length() - 1 if tile else 0 for tile in tiles)
    empty = ranks.count(0)

    # Ignore gaps for merges. Count every tile in a matching run of size 2+.
    merges = 0
    for _, group in groupby(rank for rank in ranks if rank):
        size = sum(1 for _ in group)
        if size > 1:
            merges += size

    powers = [rank ** 4 for rank in ranks]
    rising = falling = 0
    for left, right in zip(powers, powers[1:]):
        rising += max(0, right - left)
        falling += max(0, left - right)

    return (
        LINE_OFFSET
        + 270 * empty
        + 700 * merges
        - 47 * min(rising, falling)
        - 11 * sum(rank ** 3.5 for rank in ranks)
    )


def evaluate_expert_board(board):
    """Sum the scores of the four rows and four columns."""
    return sum(evaluate_line(line) for line in (*board, *zip(*board)))
