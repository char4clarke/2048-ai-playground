"""Starter baselines. Add your own function taking a board and returning a move."""
import random
from game import legal_moves, move

def random_agent(board):
    return random.choice(legal_moves(board))

def corner_agent(board):
    # Prefer the bottom-left corner; fall back when blocked.
    return legal_moves(board)[0]

def greedy_agent(board):
    return max(legal_moves(board), key=lambda d: move(board,d)[1])

AGENTS = {'Random': random_agent, 'Corner': corner_agent, 'Greedy': greedy_agent}
# TODO: heuristic evaluation, heuristic-greedy agent, expectimax.
