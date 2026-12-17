# Lessons

## Verify tests in an environment like the user's

- **What happened (2026-12-17):** in Phase 2a a new `import yaml` went at the top of `test_box_firmware_flow.py`, before `installer.runtime` was imported. `installer.runtime` is what puts the vendored PyYAML on `sys.path`. The suite passed for me only because my scratch venv used `--system-site-packages` on a Python that had PyYAML, and it failed for the user.
- **Rule:** run the suite in a venv built from `installer/tests/requirements.txt` only, with no system site-packages, on the same Python as `build/test-venv`.
- **Rule:** in tests, import vendored modules (`yaml`, `rich`) only after an `installer.runtime` import.
