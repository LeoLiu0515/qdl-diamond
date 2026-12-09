"""Checks for cavity_map.py. Run:  python tests/test_cavity_map.py"""
import math
import os
import tempfile

from qdlutils.applications.qdlmove.cavity_map import (CavityMap, SampleLibrary, row_number, set_indices, set_name_at,
                                                      table_position)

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


def placed_again(set_name, row, col, turn_deg=3.0, shift=(-250.0, 180.0)):
    """Where a cavity is when the same sample is put on the stage again: turned and shifted."""
    x, y = true_position(set_name, row, col)
    a = math.radians(turn_deg)
    x0, y0 = ORIGIN
    dx, dy = x - x0, y - y0
    return (x0 + dx * math.cos(a) - dy * math.sin(a) + shift[0], y0 + dx * math.sin(a) + dy * math.cos(a) + shift[1])


def test_same_sample_placed_again_needs_only_two_cavities():
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    for key in CALIBRATION:
        save_true(m, *key)
    assert m.layout is not None                                    # the layout is kept ...
    m = CavityMap(m.path)                                          # ... also in the file (another day)
    m.start_over(keep_layout=True)
    assert m.points == {} and m.layout is not None
    m.save_point('11', 'A', 1, *placed_again('11', 'A', 1))
    x, y, _, kind, _ = m.lookup('52', 'A', 1)                      # one cavity: shift only, last time's angle
    tx, ty = placed_again('52', 'A', 1)
    assert kind == 'guessed' and 50 < math.hypot(x - tx, y - ty) < 150    # roughly there (the turn is not known yet)
    m.save_point('52', 'A', 1, tx, ty)                             # two cavities: the turn is known
    assert m.fit_problem() is None
    for key in [('42', 'C', 5), ('11', 'D', 12), ('21', 'B', 3)]:
        x, y, _, kind, _ = m.lookup(*key)
        tx, ty = placed_again(*key)
        assert kind == 'guessed' and math.hypot(x - tx, y - ty) < 1e-6


def test_same_sample_with_a_wrong_cavity_is_noticed():
    """With the real layout (tools/example_cavities.yaml, from the 11/24 notes): the three cavities of
    the same-sample setup, each one cavity off (one number down or one letter across) after the
    sample was turned and shifted: every mistake is reported. Right positions with a few um of
    measuring error are not."""
    import random
    import shutil
    import numpy as np
    example = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'example_cavities.yaml')
    path = os.path.join(tempfile.mkdtemp(), 'cavities.yaml')
    shutil.copy(example, path)
    m = CavityMap(path)
    old = [np.array(m.layout[k]) for k in ('origin', 'set_down', 'set_across', 'number', 'letter')]
    angle = math.radians(4)
    turn = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
    place = lambda key: turn @ CavityMap.predict(old, key) + np.array([300.0, -120.0])
    anchors = [(name, 'A', 1) for name in m.anchor_sets()]
    for anchor in anchors:
        for wrong in [(anchor[0], 'A', 2), (anchor[0], 'B', 1)]:
            m.start_over(keep_layout=True)
            for key in anchors:
                m.save_point(*key, *place(wrong if key == anchor else key))
            assert m.fit_problem() is not None, wrong
            assert m.lookup('42', 'C', 5)[3] is None                     # no guessing from it
    random.seed(1)
    for _ in range(20):
        m.start_over(keep_layout=True)
        for key in anchors:
            x, y = place(key)
            m.save_point(*key, x + random.uniform(-3, 3), y + random.uniform(-3, 3))
        assert m.fit_problem() is None                                  # 3 um of centring error is fine


def test_new_sample_forgets_the_layout():
    m = new_map()
    for key in CALIBRATION:
        save_true(m, *key)
    m.start_over(keep_layout=False)
    assert m.layout is None and m.lookup('42', 'C', 5)[3] is None


def test_several_people_keep_their_own_samples():
    folder = os.path.join(tempfile.mkdtemp(), 'samples')
    library = SampleLibrary(folder, old_file=None)
    assert library.samples() == [] and library.last() is None
    alice = library.create('Alice diamond')
    for key in CALIBRATION:
        save_true(alice, *key)
    bob = library.create('Bob / sample 2')                       # odd characters are fine in a name
    assert library.create('Alice diamond') is None               # names are unique
    assert library.create('  ') is None
    bob.mark_used()
    assert library.names()[0] == 'Bob / sample 2'                 # the most recent first
    again = SampleLibrary(folder, old_file=None).open('Alice diamond')   # another day
    assert again.name == 'Alice diamond' and again.layout is not None and len(again.points) == len(CALIBRATION)
    again.start_over(keep_layout=True)                           # old copies go to 'old', not into the list
    assert sorted(library.names()) == ['Alice diamond', 'Bob / sample 2']


def test_the_old_single_file_is_taken_in_once():
    folder = tempfile.mkdtemp()
    old = os.path.join(folder, 'cavities.yaml')
    m = CavityMap(old)
    for key in CALIBRATION:
        save_true(m, *key)
    library = SampleLibrary(os.path.join(folder, 'samples'), old_file=old)
    assert library.names() == ['Imported sample'] and len(library.open('Imported sample').points) == len(CALIBRATION)
    assert SampleLibrary(os.path.join(folder, 'samples'), old_file=old).names() == ['Imported sample']   # once


def lab_sample_position(key, angle=2.5, shift=(11700.0, 9700.0), set_across=(409.0, 0.0), set_down=(0.0, -400.0)):
    """Where a cavity is on a made-up sample like the lab's (lines across, numbers down, sets 400 um apart),
    turned by `angle` degrees and moved by `shift`."""
    a = math.radians(angle)
    i, j = set_indices(key[0])
    x = j * set_across[0] + row_number(key[1]) * 83.0 + i * set_down[0] + (key[2] - 1) * 0.0
    y = j * set_across[1] + i * set_down[1] + (key[2] - 1) * -28.0
    return (shift[0] + x * math.cos(a) - y * math.sin(a), shift[1] + x * math.sin(a) + y * math.cos(a))


def lab_sample(picks, **kw):
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    m.set_cavity_size(4, 10)
    for key in picks:
        x, y = lab_sample_position(key, **kw)
        m.save_point(*key, x, y, 0.0)
    return m


def worst_error(m, probes, **kw):
    worst = 0.0
    for key in probes:
        x, y, _, kind, _ = m.lookup(*key)
        assert kind == 'guessed'
        tx, ty = lab_sample_position(key, **kw)
        worst = max(worst, math.hypot(x - tx, y - ty))
    return worst


FAR = [('52', 'D', 10), ('42', 'B', 5), ('22', 'C', 3), ('32', 'D', 7)]


def test_the_setup_asks_for_a_fixed_number_of_reference_cavities():
    m = new_map()
    m.set_sample(['11', '21', '22', '31', '32', '41', '42', '51', '52'])
    assert m.reference_count(False) == 5 and m.reference_count(True) == 3
    m.set_sample(['11'])                                  # a sample with one set has no set steps to find
    assert m.reference_count(False) == 3


def test_reference_cavities_that_cannot_reach_everywhere_are_completed_from_a_typical_layout():
    spread = lab_sample([('11', 'A', 1), ('22', 'A', 1), ('51', 'A', 1), ('11', 'A', 10), ('11', 'D', 1)])
    assert spread.position_source() == 'fit' and worst_error(spread, FAR) < 1e-6          # fully measured: exact
    # the stage could not go far down: only set 11 and one cavity of set 21 were reached
    reachable = [('11', 'A', 1), ('11', 'A', 10), ('11', 'D', 1), ('11', 'D', 10), ('21', 'A', 1)]
    m = lab_sample(reachable)
    assert m.position_source() == 'prior' and m.fit_problem() is None
    assert worst_error(m, FAR) < 15                       # the unmeasured sets are estimates, near enough to fine-tune
    assert m.finish_setup() is True                       # the setup says part of it was not measured ...
    assert CavityMap(m.path).layout is not None           # ... and keeps the layout for next time
    # even all five inside one set, turned and moved a lot
    one_set = lab_sample([('11', 'A', 1), ('11', 'A', 10), ('11', 'D', 1), ('11', 'D', 10), ('11', 'B', 5)],
                         angle=8.0, shift=(14000.0, 7000.0))
    assert one_set.position_source() == 'prior' and worst_error(one_set, FAR, angle=8.0, shift=(14000.0, 7000.0)) < 15
    # a sample that is not like the typical one is still found to within a few tens of um
    other = lab_sample(reachable, set_across=(430.0, 0.0), set_down=(0.0, -380.0))
    assert worst_error(other, FAR, set_across=(430.0, 0.0), set_down=(0.0, -380.0)) < 30
    assert spread.finish_setup() is False                 # a fully measured sample is not "estimated"


def test_a_saved_cavity_remembers_micro_and_piezo_and_old_files_still_load():
    m = new_map()
    m.set_sample(['11', '21', '22'])
    m.save_point('11', 'A', 1, 11703.4, 9697.9, 1.5, micro=(11700.0, 9700.0), piezo=(3.4, -2.1))
    m.save_point('21', 'B', 2, 11800.0, 9300.0, 1.0)                           # no state given: like an old file
    again = CavityMap(m.path)
    assert again.saved_state('11', 'A', 1) == (11700.0, 9700.0, 3.4, -2.1, 1.5)   # put back exactly as it was
    assert again.points[('11', 'A', 1)]['x'] == 11703.4                             # x, y = micro + piezo
    assert again.saved_state('21', 'B', 2) is None and again.saved_state('22', 'A', 1) is None


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('ok  ', name)
