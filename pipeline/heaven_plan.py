"""Where everything in heaven is: out from the hotel's door, across to the left, and up. The suite stands on the summit of a cloud."""

import math

CENTRE = (13.6, 0.0)
FLOOR = 0.48
STEPS, TREAD = 3, 0.42
RADIUS = 6.1
COLUMNS, RING, TALL = 12, 5.45, 4.55
CAUSEWAY = (0.35, 1.55)
GATES, LEAF = 4.75, 1.32
ANGELS = ((3.15, 2.30), (3.15, -2.30))
BATH, BATH_RADIUS = (13.6, 9.55), 2.05
LANDING, LANDING_RADIUS = (13.6, -10.2), 1.75
PATHS = (((13.6, 6.0), (13.6, 8.0), 0.95), ((13.6, -6.0), (13.6, -8.8), 0.95))
BED = (17.15, 0.0)
SHRINE = (118.0, -96.0, 34.0)
SUN = tuple(c / math.sqrt(sum(x * x for x in (0.80, -0.44, 0.40))) for c in (0.80, -0.44, 0.40))
NEAR = {"from": (-18.4, -32.0, -10.0), "size": (64.0, 64.0, 24.0), "cells": (256, 256, 96)}
MID = {"from": (-754.4, -768.0, -130.0), "size": (1536.0, 1536.0, 384.0), "cells": (320, 320, 96)}


def column(k):
    """Two bays stand open to the causeway and to the head of the bed."""
    turn = (k + 0.5) / COLUMNS * math.tau
    return CENTRE[0] + RING * math.cos(turn), CENTRE[1] + RING * math.sin(turn)


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
