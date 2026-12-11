import unittest
from unittest.mock import patch

from expectimax import adaptive_expectimax_agent, expectimax_agent
from heuristics import TUNED_WEIGHTS, EXPERT_TERMINAL_SCORE, LINE_OFFSET, evaluate_expert_board, evaluate_line
from game import EMPTY, legal_moves


class TestExpert(unittest.TestCase):
    def test_line_uses_upstream_merge_run_counts(self):
        # Three tiles in one run count as three, even with an internal gap.
        self.assertEqual(evaluate_line((2, 0, 2, 2)),
                         LINE_OFFSET + 270 + 3 * 700 - 47 - 11 * 3)
        # Two separate runs contribute two tiles each.
        self.assertAlmostEqual(evaluate_line((2, 2, 4, 4)),
                               LINE_OFFSET + 4 * 700 - 11 * (2 + 2 * 2 ** 3.5))
        # A different nonzero rank breaks the run. Empty cells matter to monotonicity.
        self.assertAlmostEqual(evaluate_line((2, 4, 2, 0)),
                               LINE_OFFSET + 270 - 47 * 15 - 11 * (2 + 2 ** 3.5))

    def test_board_counts_all_rows_and_columns(self):
        board = ((2, 0, 0, 0), *EMPTY[1:])
        self.assertEqual(evaluate_expert_board(board),
                         8 * LINE_OFFSET + 2 * (15 * 270 - 11))
        self.assertEqual(evaluate_expert_board(tuple(zip(*board))), evaluate_expert_board(board))

    def test_custom_objective_and_terminal_score(self):
        def constant_score(board):
            return 1.0

        board = (*EMPTY[:3], (0, 2, 2, 0))
        # A constant evaluator makes every direction tie, even up and merging moves.
        self.assertEqual(expectimax_agent(board, None, 1, board_evaluator=constant_score),
                         legal_moves(board)[0])

        board = (
            (64, 2, 32, 2),
            (4, 8, 64, 4),
            (4, 64, 16, 2),
            (32, 16, 4, 64),
        )
        # Down can lose after a 4 spawn. Up survives either spawn.
        self.assertEqual(expectimax_agent(board, None, 2, board_evaluator=constant_score),
                         "down")
        self.assertEqual(expectimax_agent(
            board, None, 2, board_evaluator=constant_score, terminal_score=EXPERT_TERMINAL_SCORE
        ), "up")

    @patch("expectimax.expectimax_agent")
    def test_adaptive_threshold_and_evaluator_forwarding(self, search):
        for empty, depth in ((5, 2), (4, 3), (0, 3)):
            tiles = (0,) * empty + (2,) * (16 - empty)
            board = tuple(tiles[start:start + 4] for start in range(0, 16, 4))
            with self.subTest(empty=empty):
                adaptive_expectimax_agent(board, TUNED_WEIGHTS)
                search.assert_called_with(board, TUNED_WEIGHTS, depth)
                adaptive_expectimax_agent(board, None, board_evaluator=evaluate_expert_board,
                                          terminal_score=EXPERT_TERMINAL_SCORE)
                search.assert_called_with(board, None, depth, board_evaluator=evaluate_expert_board,
                                          terminal_score=EXPERT_TERMINAL_SCORE)
