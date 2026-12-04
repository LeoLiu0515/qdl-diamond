"""Remember where cavities are, and work out where the other ones are.

The sample is a grid of SETS (named 11, 12, 21, ... : first digit = row of sets,
second digit = column of sets). Every set is a grid of CAVITIES (row letter A, B, C, ...
and column number 1, 2, 3, ...). So 11A02 = set 11, row A, column 2.

What is stored (file cavities.yaml): the size of these grids, and for every cavity
you saved, the stage position x, y (micros, in um) and z (piezo, in um).

How a position is worked out:
  1. The stage position of a cavity is a straight-line formula of five numbers:
         position = O + i*Sd + j*Sr + (column-1)*u + (row)*v
     i, j  = which set (counted from 0)         Sd, Sr = stage step to the next set down / right
     column, row = which cavity inside the set  u, v   = stage step to the next cavity right / down
     O = position of cavity A1 of set 11.
     The sample is a bit rotated, which is why the steps are not exactly along x and y.
  2. O, Sd, Sr, u, v are found from the cavities you saved (least squares: the best fit
     through all of them). You need 3 sets (not in one line) and 3 cavities of one set
     (not in one row or column). The Calibrate window walks you through that.
  3. The spacing is not perfectly even. So the guess is corrected by how much the nearest
     saved cavity differed from the formula.
  4. The diamond surface is tilted, so the focus (z) changes with position.
     With 3 or more saved z values we fit a plane  z = z0 + a*x + b*y.
"""
import numpy as np
import yaml

# Before you set anything up: 5 x 2 sets, and every cell of a 4-row set has a cavity.
# 'cavities' lists, for each row letter, the column numbers where a cavity really exists.
MAX_ROWS, MAX_COLUMNS = 8, 8           # size of the table you tick in the Calibrate window
DEFAULT_SAMPLE = {'set_rows': 5, 'set_columns': 2,
                  'cavities': {chr(ord('A') + r): list(range(1, MAX_COLUMNS + 1)) for r in range(4)}}


def display_name(set_name: str, row: str, column: int) -> str:
    return f'{set_name}{row}{column:02d}'          # e.g. 11A02


def row_number(row: str) -> int:
    return ord(row.upper()) - ord('A')             # A -> 0, B -> 1, ...


def set_indices(set_name: str):
    """'11' -> (0, 0)   '52' -> (4, 1)"""
    return int(set_name[0]) - 1, int(set_name[1:]) - 1


class CavityMap:

    def __init__(self, path: str):
        self.path = path
        self.sample = dict(DEFAULT_SAMPLE)
        self.configured = False   # True once the shape of a set was chosen (and saved in the file)
        self.points = {}      # (set name, row letter, column) -> {'x': .., 'y': .., 'z': .. or None}
        self.load()

    # ---------- the file ----------
    def load(self) -> None:
        self.sample = dict(DEFAULT_SAMPLE)
        self.points = {}
        try:
            with open(self.path, 'r') as f:
                data = yaml.safe_load(f) or {}
        except FileNotFoundError:
            return
        saved = data.get('sample') or {}
        self.configured = 'cavities' in saved
        self.sample.update({k: v for k, v in saved.items() if k in ('set_rows', 'set_columns', 'cavities')})
        for p in data.get('points') or []:
            key = (str(p['set']), str(p['row']).upper(), int(p['col']))
            self.points[key] = {'x': float(p['x']), 'y': float(p['y']),
                                'z': None if p.get('z') is None else float(p['z'])}

    def save(self) -> None:
        records = [{'set': s, 'row': r, 'col': c, **v} for (s, r, c), v in sorted(self.points.items())]
        with open(self.path, 'w') as f:
            yaml.safe_dump({'sample': self.sample, 'points': records}, f,
                           sort_keys=False, default_flow_style=None)

    def set_sample(self, set_rows: int, set_columns: int, cavities: dict) -> None:
        """cavities: {row letter: [column numbers that have a cavity]}, same for every set."""
        self.sample = {'set_rows': set_rows, 'set_columns': set_columns,
                       'cavities': {row: sorted(columns) for row, columns in cavities.items() if columns}}
        self.configured = True
        self.save()

    # ---------- the names that exist ----------
    def set_names(self):
        return [f'{i}{j}' for i in range(1, self.sample['set_rows'] + 1)
                for j in range(1, self.sample['set_columns'] + 1)]

    def row_letters(self):
        """A, B, ... down to the last row that has a cavity."""
        last = max(row_number(row) for row in self.sample['cavities'])
        return [chr(ord('A') + i) for i in range(last + 1)]

    def columns(self):
        """1, 2, ... up to the last column that has a cavity."""
        return list(range(1, max(max(cols) for cols in self.sample['cavities'].values()) + 1))

    def exists(self, row: str, column: int) -> bool:
        return column in self.sample['cavities'].get(row, [])

    def first_cavity(self):
        """The top-left cavity of a set: first row that has one, and its smallest column. e.g. ('A', 1)"""
        row = min(self.sample['cavities'], key=row_number)
        return row, min(self.sample['cavities'][row])

    # ---------- saving a position ----------
    def is_saved(self, set_name: str, row: str, column: int) -> bool:
        return (set_name, row, column) in self.points

    def set_has_saved(self, set_name: str) -> bool:
        return any(key[0] == set_name for key in self.points)

    def save_point(self, set_name: str, row: str, column: int, x: float, y: float, z: float = None) -> None:
        self.points[(set_name, row, column)] = {'x': float(x), 'y': float(y),
                                                'z': None if z is None else float(z)}
        self.save()

    # ---------- the straight-line formula ----------
    def _features(self, key):
        """The numbers the formula multiplies:  [1, i, j, column-1, row]  for one cavity."""
        set_name, row, column = key
        i, j = set_indices(set_name)
        return np.array([1.0, i, j, column - 1, row_number(row)])

    def _used(self):
        """Which of the five numbers can change on this sample (a 1-column sample has no use for j, ...)."""
        s = self.sample
        used = [0]
        for index, size in ((1, s['set_rows']), (2, s['set_columns']),
                            (3, len(self.columns())), (4, len(self.row_letters()))):
            if size > 1:
                used.append(index)
        return used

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

    def _model(self, coef, key):
        return self._features(key)[self._used()] @ coef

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

    # ---------- the main question: where is this cavity? ----------
    def lookup(self, set_name: str, row: str, column: int):
        """Return (x, y, z, kind, message).  kind is 'saved', 'guessed' or None (cannot say)."""
        key = (set_name, row, column)
        name = display_name(*key)

        if key in self.points:
            p = self.points[key]
            return p['x'], p['y'], p['z'], 'saved', f'{name}: saved position'

        coef = self.fit()
        if coef is None:
            return None, None, None, None, (
                f'{name}: no position yet. Move there by hand and press Save here, '
                'or use Calibrate to let the program work out the rest.')

        x, y = self._model(coef, key)
        # Correct by how far off the formula was at the nearest saved cavity (same set first)
        def distance(other):
            if other[0] == set_name:
                return abs(other[2] - column) + abs(row_number(other[1]) - row_number(row))
            (i1, j1), (i2, j2) = set_indices(other[0]), set_indices(set_name)
            return 1000 + abs(i1 - i2) + abs(j1 - j2)
        nearest = min(self.points, key=distance)
        dx, dy = np.array([self.points[nearest]['x'], self.points[nearest]['y']]) - self._model(coef, nearest)
        x, y = x + dx, y + dy
        z = self.guess_z(x, y)
        return x, y, z, 'guessed', (
            f'{name}: GUESSED (from {len(self.points)} saved cavities, nearest {display_name(*nearest)}). '
            'Fine tune, then press Save here.')
