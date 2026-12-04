"""Remember where cavities are, and guess where the other ones are.

Cavity names look like "11A02": set 11, row A, column 02.
(Rows are letters A, B, C, D ... and columns are numbers 01, 02, ... )

What is stored: for every cavity you saved, its stage position
x, y (micros, in um) and z (piezo, in um) in a small yaml file.

How a guess is made:
  1. Inside one set, going one column to the right moves the stage by a fixed
     step u = (ux, uy). Going one row down moves it by v = (vx, vy).
     The sample is a bit rotated, so u and v are not exactly along x and y.
     We get u and v from cavities you already saved in the same set.
  2. To guess a cavity, start from any saved cavity in the same set and walk
     there with u and v.
  3. The diamond surface is tilted, so the focus (z) changes with position.
     With 3 or more saved z values we fit a plane  z = z0 + a*x + b*y.
"""
import re
import numpy as np
import yaml


NAME_PATTERN = re.compile(r'^(\d+)([A-Za-z])(\d+)$')


def split_name(name: str):
    """'11B03' -> ('11', 1, 2)  = (set, row number, column number), counting from 0."""
    match = NAME_PATTERN.match(name.strip())
    if match is None:
        raise ValueError(f'"{name}" is not a cavity name like 11A02')
    set_id, letter, column = match.groups()
    return set_id, ord(letter.upper()) - ord('A'), int(column) - 1


class CavityMap:

    def __init__(self, path: str):
        self.path = path
        self.points = {}          # name -> {'x': .., 'y': .., 'z': .. or None}
        self.load()

    # ---------- the file ----------
    def load(self) -> None:
        try:
            with open(self.path, 'r') as f:
                self.points = yaml.safe_load(f) or {}
        except FileNotFoundError:
            self.points = {}

    def save(self) -> None:
        with open(self.path, 'w') as f:
            yaml.safe_dump(self.points, f, sort_keys=True)

    def save_point(self, name: str, x: float, y: float, z: float = None) -> None:
        split_name(name)          # raises an error if the name is not valid
        name = name.strip().upper()
        self.points[name] = {'x': float(x), 'y': float(y),
                             'z': None if z is None else float(z)}
        self.save()

    # ---------- the lattice steps u and v ----------
    def lattice_steps(self):
        """Return (u, v), or None if there are not enough saved cavities yet.

        Needs two saved cavities in the same set that differ in BOTH row and column
        (or three that are not in a line), e.g. 11A01, 11A02 and 11B01.
        """
        equations = []   # each: [delta_column, delta_row, delta_x, delta_y]
        for set_id in {split_name(n)[0] for n in self.points}:
            names = [n for n in self.points if split_name(n)[0] == set_id]
            _, row0, col0 = split_name(names[0])
            p0 = self.points[names[0]]
            for n in names[1:]:
                _, row, col = split_name(n)
                p = self.points[n]
                equations.append([col - col0, row - row0, p['x'] - p0['x'], p['y'] - p0['y']])
        if not equations:
            return None
        eq = np.array(equations, dtype=float)
        if np.linalg.matrix_rank(eq[:, :2]) < 2:
            return None
        steps, *_ = np.linalg.lstsq(eq[:, :2], eq[:, 2:], rcond=None)
        return steps[0], steps[1]          # u, v  (each is an (x, y) pair)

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

    # ---------- the main question: where is cavity "name"? ----------
    def lookup(self, name: str):
        """Return (x, y, z, kind, message).  kind is 'saved', 'guessed' or None (cannot say)."""
        set_id, row, col = split_name(name)
        name = name.strip().upper()

        if name in self.points:
            p = self.points[name]
            return p['x'], p['y'], p['z'], 'saved', f'{name}: saved position'

        steps = self.lattice_steps()
        if steps is None:
            return None, None, None, None, (
                'Cannot guess yet. Save two or three cavities of one set first '
                '(for example A01, A02 and B01).')
        u, v = steps

        same_set = [n for n in self.points if split_name(n)[0] == set_id]
        if not same_set:
            return None, None, None, None, f'No saved cavity in set {set_id} yet. Save one first (e.g. {set_id}A01).'

        _, row0, col0 = split_name(same_set[0])
        p0 = self.points[same_set[0]]
        x = p0['x'] + (col - col0) * u[0] + (row - row0) * v[0]
        y = p0['y'] + (col - col0) * u[1] + (row - row0) * v[1]
        z = self.guess_z(x, y)
        return x, y, z, 'guessed', f'{name}: GUESSED from {same_set[0]}. Fine tune, then Save.'
