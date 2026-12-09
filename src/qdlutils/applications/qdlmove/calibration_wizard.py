"""The setup, shown inside the main window (no pop-up), one page at a time like a phone's first start.

Page 1: tick the sets of the sample, like a map (the top-left one is ticked for you).
Then the program picks by itself which sets and cavities to use as reference points
(the sets that are farthest apart) and shows one page per position: a picture of WHICH set and
WHICH cavity, and three short things to do. The stage controls stay on the right the whole time.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import (MAX_COLUMNS, MAX_ROWS, display_name,
                                                      set_name_at, table_position)
from qdlutils.applications.qdlmove.style import (ACCENT, BG, CARD, FONTS, HOVER, MUTED, ERROR, OFF_PILL, ON_ACCENT, RAISED,
                                                 SAVED_FILL, make_card, rounded_rectangle)

CELL = 22          # size of one set square in the pictures (pixels)
PILL_WIDTH, PILL_HEIGHT = 30, 11            # one cavity in the pictures
PILL_PITCH_X, PILL_PITCH_Y = 36, 15         # distance between neighbouring cavities


MAX_LINES, MAX_NUMBERS = 8, 16            # the biggest set the size picker can describe
SIZE_TILE, SIZE_GAP = 16, 3               # the tiles of the size picker (pixels)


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


TILE, TILE_GAP = 30, 6           # the tiles of the set map (pixels)


class TileMap(tk.Canvas):
    """A grid of tiles. Click a tile to switch it on (blue) or off. `vars` holds one 0/1 per tile."""

    def __init__(self, parent: tk.Misc, rows: int, columns: int, on: set):
        super().__init__(parent, width=columns * (TILE + TILE_GAP) - TILE_GAP, height=rows * (TILE + TILE_GAP) - TILE_GAP,
                         bg=BG, highlightthickness=0, cursor='hand2')
        self.vars = {(r, c): tk.IntVar(value=int((r, c) in on)) for r in range(rows) for c in range(columns)}
        self.hover = None
        self.bind('<Button-1>', self.click)
        self.bind('<Motion>', self.move)
        self.bind('<Leave>', lambda event: self.set_hover(None))
        self.draw()

    def tile_at(self, event):
        c, r = event.x // (TILE + TILE_GAP), event.y // (TILE + TILE_GAP)
        inside = event.x % (TILE + TILE_GAP) < TILE and event.y % (TILE + TILE_GAP) < TILE
        return (r, c) if inside and (r, c) in self.vars else None

    def click(self, event):
        tile = self.tile_at(event)
        if tile is not None:
            self.vars[tile].set(1 - self.vars[tile].get())
            self.draw()

    def move(self, event):
        self.set_hover(self.tile_at(event))

    def set_hover(self, tile):
        if tile != self.hover:
            self.hover = tile
            self.draw()

    def draw(self):
        self.delete('all')
        for (r, c), var in self.vars.items():
            x, y = c * (TILE + TILE_GAP), r * (TILE + TILE_GAP)
            fill = ACCENT if var.get() else (HOVER if (r, c) == self.hover else RAISED)
            rounded_rectangle(self, x, y, x + TILE, y + TILE, 8, fill=fill)


class SizePicker(tk.Canvas):
    """Shows the lines (letters) of a set left to right and the cavities down each line.
    Click the LAST cavity (bottom right) and everything from the top-left to there turns blue."""

    def __init__(self, parent: tk.Misc, lines: int, numbers: int, on_change):
        pitch = SIZE_TILE + SIZE_GAP
        super().__init__(parent, width=MAX_LINES * pitch - SIZE_GAP, height=MAX_NUMBERS * pitch - SIZE_GAP,
                         bg=BG, highlightthickness=0, cursor='hand2')
        self.lines, self.numbers = lines, numbers
        self.on_change = on_change
        self.hover = None
        self.bind('<Button-1>', self.click)
        self.bind('<Motion>', lambda event: self.set_hover(self.tile_at(event)))
        self.bind('<Leave>', lambda event: self.set_hover(None))
        self.draw()

    def tile_at(self, event):
        pitch = SIZE_TILE + SIZE_GAP
        x, y = event.x // pitch, event.y // pitch
        return (x, y) if 0 <= x < MAX_LINES and 0 <= y < MAX_NUMBERS else None

    def click(self, event):
        tile = self.tile_at(event)
        if tile is not None:
            self.lines, self.numbers = tile[0] + 1, tile[1] + 1
            self.draw()
            self.on_change(self.lines, self.numbers)

    def set_hover(self, tile):
        if tile != self.hover:
            self.hover = tile
            self.draw()

    def draw(self):
        self.delete('all')
        pitch = SIZE_TILE + SIZE_GAP
        for x in range(MAX_LINES):
            for y in range(MAX_NUMBERS):
                if x < self.lines and y < self.numbers:
                    fill = ACCENT
                elif self.hover is not None and x <= self.hover[0] and y <= self.hover[1]:
                    fill = HOVER                       # preview of what a click would select
                else:
                    fill = RAISED
                rounded_rectangle(self, x * pitch, y * pitch, x * pitch + SIZE_TILE, y * pitch + SIZE_TILE, 4, fill=fill)


class CalibrationWizard():

    def __init__(self, parent: tk.Misc, control, on_close):
        self.control = control            # the CavityControl
        self.map = control.map
        self.on_close = on_close          # called when the setup is over (the main view comes back)
        self.steps = []
        self.step_index = 0
        self.target = None                # (set, row, column) of the page shown
        self.note = ''                    # a short line shown on the page (e.g. "Moved back to 11A01")
        self.card = make_card(parent, '')
        self.outer = self.card.master
        self.show_table_page()

    # ---------- small helpers ----------
    def close(self):
        self.outer.destroy()
        self.on_close()

    def clear(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def text(self, text: str, muted: bool = False, big: bool = False, pady=(0, 8)):
        label = ttk.Label(self.card, text=text, style='Muted.TLabel' if muted else 'Status.TLabel',
                          wraplength=330, justify='left')
        if big:
            label.config(font=FONTS['big'])
        label.pack(side=tk.TOP, anchor='w', pady=pady)
        return label

    def footer(self, left_buttons: list, continue_text: str, continue_command, dots: str = ''):
        """Dots (where you are), the big Continue button, and small buttons (Back / Skip / Close)."""
        bottom = ttk.Frame(self.card, style='Card.TFrame')
        bottom.pack(side=tk.BOTTOM, fill=tk.X, pady=[16, 0])
        if dots:
            ttk.Label(bottom, text=dots, style='Muted.TLabel').pack(side=tk.TOP, pady=[0, 8])
        ttk.Button(bottom, text=continue_text, style='Accent.TButton', command=continue_command).pack(
            side=tk.TOP, fill=tk.X, ipady=4)
        if left_buttons:
            small = ttk.Frame(bottom, style='Card.TFrame')
            small.pack(side=tk.TOP, fill=tk.X, pady=[8, 0])
            for text, command, side in left_buttons:
                ttk.Button(small, text=text, command=command).pack(side=side, padx=[0, 6])

    # ---------- page 1: tick the sets ----------
    def show_table_page(self):
        self.clear()
        self.text('Tick your sets', big=True)
        existing = {table_position(name) for name in self.map.set_names()} if self.map.configured else {(0, 0)}
        self.tile_map = TileMap(self.card, MAX_ROWS, MAX_COLUMNS, existing)
        self.tile_map.pack(side=tk.TOP, anchor='w', pady=[8, 14])
        self.ticks = self.tile_map.vars
        self.table_message = ttk.Label(self.card, text='', style='Status.TLabel')
        self.table_message.pack(side=tk.TOP, anchor='w')
        buttons = [('Close', self.close, tk.RIGHT)] if self.map.configured else []
        self.footer(buttons, 'Continue', self.after_table_page)

    def after_table_page(self):
        sets = [set_name_at(row, column) for (row, column), var in self.ticks.items() if var.get()]
        if not sets:
            self.table_message.config(text='Tick at least one set.')
            return
        self.map.set_sample(sets)
        self.control.redraw()
        self.show_size_page()

    # ---------- page 2: how big is a set ----------
    def show_size_page(self):
        self.clear()
        self.text('How big is a set?', big=True)
        self.text('Click its last cavity (bottom right).', muted=True, pady=(0, 6))
        s = self.map.sample
        self.size = [s['cavity_rows'], s['cavity_columns']]
        self.size_picker = SizePicker(self.card, self.size[0], self.size[1], self.size_changed)
        self.size_picker.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        self.size_label = ttk.Label(self.card, text='', style='Muted.TLabel')
        self.size_label.pack(side=tk.TOP, anchor='w')
        self.size_changed(*self.size)
        self.footer([('Back', self.show_table_page, tk.LEFT)], 'Continue', self.after_size_page)

    def size_changed(self, lines: int, numbers: int):
        self.size = [lines, numbers]
        self.size_label.config(text=f'{lines} lines (A\u2013{chr(ord("A") + lines - 1)}) \u00D7 {numbers}')

    def after_size_page(self):
        self.map.set_cavity_size(*self.size)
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

        self.heading = self.text('', big=True, pady=(0, 6))
        if self.note:
            self.text(self.note, muted=True, pady=(0, 6))
        self.canvas = tk.Canvas(self.card, bg=CARD, highlightthickness=0)
        self.canvas.pack(side=tk.TOP, anchor='w', pady=[0, 6])
        self.draw_picture()

        for number, line in enumerate(['Move to the blue cavity.', 'Centre on the signal.', 'Save.'], start=1):
            self.text(f'{number}   {line}', pady=(0, 2))
        self.text("Can't find it? Click another one.", muted=True, pady=(6, 0))
        self.step_message = ttk.Label(self.card, text='', style='Status.TLabel', foreground=ERROR,
                                      wraplength=330, justify='left')
        self.step_message.pack(side=tk.TOP, anchor='w', pady=[6, 0])

        dots = '  '.join('●' if i == self.step_index else '○' for i in range(len(self.steps)))
        self.footer([('Back', self.back, tk.LEFT), ('Skip', self.next_step, tk.RIGHT)],
                    'Save position', self.save_step, dots)

    def draw_picture(self):
        """Left: the sets, shaped like the table you ticked. Right: the cavities of a set. Target = blue."""
        target_set, target_row, target_column = self.target
        self.heading.config(text=display_name(*self.target))
        canvas = self.canvas
        canvas.delete('all')
        positions = {name: table_position(name) for name in self.map.set_names()}
        n_set_rows = max(r for r, _ in positions.values()) + 1
        n_set_columns = max(c for _, c in positions.values()) + 1
        letters, numbers = self.map.row_letters(), self.map.columns()
        left_width, gap = n_set_columns * CELL + 2, 40
        canvas.config(width=left_width + gap + len(letters) * PILL_PITCH_X + 2,
                      height=max(n_set_rows * CELL, len(numbers) * PILL_PITCH_Y) + 8)

        for name, (r, c) in positions.items():
            x, y = c * CELL + 2, r * CELL + 2
            colour = ACCENT if name == target_set else (SAVED_FILL if self.map.set_has_saved(name) else RAISED)
            rounded_rectangle(canvas, x, y, x + CELL - 3, y + CELL - 3, 5, fill=colour)
            canvas.create_text(x + (CELL - 3) / 2, y + (CELL - 3) / 2, text=name, font=('TkDefaultFont', 8),
                               fill=ON_ACCENT if name == target_set else MUTED)

        canvas.create_text(left_width + gap / 2, 14, text='>', fill=MUTED, font=('TkDefaultFont', 16))
        for x_index, row in enumerate(letters):            # letters = vertical lines, left to right
            for y_index, column in enumerate(numbers):     # numbers count down each line
                x, y = left_width + gap + x_index * PILL_PITCH_X + 2, y_index * PILL_PITCH_Y + 4
                is_target = (row, column) == (target_row, target_column)
                item = canvas.create_line(x + PILL_HEIGHT / 2, y + PILL_HEIGHT / 2,
                                          x + PILL_WIDTH - PILL_HEIGHT / 2, y + PILL_HEIGHT / 2,
                                          width=PILL_HEIGHT if is_target else PILL_HEIGHT - 4, capstyle='round',
                                          fill=ACCENT if is_target else OFF_PILL)
                canvas.tag_bind(item, '<Button-1>', lambda event, row=row, column=column: self.pick(row, column))

    def pick(self, row: str, column: int):
        self.target = (self.target[0], row, column)
        self.draw_picture()

    def save_step(self):
        if not self.control.save_cavity(*self.target):
            self.step_message.config(text=self.control.last_message)       # not saved: stay on this page
            return
        self.next_step()

    def next_step(self):
        previous_kind = self.steps[self.step_index][3]
        self.step_index += 1
        self.note = ''
        # After the sets are done, bring the stage back to the first cavity, so that finding the
        # cavities inside that set starts from there.
        if self.step_index < len(self.steps) and self.steps[self.step_index][3] == 'inside' \
                and previous_kind == 'set':
            first_set, first_row, first_column, _ = self.steps[0]
            if self.control.go_to_saved(first_set, first_row, first_column):
                self.note = f'Moved back to {display_name(first_set, first_row, first_column)}.'
        self.show_step_page()

    def back(self):
        if self.step_index == 0:
            self.show_size_page()
        else:
            self.step_index -= 1
            self.show_step_page()

    def show_done_page(self):
        self.clear()
        self.text('Done', big=True, pady=(0, 6))
        if self.map.fit_problem():
            self.text(self.map.fit_problem(), muted=True)
        elif self.map.fit() is None:
            self.text('Some steps were skipped. Run Calibrate again.', muted=True)
        else:
            self.text('Click a cavity to go there.', muted=True)
        self.footer([('Back', self.back, tk.LEFT)], 'Start', self.close,
                    '  '.join('●' for _ in self.steps))
