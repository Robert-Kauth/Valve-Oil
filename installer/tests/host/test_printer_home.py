from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from installer.runtime import printer_home
from installer.tests.helpers import REPO_ROOT, load_source

# printer_home.py and the copies of its discovery in the files that run without the bundle: bootstrap.py, and the
# scripts installed into /usr/local/lib.
COPIES = (
    "installer/runtime/printer_home.py",
    "installer/runtime/bootstrap.py",
    "installer/system/vo_status.py",
    "installer/system/vo_addons.py",
    "installer/system/vo_box_monitor.py",
    "installer/system/vo_boot_animation.py",
    "installer/system/vo_klipper_launch.py",
)


def _discovered(copy: str, environ: dict[str, str], printer_data: set[str]) -> str:
    """The home `copy` finds when imported with `environ` and only the `printer_data` folders under /home."""
    real_isdir = os.path.isdir

    def isdir(path) -> bool:
        path = os.fspath(path)
        return path in printer_data if path.startswith("/home/") else real_isdir(path)

    with mock.patch.dict(os.environ, environ, clear=True), mock.patch("os.path.isdir", isdir):
        module = load_source(f"printer_home_copy_{Path(copy).stem}", REPO_ROOT / copy)
    return str(module.HOME)


class PrinterHomeTests(unittest.TestCase):
    def test_every_copy_finds_the_same_home(self):
        # Every printer before the Q2 runs as qidi, and the Q2 as mks; a copy that disagreed would put a service's files
        # in one home and look for them in the other. qidi comes first, so a qidi printer resolves as it always did.
        cases = (
            ({}, set(), "/home/qidi"),
            ({}, {"/home/mks/printer_data"}, "/home/mks"),
            ({}, {"/home/qidi/printer_data", "/home/mks/printer_data"}, "/home/qidi"),
            ({printer_home.PRINTER_HOME_ENV: "/home/mks"}, {"/home/qidi/printer_data"}, "/home/mks"),
            ({printer_home.PRINTER_HOME_ENV: "/home/qidi"}, {"/home/mks/printer_data"}, "/home/qidi"),
        )
        for environ, printer_data, expected in cases:
            for copy in COPIES:
                with self.subTest(environ=environ, printer_data=sorted(printer_data), copy=copy):
                    self.assertEqual(_discovered(copy, environ, printer_data), expected)

    def test_units_run_as_the_printer_user(self):
        # On the Q2 every service Valve Oil installs runs as mks, from mks's home.
        script = (
            "from installer.runtime import addons, addons_service, auto_update, boot_screen, box_config, remote_screen,"
            " status_service\n"
            "units = [module.UNIT_CONTENT for module in (addons_service, boot_screen, box_config, remote_screen,"
            " status_service)]\n"
            "units.append(auto_update.SERVICE_CONTENT)\n"
            "units += [addon.render_unit(addons.addon_paths(addon.id))"
            " for addon in (addons.OCTOEVERYWHERE, addons.OBICO, addons.TAILSCALE, addons.ZEROTIER)]\n"
            "print('\\0'.join(units))\n"
        )
        result = subprocess.run([sys.executable, "-c", script], cwd=REPO_ROOT, capture_output=True, text=True,
                                env={**os.environ, printer_home.PRINTER_HOME_ENV: "/home/mks"}, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        units = result.stdout.split("\0")
        self.assertEqual(len(units), 10)
        for unit in units:
            with self.subTest(unit=unit.splitlines()[0]):
                self.assertIn("\nUser=mks\n", unit)
                self.assertNotIn("/home/qidi", unit)


if __name__ == "__main__":
    unittest.main()
