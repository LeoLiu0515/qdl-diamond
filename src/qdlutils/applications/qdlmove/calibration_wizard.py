"""The setup, shown inside the main window (no pop-up), one page at a time like a phone's first start.

Start page (when a sample was set up before):
    Same sample     the sample from last time, put on the stage again (somewhere else, turned by
                    another angle): find 3 cavities, everything else is worked out from its layout.
    New sample      tick the sets, choose the set size, find 5 cavities.
    Keep positions  the sample has not been moved: use the saved positions as they are.
The first time (nothing set up yet) the setup starts at "tick the sets".

The program picks by itself which cavities to find (the sets farthest apart) and shows one page per
position. The cavity to find is marked on the map; the map and the stage controls stay in the window.
"""
import os
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import (MAX_COLUMNS, MAX_ROWS, display_name,
                                                      set_name_at, table_position)
from qdlutils.applications.qdlmove.style import (ACCENT, BG, ERROR, HOVER, RAISED, hand, make_card,
                                                 rounded_rectangle)

TEXT_WIDTH = 240                          # long lines wrap at this width (pixels)
TILE, TILE_GAP = 24, 5                    # the tiles of the sets table (pixels)
MAX_LINES, MAX_NUMBERS = 6, 15            # the biggest set the size picker can describe (samples so far: 3 x 8 to 5 x 13)
SIZE_TILE, SIZE_GAP = 13, 3               # the tiles of the size picker (pixels)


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


class TileMap(tk.Canvas):
    """A grid of tiles. Click a tile to switch it on (blue) or off. `vars` holds one 0/1 per tile."""

    def __init__(self, parent: tk.Misc, rows: int, columns: int, on: set):
        super().__init__(parent, width=columns * (TILE + TILE_GAP) - TILE_GAP, height=rows * (TILE + TILE_GAP) - TILE_GAP,
                         bg=BG, highlightthickness=0, cursor=hand(parent))
        self.vars = {(r, c): tk.IntVar(value=int((r, c) in on)) for r in range(rows) for c in range(columns)}
        self.hover = None
        self.bind('<Button-1>', self.click)
        self.bind('<Motion>', lambda event: self.set_hover(self.tile_at(event)))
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

    def set_hover(self, tile):
        if tile != self.hover:
            self.hover = tile
            self.draw()

    def draw(self):
        self.delete('all')
        for (r, c), var in self.vars.items():
            x, y = c * (TILE + TILE_GAP), r * (TILE + TILE_GAP)
            fill = ACCENT if var.get() else (HOVER if (r, c) == self.hover else RAISED)
            rounded_rectangle(self, x, y, x + TILE, y + TILE, 6, fill=fill)
            if var.get():
                self.create_text(x + TILE / 2, y + TILE / 2, text=set_name_at(r, c), fill='#FFFFFF',
                                 font=('TkDefaultFont', 9))


class SizePicker(tk.Canvas):
    """The lines (letters) of a set left to right and the cavities down each line.
    Click the LAST cavity (bottom right) and everything from the top-left to there turns blue."""

    def __init__(self, parent: tk.Misc, lines: int, numbers: int, on_change):
        pitch = SIZE_TILE + SIZE_GAP
        super().__init__(parent, width=MAX_LINES * pitch - SIZE_GAP, height=MAX_NUMBERS * pitch - SIZE_GAP,
                         bg=BG, highlightthickness=0, cursor=hand(parent))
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
                rounded_rectangle(self, x * pitch, y * pitch, x * pitch + SIZE_TILE, y * pitch + SIZE_TILE, 3, fill=fill)


class CalibrationWizard():

    def __init__(self, parent: tk.Misc, control, on_close):
        self.control = control            # the CavityControl
        self.map = control.map
        self.on_close = on_close          # called when the setup is over (the main view comes back)
        self.steps = []
        self.step_index = 0
        self.target = None                # (set, row, column) to find on the page shown (None on other pages)
        self.note = ''                    # a short line shown on the page (e.g. "Moved back to 11A01")
        self.mode = 'new'                 # 'new' sample or the 'same' sample placed again
        self.page = None                  # which page is shown ('start' hides the map: nothing is known yet)
        self.card = make_card(parent, '')
        self.outer = self.card.master
        if self.map.configured:
            self.show_start_page()
        else:
            self.show_table_page()        # nothing set up yet: straight to a new sample

    # ---------- small helpers ----------
    def close(self):
        self.page = None
        self.set_target(None)
        self.outer.destroy()
        self.on_close()

    def clear(self):
        for widget in self.card.winfo_children():
            widget.destroy()

    def set_target(self, key):
        """The cavity to find, marked on the map (None: nothing marked)."""
        self.target = key
        if self.control.sample_map is not None:
            self.control.sample_map.set_focus(key)

    def text(self, text: str, style: str = 'Status.TLabel', pady=(0, 8)):
        label = ttk.Label(self.card, text=text, style=style, wraplength=TEXT_WIDTH, justify='left')
        label.pack(side=tk.TOP, anchor='w', pady=pady)
        return label

    def footer(self, main_text: str, main_command, quiet_buttons: list):
        """The one blue button, and quiet text buttons under it (Back / Skip / Cancel)."""
        bottom = ttk.Frame(self.card, style='Card.TFrame')
        bottom.pack(side=tk.TOP, fill=tk.X, pady=[20, 0])
        ttk.Button(bottom, text=main_text, style='Accent.TButton', command=main_command).pack(
            side=tk.TOP, fill=tk.X, ipady=3)
        if quiet_buttons:
            row = ttk.Frame(bottom, style='Card.TFrame')
            row.pack(side=tk.TOP, fill=tk.X, pady=[6, 0])
            for text, command, side in quiet_buttons:
                ttk.Button(row, text=text, style='Link.TButton', command=command).pack(side=side)

    # ---------- the map, during the setup ----------
    def can_pick(self, key) -> bool:
        """On a step page, another cavity of the same set can be picked on the map."""
        return self.target is not None and key[0] == self.target[0]

    def pick(self, key):
        if self.can_pick(key):
            self.set_target(key)
            self.heading.config(text=display_name(*key))

    # ---------- the start page ----------
    def show_page(self, page: str):
        """Note which page is shown, and let the map show or hide itself."""
        self.page = page
        self.control.redraw_map()

    def show_start_page(self):
        self.clear()
        self.set_target(None)
        self.show_page('start')
        self.text('Setup', 'Muted.TLabel', pady=(0, 2))
        self.text('Which sample?', 'Title.TLabel', pady=(0, 16))
        same = self.map.layout is not None
        s = self.map.sample
        if same:
            ttk.Button(self.card, text='Same sample', style='Accent.TButton', command=self.choose_same).pack(
                side=tk.TOP, fill=tk.X, ipady=3)
            self.text(f'{len(s["sets"])} sets, {s["cavity_rows"]} \u00D7 {s["cavity_columns"]}. '
                      'Put on the stage again: find 3 cavities.', 'Muted.TLabel', pady=(6, 18))
        ttk.Button(self.card, text='New sample', style='TButton' if same else 'Accent.TButton',
                   command=self.choose_new).pack(side=tk.TOP, fill=tk.X, ipady=3)
        self.text('Tick the sets, set size, find 5 cavities.', 'Muted.TLabel', pady=(6, 18))
        if self.map.points:
            ttk.Button(self.card, text='Not moved: keep saved positions', style='Link.TButton',
                       command=self.close).pack(side=tk.TOP, anchor='w')

    def put_aside(self, keep_layout: bool):
        """Start from no saved positions; the old ones go to a copy of the file."""
        backup = self.map.start_over(keep_layout=keep_layout)
        self.note = f'Old positions were put aside in {os.path.basename(backup)}.' if backup else ''
        self.control.redraw()

    def choose_same(self):
        self.mode = 'same'
        self.page = 'steps'
        self.put_aside(keep_layout=True)
        self.steps = [(name, *self.map.first_cavity(), 'set') for name in self.map.anchor_sets()]
        self.step_index = 0
        self.show_step_page()

    def choose_new(self):
        self.mode = 'new'
        self.page = 'table'
        self.control.redraw_map()
        self.show_table_page()            # the old positions are put aside after the set size page

    # ---------- page 1: tick the sets ----------
    def show_table_page(self):
        self.clear()
        self.set_target(None)
        self.text('Setup', 'Muted.TLabel', pady=(0, 2))
        self.text('Tick your sets', 'Title.TLabel', pady=(0, 14))
        existing = {table_position(name) for name in self.map.set_names()} if self.map.configured else {(0, 0)}
        self.tile_map = TileMap(self.card, MAX_ROWS, MAX_COLUMNS, existing)
        self.tile_map.pack(side=tk.TOP, anchor='w')
        self.ticks = self.tile_map.vars
        self.table_message = self.text('', pady=(10, 0))
        buttons = [('Back', self.show_start_page, tk.LEFT)] if self.map.configured else []
        self.footer('Continue', self.after_table_page, buttons)

    def after_table_page(self):
        sets = [set_name_at(row, column) for (row, column), var in self.ticks.items() if var.get()]
        if not sets:
            self.table_message.config(text='Tick at least one set.', foreground=ERROR)
            return
        self.map.set_sample(sets)
        self.control.redraw()
        self.show_size_page()

    # ---------- page 2: how big is a set ----------
    def show_size_page(self):
        self.clear()
        self.set_target(None)
        self.text('Setup', 'Muted.TLabel', pady=(0, 2))
        self.text('Set size', 'Title.TLabel', pady=(0, 14))
        s = self.map.sample
        self.size = [s['cavity_rows'], s['cavity_columns']]
        self.size_picker = SizePicker(self.card, self.size[0], self.size[1], self.size_changed)
        self.size_picker.pack(side=tk.TOP, anchor='w')
        self.size_label = self.text('', 'Muted.TLabel', pady=(8, 0))
        self.size_changed(*self.size)
        self.footer('Continue', self.after_size_page, [('Back', self.show_table_page, tk.LEFT)])

    def size_changed(self, lines: int, numbers: int):
        self.size = [lines, numbers]
        self.size_label.config(text=f'A–{chr(ord("A") + lines - 1)}  ×  {numbers}')

    def after_size_page(self):
        self.map.set_cavity_size(*self.size)
        # Start from nothing: positions saved before (another time the sample was on the stage) would be
        # mixed up with the new ones. They are kept in a copy of the file, in case they are wanted back.
        self.put_aside(keep_layout=False)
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

        self.text(f'Step {self.step_index + 1} of {len(self.steps)}', 'Muted.TLabel', pady=(0, 2))
        self.heading = self.text('', 'Hero.TLabel', pady=(0, 4))
        self.set_target((set_name, row, column))
        self.heading.config(text=display_name(*self.target))
        self.text('Find the blue cavity on the map, centre on the signal, then save.', pady=(0, 6))
        self.text("Can't find it? Click another one in the same set.", 'Muted.TLabel', pady=(0, 6))
        if self.note:
            self.text(self.note, 'Muted.TLabel', pady=(0, 6))
        self.step_message = self.text(self.map.fit_problem() or '', pady=(0, 0))   # e.g. a set size that cannot be right
        self.step_message.config(foreground=ERROR)
        self.footer('Save position', self.save_step, [('Back', self.back, tk.LEFT), ('Skip', self.next_step, tk.RIGHT)])

    def save_step(self):
        if not self.control.save_cavity(*self.target):
            self.step_message.config(text=self.control.last_message)       # not saved: stay on this page
            return
        self.next_step()

    def next_step(self):
        previous_kind = self.steps[self.step_index][3]
        self.step_index += 1
        self.note = ''
        # Same sample: after the first cavity the layout says roughly where the next one is
        # (after two, exactly), so the stage is brought there; only fine-tuning is left.
        if self.mode == 'same' and self.step_index < len(self.steps) and self.map.points:
            next_set, next_row, next_column, _ = self.steps[self.step_index]
            x, y, z, kind, _ = self.map.lookup(next_set, next_row, next_column)
            if kind == 'guessed' and not self.control.move_stage(x, y, z):
                self.note = f'Moved close to {display_name(next_set, next_row, next_column)}. Fine-tune, then save.'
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
            self.show_start_page() if self.mode == 'same' else self.show_size_page()
        else:
            self.step_index -= 1
            self.show_step_page()

    def show_done_page(self):
        self.clear()
        self.set_target(None)
        self.text('Setup', 'Muted.TLabel', pady=(0, 2))
        self.text('Done', 'Hero.TLabel', pady=(0, 6))
        if self.map.fit_problem():
            self.text(self.map.fit_problem(), pady=(0, 6)).config(foreground=ERROR)
        elif self.map.model_vectors() is None:
            self.text('Some steps were skipped. Start a New Setup (File menu).', 'Muted.TLabel')
        else:
            self.text('Click a cavity on the map to go there.', 'Muted.TLabel')
        self.footer('Start', self.close, [('Back', self.back, tk.LEFT)])
