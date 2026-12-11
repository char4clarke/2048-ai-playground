"""Exact expectimax search for 2048."""

from functools import cache

from game import empty_cells, legal_moves, move, place
from heuristics import add_action_rewards, evaluate_board


def expected_spawn_value(board, value):
    """Average a continuation over each possible position and tile value."""
    cells = empty_cells(board)
    if not cells:
        return value(board)

    return sum(
        0.9 * value(place(board, row, col, 2))
        + 0.1 * value(place(board, row, col, 4))
        for row, col in cells
    ) / len(cells)


def expectimax_agent(board, weights, depth):
    """Return the best direction, or None if no move exists.

    Depth counts player moves. A positive integer is required.
    """
    if type(depth) is not int or depth < 1:
        raise ValueError("depth must be a positive integer")

    @cache
    def leaf_value(position):
        return evaluate_board(position, weights)

    @cache
    def max_node(position, remaining):
        directions = legal_moves(position)
        if not directions:
            return None, leaf_value(position)

        def rank(direction):
            after_move, points = move(position, direction)
            # Evaluate the final move before a spawn to match the greedy heuristic.
            if remaining == 1:
                continuation = leaf_value(after_move)
            else:
                continuation = chance_node(after_move, remaining - 1)
            return add_action_rewards(continuation, after_move, points, direction, weights)

        # Compare scores only so that max keeps the first legal direction on ties.
        return max(((direction, rank(direction)) for direction in directions),
                   key=lambda candidate: candidate[1])

    @cache
    def chance_node(position, remaining):
        # A spawn does not consume one of the remaining player moves.
        return expected_spawn_value(position, lambda spawned: max_node(spawned, remaining)[1])

    try:
        return max_node(board, depth)[0]
    finally:
        # Release the entries promptly, even though the recursive functions refer to each other.
        max_node.cache_clear()
        chance_node.cache_clear()
        leaf_value.cache_clear()
