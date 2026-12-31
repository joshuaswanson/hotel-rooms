"""Where the cable car hangs, and what stands in it.

`u` runs from the hotel door out over the valley, `v` to the left along the cable, `z` up from the cabin's floor. src/ropeway.js uses the same frame, carried along with the car.
"""

import math

import numpy as np

ZERO = (46.98085, -121.83398)
BEARING = 146.0
SUN_AT, SUN_UP = 60.0, 45.0
SUN = np.array([math.cos(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_UP))])

NEAR = {"u": (-2600.0, 5400.0), "v": (-4000.0, 4000.0)}
FAR = {"u": (-14000.0, 34000.0), "v": (-24000.0, 24000.0)}

RIVER, STRETCH = 690.0, 1.15
HALTS = {"left": (898.0, 640.0), "right": (-985.0, 650.0)}
