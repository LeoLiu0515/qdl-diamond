"""A live map of the sample, like a navigation view.

It draws every set (an outline) and every cavity (a small capsule) where the stage would have to be to
see it, and a blue marker for where the stage is right now. Move the stage, and the marker moves.
Bright dots are cavities whose position you saved; grey dots are worked out by the program.

Before the setup is done the map shows a rough picture of the sample; it becomes exact as you save
positions. Up on the map is up in the stage coordinates (y gets bigger upwards), the same way the sets are numbered on the sample.
"""
import math
import tkinter as tk

import numpy as np
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import ROUGH_STEPS, display_name, row_number, set_indices
from qdlutils.applications.qdlmove.style import (BG, ERROR, TEXT, MAP_DOT, MAP_DOT_ROUGH, MAP_MARKER, MAP_SAVED, MAP_SET_FILL,
                                                 MAP_SET_LINE, MUTED, make_card, rounded_rectangle)

WIDTH, HEIGHT, MARGIN = 250, 500, 12
NEAR_UM = 40.0            # "near 11A03" is only shown when the stage is this close to a cavity


class SampleMap:

    def __init__(self, parent: tk.Misc, control):
        self.control = control            # the CavityControl: it has the cavity map and knows where the stage is
        self.card = make_card(parent, '')
        self.canvas = tk.Canvas(self.card, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.TOP)
        self.where = ttk.Label(self.card, text='', style='Section.TLabel')
        self.where.pack(side=tk.TOP, anchor='w', pady=[8, 0])
        self.coordinates = ttk.Label(self.card, text='', style='Muted.TLabel')
        self.coordinates.pack(side=tk.TOP, anchor='w')
        self.positions = {}               # (set, row, column) -> (x, y)
        self.screen = None                # function: stage (x, y) -> canvas (x, y)
        self.rough = True                 # True until the setup has found the real layout
        self.problem = None               # a message when the saved positions look wrong
        self.canvas.bind('<Destroy>', self.stop)
        self.redraw()
        self.tick()

    # ---------- the sample (only redrawn when the saved positions change) ----------
    def redraw(self):
        cavity_map = self.control.map
        canvas = self.canvas
        canvas.delete('all')
        rows, columns = cavity_map.row_letters(), cavity_map.columns()
        self.problem = cavity_map.fit_problem()          # saved positions that cannot be right

        # The straight-line formula for the whole sample: once the setup found enough positions it
        # is the fitted one; before that it is a rough picture, fixed on the first saved cavity
        # (or, if nothing is saved yet, on where the stage is now).
        vectors = cavity_map.model_vectors()
        self.rough = vectors is None
        if self.rough:
            r = ROUGH_STEPS
            step_down, step_across, step_number, step_letter = (np.array(r[k]) for k in
                                                                ('set_down', 'set_across', 'number', 'letter'))
            saved = sorted(cavity_map.points)
            if saved:
                anchor_key = saved[0]
                anchor_xy = np.array([cavity_map.points[anchor_key]['x'], cavity_map.points[anchor_key]['y']])
            else:
                anchor_key = (cavity_map.set_names()[0], rows[0], columns[0])
                try:
                    anchor_xy = np.array([float(v) for v in self.control.current_position()[:2]])
                except (AttributeError, TypeError, ValueError):
                    anchor_xy = np.zeros(2)
            (i0, j0), column0, row0 = set_indices(anchor_key[0]), anchor_key[2], row_number(anchor_key[1])
            origin = anchor_xy - (i0 * step_down + j0 * step_across + (column0 - 1) * step_number + row0 * step_letter)
        else:
            origin, step_down, step_across, step_number, step_letter = vectors

        def stage_position(set_name, row, column):
            i, j = set_indices(set_name)
            return origin + i * step_down + j * step_across + (column - 1) * step_number + row_number(row) * step_letter

        # The map is drawn upright: the sample is a little rotated on the stage, so the picture is
        # turned back until the cavities of a line run straight down. Lines then really are straight
        # and rows line up. Everything (dots, outlines, the marker) goes through the same turn.
        for vector, wanted in ((step_number, -math.pi / 2), (step_down, -math.pi / 2),
                               (step_letter, 0.0), (step_across, 0.0)):
            if math.hypot(*vector) > 1e-9:
                turn = wanted - math.atan2(vector[1], vector[0])
                break
        else:
            turn = 0.0
        cos_t, sin_t = math.cos(turn), math.sin(turn)
        upright = lambda x, y: (x * cos_t - y * sin_t, x * sin_t + y * cos_t)

        self.positions, kinds = {}, {}
        for set_name in cavity_map.set_names():
            for row in rows:
                for column in columns:
                    key = (set_name, row, column)
                    self.positions[key] = tuple(stage_position(*key))
                    kinds[key] = 'saved' if cavity_map.is_saved(*key) else ('rough' if self.rough else 'guessed')

        shown = [upright(*xy) for xy in self.positions.values()]
        xs, ys = [x for x, _ in shown], [y for _, y in shown]
        x_min, x_max, y_min, y_max = min(xs), max(xs), min(ys), max(ys)
        top = MARGIN + 14                                   # room above the first sets for their names
        scale = min((WIDTH - 2 * MARGIN) / max(x_max - x_min, 1), (HEIGHT - top - MARGIN) / max(y_max - y_min, 1))
        x_offset = (WIDTH - (x_max - x_min) * scale) / 2
        y_offset = top + (HEIGHT - top - MARGIN - (y_max - y_min) * scale) / 2

        def screen(x, y):
            ux, uy = upright(x, y)
            return x_offset + (ux - x_min) * scale, y_offset + (y_max - uy) * scale
        self.screen = screen

        # Sizes are taken from the real spacing, so the picture has the proportions of the sample:
        # a cavity is a flat capsule about 70% as long as the distance between two lines, and about
        # half as thick as the distance between two cavities down a line. All whole pixels.
        letter_px = math.hypot(*step_letter) * scale if len(rows) > 1 else 24.0
        number_px = math.hypot(*step_number) * scale if len(columns) > 1 else 8.0
        thickness = max(2, round(0.5 * number_px))
        half = max(2, round((0.72 * letter_px - thickness) / 2))       # the round ends add `thickness` to the length

        # the sets: a soft rounded block around the cavities, its name above it
        for set_name in cavity_map.set_names():
            corners = [self.screen(*self.positions[(set_name, row, column)]) for row, column in
                       [(rows[0], columns[0]), (rows[-1], columns[0]), (rows[-1], columns[-1]), (rows[0], columns[-1])]]
            left = round(min(x for x, _ in corners) - half - 4)
            right = round(max(x for x, _ in corners) + half + 4)
            top_edge = round(min(y for _, y in corners) - number_px - 2)
            bottom = round(max(y for _, y in corners) + number_px + 2)
            rounded_rectangle(canvas, left, top_edge, right, bottom, 6, fill=MAP_SET_FILL, outline=MAP_SET_LINE)
            canvas.create_text((left + right) / 2, top_edge - 3, text=set_name, anchor='s', fill=MUTED,
                               font=('TkDefaultFont', 9))

        # the cavities (bright blue = saved, grey = worked out, darker while it is only a rough picture)
        for key, (x, y) in self.positions.items():
            sx, sy = (round(v) for v in self.screen(x, y))
            colour = MAP_SAVED if kinds[key] == 'saved' else (MAP_DOT if kinds[key] == 'guessed' else MAP_DOT_ROUGH)
            canvas.create_line(sx - half, sy, sx + half, sy, width=thickness, capstyle='round', fill=colour)

    # ---------- you are here (every moment) ----------
    def tick(self):
        try:
            self.update_marker()
            self.job = self.canvas.after(150, self.tick)
        except tk.TclError:
            pass                                          # the window was closed: stop updating

    def stop(self, tkinter_event=None):
        """Cancel the next update (called when the map is destroyed)."""
        job = getattr(self, 'job', None)
        if job is not None:
            try:
                self.canvas.after_cancel(job)
            except tk.TclError:
                pass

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
        dash = (3, 3) if off_map else None
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=BG, width=5, tags='marker')    # dark halo
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=MAP_MARKER, width=2, dash=dash, tags='marker')
        self.canvas.create_oval(sx - 5, sy - 5, sx + 5, sy + 5, fill=BG, outline='', tags='marker')
        self.canvas.create_oval(sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5, fill=MAP_MARKER, outline='', tags='marker')

        nearest = min(self.positions, key=lambda key: math.hypot(self.positions[key][0] - x,
                                                                  self.positions[key][1] - y))
        distance = math.hypot(self.positions[nearest][0] - x, self.positions[nearest][1] - y)
        if self.problem:
            self.where.config(text='Check saved positions', foreground=ERROR)
        elif off_map:
            self.where.config(text='Off the map', foreground=TEXT)
        else:
            self.where.config(text=display_name(*nearest) if distance <= NEAR_UM else 'Between cavities',
                              foreground=TEXT)
