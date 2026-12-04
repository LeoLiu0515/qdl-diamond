"""Checks for cavity_map.py. Run:  python tests/test_cavity_map.py"""
import math
import os
import tempfile

from qdlutils.applications.qdlmove.cavity_map import CavityMap, split_name

# Top-left cavity (A01) of each set, from the 11/24 notes.
SET_ORIGINS = {'11': (11698, 9698), '21': (11718, 9298), '31': (11738, 8888),
               '41': (11738, 8508), '51': (11758, 8098), '22': (12127, 9317),
               '32': (12137, 8907), '42': (12137, 8528), '52': (12167, 8182)}

# A made-up sample for testing only: rotated by 2.5 degrees,
# 20 um between columns and 30 um between rows.
ANGLE = math.radians(2.5)
U = (20 * math.cos(ANGLE), 20 * math.sin(ANGLE))
V = (-30 * math.sin(ANGLE), 30 * math.cos(ANGLE))


def true_position(name):
    set_id, row, col = split_name(name)
    x0, y0 = SET_ORIGINS[set_id]
    return x0 + col * U[0] + row * V[0], y0 + col * U[1] + row * V[1]


def true_z(x, y):
    return 5.0 + 0.002 * (x - 11700) - 0.001 * (y - 9700)     # tilted surface


def make_map():
    path = os.path.join(tempfile.mkdtemp(), 'cavities.yaml')
    return CavityMap(path)


def test_names():
    assert split_name('11A01') == ('11', 0, 0)
    assert split_name('52d12') == ('52', 3, 11)


def test_cannot_guess_with_one_point():
    m = make_map()
    m.save_point('11A01', *true_position('11A01'))
    assert m.lookup('11A02')[3] is None


def test_guess_after_three_points():
    m = make_map()
    for n in ['11A01', '11A02', '11B01']:
        x, y = true_position(n)
        m.save_point(n, x, y, true_z(x, y))
    x, y, z, kind, _ = m.lookup('11D09')
    tx, ty = true_position('11D09')
    assert kind == 'guessed'
    assert abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6
    # another set: one saved cavity there is enough once u and v are known
    x, y = true_position('42A01')
    m.save_point('42A01', x, y, true_z(x, y))
    x, y, z, kind, _ = m.lookup('42C05')
    tx, ty = true_position('42C05')
    assert abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6
    assert abs(z - true_z(tx, ty)) < 1e-6          # plane fit from 4 points


def test_saved_wins_and_file_roundtrip():
    m = make_map()
    m.save_point('11A01', 1, 2, 3)
    m2 = CavityMap(m.path)
    assert m2.lookup('11a01')[:4] == (1.0, 2.0, 3.0, 'saved')


def test_bad_name():
    try:
        split_name('hello')
    except ValueError:
        return
    raise AssertionError('bad name was accepted')


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok  ', name)
