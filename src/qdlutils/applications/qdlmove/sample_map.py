"""A live map of the sample, like a navigation view.

It draws every set (an outline) and every cavity (a dot) where the stage would have to be to
see it, and a blue marker for where the stage is right now. Move the stage, and the marker moves.
Bright dots are cavities whose position you saved; grey dots are worked out by the program.

Before the setup is done the map shows a rough picture of the sample; it becomes exact as you save
positions. Up on the map is up in the stage coordinates (y gets bigger upwards), the same way the sets are numbered on the sample.
"""
import math
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import display_name
from qdlutils.applications.qdlmove.style import (ACCENT, BG, MAP_DOT, MAP_DOT_ROUGH, MAP_SET_FILL, MAP_SET_LINE,
                                                 MAP_SAVED, MUTED, make_card)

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
        self.screen = None                # function: stage (x, y) -> canvas (x, y)
        self.rough = True                 # True until the setup has found the real layout
        self.redraw()
        self.tick()

    # ---------- the sample (only redrawn when the saved positions change) ----------
    def redraw(self):
        cavity_map = self.control.map
        canvas = self.canvas
        canvas.delete('all')
        rows, columns = cavity_map.row_letters(), cavity_map.columns()
        fitted = cavity_map.fit() is not None

        # Where every cavity is. Once the setup has found enough positions this is the real
        # (fitted) layout; before that it is a rough picture of the sample, fixed on the first
        # saved cavity (or, if nothing is saved yet, on where the stage is now).
        self.positions, kinds = {}, {}
        if not fitted:
            saved = sorted(cavity_map.points)
            if saved:
                anchor_key = saved[0]
                anchor_xy = (cavity_map.points[anchor_key]['x'], cavity_map.points[anchor_key]['y'])
            else:
                anchor_key = (cavity_map.set_names()[0], rows[0], columns[0])
                try:
                    anchor_xy = tuple(float(v) for v in self.control.current_position()[:2])
                except (AttributeError, TypeError, ValueError):
                    anchor_xy = (0.0, 0.0)
        for set_name in cavity_map.set_names():
            for row in rows:
                for column in columns:
                    key = (set_name, row, column)
                    if cavity_map.is_saved(*key):
                        self.positions[key] = (cavity_map.points[key]['x'], cavity_map.points[key]['y'])
                        kinds[key] = 'saved'
                    elif fitted:
                        self.positions[key] = cavity_map.lookup(*key)[:2]
                        kinds[key] = 'guessed'
                    else:
                        self.positions[key] = cavity_map.rough_position(key, anchor_key, anchor_xy)
                        kinds[key] = 'rough'
        self.rough = not fitted

        xs = [x for x, _ in self.positions.values()]
        ys = [y for _, y in self.positions.values()]
        x_min, x_max, y_min, y_max = min(xs), max(xs), min(ys), max(ys)
        scale = min((WIDTH - 2 * MARGIN) / max(x_max - x_min, 1), (HEIGHT - 2 * MARGIN) / max(y_max - y_min, 1))
        x_offset = (WIDTH - (x_max - x_min) * scale) / 2
        y_offset = (HEIGHT - (y_max - y_min) * scale) / 2
        self.screen = lambda x, y: (x_offset + (x - x_min) * scale, y_offset + (y_max - y) * scale)

        # the sets: an outline around the four corner cavities, a little bigger, with the set name
        for set_name in cavity_map.set_names():
            corners = [self.positions[(set_name, row, column)] for row, column in
                       [(rows[0], columns[0]), (rows[-1], columns[0]), (rows[-1], columns[-1]), (rows[0], columns[-1])]]
            centre_x = sum(x for x, _ in corners) / 4
            centre_y = sum(y for _, y in corners) / 4
            points = []
            for x, y in corners:
                points += self.screen(centre_x + (x - centre_x) * 1.14, centre_y + (y - centre_y) * 1.14)
            canvas.create_polygon(points, fill=MAP_SET_FILL, outline=MAP_SET_LINE)
            # the set name, inside the outline at the top left (A1 corner)
            canvas.create_text(points[0] + 5, points[1] + 4, text=set_name, anchor='nw', fill=MUTED,
                               font=('TkDefaultFont', 8))

        # the cavities, drawn like the real ones: small flat capsules, snapped to whole pixels so they
        # all look the same. Bright = saved, grey = worked out (dimmer while it is only a rough picture).
        for key, (x, y) in self.positions.items():
            sx, sy = (round(v) for v in self.screen(x, y))
            if kinds[key] == 'saved':
                half, thickness, colour = 5, 4, MAP_SAVED
            else:
                half, thickness, colour = 4, 3, MAP_DOT if kinds[key] == 'guessed' else MAP_DOT_ROUGH
            canvas.create_line(sx - half, sy, sx + half, sy, width=thickness, capstyle='round', fill=colour)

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
        rough = ' (rough)' if self.rough else ''
        self.coordinates.config(text=f'x {x:.1f}    y {y:.1f}{rough}')
        sx, sy = self.screen(x, y)
        edge = 12                                           # keep the whole marker inside the map
        off_map = not (edge <= sx <= WIDTH - edge and edge <= sy <= HEIGHT - edge)
        sx, sy = min(max(sx, edge), WIDTH - edge), min(max(sy, edge), HEIGHT - edge)
        self.canvas.create_oval(sx - 9, sy - 9, sx + 9, sy + 9, outline=ACCENT, width=1,
                                dash=(3, 3) if off_map else None, tags='marker')
        self.canvas.create_oval(sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5, fill=ACCENT, outline='', tags='marker')

        nearest = min(self.positions, key=lambda key: math.hypot(self.positions[key][0] - x,
                                                                  self.positions[key][1] - y))
        distance = math.hypot(self.positions[nearest][0] - x, self.positions[nearest][1] - y)
        if off_map:
            self.where.config(text='Off the map')
        else:
            self.where.config(text=display_name(*nearest) if distance <= NEAR_UM else 'Between cavities')
