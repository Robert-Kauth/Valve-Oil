# QIDI Q2 stock config snapshots

Source repository: <https://github.com/Robert-Kauth/Qidi-Q2-Defaults>

Runtime restore path: `installer/runtime/legacy_manual_install.py`.

Bundled restore roots:

- `installer/stock/qidi-q2-defaults/firmwares/1.1.1/config/`

Firmware `1.1.1` uses defaults commit `c98876554b5e769dc2eba1f71d64b490dbe69e49` (tag `qidi-q2-firmware-1.1.1-4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7`). Its release archive is `Q2_V1.1.1.zip`, 137130401 bytes, with SHA-256 `4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7`; QIDI publishes it at <https://github.com/QIDITECH/QIDI_Q2/releases/tag/Q2_V1.1.1>. The SOC payload `QD_Q2_SOC_V1.1.1_20260109_Release` is the Debian package `qidi-q2-system` 1.1.1, with SHA-256 `fcb48d77cbf707079cee2ecc00913f539d80d2221e16935592738c449e6eb700`. The files come from its `home/mks/printer_data/config/`. The Q2's package has no firmware manifest.

The snapshot comes from the release archive, not QIDI's "Source code" tarball, whose `drying.conf` and Klipper files differ from what the printer installs. QIDI ships `drying.conf` with CRLF line endings and the other files with LF; the snapshot keeps both. The files contain no copyright e-mail addresses, so nothing is redacted.

The installer keys Q2 firmware as `q2-<version>`; the snapshot directory keeps QIDI's version.

Legacy manual-install reset selects the restore root by detected firmware.

Excluded runtime files:

- `config/saved_variables.cfg.bak`: QIDI's package restores it into `saved_variables.cfg`.
- `config/box.cfg`: QIDI's `box_detect` module rewrites it from `~/cfg_with_<boxes>` as Boxes are connected, with the Box's serial.
- `config/MCU_ID.cfg` and `config/saved_variables.cfg`: written on the printer.
- `config/timelapse.cfg`: `printer.cfg` includes it, but QIDI's package doesn't ship it.
