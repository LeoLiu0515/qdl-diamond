"""Remember where cavities are, and work out where the other ones are.

The sample is a grid of SETS (named 11, 12, 21, ... : first digit = how far down, second digit =
how far across). Every set is a grid of CAVITIES (row letter A, B, C, D and column number
1, 2, 3 ... 12). So 11A02 = set 11, row A, column 2.

What is stored: one file per sample (folder cavity_samples, in the folder you start the program
from), named after the sample. In it: the sample's name, when it was last used, which sets exist,
for every cavity you saved the position x, y (micros + piezos together, in um) and z (piezo z, in um),
how it was made up (micro x, y and piezo x, y, so the stage can be put back exactly as it was), and
the sample's layout (see 5).

How a position is worked out:
  1. The stage position of a cavity is a straight-line formula of five numbers:
         position = O + i*Sd + j*Sr + (column-1)*u + (row)*v
     i, j  = which set (counted from 0)         Sd, Sr = stage step to the next set down / across
     column, row = which cavity inside the set  u, v   = stage step to the next cavity right / down
     O = position of cavity A1 of set 11.
     The sample is a bit rotated, which is why the steps are not exactly along x and y.
  2. O, Sd, Sr, u, v are found from the cavities you saved (least squares: the best fit
     through all of them). You need 3 sets (not in one line) and 3 cavities of one set
     (not in one row or column). The setup (File > New Setup) works out which ones and walks you through it.
  3. The spacing is not perfectly even. So the guess is corrected by how much the nearest
     saved cavity differed from the formula.
  4. The diamond surface is tilted, so the focus (z) changes with position.
     With 3 or more saved z values we fit a plane  z = z0 + a*x + b*y.
  5. The SAME sample on another day: it sits somewhere else on the stage, turned by another angle,
     but the sample itself has not changed. So the five numbers of the last good fit are kept (the
     "layout", in the sample's file), and only the turn and the shift are found again: from 2 saved
     cavities (1 cavity gives the shift only, keeping last time's angle). Positions that do not
     match the layout (closer or farther apart than they should be) are reported.
"""
import math
import os
import re
import shutil
from datetime import datetime

import numpy as np
import yaml

# The table you tick in the setup has this many rows and columns.
MAX_ROWS, MAX_COLUMNS = 8, 8
# Before you set anything up: the sets of the lab sample (5 down on the left, 4 on the right),
# and 4 rows x 12 columns of cavities in every set (cells that do not exist are just never clicked).
MIN_STEP_UM = 5        # a step between neighbours shorter than this means several saved positions are the same place
MAX_SKEW_DEG = 12      # lines of a grid may be this far from a right angle before the positions look wrong
STATE_KEYS = ('micro_x', 'micro_y', 'piezo_x', 'piezo_y')
LAYOUT_KEYS = ('origin', 'set_down', 'set_across', 'number', 'letter')
MATCH_UM = 10.0          # same sample: saved positions may be off the layout by this much ...
MATCH_FRACTION = 0.005   # ... plus this fraction of their distance apart (the sample does not change size)
MIN_SPAN_UM = 50.0       # two positions closer than this cannot tell the angle
DEFAULT_SAMPLE = {'sets': ['11', '21', '31', '41', '51', '22', '32', '42', '52'],
                  'cavity_rows': 4, 'cavity_columns': 12}


# A rough layout, only used to DRAW the sample on the map before the setup has found the real
# positions. In um on the stage. The two set steps come from the 11/24 notes (sets lie about 400 um
# apart down and 409 um across, a little rotated). The steps inside a set are a guess.
ROUGH_STEPS = {'set_down': (15.0, -400.0), 'set_across': (409.0, 19.0),
               'number': (1.3, -30.0), 'letter': (89.9, 3.8)}


def display_name(set_name: str, row: str, column: int) -> str:
    return f'{set_name}{row}{column:02d}'          # e.g. 11A02


def row_number(row: str) -> int:
    return ord(row.upper()) - ord('A')             # A -> 0, B -> 1, ...


def set_indices(set_name: str):
    """'11' -> (0, 0)   '52' -> (4, 1)   = (how far down, how far across), counted from 0"""
    return int(set_name[0]) - 1, int(set_name[1:]) - 1


# The tick table and the pictures show the sets as they lie on the sample: table row = how far
# down, table column = how far across. So ticking column 1 rows 1-5 and column 2 rows 2-5
# means the sets 11 21 31 41 51 and 22 32 42 52.
def table_position(set_name: str):
    """'21' -> (row 1, column 0) of the tick table (counted from 0)"""
    return set_indices(set_name)


def set_name_at(table_row: int, table_column: int) -> str:
    """The set at a place of the tick table (both counted from 0): (1, 0) -> '21'"""
    return f'{table_row + 1}{table_column + 1}'


class CavityMap:

    def __init__(self, path: str = None):
        self.path = path              # None: not kept in a file (no sample chosen yet)
        self.name = os.path.splitext(os.path.basename(path))[0] if path else ''
        self.last_used = ''           # date and time, e.g. '2026-12-09 14:30'
        self.sample = dict(DEFAULT_SAMPLE)
        self.configured = False   # True once the shape of a set was chosen (and saved in the file)
        self.points = {}      # (set name, row letter, column) -> {'x': .., 'y': .., 'z': .. or None}
        self.layout = None    # the five vectors of the last good fit (LAYOUT_KEYS), to set up the same sample again
        self.load()

    # ---------- the file ----------
    def load(self) -> None:
        self.sample = dict(DEFAULT_SAMPLE)
        self.points = {}
        self.layout = None
        if not self.path:
            return
        try:
            with open(self.path, 'r') as f:
                data = yaml.safe_load(f) or {}
        except FileNotFoundError:
            return
        self.name = str(data.get('name') or self.name)
        self.last_used = str(data.get('last_used') or '')
        saved = data.get('sample') or {}
        self.configured = 'sets' in saved
        self.sample.update({k: v for k, v in saved.items() if k in ('sets', 'cavity_rows', 'cavity_columns')})
        self.sample['sets'] = [str(name) for name in self.sample['sets']]
        for p in data.get('points') or []:
            key = (str(p['set']), str(p['row']).upper(), int(p['col']))
            self.points[key] = {'x': float(p['x']), 'y': float(p['y']),
                                'z': None if p.get('z') is None else float(p['z'])}
            for extra in STATE_KEYS:                            # how x, y were made up (older files: not there)
                if p.get(extra) is not None:
                    self.points[key][extra] = float(p[extra])
        layout = data.get('layout')
        if layout and all(k in layout for k in LAYOUT_KEYS):
            self.layout = {k: [float(v) for v in layout[k]] for k in LAYOUT_KEYS}
        self.remember_layout()                     # files from before the layout was kept: work it out

    def save(self) -> None:
        self.remember_layout()
        records = [{'set': s, 'row': r, 'col': c, **v} for (s, r, c), v in sorted(self.points.items())]
        data = {'name': self.name, 'last_used': self.last_used, 'sample': self.sample, 'points': records}
        if self.layout:
            data['layout'] = self.layout
        if not self.path:
            return
        with open(self.path, 'w') as f:
            yaml.safe_dump(data, f, sort_keys=False, default_flow_style=None)

    def remember_layout(self) -> None:
        """Keep the five vectors of the full fit, if there is one and it looks right."""
        vectors = self._fit_vectors()
        if vectors is not None and self._grid_problem(vectors) is None:
            self.layout = {k: [float(x) for x in v] for k, v in zip(LAYOUT_KEYS, vectors)}

    def set_sample(self, sets: list) -> None:
        """Remember which sets exist (a list of names like '11')."""
        self.sample['sets'] = sorted(sets, key=set_indices)
        self.configured = True
        self.save()

    def set_cavity_size(self, lines: int, numbers: int) -> None:
        """How many cavities a set has: `lines` letters (A, B, ...) and `numbers` cavities down each line.
        Every set has the same size."""
        self.sample['cavity_rows'] = int(lines)
        self.sample['cavity_columns'] = int(numbers)
        self.save()

    # ---------- the names that exist ----------
    def set_names(self):
        return list(self.sample['sets'])

    def row_letters(self):
        return [chr(ord('A') + i) for i in range(self.sample['cavity_rows'])]

    def columns(self):
        return list(range(1, self.sample['cavity_columns'] + 1))

    def exists(self, row: str, column: int) -> bool:
        return row in self.row_letters() and column in self.columns()

    def first_cavity(self):
        return 'A', 1

    def anchor_sets(self):
        """The sets to calibrate on: the three that are farthest apart (the biggest triangle).
        A long thin set of anchors would make the guesses far away less accurate.
        If all sets lie in one line, two sets are enough: the two farthest apart."""
        names = self.set_names()
        if len(names) < 2:
            return names
        indices = {name: set_indices(name) for name in names}
        best, best_area = None, 0.0
        for a in range(len(names)):
            for b in range(a + 1, len(names)):
                for c in range(b + 1, len(names)):
                    (i1, j1), (i2, j2), (i3, j3) = indices[names[a]], indices[names[b]], indices[names[c]]
                    area = abs((i2 - i1) * (j3 - j1) - (i3 - i1) * (j2 - j1)) / 2
                    if area > best_area:
                        best, best_area = [names[a], names[b], names[c]], area
        if best is not None:
            return best
        # all in one line (or only two sets): the two farthest apart
        far = max(((x, y) for x in names for y in names if x < y),
                  key=lambda pair: (indices[pair[0]][0] - indices[pair[1]][0]) ** 2
                  + (indices[pair[0]][1] - indices[pair[1]][1]) ** 2)
        return list(far)

    # ---------- saving a position ----------
    def is_saved(self, set_name: str, row: str, column: int) -> bool:
        return (set_name, row, column) in self.points

    def set_has_saved(self, set_name: str) -> bool:
        return any(key[0] == set_name for key in self.points)

    def same_place_as(self, set_name: str, row: str, column: int, x: float, y: float, tolerance: float = 2.0):
        """The name of ANOTHER saved cavity at this position (within `tolerance` um), or None.
        Two cavities are never in the same place, so this means the stage was not moved."""
        for key, p in self.points.items():
            if key != (set_name, row, column) and math.hypot(p['x'] - x, p['y'] - y) <= tolerance:
                return display_name(*key)
        return None

    def start_over(self, keep_layout: bool = False):
        """Forget the saved positions (the setup is run again, usually because the sample was put back
        on the stage, so the old positions are no longer right). keep_layout=True: it is the same sample,
        so keep its layout. The old file is copied first, next to it, with the date and time in its name.
        Returns that file's name, or None if nothing was saved."""
        backup = None
        if self.points and self.path and os.path.exists(self.path):
            folder, file_name = os.path.split(self.path)
            base, extension = os.path.splitext(file_name)
            os.makedirs(os.path.join(folder, 'old'), exist_ok=True)
            backup = os.path.join(folder, 'old', f'{base}.before-{datetime.now():%Y%m%d-%H%M%S}{extension}')
            shutil.copyfile(self.path, backup)
        self.points = {}
        if not keep_layout:
            self.layout = None
        self.save()
        return backup

    def mark_used(self) -> None:
        """Remember that this sample is the one on the stage now (the newest is offered first)."""
        self.last_used = f'{datetime.now():%Y-%m-%d %H:%M:%S.%f}'      # sortable; the screen shows the date
        self.save()

    def save_point(self, set_name: str, row: str, column: int, x: float, y: float, z: float = None,
                   micro=None, piezo=None) -> None:
        """Remember where this cavity is: x, y (micros + piezos together), z. `micro` = (x, y) of the micros and
        `piezo` = (x, y) of the piezos, if known: then the stage can be put back exactly as it was."""
        point = {'x': float(x), 'y': float(y), 'z': None if z is None else float(z)}
        if micro is not None and piezo is not None:
            point.update(zip(STATE_KEYS, (float(micro[0]), float(micro[1]), float(piezo[0]), float(piezo[1]))))
        self.points[(set_name, row, column)] = point
        self.save()

    def saved_state(self, set_name: str, row: str, column: int):
        """How the saved cavity was made up: (micro x, micro y, piezo x, piezo y, z), or None if it was not
        recorded (older files) or the cavity was never saved."""
        point = self.points.get((set_name, row, column))
        if point is None or not all(k in point for k in STATE_KEYS):
            return None
        return (point['micro_x'], point['micro_y'], point['piezo_x'], point['piezo_y'], point['z'])

    # ---------- the straight-line formula ----------
    def _features(self, key):
        """The numbers the formula multiplies:  [1, i, j, column-1, row]  for one cavity."""
        set_name, row, column = key
        i, j = set_indices(set_name)
        return np.array([1.0, i, j, column - 1, row_number(row)])

    def _used(self):
        """Which of the five numbers can change on this sample (a 1-column sample has no use for j, ...)."""
        indices = [set_indices(name) for name in self.sample['sets']]
        sizes = ((1, len({i for i, _ in indices})), (2, len({j for _, j in indices})),
                 (3, len(self.columns())), (4, len(self.row_letters())))
        return [0] + [index for index, size in sizes if size > 1]

    def fit(self):
        """Return the fitted numbers (one x column and one y column), or None if not enough points."""
        used = self._used()
        keys = list(self.points)
        if len(keys) < len(used):
            return None
        A = np.array([self._features(k)[used] for k in keys])
        if np.linalg.matrix_rank(A) < len(used):
            return None
        xy = np.array([[self.points[k]['x'], self.points[k]['y']] for k in keys])
        coef, *_ = np.linalg.lstsq(A, xy, rcond=None)
        return coef

    def _fit_vectors(self):
        """The fit as five stage vectors, with no check at all. None if there is no fit."""
        coef = self.fit()
        if coef is None:
            return None
        vectors = {feature: np.zeros(2) for feature in range(5)}
        for row, feature in zip(coef, self._used()):
            vectors[feature] = row
        return tuple(vectors[feature] for feature in range(5))

    @staticmethod
    def predict(vectors, key):
        """Where the formula with these five vectors puts this cavity."""
        origin, set_down, set_across, number_step, letter_step = (np.asarray(v, dtype=float) for v in vectors)
        i, j = set_indices(key[0])
        return origin + i * set_down + j * set_across + (key[2] - 1) * number_step + row_number(key[1]) * letter_step

    def _layout_fit(self, layout=None):
        """The same sample placed again: last time's layout (or the one given), turned and shifted onto the
        saved positions. Returns (vectors, the worst mismatch), or None. The mismatch is about distances,
        which do not depend on how the sample lies: two saved cavities must be as far apart as they were
        last time. It is (how much more than allowed, in um, the two names) for the worst pair, or None."""
        layout = layout or self.layout
        if not layout or not self.points:
            return None
        old = [np.array(layout[k]) for k in LAYOUT_KEYS]
        keys = list(self.points)
        before = np.array([self.predict(old, k) for k in keys])           # where they were last time
        now = np.array([[self.points[k]['x'], self.points[k]['y']] for k in keys])
        b, n = before - before.mean(axis=0), now - now.mean(axis=0)
        span = 2 * float(np.linalg.norm(b, axis=1).max())
        if len(keys) >= 2 and span >= MIN_SPAN_UM:                      # the turn that fits best
            angle = math.atan2(float(np.sum(b[:, 0] * n[:, 1] - b[:, 1] * n[:, 0])), float(np.sum(b * n)))
        else:
            angle = 0.0                                                  # one position: keep last time's angle
        turn = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
        shift = now.mean(axis=0) - turn @ before.mean(axis=0)
        vectors = (turn @ old[0] + shift,) + tuple(turn @ v for v in old[1:])
        worst = None
        for a in range(len(keys)):
            for c in range(a + 1, len(keys)):
                distance_before = float(np.linalg.norm(before[a] - before[c]))
                off = abs(float(np.linalg.norm(now[a] - now[c])) - distance_before)
                if off > MATCH_UM + MATCH_FRACTION * distance_before and (worst is None or off > worst[0]):
                    worst = (off, keys[a], keys[c])
        return vectors, worst

    def prior_layout(self):
        """A typical layout of the lab's sample (ROUGH_STEPS), with the sets spaced far enough apart for
        this sample's set size. Used for the directions that the reference cavities did not measure."""
        steps = {k: np.array(ROUGH_STEPS[k], dtype=float) for k in ('set_down', 'set_across', 'number', 'letter')}
        for step, cavity_step, count in (('set_down', 'number', len(self.columns())),
                                         ('set_across', 'letter', len(self.row_letters()))):
            room = (count - 0.5) * np.linalg.norm(steps[cavity_step])      # a set must fit between its neighbours
            if np.linalg.norm(steps[step]) < room:
                steps[step] = steps[step] * room / np.linalg.norm(steps[step])
        return {'origin': [0.0, 0.0], 'set_down': list(steps['set_down']), 'set_across': list(steps['set_across']),
                'number': list(steps['number']), 'letter': list(steps['letter'])}

    def _prior_fit(self):
        """A new sample whose reference cavities do not measure all five numbers (for example the stage
        could not reach the lower sets): what was measured is used, and what was not is taken from a
        typical layout, turned to fit. Only for a sample with no layout of its own. None if there are
        fewer than two positions."""
        if self.layout is not None or len(self.points) < 2:
            return None
        rigid = self._layout_fit(self.prior_layout())
        if rigid is None:
            return None
        base = np.array(rigid[0])                       # the typical layout, turned and shifted onto the points
        used = self._used()
        keys = list(self.points)
        A = np.array([self._features(k)[used] for k in keys])
        xy = np.array([[self.points[k]['x'], self.points[k]['y']] for k in keys])
        weight = math.sqrt(1e-3)                        # small: measured directions follow the data
        steps = np.eye(len(used))[1:]                   # the origin (first number) is not pulled to the typical layout
        coef, *_ = np.linalg.lstsq(np.vstack([A, weight * steps]), np.vstack([xy, weight * base[used][1:]]), rcond=None)
        vectors = {feature: np.zeros(2) for feature in range(5)}
        for row, feature in zip(coef, used):
            vectors[feature] = row
        return tuple(vectors[feature] for feature in range(5))

    def _vectors(self):
        """The five vectors to work positions out with, and where they come from: ('fit', from the saved
        positions alone), ('layout', the same sample as before), ('prior', measured as far as the
        positions go, the rest from a typical layout), or (None, None)."""
        vectors = self._fit_vectors()
        if vectors is not None:
            return vectors, 'fit'
        layout_fit = self._layout_fit()
        if layout_fit is not None:
            return layout_fit[0], 'layout'
        vectors = self._prior_fit()
        if vectors is not None:
            return vectors, 'prior'
        return None, None

    def position_source(self):
        """'fit', 'layout', 'prior' or None: how positions are worked out now (see _vectors)."""
        return self._vectors()[1]

    def finish_setup(self) -> bool:
        """The setup is over: keep this sample's layout for next time. Returns True if part of it was not
        measured (the reference cavities did not reach everywhere) and a typical layout fills the rest."""
        vectors, source = self._vectors()
        if vectors is not None and source in ('fit', 'prior') and self._grid_problem(vectors) is None \
                and self.layout is None:
            self.layout = {k: [float(x) for x in v] for k, v in zip(LAYOUT_KEYS, vectors)}
            self.save()
        return source == 'prior'

    def fit_problem(self):
        """None if the saved positions look right. Otherwise a short message."""
        vectors, source = self._vectors()
        if source in ('fit', 'prior'):
            return self._grid_problem(vectors)
        if source == 'layout':
            worst = self._layout_fit()[1]
            if worst is not None:
                off, first, second = worst
                return (f'{display_name(*first)} and {display_name(*second)} are {off:.0f} \u00b5m off the '
                        'distance they had last time: one is on the wrong cavity, or it is another sample. Set up again.')
        return None

    def _grid_problem(self, vectors):
        """None if the saved positions look like a real, regular sample. Otherwise a short message.

        The sample is a rigid grid: the step between neighbouring sets down and across should be at
        a right angle, and so should the step between cavities along a line and across lines. Five
        positions fit exactly whatever they are, so a position saved in the wrong place (for example
        before moving the stage) cannot be noticed by the fit; it shows up as a grid that is not square.
        """
        _, set_down, set_across, number_step, letter_step = vectors
        used = self._used()
        for feature, step in ((1, set_down), (2, set_across), (3, number_step), (4, letter_step)):
            if feature in used and np.linalg.norm(step) < MIN_STEP_UM:
                return 'Some positions were saved in the same place: the stage was not moved. Set up again.'
        for first, second in ((set_down, set_across), (number_step, letter_step)):
            lengths = np.linalg.norm(first) * np.linalg.norm(second)
            if lengths < 1e-9:
                continue                      # only one of the two directions exists on this sample
            angle = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(first, second)) / lengths))))
            if abs(angle - 90.0) > MAX_SKEW_DEG:
                return 'The saved positions do not form a regular grid: one is probably on the wrong cavity. Set up again.'
        # A set must fit between its neighbours: if it is longer than the step to the next set, the
        # set size is wrong (or a position is), because sets on a real sample never overlap.
        lines, numbers = len(self.row_letters()), len(self.columns())
        for set_feature, set_step, cavity_feature, cavity_step, count in (
                (1, set_down, 3, number_step, numbers), (2, set_across, 4, letter_step, lines)):
            if set_feature in used and cavity_feature in used and count > 1:
                if np.linalg.norm(set_step) < (count - 0.5) * np.linalg.norm(cavity_step):
                    return f'Sets of {lines} \u00D7 {numbers} would overlap: check the set size. Set up again.'
        return None

    def model_vectors(self):
        """The fitted formula as five stage vectors (each an (x, y) pair):
        origin (set 11, first column, row A), step to the set below, step to the set across,
        step to the next number, step to the next letter. None if there is no fit yet,
        or if the saved positions do not look right (see fit_problem)."""
        if self.fit_problem() is not None:
            return None
        return self._vectors()[0]

    # ---------- choosing the reference cavities ----------
    def reference_count(self, same_sample: bool) -> int:
        """How many reference cavities the setup asks for: 3 for the same sample put on the stage again
        (its layout is known: only the shift and the turn are missing, the third catches mistakes), else
        one for every number of the sample's formula (5 for the usual sample). The user chooses which
        ones, whichever can be reached; what they do not measure is taken from a typical layout."""
        return 3 if same_sample else len(self._used())

    # ---------- guessing z from the tilted surface ----------
    def guess_z(self, x: float, y: float):
        """z at (x, y): plane fit if 3+ saved z values, nearest saved z if fewer, None if none."""
        with_z = [p for p in self.points.values() if p['z'] is not None]
        if not with_z:
            return None
        if len(with_z) < 3:
            nearest = min(with_z, key=lambda p: (p['x'] - x) ** 2 + (p['y'] - y) ** 2)
            return nearest['z']
        A = np.array([[1.0, p['x'], p['y']] for p in with_z])
        z = np.array([p['z'] for p in with_z])
        (z0, a, b), *_ = np.linalg.lstsq(A, z, rcond=None)
        return z0 + a * x + b * y

    # ---------- a rough position, to draw the map before the setup is done ----------
    def rough_position(self, key, anchor_key, anchor_xy):
        """Where `key` would be if the sample looked like ROUGH_STEPS and `anchor_key` is at `anchor_xy`."""
        (i, j), (i0, j0) = set_indices(key[0]), set_indices(anchor_key[0])
        d = {'down': i - i0, 'across': j - j0, 'number': key[2] - anchor_key[2],
             'letter': row_number(key[1]) - row_number(anchor_key[1])}
        r = ROUGH_STEPS
        x = anchor_xy[0] + d['down'] * r['set_down'][0] + d['across'] * r['set_across'][0] \
            + d['number'] * r['number'][0] + d['letter'] * r['letter'][0]
        y = anchor_xy[1] + d['down'] * r['set_down'][1] + d['across'] * r['set_across'][1] \
            + d['number'] * r['number'][1] + d['letter'] * r['letter'][1]
        return x, y

    # ---------- the main question: where is this cavity? ----------
    def lookup(self, set_name: str, row: str, column: int):
        """Return (x, y, z, kind, message).  kind is 'saved', 'guessed' or None (cannot say)."""
        key = (set_name, row, column)
        name = display_name(*key)

        if key in self.points:
            p = self.points[key]
            return p['x'], p['y'], p['z'], 'saved', f'{name} saved'

        problem = self.fit_problem()
        if problem is not None:
            return None, None, None, None, problem              # never guess from positions that look wrong
        vectors = self._vectors()[0]
        if vectors is None:
            return None, None, None, None, f'{name}: not saved. Move there, then Save here.'

        x, y = self.predict(vectors, key)
        # Correct by how far off the formula was at the nearest saved cavity (same set first)
        def distance(other):
            if other[0] == set_name:
                return abs(other[2] - column) + abs(row_number(other[1]) - row_number(row))
            (i1, j1), (i2, j2) = set_indices(other[0]), set_indices(set_name)
            return 1000 + abs(i1 - i2) + abs(j1 - j2)
        nearest = min(self.points, key=distance)
        dx, dy = np.array([self.points[nearest]['x'], self.points[nearest]['y']]) - self.predict(vectors, nearest)
        x, y = x + dx, y + dy
        z = self.guess_z(x, y)
        return x, y, z, 'guessed', f'{name}: guess. Fine tune, then Save here.'


# ---------- several samples (shared by everyone in the lab) ----------
SAMPLES_FOLDER = 'cavity_samples'     # in the folder you start the program from
OLD_FILE = 'cavities.yaml'            # where the one sample used to be kept (taken in once, see below)


class SampleLibrary:
    """The saved samples: one file per sample in SAMPLES_FOLDER, named after the sample.
    Old copies (from starting a sample over) are in its 'old' folder and are not samples."""

    def __init__(self, folder: str = SAMPLES_FOLDER, old_file: str = OLD_FILE):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        # The program used to keep one sample in cavities.yaml: take it in as a named sample, once.
        if old_file and os.path.exists(old_file) and not self.samples():
            sample = CavityMap(old_file)
            sample.path, sample.name = self.path_for('Imported sample'), 'Imported sample'
            sample.save()

    def path_for(self, name: str) -> str:
        safe = re.sub(r'[^\w .()-]+', '_', name).strip(' .') or 'sample'      # no / : * ? in file names
        return os.path.join(self.folder, safe + '.yaml')

    def samples(self):
        """All saved samples, the one used most recently first."""
        found = [CavityMap(os.path.join(self.folder, f)) for f in sorted(os.listdir(self.folder))
                 if f.endswith('.yaml')]
        return sorted(found, key=lambda m: m.last_used, reverse=True)

    def names(self):
        return [m.name for m in self.samples()]

    def last(self):
        """The sample used most recently (the one on the stage last time), or None."""
        samples = self.samples()
        return samples[0] if samples else None

    def open(self, name: str):
        for m in self.samples():
            if m.name == name:
                return m
        return None

    def create(self, name: str):
        """A new, empty sample with this name. None if the name is taken (or empty)."""
        name = name.strip()
        if not name or os.path.exists(self.path_for(name)) or name in self.names():
            return None
        m = CavityMap()
        m.path, m.name = self.path_for(name), name
        m.mark_used()
        return m
