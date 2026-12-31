"""The first floor: the same corridor, numbered from 101."""

import os
import runpy
from pathlib import Path

os.environ["FLOOR"] = "1"
runpy.run_path(str(Path(__file__).parent / "corridor.py"), run_name="__main__")
