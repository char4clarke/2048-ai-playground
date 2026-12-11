"""Tkinter interface for manual play and watching agents."""

import tkinter as tk
from collections import Counter
from time import perf_counter
from tkinter import ttk

from agents import AGENTS
from game import DIRECTIONS, Game

BACKGROUND = '#faf8ef'
INK = '#776e65'
PALETTE = {
    0: '#cdc1b4', 2: '#eee4da', 4: '#ede0c8', 8: '#f2b179',
    16: '#f59563', 32: '#f67c5f', 64: '#f65e3b', 128: '#edcf72',
    256: '#edcc61', 512: '#edc850', 1024: '#edc53f', 2048: '#edc22e',
}
TILE, GAP = 84, 10
PITCH = TILE + GAP
BOARD_SIZE = 4 * PITCH + GAP
SLIDE_TIME = 0.120
SETTLE_TIME = 0.064


def main():
    root = tk.Tk()
    root.title('2048 AI Playground')
    root.configure(bg=BACKGROUND)
    root.resizable(False, False)

    game = Game()
    running, animating = False, False
    timer = None
    queued_direction = None
    move_started = 0.0
    mode = tk.StringVar(value='Manual')
    delay = tk.IntVar(value=150)
    animations = tk.BooleanVar(value=True)

    header = tk.Frame(root, bg=BACKGROUND)
    header.pack(fill='x', padx=16, pady=(12, 8))
    tk.Label(header, text='2048', font=('Helvetica', 36, 'bold'),
             bg=BACKGROUND, fg=INK).pack(side='left')
    stats = tk.Label(header, bg=BACKGROUND, fg=INK, font=('Helvetica', 13),
                     justify='right')
    stats.pack(side='right')

    board = tk.Canvas(root, width=BOARD_SIZE, height=BOARD_SIZE,
                      bg='#bbada0', highlightthickness=0)
    board.pack(padx=16)
    for row in range(4):
        for col in range(4):
            x, y = GAP + col * PITCH, GAP + row * PITCH
            board.create_rectangle(x, y, x + TILE, y + TILE,
                                   fill=PALETTE[0], width=0)

    controls = ttk.Frame(root, padding=(16, 12))
    controls.pack(fill='x')
    for col in range(4):
        controls.columnconfigure(col, weight=1)

    def tile(row, col, value, scale=1):
        x = GAP + col * PITCH + TILE / 2
        y = GAP + row * PITCH + TILE / 2
        half = TILE * scale / 2
        board.create_rectangle(x - half, y - half, x + half, y + half,
                               fill=PALETTE.get(value, '#3c3a32'),
                               width=0, tags='tile')
        size = 28 if value < 1000 else 22 if value < 100000 else 17
        board.create_text(x, y, text=str(value), fill=INK if value <= 4 else '#fffaf0',
                          font=('Helvetica', max(1, round(size * scale)), 'bold'),
                          tags='tile')

    def draw(destinations=None, progress=1):
        board.delete('tile')
        for row, values in enumerate(game.board):
            for col, value in enumerate(values):
                if not value:
                    continue
                scale = 1
                if destinations is not None:
                    arrivals = destinations[row, col]
                    if arrivals == 0:
                        scale = 0.72 + 0.28 * progress
                    elif arrivals == 2:
                        scale = 1 + 0.08 * (1 - abs(2 * progress - 1))
                tile(row, col, value, scale)
        if destinations is None:
            status = ' • Game over' if game.over else ''
            stats.configure(text=f'Score  {game.score}\nMoves  {game.moves}{status}')

    # The same timer drives animation frames and the next automatic turn.
    def schedule(ms, action):
        nonlocal timer

        def fire():
            nonlocal timer
            timer = None
            action()

        timer = root.after(ms, fire)

    def cancel_timer():
        nonlocal timer
        if timer is not None:
            root.after_cancel(timer)
            timer = None

    def set_running(value):
        nonlocal running
        running = value
        run_button.configure(text='Pause' if running else 'Run')

    def schedule_agent():
        if running:
            if game.over:
                set_running(False)
            else:
                elapsed = (perf_counter() - move_started) * 1000
                schedule(max(1, round(delay.get() - elapsed)), step_agent)

    def finish_move():
        nonlocal animating, queued_direction
        animating = False
        draw()
        direction, queued_direction = queued_direction, None
        if direction is not None:
            make_move(direction)
        else:
            schedule_agent()

    def animate(previous, slides):
        nonlocal animating
        animating = True
        destinations = Counter(end for _, end in slides)

        def frame():
            elapsed = perf_counter() - move_started
            if elapsed < SLIDE_TIME:
                progress = 1 - (1 - elapsed / SLIDE_TIME) ** 2
                board.delete('tile')
                for (row, col), (end_row, end_col) in slides:
                    tile(row + (end_row - row) * progress,
                         col + (end_col - col) * progress, previous[row][col])
            elif elapsed < SLIDE_TIME + SETTLE_TIME:
                draw(destinations, (elapsed - SLIDE_TIME) / SETTLE_TIME)
            else:
                finish_move()
                return
            schedule(16, frame)

        frame()

    def make_move(direction):
        nonlocal move_started
        previous = game.board
        slides = [] if animations.get() else None
        move_started = perf_counter()
        if game.step(direction, slides=slides) and slides:
            animate(previous, slides)
        else:
            finish_move()

    def step_agent():
        agent = AGENTS.get(mode.get())
        if agent is None or animating:
            return
        cancel_timer()
        if game.over:
            set_running(False)
        else:
            make_move(agent(game.board))

    def toggle_run():
        if mode.get() not in AGENTS or game.over:
            return
        set_running(not running)
        if not animating:
            cancel_timer()
            schedule_agent()

    def stop_playback():
        nonlocal animating, queued_direction
        cancel_timer()
        set_running(False)
        animating = False
        queued_direction = None

    def reset():
        nonlocal game
        stop_playback()
        game = Game()
        draw()
        board.focus_set()

    def switch_agent(event):
        stop_playback()
        draw()
        board.focus_set()

    def toggle_animations():
        if animating and not animations.get():
            cancel_timer()
            finish_move()
        board.focus_set()

    def key(event):
        nonlocal queued_direction
        direction = event.keysym.lower()
        if mode.get() == 'Manual' and direction in DIRECTIONS:
            if animating:
                queued_direction = direction
            else:
                make_move(direction)
            return 'break'

    modes = ['Manual', *AGENTS]
    selector = ttk.Combobox(controls, textvariable=mode, values=modes,
                            state='readonly', width=max(map(len, modes)))
    selector.grid(row=0, column=0, sticky='ew')
    selector.bind('<<ComboboxSelected>>', switch_agent)
    ttk.Button(controls, text='Step', command=step_agent).grid(row=0, column=1)
    run_button = ttk.Button(controls, text='Run', command=toggle_run)
    run_button.grid(row=0, column=2)
    ttk.Button(controls, text='New game', command=reset).grid(row=0, column=3)
    ttk.Checkbutton(controls, text='Animations', variable=animations,
                    command=toggle_animations).grid(row=1, column=0, sticky='w', pady=(8, 0))
    ttk.Label(controls, text='Delay (ms)').grid(row=1, column=1, pady=(8, 0))
    tk.Scale(controls, from_=20, to=500, orient='horizontal', variable=delay,
             bg=BACKGROUND, fg=INK, highlightthickness=0).grid(
                 row=1, column=2, columnspan=2, sticky='ew', pady=(8, 0))

    root.bind('<KeyPress>', key)
    draw()
    board.focus_set()
    root.mainloop()


if __name__ == '__main__':
    main()
