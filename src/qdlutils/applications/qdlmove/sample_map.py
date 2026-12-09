"""The map of the sample: where every cavity is, and where the stage is now.

Every cavity is a small capsule, drawn where the stage would have to be to see it, grouped by set
with the set's name above. The white ring is the stage; it moves when the stage moves, and the set
it is in lights up. Blue capsules are cavities whose position was saved; grey ones are worked out.
The cavity you picked (or, during the setup, the one to find) is the bright blue one with a ring.

Click a cavity to go there. Up on the map is up in stage coordinates (y gets bigger upwards).
Before the setup is done the map is only a schematic picture (no ring: where the stage is cannot be
shown yet); the cavity to find is marked. When all reference cavities are found the map becomes exact.
"""
import math
import tkinter as tk

import numpy as np

from qdlutils.applications.qdlmove.cavity_map import ROUGH_STEPS, display_name, row_number, set_indices
from qdlutils.applications.qdlmove.style import (ACCENT, BG, MAP_DOT, MAP_DOT_HERE, MAP_DOT_ROUGH, MAP_MARKER,
                                                 MAP_SAVED, MAP_SET_LINE, MUTED, TEXT, hand, make_card, rounded_rectangle)

WIDTH, HEIGHT, MARGIN = 300, 600, 12
MAX_PITCH_PX = 16        # at most this many pixels from one cavity to the next down a line
IN_SET_UM = 60.0          # the set lights up when the stage is this close to one of its cavities
SET_FONT = ('TkDefaultFont', 10)
SET_FONT_HERE = ('TkDefaultFont', 10, 'bold')


class SampleMap:

    def __init__(self, parent: tk.Misc, control):
        self.control = control            # the CavityControl: it has the cavity map and knows where the stage is
        self.card = make_card(parent, '')
        self.canvas = tk.Canvas(self.card, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.TOP)
        self.positions = {}               # (set, row, column) -> stage (x, y)
        self.on_screen = {}               # (set, row, column) -> canvas (x, y)
        self.screen = None                # function: stage (x, y) -> canvas (x, y)
        self.rough = True                 # True until the setup has found the real layout
        self.problem = None               # a message when the saved positions look wrong
        self.focus = None                 # the picked cavity (drawn bright blue with a ring)
        self.hovered = None
        self.current_set = None
        self.canvas.bind('<Destroy>', self.stop)
        self.canvas.bind('<Motion>', lambda event: self.show_hover(self.cavity_at(event.x, event.y)))
        self.canvas.bind('<Leave>', lambda event: self.show_hover(None))
        self.canvas.bind('<Button-1>', self.mouse_click)
        self.redraw()
        self.tick()

    # ---------- the sample (only redrawn when the saved positions change) ----------
    def redraw(self):
        cavity_map = self.control.map
        canvas = self.canvas
        canvas.delete('all')
        self.shown = self.control.map_shown()
        if not self.shown:
            self.positions, self.on_screen, self.set_label = {}, {}, {}
            canvas.create_text(WIDTH / 2, HEIGHT / 2, text='Choose a sample', fill=MAP_DOT, font=SET_FONT)
            return
        rows, columns = cavity_map.row_letters(), cavity_map.columns()
        self.problem = cavity_map.fit_problem()          # saved positions that cannot be right

        # The straight-line formula for the whole sample: once the setup found enough positions it
        # is the fitted one; before that it is a rough picture, fixed on the first saved cavity
        # (or, if nothing is saved yet, on where the stage is now).
        # While the reference cavities are being found, nothing is known yet (even a good-looking fit
        # from the first one or two cavities is not exact): draw only a schematic of the sample, with
        # the cavity to find marked, and no stage ring. The exact map comes when they are all found.
        self.schematic = self.control.map_is_schematic()
        vectors = None if self.schematic else cavity_map.model_vectors()
        self.rough = vectors is None
        if self.rough:
            # the layout of this sample from last time if there is one, else a typical sample
            r = cavity_map.layout or cavity_map.prior_layout()
            step_down, step_across, step_number, step_letter = (np.array(r[k], dtype=float) for k in
                                                                ('set_down', 'set_across', 'number', 'letter'))
            # It is only a rough picture, so make the sets far enough apart for the size you chose
            for step, cavity_step, count in ((step_down, step_number, len(columns)),
                                             (step_across, step_letter, len(rows))):
                room = (count + 1.5) * np.linalg.norm(cavity_step)
                if np.linalg.norm(step) < room:
                    step *= room / np.linalg.norm(step)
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
        # turned back until the cavities of a line run straight down. Everything (cavities, the
        # stage ring) goes through the same turn.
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
        top = MARGIN + 16                                   # room above the first sets for their names
        # Fit the whole sample (plus half a capsule at each side) in the map, but never zoom in so far
        # that a cavity gets bigger than MAX_PITCH_PX (a sample with only one set would look huge).
        pitch_um = max(math.hypot(*step_number), 1e-9)
        letter_um = math.hypot(*step_letter) if len(rows) > 1 else pitch_um * 3
        scale = min((WIDTH - 2 * MARGIN) / max(x_max - x_min + 0.8 * letter_um, 1),
                    (HEIGHT - top - MARGIN) / max(y_max - y_min + pitch_um, 1),
                    MAX_PITCH_PX / pitch_um)
        x_offset = (WIDTH - (x_max - x_min) * scale) / 2
        y_offset = top + (HEIGHT - top - MARGIN - (y_max - y_min) * scale) / 2

        def screen(x, y):
            ux, uy = upright(x, y)
            return x_offset + (ux - x_min) * scale, y_offset + (y_max - uy) * scale
        self.screen = screen

        # Sizes come from the real spacing, so the picture has the proportions of the sample.
        letter_px = math.hypot(*step_letter) * scale if len(rows) > 1 else 24.0
        number_px = math.hypot(*step_number) * scale if len(columns) > 1 else 8.0
        self.thickness = thickness = max(2, round(0.5 * number_px))
        self.half = half = max(2, round((0.72 * letter_px - thickness) / 2))   # the round ends add `thickness`
        self.hit = (half + thickness / 2 + 2, max(number_px / 2, thickness / 2 + 2))
        self.on_screen = {key: tuple(round(v) for v in screen(*xy)) for key, xy in self.positions.items()}

        # The sets are told apart by the space between them; each name sits in the gap above its set.
        self.set_label = {}
        for set_name in cavity_map.set_names():
            tops = [self.on_screen[(set_name, row, columns[0])] for row in rows]
            x_middle = round(sum(x for x, _ in tops) / len(tops))
            y_top = round(min(y for _, y in tops) - thickness / 2 - 1)
            self.set_label[set_name] = canvas.create_text(x_middle, y_top, text=set_name, anchor='s', fill=MUTED,
                                                          font=SET_FONT)

        self.dot_colour = MAP_DOT_ROUGH if self.rough else MAP_DOT
        for key, (sx, sy) in self.on_screen.items():
            saved = kinds[key] == 'saved'
            canvas.create_line(sx - half, sy, sx + half, sy, width=thickness, capstyle='round',
                               fill=MAP_SAVED if saved else self.dot_colour,
                               tags=(f'set_{key[0]}', 'saved' if saved else 'dot'))
        self.current_set = None
        self.hovered = None
        self.draw_focus()

    # ---------- the picked cavity ----------
    def set_focus(self, key):
        """Show this cavity as the picked one (None: no cavity)."""
        self.focus = key
        self.draw_focus()

    def draw_focus(self):
        canvas = self.canvas
        canvas.delete('focus')
        if self.focus not in getattr(self, 'on_screen', {}):
            return
        sx, sy = self.on_screen[self.focus]
        half, thick = self.half, self.thickness
        canvas.create_line(sx - half, sy, sx + half, sy, width=thick + 2, capstyle='round', fill=ACCENT, tags='focus')
        reach_x, reach_y = self.hit
        rounded_rectangle(canvas, sx - reach_x - 2, sy - reach_y - 2, sx + reach_x + 2, sy + reach_y + 2, 4,
                          fill='', outline=ACCENT, width=2, tags='focus')
        canvas.tag_raise('marker')
        canvas.tag_raise('hover')

    # ---------- hover and click ----------
    def cavity_at(self, x: float, y: float):
        reach_x, reach_y = self.hit if self.on_screen else (0, 0)
        for key, (sx, sy) in self.on_screen.items():
            if abs(x - sx) <= reach_x and abs(y - sy) <= reach_y:
                return key if self.control.map_can_pick(key) else None
        return None

    def show_hover(self, key):
        """A thin ring around the cavity under the mouse, and its name."""
        if key == self.hovered:
            return
        self.hovered = key
        canvas = self.canvas
        canvas.delete('hover')
        canvas.config(cursor=hand(canvas) if key else '')     # the pointing hand only over a cavity you can pick
        if key is None:
            return
        sx, sy = self.on_screen[key]
        reach_x, reach_y = self.hit
        rounded_rectangle(canvas, sx - reach_x - 2, sy - reach_y - 2, sx + reach_x + 2, sy + reach_y + 2, 4,
                          fill='', outline=TEXT, width=1, tags='hover')
        name = canvas.create_text(sx, sy - reach_y - 6, text=display_name(*key), anchor='s', fill=TEXT,
                                  font=SET_FONT_HERE, tags='hover')
        x1, y1, x2, y2 = canvas.bbox(name)
        if y1 < 2:                                          # no room above (top row): put the name below
            canvas.coords(name, sx, sy + reach_y + 6)
            canvas.itemconfig(name, anchor='n')
        x1, y1, x2, y2 = canvas.bbox(name)
        canvas.move(name, max(8 - x1, min(0, WIDTH - 8 - x2)), 0)      # keep it inside the map
        x1, y1, x2, y2 = canvas.bbox(name)
        back = rounded_rectangle(canvas, x1 - 6, y1 - 2, x2 + 6, y2 + 2, 5, fill=BG, outline=MAP_SET_LINE,
                                 tags='hover')
        canvas.tag_raise(name, back)

    def mouse_click(self, event):
        key = self.cavity_at(event.x, event.y)
        if key is not None:
            self.control.map_click(key)

    # ---------- the stage (every moment) ----------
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

    def light_up(self, set_name):
        """Make the set the stage is in stand out: brighter cavities and a white name."""
        if set_name == self.current_set:
            return
        canvas = self.canvas
        if self.current_set in self.set_label:
            canvas.itemconfig(f'set_{self.current_set}&&dot', fill=self.dot_colour)
            canvas.itemconfig(self.set_label[self.current_set], fill=MUTED, font=SET_FONT)
        if set_name in self.set_label:
            canvas.itemconfig(f'set_{set_name}&&dot', fill=MAP_DOT_HERE)
            canvas.itemconfig(self.set_label[set_name], fill=TEXT, font=SET_FONT_HERE)
        self.current_set = set_name

    def update_marker(self):
        self.canvas.delete('marker')
        if not getattr(self, 'shown', True) or not self.positions:
            return
        if self.rough:                                      # only a picture, not where things really are:
            self.light_up(None)                             # no ring, and no set lit up
            return
        try:
            x, y, _ = self.control.current_position()
            x, y = float(x), float(y)
        except (AttributeError, TypeError, ValueError):
            return                                          # the axes have not been set yet
        sx, sy = self.screen(x, y)
        edge = 12                                           # keep the whole ring inside the map
        off_map = not (edge <= sx <= WIDTH - edge and edge <= sy <= HEIGHT - edge)
        sx, sy = min(max(sx, edge), WIDTH - edge), min(max(sy, edge), HEIGHT - edge)
        dash = (3, 3) if off_map else None                  # dashed: the stage is outside the map, this way
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=BG, width=5, tags='marker')
        self.canvas.create_oval(sx - 10, sy - 10, sx + 10, sy + 10, outline=MAP_MARKER, width=2, dash=dash,
                                tags='marker')
        self.canvas.tag_raise('hover')

        nearest = min(self.positions, key=lambda key: math.hypot(self.positions[key][0] - x,
                                                                  self.positions[key][1] - y))
        distance = math.hypot(self.positions[nearest][0] - x, self.positions[nearest][1] - y)
        self.light_up(nearest[0] if distance <= IN_SET_UM and not off_map else None)
