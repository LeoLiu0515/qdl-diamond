"""A guided tour that collects the few saved positions needed to work out all the others.

Page 1: tick the cavities that one set has (A1, the top-left one, is ticked for you).
Then one picture page per position to find: it shows WHICH set and WHICH cavity,
and three short things to do. The positions asked for are
  - the first cavity of three sets (the first, the last of the first column, the very last), and
  - two more cavities inside the first set (far along its first row, far down its last row).
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import MAX_COLUMNS, MAX_ROWS, row_number
from qdlutils.applications.qdlmove.style import ACCENT, BG, CARD, LINE, MUTED, OK, TEXT, make_card

CELL = 24          # size of one square in the pictures (pixels)


def make_steps(cavity_map):
    """The list of (set, row, column, what-it-is) to visit."""
    s = cavity_map.sample
    first = '11'
    first_row, first_column = cavity_map.first_cavity()
    corners = [first, f"{s['set_rows']}1", f"{s['set_rows']}{s['set_columns']}"]
    steps = [(name, first_row, first_column, 'set') for i, name in enumerate(corners) if name not in corners[:i]]
    # Two more cavities inside the first set: as far along the first row as possible,
    # and as far down as possible (the left-most cavity of the last row).
    cavities = s['cavities']
    far_right = max(cavities[first_row])
    if far_right > first_column:
        steps.append((first, first_row, far_right, 'inside'))
    last_row = max(cavities, key=row_number)
    if last_row != first_row:
        steps.append((first, last_row, min(cavities[last_row]), 'inside'))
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
        self.card = make_card(self, '')
        self.card.master.pack_configure(padx=16, pady=16)
        self.show_table_page()

    def clear(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def text(self, text: str, muted: bool = False, pady=(0, 8)):
        ttk.Label(self.card, text=text, style='Muted.TLabel' if muted else 'Status.TLabel',
                  wraplength=440, justify='left').pack(side=tk.TOP, anchor='w', pady=pady)

    # ---------- page 1: tick the cavities of one set ----------
    def show_table_page(self):
        self.clear()
        self.text('Tick the cavities that one set has.')
        self.text('Every set has the same shape. The top-left one is already ticked.', muted=True)
        table = ttk.Frame(self.card, style='Card.TFrame')
        table.pack(side=tk.TOP, anchor='w', pady=[0, 12])
        self.ticks = {}
        for r in range(MAX_ROWS):
            row = chr(ord('A') + r)
            for column in range(1, MAX_COLUMNS + 1):
                if self.map.configured:
                    value = self.map.exists(row, column)          # what you ticked last time
                else:
                    value = (r == 0 and column == 1)              # first time: only the top-left
                var = tk.IntVar(value=int(value))
                ttk.Checkbutton(table, variable=var).grid(row=r, column=column)
                self.ticks[(row, column)] = var
        self.table_message = ttk.Label(self.card, text='', style='Status.TLabel')
        self.table_message.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        ttk.Button(self.card, text='Next', style='Accent.TButton', command=self.after_table_page).pack(
            side=tk.TOP, anchor='e')

    def after_table_page(self):
        cavities = {}
        for (row, column), var in self.ticks.items():
            if var.get():
                cavities.setdefault(row, []).append(column)
        if not cavities:
            self.table_message.config(text='Tick at least one cavity.')
            return
        sample = self.map.sample
        self.map.set_sample(sample['set_rows'], sample['set_columns'], cavities)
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
        self.step = (set_name, row, column)

        self.text(f'Step {self.step_index + 1} of {len(self.steps)}:  '
                  f'set {set_name}, cavity {row}{column}', pady=(0, 6))
        self.draw_picture(set_name, row, column)

        for number, line in enumerate(['Move the stage to the blue cavity (Micros / Piezos in the main window).',
                                       'Centre on the signal.',
                                       'Press Save position.'], start=1):
            self.text(f'{number}.  {line}', pady=(0, 2))

        buttons = ttk.Frame(self.card, style='Card.TFrame')
        buttons.pack(side=tk.TOP, fill=tk.X, pady=[12, 0])
        ttk.Button(buttons, text='Save position', style='Accent.TButton', command=self.save_step).pack(side=tk.LEFT)
        ttk.Button(buttons, text='Skip', command=self.next_step).pack(side=tk.LEFT, padx=8)
        ttk.Button(buttons, text='Close', command=self.destroy).pack(side=tk.RIGHT)

    def draw_picture(self, target_set: str, target_row: str, target_column: int):
        """Left: the sets of the sample. Right: the cavities of one set. The target is blue."""
        s = self.map.sample
        rows, columns = self.map.row_letters(), self.map.columns()
        gap = 50
        left_width = s['set_columns'] * CELL + 2
        right_width = len(columns) * CELL + 2
        height = max(s['set_rows'], len(rows)) * CELL + 4
        canvas = tk.Canvas(self.card, width=left_width + gap + right_width, height=height,
                           bg=CARD, highlightthickness=0)
        canvas.pack(side=tk.TOP, anchor='w', pady=[0, 10])

        # the sets
        for i in range(1, s['set_rows'] + 1):
            for j in range(1, s['set_columns'] + 1):
                name = f'{i}{j}'
                x, y = (j - 1) * CELL + 2, (i - 1) * CELL + 2
                colour = ACCENT if name == target_set else (OK if self.map.set_has_saved(name) else CARD)
                canvas.create_rectangle(x, y, x + CELL - 3, y + CELL - 3, outline=LINE if colour == CARD else colour,
                                        fill=colour, width=1)
                canvas.create_text(x + (CELL - 3) / 2, y + (CELL - 3) / 2, text=name, font=('TkDefaultFont', 8),
                                   fill=BG if name == target_set else MUTED)

        # the cavities of one set
        canvas.create_text(left_width + gap / 2, height / 2, text='>', fill=MUTED, font=('TkDefaultFont', 16))
        for r, row in enumerate(rows):
            for c, column in enumerate(columns):
                if not self.map.exists(row, column):
                    continue
                x, y = left_width + gap + c * CELL + 2, r * CELL + 2
                if (row, column) == (target_row, target_column):
                    canvas.create_oval(x, y, x + CELL - 5, y + CELL - 5, fill=ACCENT, outline=ACCENT)
                else:
                    canvas.create_oval(x + 3, y + 3, x + CELL - 8, y + CELL - 8, outline=MUTED)

    def save_step(self):
        self.control.save_cavity(*self.step)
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
