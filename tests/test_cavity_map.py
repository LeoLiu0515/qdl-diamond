"""Checks for cavity_layout.py and cavity_map.py. Run:  python tests/test_cavity_map.py"""
import math
import os
import tempfile

from qdlutils.applications.qdlmove.cavity_layout import Layout
from qdlutils.applications.qdlmove.cavity_map import CavityMap

# Top-left cavity (A01) of each set, from the 11/24 notes.
SET_ORIGINS = {'11': (11698, 9698), '21': (11718, 9298), '31': (11738, 8888),
               '41': (11738, 8508), '51': (11758, 8098), '22': (12127, 9317),
               '32': (12137, 8907), '42': (12137, 8528), '52': (12167, 8182)}

# A made-up sample for testing only: rotated by 2.5 degrees,
# 20 um between columns and 30 um between rows.
ANGLE = math.radians(2.5)
U = (20 * math.cos(ANGLE), 20 * math.sin(ANGLE))
V = (-30 * math.sin(ANGLE), 30 * math.cos(ANGLE))


def true_position(set_name, row, col):
    x0, y0 = SET_ORIGINS[set_name]
    r = ord(row) - ord('A')
    return x0 + (col - 1) * U[0] + r * V[0], y0 + (col - 1) * U[1] + r * V[1]


def true_z(x, y):
    return 5.0 + 0.002 * (x - 11700) - 0.001 * (y - 9700)     # tilted surface


def temp_path(name):
    return os.path.join(tempfile.mkdtemp(), name)


def save_true(m, set_name, row, col):
    x, y = true_position(set_name, row, col)
    m.save_point(set_name, row, col, x, y, true_z(x, y))


def test_cannot_guess_with_one_point():
    m = CavityMap(temp_path('c.yaml'))
    save_true(m, '11', 'A', 1)
    assert m.lookup('11', 'A', 2)[3] is None


def test_guess_after_three_points():
    m = CavityMap(temp_path('c.yaml'))
    for row, col in [('A', 1), ('A', 2), ('B', 1)]:
        save_true(m, '11', row, col)
    x, y, z, kind, _ = m.lookup('11', 'D', 9)
    tx, ty = true_position('11', 'D', 9)
    assert kind == 'guessed'
    assert abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6
    save_true(m, '42', 'A', 1)            # another set: one saved cavity is enough now
    x, y, z, kind, _ = m.lookup('42', 'C', 5)
    tx, ty = true_position('42', 'C', 5)
    assert abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6
    assert abs(z - true_z(tx, ty)) < 1e-6          # plane fit from 4 points


def test_saved_wins_and_file_roundtrip():
    m = CavityMap(temp_path('c.yaml'))
    m.save_point('S1', 'A', 1, 1, 2, 3)           # set names do not have to be numbers
    m2 = CavityMap(m.path)
    assert m2.lookup('S1', 'A', 1)[:4] == (1.0, 2.0, 3.0, 'saved')


def test_layout_default_edit_and_roundtrip():
    lay = Layout(temp_path('layout.yaml'))
    assert lay.set_names() == ['11'] and lay.n_columns('11') == 10 and lay.rows('11') == list('ABCD')
    # row A has columns 1-5, row B has columns 2-5 (the example from the lab)
    present = {('A', c) for c in range(1, 6)} | {('B', c) for c in range(2, 6)}
    lay.put_set('12', 2, present)
    lay2 = Layout(lay.path)
    assert lay2.exists('12', 'A', 1) and not lay2.exists('12', 'B', 1) and lay2.exists('12', 'B', 5)
    assert lay2.n_columns('12') == 5
    lay2.delete_set('12')
    assert Layout(lay.path).set_names() == ['11']


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok  ', name)
