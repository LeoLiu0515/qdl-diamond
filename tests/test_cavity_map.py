"""Checks for cavity_map.py. Run:  python tests/test_cavity_map.py"""
import math
import os
import tempfile

from qdlutils.applications.qdlmove.cavity_map import CavityMap, row_number, set_indices, set_name_at, table_position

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


# What the Calibrate window asks for: 3 sets' A01, then A12 and D01 inside set 11.
CALIBRATION = [('11', 'A', 1), ('51', 'A', 1), ('52', 'A', 1), ('11', 'A', 12), ('11', 'D', 1)]


def test_names():
    m = new_map()
    assert m.set_names() == ['11', '21', '31', '41', '51', '22', '32', '42', '52']      # no set 12
    assert m.row_letters() == list('ABCD') and m.columns() == list(range(1, 13))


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
    for target in [('11', 'C', 5), ('42', 'B', 6), ('21', 'D', 8), ('22', 'A', 7)]:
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
    m.set_sample(['11'])
    m.save_point('11', 'A', 2, 1, 2, 3)
    m2 = CavityMap(m.path)
    assert m2.set_names() == ['11'] and m2.configured
    assert m2.lookup('11', 'A', 2)[:4] == (1.0, 2.0, 3.0, 'saved')


def test_table_ticks_become_set_names():
    # first column of the table: rows 1-5 ticked, second column: rows 2-5 ticked
    ticked = [(r, 0) for r in range(5)] + [(r, 1) for r in range(1, 5)]
    names = [set_name_at(r, c) for r, c in ticked]
    assert sorted(names) == ['11', '21', '22', '31', '32', '41', '42', '51', '52']      # no set 12
    assert [table_position(n) for n in ['11', '21', '22']] == [(0, 0), (1, 0), (1, 1)]


def test_anchor_sets_are_far_apart_and_the_steps_follow():
    m = new_map()
    m.set_sample(['11', '21', '31', '41', '51', '22', '32', '42', '52'])
    anchors = m.anchor_sets()
    assert '11' in anchors and '51' in anchors and len(anchors) == 3
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    steps = make_steps(m)
    assert [s[:3] for s in steps[:3]] == [(a, 'A', 1) for a in anchors]
    assert steps[3][1:3] == ('A', 12) and steps[4][1:3] == ('D', 1) and steps[3][0] == anchors[0]


def test_calibration_from_the_chosen_steps_guesses_everything():
    m = new_map()
    m.set_sample(['11', '21', '31', '41', '51', '22', '32', '42', '52'])
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    for set_name, row, col, _ in make_steps(m):
        save_true(m, set_name, row, col)
    x, y, _, kind, _ = m.lookup('42', 'C', 5)
    tx, ty = true_position('42', 'C', 5)
    assert kind == 'guessed' and abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6


def test_one_set_sample_needs_only_the_cavities_of_that_set():
    m = new_map()
    m.set_sample(['11'])
    assert m.anchor_sets() == ['11']
    for key in [('11', 'A', 1), ('11', 'A', 12), ('11', 'D', 1)]:
        save_true(m, *key)
    x, y, _, kind, _ = m.lookup('11', 'C', 7)
    tx, ty = true_position('11', 'C', 7)
    assert kind == 'guessed' and abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6


def test_sets_can_have_other_sizes():
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    for lines, numbers in [(3, 8), (5, 13), (4, 12)]:
        m = new_map()
        m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
        m.set_cavity_size(lines, numbers)
        assert len(m.row_letters()) == lines and len(m.columns()) == numbers
        assert CavityMap(m.path).sample['cavity_columns'] == numbers          # kept in the file
        steps = make_steps(m)
        last_letter = chr(ord('A') + lines - 1)
        assert steps[3][1:3] == ('A', numbers) and steps[4][1:3] == (last_letter, 1)
        # work out the sample with this size from the five steps; every cavity is found
        true = lambda s, r, c: true_position(s, r, c)
        for s_, r_, c_, _ in steps:
            save_true(m, s_, r_, c_)
        x, y, _, kind, _ = m.lookup('42', last_letter, numbers)
        tx, ty = true_position('42', last_letter, numbers)
        assert kind == 'guessed' and abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6, (lines, numbers)


def test_sets_in_one_line_need_only_two_anchor_sets():
    m = new_map()
    m.set_sample(['11', '21', '31', '41', '51'])                # a single column of sets
    assert m.anchor_sets() == ['11', '51']
    m.set_sample(['11', '12'])
    assert m.anchor_sets() == ['11', '12']
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    m.set_sample(['11', '21', '31', '41', '51'])
    steps = make_steps(m)
    assert len(steps) == 4                                       # 2 sets + 2 cavities inside the first
    for s_, r_, c_, _ in steps:
        save_true(m, s_, r_, c_)
    x, y, _, kind, _ = m.lookup('31', 'C', 5)
    tx, ty = true_position('31', 'C', 5)
    assert kind == 'guessed' and abs(x - tx) < 1e-6 and abs(y - ty) < 1e-6


def test_a_position_saved_in_the_wrong_place_is_noticed():
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    for s_, r_, c_, _ in make_steps(m):
        save_true(m, s_, r_, c_)
    assert m.fit_problem() is None and m.model_vectors() is not None            # good positions: fine
    m.save_point('11', 'A', 1, 11399.0, 9948.0, 0.0)                              # saved before moving the stage
    assert m.fit_problem() is not None
    assert m.model_vectors() is None                                              # no drawing from it
    x, y, z, kind, message = m.lookup('42', 'C', 5)
    assert kind is None and 'regular grid' in message                              # and no guessing from it


def test_saving_without_moving_the_stage_is_noticed():
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    m.save_point('11', 'A', 1, 11399.0, 9948.0, 0.0)
    assert m.same_place_as('11', 'A', 12, 11399.0, 9948.0) == '11A01'           # same place, another cavity
    assert m.same_place_as('11', 'A', 1, 11399.0, 9948.0) is None               # re-saving the same cavity is fine
    assert m.same_place_as('11', 'A', 12, 11712.0, 9368.0) is None
    # four positions that are the same place (the stage never moved): not a usable grid
    for key in [('11', 'A', 12), ('22', 'A', 1), ('51', 'A', 1)]:
        m.save_point(*key, 11399.0, 9948.0, 0.0)
    m.save_point('11', 'D', 1, 11968.0, 9709.0, 0.0)
    assert m.fit_problem() is not None and m.model_vectors() is None


def test_a_set_size_that_would_make_sets_overlap_is_noticed():
    from qdlutils.applications.qdlmove.calibration_wizard import make_steps
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    m.set_cavity_size(4, 16)                 # 16 cavities, 20 um apart, fit in the 400 um between sets
    for s_, r_, c_, _ in make_steps(m):
        save_true(m, s_, r_, c_)
    assert m.fit_problem() is None
    m.set_cavity_size(4, 21)                 # 21 cavities would be 400 um long: longer than the step to the next set
    assert 'overlap' in m.fit_problem()
    assert m.model_vectors() is None         # the map does not draw sets on top of each other


def test_running_the_setup_again_starts_from_nothing_and_keeps_a_copy():
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    for key in CALIBRATION:
        save_true(m, *key)
    backup = m.start_over()
    assert m.points == {} and m.fit() is None                   # nothing old left to mix with the new positions
    assert CavityMap(m.path).points == {}                        # also in the file
    assert len(CavityMap(backup).points) == len(CALIBRATION)     # the old positions are in the copy
    assert m.start_over() is None                                # nothing saved: no copy


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok  ', name)
