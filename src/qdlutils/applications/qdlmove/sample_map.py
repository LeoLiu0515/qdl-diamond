"""A live map of the sample, like a navigation view.

It draws every set (an outline) and every cavity (a dot) where the stage would have to be to
see it, and a blue marker for where the stage is right now. Move the stage, and the marker moves.
Green dots are cavities whose position you saved; grey dots are worked out by the program.

The map appears once the setup has given the program enough positions. Up on the map is up in
the stage coordinates (y gets bigger upwards), the same way the sets are numbered on the sample.
"""
import math
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import display_name
from qdlutils.applications.qdlmove.style import ACCENT, BG, MUTED, OK, RAISED, TEXT, make_card

WIDTH, HEIGHT, MARGIN = 230, 470, 14
NEAR_UM = 40.0            # "near 11A03" is only shown when the stage is this close to a cavity


class SampleMap:

    def __init__(self, parent: tk.Misc, control):
        self.control = control            # the CavityControl: it has the cavity map and knows where the stage is
        self.card = make_card(parent, 'Map')
        self.canvas = tk.Canvas(self.card, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.TOP)
        self.where = ttk.Label(self.card, text='', style='Section.TLabel')
        self.where.pack(side=tk.TOP, anchor='w', pady=[8, 0])
        self.coordinates = ttk.Label(self.card, text='', style='Muted.TLabel')
        self.coordinates.pack(side=tk.TOP, anchor='w')
        self.positions = {}               # (set, row, column) -> (x, y)
        self.screen = None                # function: stage (x, y) -> canvas (x, y), or None if nothing to draw
        self.redraw()
        self.tick()

    # ---------- the sample (only redrawn when the saved positions change) ----------
    def redraw(self):
        cavity_map = self.control.map
        canvas = self.canvas
        canvas.delete('all')
        self.positions, kinds = {}, {}
        for set_name in cavity_map.set_names():
            for row in cavity_map.row_letters():
                for column in cavity_map.columns():
                    x, y, _, kind, _ = cavity_map.lookup(set_name, row, column)
                    if kind is not None:
                        self.positions[(set_name, row, column)] = (x, y)
                        kinds[(set_name, row, column)] = kind
        if not self.positions:
            self.screen = None
            canvas.create_text(WIDTH / 2, HEIGHT / 2, text='The map appears after the setup.', fill=MUTED,
                               width=WIDTH - 40, justify='center')
            return

        xs = [x for x, _ in self.positions.values()]
        ys = [y for _, y in self.positions.values()]
        x_min, x_max, y_min, y_max = min(xs), max(xs), min(ys), max(ys)
        scale = min((WIDTH - 2 * MARGIN) / max(x_max - x_min, 1), (HEIGHT - 2 * MARGIN) / max(y_max - y_min, 1))
        x_offset = (WIDTH - (x_max - x_min) * scale) / 2
        y_offset = (HEIGHT - (y_max - y_min) * scale) / 2
        self.screen = lambda x, y: (x_offset + (x - x_min) * scale, y_offset + (y_max - y) * scale)

        # the sets: an outline around the four corner cavities, a little bigger
        rows, columns = cavity_map.row_letters(), cavity_map.columns()
        for set_name in cavity_map.set_names():
            corners = [self.positions.get((set_name, row, column)) for row, column in
                       [(rows[0], columns[0]), (rows[-1], columns[0]), (rows[-1], columns[-1]), (rows[0], columns[-1])]]
            if None in corners:
                continue
            centre_x = sum(x for x, _ in corners) / 4
            centre_y = sum(y for _, y in corners) / 4
            points = []
            for x, y in corners:
                points += self.screen(centre_x + (x - centre_x) * 1.12, centre_y + (y - centre_y) * 1.12)
            canvas.create_polygon(points, fill='#242426', outline='#3A3A3C')

        # the cavities: green = saved, grey = worked out
        for key, (x, y) in self.positions.items():
            sx, sy = self.screen(x, y)
            saved = kinds[key] == 'saved'
            radius = 2.2 if saved else 1.2
            canvas.create_oval(sx - radius, sy - radius, sx + radius, sy + radius,
                               fill=OK if saved else '#636366', outline='')

    # ---------- you are here (every moment) ----------
    def tick(self):
        self.update_marker()
        self.canvas.after(150, self.tick)

    def update_marker(self):
        self.canvas.delete('marker')
        try:
            x, y, _ = self.control.current_position()
            x, y = float(x), float(y)
        except (AttributeError, TypeError, ValueError):
            return                                          # the axes have not been set yet
        self.coordinates.config(text=f'x {x:.1f}    y {y:.1f}')
        if self.screen is None:
            self.where.config(text='')
            return
        sx, sy = self.screen(x, y)
        sx, sy = min(max(sx, 4), WIDTH - 4), min(max(sy, 4), HEIGHT - 4)         # stay on the map
        self.canvas.create_oval(sx - 9, sy - 9, sx + 9, sy + 9, outline=ACCENT, width=1, tags='marker')
        self.canvas.create_oval(sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5, fill=ACCENT, outline='', tags='marker')

        nearest = min(self.positions, key=lambda key: math.hypot(self.positions[key][0] - x,
                                                                  self.positions[key][1] - y))
        distance = math.hypot(self.positions[nearest][0] - x, self.positions[nearest][1] - y)
        self.where.config(text=display_name(*nearest) if distance <= NEAR_UM else 'Between cavities')
