"""Remember where cavities are, and guess where the other ones are.

A cavity is named by three things: its set (like "11"), its row (a letter, "A")
and its column (a number, 2). People write that as 11A02.

What is stored (file cavities.yaml): for every cavity you saved, the stage position
x, y (micros, in um) and z (piezo, in um).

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
import numpy as np
import yaml


def display_name(set_name: str, row: str, column: int) -> str:
    return f'{set_name}{row}{column:02d}'          # e.g. 11A02


def row_number(row: str) -> int:
    return ord(row.upper()) - ord('A')             # A -> 0, B -> 1, ...


class CavityMap:

    def __init__(self, path: str):
        self.path = path
        self.points = {}      # (set name, row letter, column) -> {'x': .., 'y': .., 'z': .. or None}
        self.load()

    # ---------- the file ----------
    def load(self) -> None:
        self.points = {}
        try:
            with open(self.path, 'r') as f:
                data = yaml.safe_load(f) or {}
        except FileNotFoundError:
            return
        for p in data.get('points') or []:
            key = (str(p['set']), str(p['row']).upper(), int(p['col']))
            self.points[key] = {'x': float(p['x']), 'y': float(p['y']),
                                'z': None if p.get('z') is None else float(p['z'])}

    def save(self) -> None:
        records = [{'set': s, 'row': r, 'col': c, **v} for (s, r, c), v in sorted(self.points.items())]
        with open(self.path, 'w') as f:
            yaml.safe_dump({'points': records}, f, sort_keys=False, default_flow_style=None)

    def is_saved(self, set_name: str, row: str, column: int) -> bool:
        return (set_name, row, column) in self.points

    def save_point(self, set_name: str, row: str, column: int, x: float, y: float, z: float = None) -> None:
        self.points[(set_name, row, column)] = {'x': float(x), 'y': float(y),
                                                'z': None if z is None else float(z)}
        self.save()

    # ---------- the lattice steps u and v ----------
    def lattice_steps(self):
        """Return (u, v), or None if there are not enough saved cavities yet.

        Needs saved cavities in one set that are not all in one row or one column,
        for example 11A01, 11A02 and 11B01.
        """
        equations = []   # each: [delta_column, delta_row, delta_x, delta_y]
        for set_name in {k[0] for k in self.points}:
            keys = [k for k in self.points if k[0] == set_name]
            _, row0, col0 = keys[0]
            p0 = self.points[keys[0]]
            for key in keys[1:]:
                _, row, col = key
                p = self.points[key]
                equations.append([col - col0, row_number(row) - row_number(row0),
                                  p['x'] - p0['x'], p['y'] - p0['y']])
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

    # ---------- the main question: where is this cavity? ----------
    def lookup(self, set_name: str, row: str, column: int):
        """Return (x, y, z, kind, message).  kind is 'saved', 'guessed' or None (cannot say)."""
        name = display_name(set_name, row, column)

        if (set_name, row, column) in self.points:
            p = self.points[(set_name, row, column)]
            return p['x'], p['y'], p['z'], 'saved', f'{name}: saved position'

        steps = self.lattice_steps()
        if steps is None:
            return None, None, None, None, (
                f'{name}: no position yet. Move there by hand and press Save here. '
                'After 3 saved cavities of a set (not all in one row or column) the rest can be guessed.')
        u, v = steps

        same_set = [k for k in self.points if k[0] == set_name]
        if not same_set:
            return None, None, None, None, (
                f'{name}: nothing saved in set {set_name} yet. Move there by hand and press Save here.')

        _, row0, col0 = same_set[0]
        p0 = self.points[same_set[0]]
        d_col = column - col0
        d_row = row_number(row) - row_number(row0)
        x = p0['x'] + d_col * u[0] + d_row * v[0]
        y = p0['y'] + d_col * u[1] + d_row * v[1]
        z = self.guess_z(x, y)
        return x, y, z, 'guessed', (
            f'{name}: GUESSED from {display_name(*same_set[0])}. Fine tune, then press Save here.')
