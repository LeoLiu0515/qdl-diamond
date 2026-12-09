"""A live map of the sample, like a navigation view.

It draws every cavity (a small capsule) where the stage would have to be to see it, grouped by set
with the set's name above, and a white marker for where the stage is right now. Move the stage, and the
marker moves; the set you are in lights up. Blue dots are cavities whose position you saved; grey dots
are worked out by the program.

Before the setup is done the map shows a rough picture of the sample; it becomes exact as you save
positions. Up on the map is up in the stage coordinates (y gets bigger upwards), the same way the sets are numbered on the sample.
"""
import math
import tkinter as tk

import numpy as np
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import ROUGH_STEPS, display_name, row_number, set_indices
from qdlutils.applications.qdlmove.style import (BG, ERROR, TEXT, MAP_DOT, MAP_DOT_HERE, MAP_DOT_ROUGH, MAP_MARKER,
                                                 MAP_SAVED, MAP_SET_LINE, MUTED, make_card, rounded_rectangle)

WIDTH, HEIGHT, MARGIN = 250, 500, 12
NEAR_UM = 40.0            # "near 11A03" is only shown when the stage is this close to a cavity
IN_SET_UM = 60.0          # the set lights up when the stage is this close to one of its cavities
SET_FONT = ('TkDefaultFont', 10)
SET_FONT_HERE = ('TkDefaultFont', 10, 'bold')


class SampleMap:

    def __init__(self, parent: tk.Misc, control):
        self.control = control            # the CavityControl: it has the cavity map and knows where the stage is
        self.card = make_card(parent, '')
        self.canvas = tk.Canvas(self.card, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.TOP)
        self.where = ttk.Label(self.card, text='', style='Section.TLabel')
        self.where.pack(side=tk.TOP, anchor='w', pady=[8, 0])
        self.details = ttk.Label(self.card, text='', style='Muted.TLabel', justify='left')   # hint + coordinates
        self.details.pack(side=tk.TOP, anchor='w', pady=[2, 0])
        self.positions = {}               # (set, row, column) -> (x, y)
        self.screen = None                # function: stage (x, y) -> canvas (x, y)
        self.rough = True                 # True until the setup has found the real layout
        self.problem = None               # a message when the saved positions look wrong
        self.canvas.bind('<Destroy>', self.stop)
        self.canvas.bind('<Motion>', self.mouse_move)
        self.canvas.bind('<Leave>', lambda event: self.show_hover(None))
        self.canvas.bind('<Button-1>', self.mouse_click)
        self.hovered = None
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

        # The sets are told apart by the space between them (no boxes: on the real sample the sets
        # are so close that a box and a name would not both fit). Each name sits in the gap above its set.
        self.set_of = {}                                   # set name -> its label item on the canvas
        for set_name in cavity_map.set_names():
            tops = [self.screen(*self.positions[(set_name, row, columns[0])]) for row in rows]
            x_middle = round(sum(x for x, _ in tops) / len(tops))
            y_top = round(min(y for _, y in tops) - thickness / 2 - 1)
            self.set_of[set_name] = canvas.create_text(x_middle, y_top, text=set_name, anchor='s', fill=MUTED,
                                                       font=SET_FONT, tags=('label',))

        # where each cavity is on screen, so a click can find it
        self.on_screen = {key: tuple(round(v) for v in self.screen(*xy)) for key, xy in self.positions.items()}
        self.hit = (half + thickness / 2 + 2, max(number_px / 2, thickness / 2 + 2))
        self.hovered = None

        # the cavities (bright blue = saved, grey = worked out, darker while it is only a rough picture)
        for key, (x, y) in self.positions.items():
            sx, sy = (round(v) for v in self.screen(x, y))
            kind = kinds[key]
            colour = MAP_SAVED if kind == 'saved' else (MAP_DOT if kind == 'guessed' else MAP_DOT_ROUGH)
            canvas.create_line(sx - half, sy, sx + half, sy, width=thickness, capstyle='round', fill=colour,
                               tags=(f'set_{key[0]}', 'saved' if kind == 'saved' else 'dot'))
        self.dot_colour = MAP_DOT if not self.rough else MAP_DOT_ROUGH
        self.current_set = None

    def light_up(self, set_name):
        """Make the set the stage is in stand out: brighter cavities and a white name."""
        if set_name == self.current_set:
            return
        canvas = self.canvas
        if self.current_set is not None:
            canvas.itemconfig(f'set_{self.current_set}&&dot', fill=self.dot_colour)
            canvas.itemconfig(self.set_of[self.current_set], fill=MUTED, font=SET_FONT)
        if set_name is not None:
            canvas.itemconfig(f'set_{set_name}&&dot', fill=MAP_DOT_HERE)
            canvas.itemconfig(self.set_of[set_name], fill=TEXT, font=SET_FONT_HERE)
        self.current_set = set_name

    # ---------- click a cavity on the map to go there ----------
    def clickable(self) -> bool:
        """Not while the setup is open (the cavity panel is hidden then) or the saved positions look wrong."""
        return self.control.gui.outer.winfo_ismapped() and not self.problem and not self.rough

    def cavity_at(self, x: float, y: float):
        if not self.clickable():
            return None
        reach_x, reach_y = self.hit
        for key, (sx, sy) in self.on_screen.items():
            if abs(x - sx) <= reach_x and abs(y - sy) <= reach_y:
                return key
        return None

    def mouse_move(self, event):
        self.show_hover(self.cavity_at(event.x, event.y))

    def show_hover(self, key):
        """A ring around the cavity under the mouse, with its name."""
        if key == self.hovered:
            return
        self.hovered = key
        canvas = self.canvas
        canvas.delete('hover')
        canvas.config(cursor='hand2' if key else '')
        if key is None:
            return
        sx, sy = self.on_screen[key]
        reach_x, reach_y = self.hit
        canvas.create_rectangle(sx - reach_x, sy - reach_y, sx + reach_x, sy + reach_y, outline=TEXT, width=1,
                                tags='hover')
        name = canvas.create_text(sx, sy - reach_y - 4, text=display_name(*key), anchor='s', fill=TEXT,
                                  font=SET_FONT_HERE, tags='hover')
        x1, y1, x2, y2 = canvas.bbox(name)
        if y1 < 0:                                          # no room above (top row): put the name below
            canvas.coords(name, sx, sy + reach_y + 4)
            canvas.itemconfig(name, anchor='n')
            x1, y1, x2, y2 = canvas.bbox(name)
        shift = max(6 - x1, min(0, WIDTH - 6 - x2))         # keep the name inside the map, left and right
        canvas.move(name, shift, 0)
        x1, y1, x2, y2 = canvas.bbox(name)
        back = rounded_rectangle(canvas, x1 - 5, y1 - 1, x2 + 5, y2 + 1, 4, fill=BG, outline=MAP_SET_LINE,
                                 tags='hover')
        canvas.tag_raise(name, back)

    def mouse_click(self, event):
        key = self.cavity_at(event.x, event.y)
        if key is not None:
            self.control.go_to_cavity(*key)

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
        coordinates = f'x {x:.1f}    y {y:.1f}{rough}'
        sx, sy = self.screen(x, y)
        edge = 12                                           # keep the whole marker inside the map
        off_map = not (edge <= sx <= WIDTH - edge and edge <= sy <= HEIGHT - edge)
        sx, sy = min(max(sx, edge), WIDTH - edge), min(max(sy, edge), HEIGHT - edge)
        dash = (3, 3) if off_map else None
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=BG, width=5, tags='marker')    # dark halo
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=MAP_MARKER, width=2, dash=dash, tags='marker')
        self.canvas.create_oval(sx - 5, sy - 5, sx + 5, sy + 5, fill=BG, outline='', tags='marker')
        self.canvas.create_oval(sx - 3.5, sy - 3.5, sx + 3.5, sy + 3.5, fill=MAP_MARKER, outline='', tags='marker')
        self.canvas.tag_raise('hover')                      # the name under the mouse stays on top

        nearest = min(self.positions, key=lambda key: math.hypot(self.positions[key][0] - x,
                                                                  self.positions[key][1] - y))
        distance = math.hypot(self.positions[nearest][0] - x, self.positions[nearest][1] - y)
        self.light_up(nearest[0] if distance <= IN_SET_UM and not off_map else None)
        if self.problem:
            self.where.config(text='Check saved positions', foreground=ERROR)
            self.details.config(text=coordinates)
        elif distance <= NEAR_UM and not off_map:
            self.where.config(text=display_name(*nearest), foreground=TEXT)
            self.details.config(text=coordinates)
        else:
            # not at a cavity: say which one is closest and how far, so you know where to head
            self.where.config(text='Off the map' if off_map else 'Between cavities', foreground=TEXT)
            self.details.config(text=f'Nearest {display_name(*nearest)}, {distance:.0f} \u00b5m away\n{coordinates}')
