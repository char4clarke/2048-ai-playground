"""Exact expectimax search for 2048."""

from functools import cache

from game import empty_cells, legal_moves, move, place
from heuristics import add_action_rewards, evaluate_board

ADAPTIVE_EMPTY_THRESHOLD = 4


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


def expectimax_agent(board, weights, depth, *, board_evaluator=None,
                     terminal_score=None, action_rewards=None):
    """Return the best direction, or None if no move exists.

    Depth counts player moves. A custom evaluator uses leaf scores alone unless
    given an action_rewards callback with the same signature as add_action_rewards.
    A terminal score replaces board evaluation when no moves remain.
    """
    if type(depth) is not int or depth < 1:
        raise ValueError("depth must be a positive integer")
    if action_rewards is None and board_evaluator is None:
        action_rewards = add_action_rewards

    @cache
    def leaf_value(position):
        if board_evaluator is not None:
            return board_evaluator(position)
        return evaluate_board(position, weights)

    @cache
    def max_node(position, remaining):
        directions = legal_moves(position)
        if not directions:
            return None, leaf_value(position) if terminal_score is None else terminal_score

        def rank(direction):
            after_move, points = move(position, direction)
            # Evaluate the final move before a spawn to match the greedy heuristic.
            if remaining == 1:
                continuation = leaf_value(after_move)
            else:
                continuation = chance_node(after_move, remaining - 1)
            if action_rewards is None:
                return continuation
            return action_rewards(continuation, after_move, points, direction, weights)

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


def adaptive_expectimax_agent(board, weights, *, empty_threshold=ADAPTIVE_EMPTY_THRESHOLD,
                              **search_options):
    """Choose a depth once for this turn, from the root board's empty count."""
    depth = 3 if len(empty_cells(board)) <= empty_threshold else 2
    return expectimax_agent(board, weights, depth, **search_options)
