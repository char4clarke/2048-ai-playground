
"""Baseline agents for the 2048 AI Playground."""

import random
from game import legal_moves, move


def random_agent(board):
    return random.choice(legal_moves(board))


def corner_agent_simple(board):
    """Always prefer left, down, right, then up."""
    moves = legal_moves(board)

    for direction in ("left", "down", "right", "up"):
        if direction in moves:
            return direction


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


def greedy_agent(board):
    return max(
        legal_moves(board),
        key=lambda d: move(board, d)[1]
    )


def human_agent(board):
    """Human-inspired snake strategy with bottom-left anchoring."""

    # Follow a snake starting in the bottom-left corner.
    path = [
        (r, c)
        for r in range(3, -1, -1)
        for c in (range(4) if r % 2 else range(3, -1, -1))
    ]

    def rank_move(direction):
        next_board, points = move(board, direction)

        chain = [next_board[r][c] for r, c in path]
        largest = max(chain)

        # Reward large tiles near the beginning of the snake.
        shape = sum(
            v / largest * (0.75 ** i)
            for i, v in enumerate(chain)
        )

        # Penalize tiles that break the descending snake order.
        disorder = sum(
            max(0, b - a) / largest
            for a, b in zip(chain, chain[1:])
        )

        # Preserve working space.
        empty = chain.count(0)

        # Count adjacent matching tiles for future merges.
        pairs = sum(
            1
            for r in range(4)
            for c in range(4)
            if next_board[r][c]
            for dr, dc in ((1, 0), (0, 1))
            if r + dr < 4 and c + dc < 4
            and next_board[r][c] == next_board[r + dr][c + dc]
        )

        # Balance the human-inspired strategic priorities.
        return (
            3.0 * shape
            - 2.0 * disorder
            + 0.12 * empty
            + 0.08 * pairs
            + 0.15 * points / largest
            - 0.25 * (direction == "up")
        )

    return max(legal_moves(board), key=rank_move)



AGENTS = {
    "Random": random_agent,
    "Simple Corner": corner_agent_simple,
    "Smart Corner": corner_agent_smart,
    "Greedy": greedy_agent,
    "Human Strategy": human_agent,
}
