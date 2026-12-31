"""Which room is let under which number, for whatever has its number written on it."""

import json
from pathlib import Path

GUESTS = {int(number): room for number, room in json.loads((Path(__file__).resolve().parent.parent / "src" / "guests.json").read_text()).items()}
NUMBERS = {room: number for number, room in GUESTS.items()}
