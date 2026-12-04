"""A guided tour that collects the few saved positions needed to work out all the others.

Page 1 asks what the sample looks like (how many sets, and a table to tick which cavities a set has).
Then it asks you to find 3 sets (the first, the last in the first column and the last of all),
and then 2 more cavities inside the first set (far along its row, far down its column).
For every page: move the stage there yourself (Micros / Piezos in the main window), centre on
the signal, and press Save position.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import MAX_COLUMNS, MAX_ROWS, row_number
from qdlutils.applications.qdlmove.style import BG, make_card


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
        self.show_sample_page()

    def clear(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def text(self, text: str, muted: bool = False, pady=(0, 8)):
        ttk.Label(self.card, text=text, style='Muted.TLabel' if muted else 'Status.TLabel',
                  wraplength=420, justify='left').pack(side=tk.TOP, anchor='w', pady=pady)

    # ---------- page 1: what does the sample look like ----------
    def show_sample_page(self):
        self.clear()
        self.text('What does the sample look like?')
        s = self.map.sample

        form = ttk.Frame(self.card, style='Card.TFrame')
        form.pack(side=tk.TOP, anchor='w', pady=[0, 10])
        self.set_boxes = {}
        for r, (key, label) in enumerate([('set_rows', 'Sets down (e.g. 5)'), ('set_columns', 'Sets across (e.g. 2)')]):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky='w', pady=2)
            box = ttk.Spinbox(form, from_=1, to=9, width=4)
            box.set(s[key])
            box.grid(row=r, column=1, padx=10, pady=2)
            self.set_boxes[key] = box

        self.text('Tick the cavities that one set has (the same for every set).', pady=(6, 4))
        table = ttk.Frame(self.card, style='Card.TFrame')
        table.pack(side=tk.TOP, anchor='w', pady=[0, 12])
        self.ticks = {}
        for column in range(1, MAX_COLUMNS + 1):
            ttk.Label(table, text=str(column), style='Muted.TLabel', anchor='center').grid(row=0, column=column)
        for r in range(MAX_ROWS):
            row = chr(ord('A') + r)
            ttk.Label(table, text=row, style='Axis.TLabel').grid(row=r + 1, column=0, padx=[0, 6])
            for column in range(1, MAX_COLUMNS + 1):
                # An empty table the first time; later it shows what you ticked before.
                var = tk.IntVar(value=int(self.map.configured and self.map.exists(row, column)))
                box = ttk.Checkbutton(table, variable=var)
                box.grid(row=r + 1, column=column)
                self.ticks[(row, column)] = var

        self.sample_message = ttk.Label(self.card, text='', style='Status.TLabel')
        self.sample_message.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        ttk.Button(self.card, text='Next', style='Accent.TButton', command=self.after_sample_page).pack(
            side=tk.TOP, anchor='e')

    def after_sample_page(self):
        sets = {}
        for key, box in self.set_boxes.items():
            try:
                sets[key] = max(1, min(9, int(box.get())))
            except ValueError:
                sets[key] = self.map.sample[key]
        cavities = {}
        for (row, column), var in self.ticks.items():
            if var.get():
                cavities.setdefault(row, []).append(column)
        if not cavities:
            self.sample_message.config(text='Tick at least one cavity.')
            return
        self.map.set_sample(sets['set_rows'], sets['set_columns'], cavities)
        self.control.redraw()
        self.steps = make_steps(self.map)
        self.step_index = 0
        self.show_step_page()

    # ---------- the pages that ask for a position ----------
    def show_step_page(self):
        self.clear()
        if self.step_index >= len(self.steps):
            self.show_done_page()
            return
        set_name, row, column, kind = self.steps[self.step_index]
        self.text(f'Step {self.step_index + 1} of {len(self.steps)}')
        if kind == 'set':
            self.text(f'Go to the first (top-left) cavity of set {set_name}: {row}{column:02d}.')
        else:
            self.text(f'Now stay inside set {set_name} and go to cavity {row}{column:02d}.')
        self.text('Move the stage there with the Micros / Piezos boxes in the main window, centre on the '
                  'signal, then press Save position.', muted=True)

        # Which cavity this step is for (you can change it if that one does not exist)
        pick = ttk.Frame(self.card, style='Card.TFrame')
        pick.pack(side=tk.TOP, anchor='w', pady=[0, 8])
        self.set_pick = ttk.Combobox(pick, width=5, values=self.map.set_names())
        self.row_pick = ttk.Combobox(pick, width=3, values=self.map.row_letters())
        self.column_pick = ttk.Combobox(pick, width=4, values=self.map.columns())
        for label, box, value in [('Set', self.set_pick, set_name), ('Row', self.row_pick, row),
                                  ('Column', self.column_pick, column)]:
            ttk.Label(pick, text=label, style='Muted.TLabel').pack(side=tk.LEFT, padx=[0, 4])
            box.set(value)
            box.pack(side=tk.LEFT, padx=[0, 12])

        self.message = ttk.Label(self.card, text='', style='Status.TLabel', wraplength=420, justify='left')
        self.message.pack(side=tk.TOP, anchor='w', pady=[0, 8])

        buttons = ttk.Frame(self.card, style='Card.TFrame')
        buttons.pack(side=tk.TOP, fill=tk.X)
        ttk.Button(buttons, text='Save position', style='Accent.TButton', command=self.save_step).pack(side=tk.LEFT)
        ttk.Button(buttons, text='Skip', command=self.next_step).pack(side=tk.LEFT, padx=8)
        ttk.Button(buttons, text='Close', command=self.destroy).pack(side=tk.RIGHT)

    def save_step(self):
        try:
            set_name, row, column = self.set_pick.get(), self.row_pick.get().upper(), int(self.column_pick.get())
            if set_name not in self.map.set_names() or not self.map.exists(row, column):
                raise ValueError
        except ValueError:
            self.message.config(text='That cavity is not in the sample. Pick set, row and column from the lists.')
            return
        self.control.save_cavity(set_name, row, column)
        self.next_step()

    def next_step(self):
        self.step_index += 1
        self.show_step_page()

    def show_done_page(self):
        self.clear()
        self.text('Done.')
        if self.map.fit() is None:
            self.text('Not enough positions were saved to guess the rest yet. Skipped steps can be done '
                      'later by pressing Calibrate again.', muted=True)
        else:
            self.text('Now click any cavity in the main window to go there. The guess may be a few um '
                      'off: fine tune, then press Save here. Every saved cavity makes the next guesses better.',
                      muted=True)
        ttk.Button(self.card, text='Close', style='Accent.TButton', command=self.destroy).pack(
            side=tk.TOP, anchor='e')
