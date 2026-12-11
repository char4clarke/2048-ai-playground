import unittest

from agents import tuned_agent
from expectimax import expected_spawn_value, expectimax_agent
from game import EMPTY, Game, empty_cells, legal_moves, move, place
from heuristics import TUNED_WEIGHTS, add_action_rewards, evaluate_board

ZERO_WEIGHTS = dict.fromkeys(TUNED_WEIGHTS, 0.0)
TERMINAL = (
    (2, 4, 2, 4),
    (4, 2, 4, 2),
    (2, 4, 2, 4),
    (4, 2, 4, 2),
)


class TestExpectimax(unittest.TestCase):
    def test_spawn_probabilities_and_positions(self):
        board = place(place(TERMINAL, 0, 0, 0), 3, 3, 0)
        outcomes = []

        def value(position):
            outcomes.append(position)
            return position[0][0] + 10 * position[3][3]

        self.assertAlmostEqual(expected_spawn_value(board, value), (2.2 + 22) / 2)
        self.assertCountEqual(outcomes, [
            place(board, 0, 0, 2), place(board, 0, 0, 4),
            place(board, 3, 3, 2), place(board, 3, 3, 4),
        ])

    def test_full_chance_node_passes_through(self):
        def value(board):
            self.assertEqual(board, TERMINAL)
            return 7.5

        self.assertEqual(expected_spawn_value(TERMINAL, value), 7.5)

    def test_terminal_boards_and_invalid_depths(self):
        for depth in (1, 2, 3):
            self.assertIsNone(expectimax_agent(TERMINAL, TUNED_WEIGHTS, depth))
            self.assertIsNone(expectimax_agent(EMPTY, TUNED_WEIGHTS, depth))
        for depth in (0, -1, 1.5, True):
            with self.subTest(depth=depth), self.assertRaises(ValueError):
                expectimax_agent(TERMINAL, TUNED_WEIGHTS, depth)

    def test_depth_one_matches_tuned_agent_and_preserves_ties(self):
        for seed in range(8):
            game = Game(seed)
            for _ in range(15):
                tuned = tuned_agent(game.board)
                self.assertEqual(expectimax_agent(game.board, TUNED_WEIGHTS, 1), tuned)
                self.assertEqual(expectimax_agent(game.board, ZERO_WEIGHTS, 1),
                                 legal_moves(game.board)[0])
                game.step(tuned)

    def test_depth_two_points_only(self):
        board = place(place(EMPTY, 0, 0, 2), 2, 1, 2)
        weights = {**ZERO_WEIGHTS, "points": 1.0}
        # All first moves earn zero. Down and up put the two 2s next to each
        # other, guaranteeing a normalized next-move reward of 1. Left and
        # right align them with a gap where a spawned 4 can block that merge.
        self.assertEqual(expectimax_agent(board, weights, 1), "left")
        self.assertEqual(expectimax_agent(board, weights, 2), "down")

    def test_cached_search_matches_uncached_search_across_configurations(self):
        # Different depths and weights change the best direction on this board.
        board = (
            (4, 32, 8, 16),
            (8, 16, 2, 4),
            (8, 2, 4, 4),
            (16, 4, 8, 2),
        )

        def reference(position, depth, weights):
            candidates = []
            for direction in legal_moves(position):
                after_move, points = move(position, direction)
                cells = empty_cells(after_move)
                if depth == 1:
                    future = evaluate_board(after_move, weights)
                elif not cells:
                    future = reference(after_move, depth - 1, weights)[1]
                else:
                    future = sum(
                        probability * reference(place(after_move, row, col, tile),
                                                depth - 1, weights)[1]
                        for row, col in cells
                        for tile, probability in ((2, 0.9), (4, 0.1))
                    ) / len(cells)
                score = add_action_rewards(future, after_move, points, direction, weights)
                candidates.append((direction, score))
            if not candidates:
                return None, evaluate_board(position, weights)
            return max(candidates, key=lambda candidate: candidate[1])

        for weights in (TUNED_WEIGHTS, ZERO_WEIGHTS, TUNED_WEIGHTS):
            for depth in (2, 3, 2):
                expected, _ = reference(board, depth, weights)
                direction = expectimax_agent(board, weights, depth)
                self.assertIn(direction, legal_moves(board))
                self.assertEqual(direction, expected)
