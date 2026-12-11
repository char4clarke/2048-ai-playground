import unittest

from agents import heuristic_agent, human_agent
from experiments import ablation_weights
from game import EMPTY, legal_moves, place
from heuristics import (
    HUMAN_WEIGHTS,
    SNAKE_PATH,
    empty_spaces,
    evaluate_board,
    evaluate_move,
    immediate_merge_reward,
    merge_potential,
    snake_disorder,
    snake_formation,
    upward_move_penalty,
)

ZERO_WEIGHTS = dict.fromkeys(HUMAN_WEIGHTS, 0.0)


class TestHeuristics(unittest.TestCase):
    def test_snake_orientation(self):
        self.assertEqual(SNAKE_PATH, (
            (3, 0), (3, 1), (3, 2), (3, 3),
            (2, 3), (2, 2), (2, 1), (2, 0),
            (1, 0), (1, 1), (1, 2), (1, 3),
            (0, 3), (0, 2), (0, 1), (0, 0),
        ))
        weights = {**ZERO_WEIGHTS, "shape": 1.0}
        self.assertEqual(evaluate_board(place(EMPTY, 3, 0, 8), weights), 1.0)
        self.assertEqual(evaluate_board(place(EMPTY, 2, 3, 8), weights), 0.75 ** 4)

    def test_feature_calculations(self):
        chain = [8, 2, 4, 0]
        self.assertEqual(snake_formation(chain, 8), 1.46875)
        self.assertEqual(snake_disorder(chain, 8), 0.25)
        board = ((2, 2, 2, 0), (2, 4, 0, 0), *EMPTY[2:])
        self.assertEqual(empty_spaces(board), 11)
        self.assertEqual(merge_potential(board), 3)
        self.assertEqual(merge_potential(EMPTY), 0)
        self.assertEqual(immediate_merge_reward(12, 8, 0.5), 0.75)
        self.assertEqual(upward_move_penalty("up"), 1)
        self.assertEqual(upward_move_penalty("down"), 0)

    def test_zeroing_weights_removes_each_contribution(self):
        board = ((2, 2, 2, 0), (2, 4, 0, 0), *EMPTY[2:])
        control = evaluate_move(board, 4, "up", HUMAN_WEIGHTS)
        configurations = ablation_weights()
        self.assertEqual(configurations["Human Strategy"], HUMAN_WEIGHTS)
        self.assertEqual(len(configurations), 1 + len(HUMAN_WEIGHTS))
        for feature, weight in HUMAN_WEIGHTS.items():
            with self.subTest(feature=feature):
                ablated = configurations[f"Without {feature}"]
                self.assertEqual(ablated, {**HUMAN_WEIGHTS, feature: 0.0})
                isolated = evaluate_move(board, 4, "up", {**ZERO_WEIGHTS, feature: weight})
                self.assertNotEqual(isolated, 0.0)
                self.assertAlmostEqual(control - evaluate_move(board, 4, "up", ablated), isolated)
        self.assertEqual(evaluate_move(board, 4, "up", ZERO_WEIGHTS), 0.0)

    def test_human_strategy_decisions_and_legal_moves(self):
        # Recorded using the original Human Strategy on a game with seed zero.
        decisions = (
            (((0, 0, 0, 0), (0, 0, 2, 0), (0, 0, 0, 0), (2, 0, 0, 0)), "down"),
            ((*EMPTY[:3], (4, 2, 2, 0)), "left"),
            ((*EMPTY[:2], (2, 2, 0, 0), (16, 4, 8, 2)), "right"),
            (((2, 0, 0, 0), (8, 0, 0, 0), (16, 4, 0, 0), (128, 16, 8, 0)), "up"),
        )
        for board, direction in decisions:
            with self.subTest(direction=direction):
                self.assertEqual(human_agent(board), direction)
                self.assertIn(heuristic_agent(board, {**HUMAN_WEIGHTS, "empty": 0.5}),
                              legal_moves(board))
                self.assertEqual(heuristic_agent(board, ZERO_WEIGHTS), legal_moves(board)[0])
