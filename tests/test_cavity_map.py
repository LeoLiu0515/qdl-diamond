"""Checks for cavity_map.py. Run:  python tests/test_cavity_map.py"""
import math
import os
import tempfile

from qdlutils.applications.qdlmove.cavity_map import CavityMap, row_number, set_indices

# A made-up sample for testing only: 5 x 2 sets, rotated by 2.5 degrees.
ANGLE = math.radians(2.5)
U = (20 * math.cos(ANGLE), 20 * math.sin(ANGLE))            # next column in a set
V = (-30 * math.sin(ANGLE), 30 * math.cos(ANGLE))           # next row in a set
SD = (3 * math.cos(ANGLE) + 400 * math.sin(ANGLE), -400 * math.cos(ANGLE) + 3 * math.sin(ANGLE))   # next set down
SR = (410 * math.cos(ANGLE), 410 * math.sin(ANGLE))         # next set right
ORIGIN = (11698, 9698)


def true_position(set_name, row, col, bumpy=False):
    i, j = set_indices(set_name)
    x = ORIGIN[0] + i * SD[0] + j * SR[0] + (col - 1) * U[0] + row_number(row) * V[0]
    y = ORIGIN[1] + i * SD[1] + j * SR[1] + (col - 1) * U[1] + row_number(row) * V[1]
    if bumpy:                                               # sets are not spaced perfectly evenly
        x += [0, 4, -3, 6, -5][i] * (1 + j)
        y += [0, -6, 8, -2, 5][i]
    return x, y


def true_z(x, y):
    return 5.0 + 0.002 * (x - 11700) - 0.001 * (y - 9700)     # tilted surface


def new_map():
    return CavityMap(os.path.join(tempfile.mkdtemp(), 'cavities.yaml'))


def save_true(m, set_name, row, col, bumpy=False):
    x, y = true_position(set_name, row, col, bumpy)
    m.save_point(set_name, row, col, x, y, true_z(x, y))


# What the Calibrate window asks for: 3 sets' A01, then A08 and D01 inside set 11.
CALIBRATION = [('11', 'A', 1), ('51', 'A', 1), ('52', 'A', 1), ('11', 'A', 8), ('11', 'D', 1)]


def test_names():
    m = new_map()
    assert m.set_names() == ['11', '12', '21', '22', '31', '32', '41', '42', '51', '52']
    assert m.row_letters() == list('ABCD') and m.columns() == list(range(1, 9))


def test_cannot_guess_before_calibration():
    m = new_map()
    save_true(m, '11', 'A', 1)
    assert m.lookup('11', 'B', 2)[3] is None
    for key in CALIBRATION[1:4]:                    # still missing a row direction inside a set
        save_true(m, *key)
    assert m.lookup('11', 'B', 2)[3] is None


def test_guess_after_calibration_exact():
    m = new_map()
    for key in CALIBRATION:
        save_true(m, *key)
    for target in [('11', 'C', 5), ('42', 'B', 6), ('21', 'D', 8), ('12', 'A', 7)]:
        x, y, z, kind, _ = m.lookup(*target)
        tx, ty = true_position(*target)
        assert kind == 'guessed'
        assert abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6, (target, x - tx, y - ty)
        assert abs(z - true_z(tx, ty)) < 1e-6


def test_guess_with_uneven_set_spacing_is_close():
    m = new_map()
    for key in CALIBRATION:
        save_true(m, *key, bumpy=True)
    save_true(m, '31', 'A', 1, bumpy=True)          # one more set saved: used as the nearby reference
    x, y, _, kind, _ = m.lookup('31', 'C', 6)
    tx, ty = true_position('31', 'C', 6, bumpy=True)
    assert math.hypot(x - tx, y - ty) < 3.0         # within 3 um even with ~8 um uneven spacing


def test_saved_wins_and_file_roundtrip():
    m = new_map()
    m.set_sample(1, 1, {'A': [1, 2, 3]})              # a tiny sample: one set, one row, three columns
    m.save_point('11', 'A', 2, 1, 2, 3)
    m2 = CavityMap(m.path)
    assert m2.columns() == [1, 2, 3]
    assert m2.lookup('11', 'A', 2)[:4] == (1.0, 2.0, 3.0, 'saved')


def test_one_row_sample_needs_only_two_points():
    m = new_map()
    m.set_sample(1, 1, {'A': list(range(1, 13))})     # one set, one row of 12 (a file can hold more than the table)
    m.save_point('11', 'A', 1, 100, 200)
    m.save_point('11', 'A', 12, 320, 210)
    x, y, _, kind, _ = m.lookup('11', 'A', 7)
    assert kind == 'guessed' and abs(x - 220) < 1e-9 and abs(y - (200 + 60 / 11)) < 1e-9   # column 7 is 6 of 11 steps along


def test_ticked_shape_like_the_lab_sample():
    # row A has columns 1-5, row B has columns 2-5 (no cavity at B1)
    m = new_map()
    m.set_sample(5, 2, {'A': [1, 2, 3, 4, 5], 'B': [2, 3, 4, 5]})
    assert m.row_letters() == ['A', 'B'] and m.columns() == [1, 2, 3, 4, 5]
    assert m.exists('A', 1) and not m.exists('B', 1) and m.exists('B', 5)
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    assert make_steps(m) == [('11', 'A', 1, 'set'), ('51', 'A', 1, 'set'), ('52', 'A', 1, 'set'),
                             ('11', 'A', 5, 'inside'), ('11', 'B', 2, 'inside')]
    for key in [('11', 'A', 1), ('51', 'A', 1), ('52', 'A', 1), ('11', 'A', 5), ('11', 'B', 2)]:
        save_true(m, *key)
    x, y, _, kind, _ = m.lookup('42', 'B', 4)
    tx, ty = true_position('42', 'B', 4)
    assert kind == 'guessed' and abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6


def test_first_cavity_need_not_be_a1():
    m = new_map()
    m.set_sample(5, 2, {'A': [3, 4], 'B': [2, 3, 4]})        # first cavity is A3
    assert m.first_cavity() == ('A', 3)
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    steps = make_steps(m)
    assert steps[0] == ('11', 'A', 3, 'set') and ('11', 'A', 4, 'inside') in steps and ('11', 'B', 2, 'inside') in steps


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok  ', name)
