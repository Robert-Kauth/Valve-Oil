"""The printer user's home and name: /home/qidi and qidi on QIDI's printers, /home/mks and mks on the QIDI Q2.

System paths in the installer are logical absolute paths, which tests re-root under VO_SYSTEM_ROOT, while
VO_PRINTER_DATA_ROOT may point anywhere, so the home can't be read from printer_data's parent. It is
$VO_PRINTER_HOME when set, else the first known home that has printer_data/ on the real filesystem, else /home/qidi.
Both values are read once, at import, so module constants built from them are fixed like any other constant.

bootstrap.py and the scripts installed from installer/system/ run standalone and carry their own copy of this
discovery; installer/tests/host/test_printer_home.py checks that every copy agrees.
"""
from __future__ import annotations

import os
from pathlib import PurePosixPath

PRINTER_HOME_ENV = "VO_PRINTER_HOME"
KNOWN_HOMES = ("/home/qidi", "/home/mks")

HOME = os.environ.get(PRINTER_HOME_ENV) or next(
    (home for home in KNOWN_HOMES if os.path.isdir(f"{home}/printer_data")), KNOWN_HOMES[0])
USER = PurePosixPath(HOME).name
