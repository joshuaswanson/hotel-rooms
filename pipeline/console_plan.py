"""What is on the flight deck and where: shared by whoever letters the panels and whoever builds the switches. Millimetres from the middle of each panel."""

TALL = 540
PANELS = {"air": (-970, 440, "LIFE SUPPORT"), "voice": (-520, 440, "COMMUNICATIONS"), "gravity": (0, 580, ""), "attitude": (520, 440, "ATTITUDE"), "power": (970, 440, "ELECTRICAL")}
#: The live display that the gravity lever stands on.
DISPLAY = {"x": 0, "y": 32, "wide": 520, "tall": 384}
ROW6 = [-175 + 70 * k for k in range(6)]
ROW8 = [-175 + 50 * k for k in range(8)]
ROW4 = [-150, -50, 50, 150]
GREEN, AMBER, WHITE, OFF, RED = "green", "amber", "white", "off", "red"


def row(kind, xs, y, labels, **more):
    return [{"kind": kind, "x": x, "y": y, "label": label, **{k: v[i] if isinstance(v, (list, tuple)) else v for k, v in more.items()}} for i, (x, label) in enumerate(zip(xs, labels))]


CONTROLS = {
    "air": [
        *row("gauge", (-140, 0, 140), 172, ("CABIN PRESS", "O2 PARTIAL", "CO2"), unit=("kPa", "kPa", "mmHg"), top=(140, 40, 10), at=(0.72, 0.53, 0.24), size=46),
        *row("display", (-108, 108), 74, ("CABIN TEMP", "HUMIDITY"), wide=124, tall=34, text=("21.5 °C", "44 %RH")),
        *row("toggle", ROW6, -6, ("FAN A", "FAN B", "SCRUB 1", "SCRUB 2", "HEAT EXCH", "SUIT LOOP"), up=(1, 1, 1, 0, 1, 0)),
        *row("knob", (-140, 0, 140), -98, ("TEMP", "AIR FLOW", "O2 MIX"), turn=(40, -25, 10), size=18),
        *row("key", ROW6, -206, ("", "", "", "", "", ""), legend=("CABIN\nAIR", "O2\nFLOW", "PURGE", "DEHUMID", "FILTER", "SUIT\nVENT"), lit=(GREEN, GREEN, OFF, WHITE, OFF, OFF)),
    ],
    "voice": [
        *row("display", (-72,), 176, ("S-BAND",), wide=252, tall=72, text=("2287.500",)),
        *row("knob", (138,), 172, ("TUNE",), turn=(-35,), size=27),
        *row("toggle", ROW6, 72, ("XMIT", "RCV", "RELAY", "SQUELCH", "TAPE", "BEACON"), up=(0, 1, 1, 0, 0, 1)),
        *[{"kind": "key", "x": -168 + 50 * (k % 3), "y": -14 - 50 * (k // 3), "label": "", "legend": mark, "lit": WHITE, "wide": 40, "tall": 40} for k, mark in enumerate("123456789*0#")],
        *row("slider", (30, 80, 130, 180), -118, ("CREW", "CABIN", "GROUND", "MUSIC"), share=(0.62, 0.45, 0.8, 0.3), long=150),
        *row("key", (40, 105, 170), -222, ("", "", ""), legend=("CALL\nDESK", "HOLD", "MUTE"), lit=(AMBER, OFF, OFF)),
    ],
    "gravity": [
        *row("key", [-245 + 70 * k for k in range(8)], -214, ("",) * 8, legend=("SPIN\nLOCK", "FIELD\nA", "FIELD\nB", "TRIM", "CREW\nADVISED", "SECURE\nLOOSE", "TEST", "LAMP"), lit=(GREEN, GREEN, GREEN, OFF, WHITE, AMBER, OFF, OFF)),
    ],
    "attitude": [
        *row("ball", (-92,), 124, ("FDAI",), size=72),
        {"kind": "gauge", "x": 118, "y": 176, "label": "PITCH RATE", "unit": "°/s", "top": 5, "at": 0.47, "size": 43},
        {"kind": "gauge", "x": 118, "y": 58, "label": "ROLL RATE", "unit": "°/s", "top": 5, "at": 0.56, "size": 43},
        *row("selector", ROW4, -58, ("SCS MODE", "RATE", "DEADBAND", "REF"), turn=(-50, 0, 50, 20)),
        *row("guard", ROW4, -158, ("THRUST A", "THRUST B", "THRUST C", "THRUST D"), shut=(1, 1, 1, 0)),
        *row("led", ROW4, -222, ("ARM", "ARM", "ARM", "ARM"), lit=(GREEN, GREEN, GREEN, AMBER)),
    ],
    "power": [
        *[item for k, (y, names) in enumerate(((206, ("MAIN A", "MAIN B", "BATT 1", "BATT 2", "BATT 3", "INV 1", "INV 2", "AC BUS")), (146, ("LTG", "GALLEY", "PUMP 1", "PUMP 2", "S-BAND", "GMBL 1", "GMBL 2", "SPARE")), (86, ("HTR 1", "HTR 2", "FAN A", "FAN B", "PANEL", "SUITE", "EVA", "SPARE")))) for item in row("breaker", ROW8, y, names, amps=(20, 20, 30, 30, 30, 15, 15, 10) if k == 0 else (5, 10, 7.5, 7.5, 5, 10, 10, 5), out=tuple(name == "SPARE" for name in names))],
        *row("toggle", ROW6, 10, ("BUS TIE", "CHARGER", "INV SEL", "FUEL CELL", "ARRAY", "DUMP"), up=(0, 1, 1, 1, 1, 0)),
        *row("gauge", (-112, 0, 112), -96, ("DC VOLTS", "DC AMPS", "AC FREQ"), unit=("V", "A", "Hz"), top=(50, 100, 800), at=(0.56, 0.38, 0.5), size=42),
        *row("key", ROW6, -210, ("",) * 6, legend=("MAIN\nBUS", "ARRAY\nTRACK", "BATT\nCHG", "LOAD\nSHED", "RESET", "MASTER\nALARM"), lit=(GREEN, GREEN, WHITE, OFF, OFF, OFF)),
    ],
}
CONTROLS = {name: [item for item in items if item] for name, items in CONTROLS.items()}
LEGENDS = [(name, k) for name, items in CONTROLS.items() for k, item in enumerate(items) if item["kind"] == "key"]
READOUTS = [(name, k) for name, items in CONTROLS.items() for k, item in enumerate(items) if item["kind"] == "display"]
DIALS = [(name, k) for name, items in CONTROLS.items() for k, item in enumerate(items) if item["kind"] == "gauge"]
#: Cells across and down in the pictures that the keys, readouts and dials are cut from.
KEY_GRID, READOUT_GRID, DIAL_GRID = (8, 6), (2, 2), (4, 2)
WARNINGS = [
    [("CABIN PRESS", OFF), ("O2 LOW", OFF), ("CO2 HIGH", OFF), ("SUIT COMP", OFF), ("COMMS", GREEN), ("FIRE", OFF), ("CRYO PRESS", OFF), ("H2O SEP", OFF), ("GLYCOL", OFF), ("HATCH", GREEN)],
    [("GIMBAL LOCK", OFF), ("THRUST D", AMBER), ("RATE LIMIT", OFF), ("STAR TRACK", GREEN), ("MAIN A", OFF), ("MAIN B", OFF), ("INVERTER", OFF), ("FUEL CELL", OFF), ("ARRAY", GREEN), ("DOCKED", OFF)],
]
