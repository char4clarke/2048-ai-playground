"""Pure 2048 moves and seeded game state. Zero represents an empty cell."""
import random
DIRECTIONS = ('left', 'down', 'right', 'up')
EMPTY = ((0, 0, 0, 0),) * 4

def merge(line, *, slides=None):
    """Merge toward index zero, optionally recording (source, destination) indices."""
    values = [(i, x) for i, x in enumerate(line) if x]
    out, score = [], 0
    while values:
        source, x = values.pop(0)
        if slides is not None:
            slides.append((source, len(out)))
        if values and values[0][1] == x:
            source, other = values.pop(0)
            if slides is not None:
                slides.append((source, len(out)))
            x += other
            score += x
        out.append(x)
    return tuple(out + [0] * (4-len(out))), score

def move(board, direction, *, slides=None):
    """Return the moved board and score, optionally recording pairs of board cells."""
    if direction not in DIRECTIONS:
        raise ValueError(direction)
    vertical = direction in ('up', 'down')
    reverse = direction in ('right', 'down')
    lines = tuple(zip(*board)) if vertical else board
    result, score = [], 0
    for i, line in enumerate(lines):
        indices = [] if slides is not None else None
        row, gain = merge(line[::-1] if reverse else line, slides=indices)
        result.append(row[::-1] if reverse else row)
        score += gain
        if slides is not None:
            for source, destination in indices:
                if reverse:
                    source, destination = 3 - source, 3 - destination
                start = (source, i) if vertical else (i, source)
                end = (destination, i) if vertical else (i, destination)
                slides.append((start, end))
    return (tuple(zip(*result)) if vertical else tuple(result)), score

def legal_moves(board):
    return [d for d in DIRECTIONS if move(board, d)[0] != board]

def empty_cells(board):
    return [(r,c) for r in range(4) for c in range(4) if board[r][c] == 0]

def place(board, r, c, value):
    return tuple(tuple(value if (i,j)==(r,c) else x for j,x in enumerate(row)) for i,row in enumerate(board))

class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.board, self.score, self.moves = EMPTY, 0, 0
        self.spawn(); self.spawn()
    def spawn(self):
        cells = empty_cells(self.board)
        if cells:
            r,c = self.rng.choice(cells)
            self.board = place(self.board,r,c,2 if self.rng.random() < .9 else 4)
    def step(self, direction, *, slides=None):
        movement = [] if slides is not None else None
        board, gain = move(self.board, direction, slides=movement)
        if board == self.board:
            return False
        if slides is not None:
            slides.extend(movement)
        self.board = board
        self.score += gain
        self.moves += 1
        self.spawn()
        return True
    @property
    def over(self):
        return not legal_moves(self.board)
