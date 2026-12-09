"""Test version only (the fake stages, no hardware): made-up measurements, so the setup can be shown
without a sample. The real version never uses this.

simulated_position(sample, cavity) says where the stage would have to be to see that cavity of a
made-up sample like the lab's one (lines across, numbers down, sets about 400 um apart, turned a little
and tilted). A sample that was set up before is "put back on the stage": its layout, turned and moved.
"""
import math

import numpy as np

from qdlutils.applications.qdlmove.cavity_map import LAYOUT_KEYS, CavityMap, row_number, set_indices

NEW_SAMPLE_TURN_DEG = 2.5
NEW_SAMPLE_ORIGIN = (11700.0, 9700.0)
PUT_BACK_TURN_DEG = 3.0                     # the same sample put on the stage again: turned this much ...
PUT_BACK_SHIFT = (250.0, -120.0)            # ... and moved this much (um)


def _turn(angle_deg: float):
    a = math.radians(angle_deg)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def simulated_position(cavity_map: CavityMap, key):
    """(x, y, z) in um where the stage would be for this cavity (set, line, number)."""
    if cavity_map.layout is not None:                       # a sample set up before, put back on the stage
        vectors = [np.array(cavity_map.layout[k]) for k in LAYOUT_KEYS]
        origin = vectors[0]
        xy = _turn(PUT_BACK_TURN_DEG) @ (CavityMap.predict(vectors, key) - origin) + origin + np.array(PUT_BACK_SHIFT)
    else:                                                    # a new sample: a typical one
        i, j = set_indices(key[0])
        flat = np.array([83.0 * row_number(key[1]) + 409.0 * j, -28.0 * (key[2] - 1) - 400.0 * i])
        xy = _turn(NEW_SAMPLE_TURN_DEG) @ flat + np.array(NEW_SAMPLE_ORIGIN)
    x, y = float(xy[0]), float(xy[1])
    z = 2.0 + 0.002 * (x - NEW_SAMPLE_ORIGIN[0]) - 0.001 * (y - NEW_SAMPLE_ORIGIN[1])      # the surface is tilted
    return x, y, z
