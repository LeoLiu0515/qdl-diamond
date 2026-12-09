"""The setup, shown inside the main window (no pop-up), one page at a time like a phone's first start.

Start page (when a sample was set up before):
    Same sample     the sample from last time, put on the stage again (somewhere else, turned by
                    another angle): its layout is known, only the shift and the turn are missing.
    New sample      name it, tick the sets, choose the set size.
    Keep positions  the sample has not been moved: use the saved positions as they are.
The first time (nothing set up yet) the setup starts at the name page.

Then you choose the reference cavities yourself, one at a time: "Reference point 1 of 5": click a cavity
on the map (one you can reach), centre on it with the stage, save; then "Reference point 2", and so on.
It is 5 cavities for a new sample and 3 for the same sample put back; after the last one the setup is
done. Whatever the cavities did not measure (the stage could not reach everywhere) is taken from a
typical layout. Until then the map is only a schematic. The map and the stage controls stay in the
window the whole time.
"""
import math
import os
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import (MAX_COLUMNS, MAX_ROWS, display_name,
                                                      set_name_at, table_position)
from qdlutils.applications.qdlmove.style import (ACCENT, BG, ERROR, FONTS, HOVER, MAP_DOT, MAP_DOT_ROUGH, MUTED,
                                                 RAISED, TEXT, hand, make_card,
                                                 rounded_rectangle)

TEXT_WIDTH = 240                          # long lines wrap at this width (pixels)
TILE, TILE_GAP = 24, 5                    # the tiles of the sets table (pixels)
MAX_LINES, MAX_NUMBERS = 6, 15            # the biggest set the size picker can describe (samples so far: 3 x 8 to 5 x 13)
SIZE_TILE, SIZE_GAP = 13, 3               # the tiles of the size picker (pixels)


def make_steps(cavity_map):
    """A good choice of reference cavities (the sets farthest apart and two inside one set), as a list of
    (set, row, column, what-it-is). The setup no longer uses it: the user chooses; kept as a suggestion."""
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


CARD_WIDTH, CARD_HEIGHT = 270, 262      # the two cards on the start screen
CARD_FILL, CARD_EDGE = '#141414', '#333333'


def make_card_canvas(parent, title: str, picture, main: bool):
    """A card: rounded box, a small picture and a title. Widgets are added by the caller."""
    card = tk.Canvas(parent, width=CARD_WIDTH, height=CARD_HEIGHT, bg=BG, highlightthickness=0)
    rounded_rectangle(card, 1, 1, CARD_WIDTH - 1, CARD_HEIGHT - 1, 14, fill=CARD_FILL,
                      outline=ACCENT if main else CARD_EDGE, width=2 if main else 1)
    picture(card, 24, 18, CARD_WIDTH - 48, 100)
    card.create_text(24, 142, text=title, anchor='w', fill=TEXT, font=FONTS['title'])
    return card


def draw_same_sample(canvas, x0, y0, width, height):
    """The sample, turned a little (it was put on the stage again), with the 3 cavities to find in blue."""
    middle_x, middle_y, turn = x0 + width / 2, y0 + height / 2, math.radians(-7)

    def at(x, y):
        dx, dy = x - middle_x, y - middle_y
        return (middle_x + dx * math.cos(turn) - dy * math.sin(turn), middle_y + dx * math.sin(turn) + dy * math.cos(turn))
    set_w, set_h, gap = 46, 32, 10
    left = middle_x - set_w - gap / 2
    top = middle_y - (3 * set_h + 2 * gap) / 2
    blue = {(0, 0), (1, 1), (2, 0)}                       # like 11, 22, 51: the sets farthest apart
    for down in range(3):
        for across in range(2):
            sx, sy = left + across * (set_w + gap), top + down * (set_h + gap)
            for line in range(4):
                for number in range(5):
                    x, y = sx + 5 + line * 11, sy + 4 + number * 6
                    first = (line, number) == (0, 0) and (down, across) in blue
                    (ax, ay), (bx, by) = at(x, y), at(x + 7, y)
                    canvas.create_line(ax, ay, bx, by, width=4 if first else 3, capstyle='round',
                                       fill=ACCENT if first else MAP_DOT)


def draw_new_sample(canvas, x0, y0, width, height):
    """The tick table: which sets the sample has."""
    tile, gap = 22, 6
    columns, rows = 4, 4
    left = x0 + (width - columns * tile - (columns - 1) * gap) / 2
    top = y0 + (height - rows * tile - (rows - 1) * gap) / 2
    ticked = {(0, 0), (1, 0), (2, 0), (3, 0), (1, 1), (2, 1), (3, 1)}
    for r in range(rows):
        for c in range(columns):
            x, y = left + c * (tile + gap), top + r * (tile + gap)
            rounded_rectangle(canvas, x, y, x + tile, y + tile, 5, fill=MAP_DOT if (r, c) in ticked else RAISED)


class WideScreen(ttk.Frame):
    """A page that covers the map and the middle column (used before a sample is chosen: nothing is
    known about where it is yet). The stage controls stay usable on the right. Put widgets in .body"""

    def __init__(self, wizard):
        self.wizard = wizard
        middle = wizard.card.master.master                # the middle column
        super().__init__(middle.master, style='Window.TFrame')
        # Cover everything left of the stage controls. On the first start the columns are not laid
        # out yet, so follow the middle column whenever it gets its real place.
        fit = lambda event=None: self.winfo_exists() and self.place(
            x=0, y=0, width=middle.winfo_x() + middle.winfo_width(), relheight=1.0)
        fit()
        self.follow = middle.bind('<Configure>', fit, add='+')
        self.middle = middle
        self.body = ttk.Frame(self, style='Window.TFrame')
        self.body.place(relx=0.5, rely=0.45, anchor='center')

    def destroy(self):
        try:
            self.middle.unbind('<Configure>', self.follow)
        except tk.TclError:
            pass                                          # the window is being closed
        super().destroy()


class NameScreen(WideScreen):
    """A new sample: its name (so everyone can find their own sample on the start screen)."""

    def __init__(self, wizard):
        super().__init__(wizard)
        body = self.body
        ttk.Label(body, text='Name your sample', style='Title.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 16])
        self.entry = ttk.Entry(body, width=44)
        self.entry.pack(side=tk.TOP, anchor='w', ipady=4)
        # Typing a name must not move the stage: leave out the window's arrow / + - keys here
        self.entry.bindtags((str(self.entry), 'TEntry'))
        self.entry.bind('<Return>', lambda event: wizard.after_name_page())
        self.entry.focus_set()
        self.message = ttk.Label(body, text='', style='Status.TLabel', foreground=ERROR, wraplength=420)
        self.message.pack(side=tk.TOP, anchor='w', pady=[8, 0])
        buttons = ttk.Frame(body, style='Window.TFrame')
        buttons.pack(side=tk.TOP, anchor='w', pady=[14, 0])
        ttk.Button(buttons, text='Continue', style='Accent.TButton', command=wizard.after_name_page).pack(
            side=tk.LEFT, ipadx=30)
        ttk.Button(buttons, text='Back', style='Link.TButton', command=wizard.show_start_page).pack(
            side=tk.LEFT, padx=[20, 0])


class StartScreen(WideScreen):
    """The first thing you see: which sample is on the stage. Pick your saved sample from the list,
    or set up a new one."""

    def __init__(self, wizard):
        super().__init__(wizard)
        library = wizard.control.library
        self.samples = library.samples()
        body = self.body
        title = 'Which sample is on the stage?' if self.samples else 'Welcome'
        ttk.Label(body, text=title, style='Title.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 20])
        cards = ttk.Frame(body, style='Window.TFrame')
        cards.pack(side=tk.TOP, anchor='w')

        inner = CARD_WIDTH - 48
        if self.samples:
            card = make_card_canvas(cards, 'Saved sample', draw_same_sample, main=True)
            card.pack(side=tk.LEFT, padx=[0, 18])
            self.choice = tk.StringVar(value=self.samples[0].name)
            names = ttk.Combobox(card, textvariable=self.choice, values=[m.name for m in self.samples],
                                 state='readonly', style='Card.TCombobox')
            card.create_window(24, 160, window=names, anchor='nw', width=inner)
            use = ttk.Button(card, text='Use this sample', style='Accent.TButton', command=self.use)
            card.create_window(24, CARD_HEIGHT - 20, window=use, anchor='sw', width=inner)
            names.bind('<<ComboboxSelected>>', lambda event: self.show_info())

        card = make_card_canvas(cards, 'New sample', draw_new_sample, main=not self.samples)
        card.pack(side=tk.LEFT)
        new = ttk.Button(card, text='Set up a new sample', style='TButton' if self.samples else 'Accent.TButton',
                         command=wizard.choose_new)
        card.create_window(24, CARD_HEIGHT - 20, window=new, anchor='sw', width=inner)

        # Only for the sample that was on the stage last time
        self.keep = ttk.Button(body, text='Not moved: keep positions',
                               style='Link.TButton', command=wizard.close)
        if self.samples:
            self.show_info()

    def show_info(self):
        """'Not moved' is offered only for the sample that was on the stage last time."""
        sample = next(m for m in self.samples if m.name == self.choice.get())
        if sample is self.samples[0] and sample.points:
            self.keep.pack(side=tk.TOP, anchor='w', pady=[16, 0])
        else:
            self.keep.pack_forget()

    def use(self):
        self.wizard.choose_saved(self.choice.get())


class CalibrationWizard():

    def __init__(self, parent: tk.Misc, control, on_close, new: bool = False):
        self.control = control            # the CavityControl (control.map is the sample on the stage)
        self.on_close = on_close          # called when the setup is over (the main view comes back)
        self.target = None                # (set, row, column) to find on the page shown (None on other pages)
        self.note = ''                    # a short line shown on the page (e.g. "Moved back to 11A01")
        self.mode = 'new'                 # 'new' sample or the 'same' sample placed again
        self.page = None                  # which page is shown (the map stays empty on start, name, table)
        self.created = None               # a sample made on the name page (removed again if left empty)
        self.card = make_card(parent, '')
        self.outer = self.card.master
        if new:
            self.choose_new()
        else:
            self.show_start_page()

    @property
    def map(self):
        return self.control.map           # changes when another sample is chosen

    # ---------- small helpers ----------
    def close(self):
        self.leave_start_page()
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
        """While reference cavities are chosen, any cavity of the map can be clicked."""
        return self.page == 'steps'

    def pick(self, key):
        """A click on the map: this is the next reference cavity (or another one instead of the one chosen)."""
        if not self.can_pick(key):
            return
        self.set_target(key)
        # If the layout is known (the same sample, or enough cavities found already) the stage goes
        # near it, so only the fine-tuning is left.
        x, y, z, kind, _ = self.map.lookup(*key)
        if kind in ('guessed', 'saved') and self.map.position_source() != 'prior':     # (not from a typical layout)
            self.control.move_to(key, x, y, z, kind)
        self.show_locate_page()

    # ---------- the start page ----------
    def show_page(self, page: str):
        """Note which page is shown, and let the map show or hide itself."""
        self.page = page
        self.control.redraw_map()

    def show_start_page(self):
        self.clear()
        self.set_target(None)
        self.forget_empty_new_sample()
        self.leave_start_page()
        self.show_page('start')
        self.start_screen = StartScreen(self)

    def forget_empty_new_sample(self):
        """A sample that was named but never set up (you went back): do not keep it in the list."""
        sample = self.created
        if sample is not None and not sample.configured and not sample.points and sample.path \
                and os.path.exists(sample.path):
            os.remove(sample.path)
            last = self.control.library.last()
            self.control.map = last if last is not None else self.control.map
        self.created = None

    def leave_start_page(self):
        """Take away the wide page (start screen or name page) if one is shown."""
        screen = getattr(self, 'start_screen', None)
        if screen is not None:
            screen.destroy()
            self.start_screen = None

    def put_aside(self, keep_layout: bool):
        """Start from no saved positions; the old ones go to a copy of the file."""
        backup = self.map.start_over(keep_layout=keep_layout)
        self.note = f'Old positions were put aside in {os.path.basename(backup)}.' if backup else ''
        self.control.redraw()

    def choose_saved(self, name: str):
        """A saved sample: find 3 cavities (or, if its setup was never finished, continue it)."""
        self.control.open_sample(name)
        if self.map.layout is not None:
            self.choose_same()
        else:
            self.leave_start_page()
            self.mode = 'new'
            self.show_table_page()

    def choose_same(self):
        self.leave_start_page()
        self.mode = 'same'
        self.page = 'steps'
        self.put_aside(keep_layout=True)
        self.show_choose_page()

    def choose_new(self):
        self.leave_start_page()
        self.show_name_page()

    # ---------- a new sample: its name ----------
    def show_name_page(self):
        self.clear()
        self.set_target(None)
        self.leave_start_page()
        self.show_page('name')
        self.start_screen = self.name_screen = NameScreen(self)

    def after_name_page(self):
        problem = self.control.new_sample(self.name_screen.entry.get())
        if problem:
            self.name_screen.message.config(text=problem)
            return
        self.leave_start_page()
        self.created = self.map
        self.mode = 'new'
        self.show_table_page()

    # ---------- page 1: tick the sets ----------
    def show_table_page(self):
        self.clear()
        self.set_target(None)
        self.show_page('table')            # the map stays empty until the sets are ticked
        self.text('Tick your sets', 'Title.TLabel', pady=(0, 14))
        existing = {table_position(name) for name in self.map.set_names()} if self.map.configured else {(0, 0)}
        self.tile_map = TileMap(self.card, MAX_ROWS, MAX_COLUMNS, existing)
        self.tile_map.pack(side=tk.TOP, anchor='w')
        self.ticks = self.tile_map.vars
        self.table_message = self.text('', pady=(10, 0))
        self.footer('Continue', self.after_table_page, [('Back', self.show_start_page, tk.LEFT)])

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
        self.show_page('size')             # now the ticked sets are known: the map shows them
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
        self.show_choose_page()

    # ---------- the reference cavities, one at a time ----------
    def found(self) -> int:
        """How many reference cavities are saved so far."""
        return len(self.map.points)

    def show_choose_page(self):
        """"Reference point k of N": click a cavity on the map. After the last one the setup is done."""
        same = self.mode == 'same'
        total = self.map.reference_count(same)
        keys = list(self.map.points)
        if len(keys) >= total:
            self.show_done_page()
            return
        self.clear()
        self.set_target(None)
        self.show_page('steps')            # the map is a schematic: any cavity can be clicked
        self.text(f'Reference point {len(keys) + 1}', 'Title.TLabel', pady=(0, 2))
        self.text(f'of {total}', 'Muted.TLabel', pady=(0, 14))
        self.text('Click a cavity on the map.' + (' Far apart is more accurate.' if not keys else ''), pady=(0, 6))
        if self.control.is_test_version():            # fake stages: made-up measurements for the demo
            ttk.Button(self.card, text='Fill all with test data', command=self.fill_all_with_test_data).pack(
                side=tk.TOP, fill=tk.X, pady=[18, 0], ipady=2)
        if not keys:
            row = ttk.Frame(self.card, style='Card.TFrame')
            row.pack(side=tk.TOP, fill=tk.X, pady=[14, 0])
            ttk.Button(row, text='Back', style='Link.TButton',
                       command=self.show_start_page if same else self.show_size_page).pack(side=tk.LEFT)

    def show_locate_page(self):
        """The cavity that was clicked: centre on it with the stage, then save."""
        self.clear()
        key = self.target
        saved_before = self.map.is_saved(*key)
        total = self.map.reference_count(self.mode == 'same')
        self.text('Measure again' if saved_before else f'Reference point {self.found() + 1} of {total}', 'Muted.TLabel', pady=(0, 2))
        self.text(display_name(*key), 'Hero.TLabel', pady=(0, 4))
        self.text('Centre on the signal, then save.', pady=(0, 6))
        self.step_message = self.text('', pady=(0, 0))
        self.step_message.config(foreground=ERROR)
        self.footer('Save position', self.save_step, [('Choose another', self.show_choose_page, tk.LEFT)])
        if self.control.is_test_version():            # fake stages: made-up measurements for the demo
            ttk.Button(self.card, text='Use test data', command=self.use_test_data).pack(side=tk.TOP, fill=tk.X, pady=[18, 0], ipady=2)

    def use_test_data(self):
        """Test version: the stage goes where a made-up sample has this cavity, and it is saved."""
        self.control.use_test_data(self.target)
        self.save_step()

    def fill_all_with_test_data(self):
        """Test version: every reference cavity still missing is chosen, found (made-up) and saved."""
        same = self.mode == 'same'
        wanted = [(name, *self.map.first_cavity()) for name in self.map.anchor_sets()] if same \
            else [key[:3] for key in make_steps(self.map)]
        total = self.map.reference_count(same)
        for key in wanted:
            if len(self.map.points) >= total:
                break
            if not self.map.is_saved(*key):
                self.control.use_test_data(key)
                self.control.save_cavity(*key)
        self.show_choose_page()                       # all found: the setup is done

    def save_step(self):
        if not self.control.save_cavity(*self.target):
            self.step_message.config(text=self.control.last_message)       # not saved: stay on this page
            return
        self.show_choose_page()

    def show_done_page(self):
        self.clear()
        self.set_target(None)
        problem = self.map.fit_problem() or (
            'Not enough positions yet.' if self.map.model_vectors() is None else None)
        self.show_page('problem' if problem else 'done')     # all found: the exact map (if it is usable)
        if problem:
            # Not usable: say why. Nothing can be worked out from these positions, so clicking a cavity
            # would not go anywhere; the main button starts the reference cavities again.
            self.text("Can't use these positions", 'Title.TLabel', pady=(0, 8))
            self.text(problem, pady=(0, 6)).config(foreground=ERROR)
            self.footer('Start again', self.redo, [('Close', self.close, tk.LEFT)])
            return
        estimated = self.map.finish_setup()                 # keeps the layout for next time
        self.text('Done', 'Hero.TLabel', pady=(0, 6))
        if estimated:
            self.text('Part of the sample was not measured, so far cavities are less accurate.', 'Muted.TLabel')
        self.footer('Start', self.close, [])

    def redo(self):
        """Start the reference cavities again from the first (the positions found so far are put aside)."""
        self.put_aside(keep_layout=(self.mode == 'same'))
        self.show_choose_page()
