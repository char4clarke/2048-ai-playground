import unittest

from game import EMPTY, Game, empty_cells, merge, move


class TestGame(unittest.TestCase):
    def test_merges(self):
        self.assertEqual(merge((2,2,2,2)),((4,4,0,0),8))
        self.assertEqual(merge((2,2,4,0)),((4,4,0,0),4))
        self.assertEqual(merge((2,0,2,4)),((4,4,0,0),4))
    def test_directions(self):
        b=((2,0,0,0),(2,0,0,0),(0,0,0,0),(0,0,0,0))
        self.assertEqual(move(b,'up')[0][0][0],4)
        self.assertEqual(move(b,'down')[0][3][0],4)
        self.assertEqual(move(b,'right')[0][0][3],2)
        self.assertEqual(move(b,'left')[0],b)
    def test_seed(self):
        self.assertEqual(Game(42).board,Game(42).board)
    def test_invalid(self):
        g=Game(1); g.board=((2,0,0,0),)*4; b=g.board
        self.assertFalse(g.step('left')); self.assertEqual(g.board,b); self.assertEqual(g.moves,0)

    def test_slide_coordinates(self):
        board = ((0, 0, 0, 0), (0, 2, 0, 2), (0, 0, 0, 0), (0, 2, 0, 0))
        expected = {
            'left': {(1, 1): (1, 0), (1, 3): (1, 0), (3, 1): (3, 0)},
            'right': {(1, 1): (1, 3), (1, 3): (1, 3), (3, 1): (3, 3)},
            'up': {(1, 1): (0, 1), (1, 3): (0, 3), (3, 1): (0, 1)},
            'down': {(1, 1): (3, 1), (1, 3): (3, 3), (3, 1): (3, 1)},
        }
        for direction, paths in expected.items():
            with self.subTest(direction=direction):
                slides = []
                self.assertEqual(move(board, direction, slides=slides), move(board, direction))
                self.assertCountEqual(slides, paths.items())

    def test_step_paths_exclude_spawn(self):
        g = Game(1)
        g.board = ((2, 2, 2, 2), *EMPTY[1:])
        slides = []
        self.assertTrue(g.step('left', slides=slides))
        self.assertEqual(slides, [
            ((0, 0), (0, 0)), ((0, 1), (0, 0)),
            ((0, 2), (0, 1)), ((0, 3), (0, 1)),
        ])
        self.assertEqual((g.score, g.moves), (8, 1))
        self.assertEqual(len(empty_cells(g.board)), 13)

    def test_unchanged_step_has_no_paths(self):
        g = Game(1)
        g.board = ((2, 0, 0, 0),) * 4
        slides = []
        self.assertFalse(g.step('left', slides=slides))
        self.assertEqual(slides, [])

if __name__=='__main__': unittest.main()
