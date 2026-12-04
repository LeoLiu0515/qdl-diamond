"""A guided tour that collects the few saved positions needed to work out all the others.

Page 1: tick the sets of the sample, like a map (the top-left one is ticked for you).
The program then picks by itself which sets and cavities to use as reference points
(the sets that are farthest apart), and shows one picture page per position:
it shows WHICH set and WHICH cavity, and three short things to do.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import (MAX_COLUMNS, MAX_ROWS, display_name,
                                                      set_name_at, table_position)
from qdlutils.applications.qdlmove.style import ACCENT, BG, CARD, LINE, MUTED, OK, make_card

CELL = 22          # size of one square in the pictures (pixels)


def make_steps(cavity_map):
    """The list of (set, row, column, what-it-is) to visit."""
    anchors = cavity_map.anchor_sets()
    row, column = cavity_map.first_cavity()
    steps = [(name, row, column, 'set') for name in anchors]
    # Two more cavities inside the first anchor set: as far right as possible, and as far down as possible.
    first_set = anchors[0]
    if cavity_map.columns()[-1] > column:
        steps.append((first_set, row, cavity_map.columns()[-1], 'inside'))
    if cavity_map.row_letters()[-1] != row:
        steps.append((first_set, cavity_map.row_letters()[-1], column, 'inside'))
    return steps


class CalibrationWizard(tk.Toplevel):

    def __init__(self, parent: tk.Misc, control):
        super().__init__(parent)
        self.title('Calibrate')
        self.configure(bg=BG)
        self.control = control            # the CavityControl
        self.map = control.map
        self.steps = []
        self.step_index = 0
        self.target = None                # (set, row, column) of the page shown
        self.card = make_card(self, '')
        self.card.master.pack_configure(padx=16, pady=16)
        self.show_table_page()

    def clear(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def text(self, text: str, muted: bool = False, pady=(0, 8)):
        label = ttk.Label(self.card, text=text, style='Muted.TLabel' if muted else 'Status.TLabel',
                          wraplength=440, justify='left')
        label.pack(side=tk.TOP, anchor='w', pady=pady)
        return label

    # ---------- page 1: tick the sets ----------
    def show_table_page(self):
        self.clear()
        self.text('Tick the sets your sample has, like a map.')
        self.text('The top-left one is already ticked.', muted=True)
        table = ttk.Frame(self.card, style='Card.TFrame')
        table.pack(side=tk.TOP, anchor='w', pady=[0, 12])
        existing = {table_position(name) for name in self.map.set_names()} if self.map.configured else {(0, 0)}
        self.ticks = {}
        for row in range(MAX_ROWS):
            for column in range(MAX_COLUMNS):
                var = tk.IntVar(value=int((row, column) in existing))
                ttk.Checkbutton(table, variable=var).grid(row=row, column=column)
                self.ticks[(row, column)] = var
        self.table_message = ttk.Label(self.card, text='', style='Status.TLabel')
        self.table_message.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        ttk.Button(self.card, text='Next', style='Accent.TButton', command=self.after_table_page).pack(
            side=tk.TOP, anchor='e')

    def after_table_page(self):
        sets = [set_name_at(row, column) for (row, column), var in self.ticks.items() if var.get()]
        if not sets:
            self.table_message.config(text='Tick at least one set.')
            return
        self.map.set_sample(sets)
        self.control.redraw()
        self.steps = make_steps(self.map)
        self.step_index = 0
        self.show_step_page()

    # ---------- one page per position to find ----------
    def show_step_page(self):
        self.clear()
        if self.step_index >= len(self.steps):
            self.show_done_page()
            return
        set_name, row, column, kind = self.steps[self.step_index]
        self.target = (set_name, row, column)

        self.heading = self.text('', pady=(0, 6))
        self.canvas = tk.Canvas(self.card, bg=CARD, highlightthickness=0)
        self.canvas.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        self.draw_picture()

        self.text('Not able to find the blue cavity? Click another circle in the picture and use that one.',
                  muted=True, pady=(0, 6))
        for number, line in enumerate(['Move the stage to the blue cavity (Micros / Piezos in the main window).',
                                       'Centre on the signal.',
                                       'Press Save position.'], start=1):
            self.text(f'{number}.  {line}', pady=(0, 2))

        buttons = ttk.Frame(self.card, style='Card.TFrame')
        buttons.pack(side=tk.TOP, fill=tk.X, pady=[12, 0])
        ttk.Button(buttons, text='Save position', style='Accent.TButton', command=self.save_step).pack(side=tk.LEFT)
        ttk.Button(buttons, text='Skip', command=self.next_step).pack(side=tk.LEFT, padx=8)
        ttk.Button(buttons, text='Close', command=self.destroy).pack(side=tk.RIGHT)

    def draw_picture(self):
        """Left: the sets, shaped like the table you ticked. Right: the cavities of a set. Target = blue."""
        target_set, target_row, target_column = self.target
        self.heading.config(text=f'Step {self.step_index + 1} of {len(self.steps)}:  '
                                 f'{display_name(*self.target)}')
        canvas = self.canvas
        canvas.delete('all')
        positions = {name: table_position(name) for name in self.map.set_names()}
        n_set_rows = max(r for r, _ in positions.values()) + 1
        n_set_columns = max(c for _, c in positions.values()) + 1
        letters, numbers = self.map.row_letters(), self.map.columns()
        left_width, gap = n_set_columns * CELL + 2, 40
        canvas.config(width=left_width + gap + len(letters) * CELL + 2,
                      height=max(n_set_rows, len(numbers)) * CELL + 4)

        for name, (r, c) in positions.items():
            x, y = c * CELL + 2, r * CELL + 2
            colour = ACCENT if name == target_set else (OK if self.map.set_has_saved(name) else CARD)
            canvas.create_rectangle(x, y, x + CELL - 3, y + CELL - 3, fill=colour,
                                    outline=LINE if colour == CARD else colour)
            canvas.create_text(x + (CELL - 3) / 2, y + (CELL - 3) / 2, text=name, font=('TkDefaultFont', 8),
                               fill=BG if name == target_set else MUTED)

        canvas.create_text(left_width + gap / 2, 14, text='>', fill=MUTED, font=('TkDefaultFont', 16))
        for x_index, row in enumerate(letters):            # letters = vertical lines, left to right
            for y_index, column in enumerate(numbers):     # numbers count down each line
                x, y = left_width + gap + x_index * CELL + 2, y_index * CELL + 2
                if (row, column) == (target_row, target_column):
                    item = canvas.create_oval(x, y, x + CELL - 5, y + CELL - 5, fill=ACCENT, outline=ACCENT)
                else:
                    item = canvas.create_oval(x + 3, y + 3, x + CELL - 8, y + CELL - 8, outline=MUTED)
                canvas.tag_bind(item, '<Button-1>', lambda event, row=row, column=column: self.pick(row, column))

    def pick(self, row: str, column: int):
        self.target = (self.target[0], row, column)
        self.draw_picture()

    def save_step(self):
        self.control.save_cavity(*self.target)
        self.next_step()

    def next_step(self):
        self.step_index += 1
        self.show_step_page()

    def show_done_page(self):
        self.clear()
        self.text('Done.', pady=(0, 6))
        if self.map.fit() is None:
            self.text('Some positions were skipped, so the program cannot guess yet. '
                      'Press Calibrate again to do them.', muted=True)
        else:
            self.text('Click any cavity in the main window to go there. '
                      'The guess can be a few um off: fine tune, then press Save here.', muted=True)
        ttk.Button(self.card, text='Close', style='Accent.TButton', command=self.destroy).pack(
            side=tk.TOP, anchor='e')
