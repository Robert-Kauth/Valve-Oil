# Valve Oil: QIDI Q2 (firmware v1.1.1) support

Goal: someone can install Valve Oil on a QIDI Q2 running QIDI firmware v1.1.1 over SSH, and the
install succeeds. Updating Valve Oil, uninstalling, and `restore.sh` also work.

Decisions (user, 2026-11-25): community tier, stock board firmware (no flashing), v1.1.1 only,
local branch `dev` (no push or PR).

## What we learned (Phase 0, done)

Sources: `tasks/q2-probe.tar.gz` (the live printer, gitignored) and QIDI's release
`QIDI_Q2-Q2_V1.1.1.tar.gz` (GitHub QIDITECH/QIDI_Q2, sha256
`64c84f4be0952d93ccc5a8b49be83a078253de067435553cec4f127e634260ee`, 71044160 bytes).

| Requirement (docs/community-printers.md) | Q2 v1.1.1 | Status |
| --- | --- | --- |
| 1. Python 3.9 (system, klippy-env, moonraker-env) | 3.9.2 for all three | ✅ |
| 2. QIDI platform: `qidi` user, firmware manifest | user `mks`, `/home/mks`; no `firmware_manifest.json`; firmware shows up only as dpkg `qidi-q2-system 1.1.1`; touchscreen program is `makerbase-client` (no `qidi-client`, no `QIDI_Client/`) | ❌ needs platform work |
| 3. Published firmware with a stock mirror | QIDI's GitHub source tarball (config, klippy, moonraker, Fluidd 1.30.4); no board `.bin` files, no SOC archive; installed from a USB drive through the touchscreen | ⚠️ no `Qidi-Q2-Defaults` mirror |
| 4. Motion and positions | values extracted (see Phase 5) | todo |
| 5. Slicer G-code and path contracts | none yet | todo |
| 6. Boards recorded | boards stay unmanaged (never read or flashed); see Phase 2 | by decision |
| 8. Owner who tests | user | ✅ |

The Q2 runs QIDI's older platform generation, from the Plus 4 era:

- Klipper is before v0.14 (`LookAheadQueue`, no motion_queuing), with a different `homing.py`. There is no `box_config.py` and no `print_stats_manager.py`, so the `SET_PRINT_SUB_STATUS` command doesn't exist. The Box code is QIDI's original compiled USB Box modules (`box_stepper`, `box_rfid`, `box_extras`, `box_detect` `.so`), configured in `box1..4.cfg`. It has none of `box485`, `box2base` or `multi_color_controller`.
- All of QIDI's macros are in one `gcode_macro.cfg`. There's no `klipper-macros-qd/` and no `_km_globals`. KAMP overrides `BED_MESH_CALIBRATE`.
- Moonraker is the same QIDI fork, but an older version from before the cloud features. The `moonraker_klippy_apis`, `moonraker_used_extruders` and `metadata_3mf` patchers refuse on it, while `moonraker_spoolman` and `moonraker_file_manager` match.
- Kernel `5.10.160` (Feb 27 2025) isn't in the zram list, so zram is skipped and doesn't refuse the install.

What the installer would do today on a Q2: it refuses before any patch runs. It finds no firmware manifest, `preflight` needs `klipper-macros-qd/*`, and `/home/qidi` is hard-coded in about 125 places.

Measured size: comparable to the Smart 5 addition (119 files), plus the platform work below.

### Correction (2026-11-25): the real firmware package

`QIDI_Q2-Q2_V1.1.1.tar.gz` is GitHub's auto-generated source tarball of QIDI's tag. QIDI's actual update package is the release asset `Q2_V1.1.1.zip`, from <https://github.com/QIDITECH/QIDI_Q2/releases/tag/Q2_V1.1.1>:

- The zip: 137130401 bytes, sha256 `4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7`.
- It holds the same SOC/MCU/THR layout as the newer printers:
  - `QD_Q2_SOC_V1.1.1_20260109_Release`, the Debian package `qidi-q2-system` 1.1.1 from Makerbase, sha256 `fcb48d77…`.
  - `QD_Q2_MCU`, sha256 `eac766ba…`.
  - `QD_Q2_THR`, sha256 `e114de22…`.
- The SOC prefix is `QD_Q2_SOC_`. The package still has no `firmware_manifest.json`, so the printer is identified by dpkg.
- Board images ship inside the deb too: `~/klipper.bin` matches `QD_Q2_MCU` and `~/klipper_THR.bin` matches `QD_Q2_THR`.
- `~/QD_Q2/{access,bin/client,bin/start.sh}` is the Q2's equivalent of `QIDI_Client/`. Phase 2 uses it.
- **The deb, not the source tarball, is the stock reference.** The tarball's `drying.conf` and several klippy files (`virtual_sdcard.py`, `gcode.py`, `pause_resume.py`, `box_extras.so`, `autotune_tmc.py`, `motor_constants.py`) differ from what QIDI shipped.
- `autotune_tmc.py` ships with QIDI's package; the user didn't add it. `color_feeder.py` and `feed_slot.py` are in neither, so on the live printer they're leftovers from earlier firmware.

## Design principle

Don't scatter `if printer == "q2"` through the code. Add **per-printer platform capabilities** in
`installer/package.yaml`, and gate each feature on one of them. A feature the Q2's platform can't
support is off, and says so, instead of half-running. Every existing printer keeps its current
values by default, so its behavior doesn't change. That has to be proven by the existing tests
passing unchanged, apart from fixture paths.

Sketch of the Q2 entry:

```yaml
- id: q2
  display_name: QIDI Q2
  support: community
  identify: {system_package: qidi-q2-system}   # instead of soc_file_prefix
  firmware_key_prefix: "q2-"
  firmware: [q2-1.1.1]
  stock_snapshots: stock/qidi-q2-defaults/firmwares
  macros: klipper/printers/q2
  platform:
    client_service: makerbase-client    # replaces the hard-coded qidi-client
    qidi_firmware_delivery: false       # no target_firmware or restore_sets
    managed_boards: none                # boards never read or flashed (explicit flag)
    usb_install: false                  # SSH install only
    box: none                           # no Box on the test printer
    macro_layer: legacy                 # gcode_macro.cfg, no klipper-macros-qd
    system_optimizations: [ ...the allow-list that works on the Q2... ]
```

## Plan

Each phase ends with its checks green and a commit. Phases 1–2 change no behavior on existing
printers.

### Phase 1: printer user and home from one source of truth  *(L)*

Design. In the code, system paths are logical absolute paths, which tests re-root under
`VO_SYSTEM_ROOT`, while `VO_PRINTER_DATA_ROOT` points at a temp dir outside that root. So the
home can't come from `printer_data.parent`. Instead:

- New `installer/runtime/printer_home.py` (stdlib only):
  - `HOME` is `$VO_PRINTER_HOME` if set, else the first of `/home/qidi` and `/home/mks` that has `printer_data/`, else `/home/qidi`.
  - `USER` is `Path(HOME).name`.
  - Both are evaluated once, at import.
- Module constants become `f"{HOME}/..."`. On a qidi printer they are byte-for-byte what they are today.
- `bootstrap.py` (which must import nothing from the bundle) and the scripts installed into `/usr/local/lib` carry the same six-line discovery, each with a comment pointing at `printer_home.py`. A test checks that every copy agrees.
- Scope is only the code the Q2 runs. The Max 4-only paths (Valve Oil's Klipper tree `klipper/klippy/*`, Box extras, `QIDI_Client` patch targets, `config/` stock mirror, boot_logo) keep their literals and are gated off on the Q2 in Phase 2.

- [x] `printer_home.py`, plus a unit test of the discovery order (qidi first, mks, then the fallback).
- [x] Runtime constants on paths the Q2 runs: `cli.py`, `bootstrap.py`, `addons*.py`, `auto_update.py` (also its `USER` fallback), `remote_screen.py`, `static_build.py`, `moonraker_*` (spoolman and file_manager only), `system_optimizations.py:80`, `earlier_names.py`, `usb_install.py` message, `status_service.py`, `box_config.py`, `boot_screen.py`.
- [x] Unit templates: `User={USER}` (13 sites) and the `remote_screen.py:46` ExecStart.
- [x] `/usr/local/lib` scripts: `vo_status.py`, `vo_addons.py`, `vo_box_monitor.py`, `vo_boot_animation.py`, `vo_klipper_launch.py`.
- [x] `package.yaml` paths that the Q2 uses: Fluidd and Moonraker targets, using a `{home}` token expanded at load.
- [x] `install-latest.sh` and `install.sh` fallback: probe `/home/qidi` then `/home/mks`.
- [x] Tests (the lifecycle install under `mks` was replaced by a subprocess unit test, because lifecycle fixtures hard-code `home/qidi`; to revisit in Phase 2): existing tests pass unchanged (they're the proof that nothing changes on qidi printers), plus one lifecycle install run with `VO_PRINTER_HOME=/home/mks`.
- [x] Check: `run_installer_core_tests.py` and `check_identifiers.py` pass.

Phase 1 result (2026-11-25):

- 26 files changed, plus the new `printer_home.py` and `tests/host/test_printer_home.py`.
- The suite went from 50/51 modules passing to 51/52, the only failure being the known sandbox `/tmp` module. Existing tests are unchanged, and `check_identifiers` passes.
- Carried into Phase 2:
  - `remote_screen.py` `NGINX_QIDI_ROOT` is matched against QIDI's stock nginx site, and the Q2's site needs checking.
  - The Fluidd asset name `index-DlFvHGAh.js` is QIDI's Max 4 bundle.
  - The probe needs to confirm whether `/home/qidi/printer_data` exists on the Q2: `/home/qidi` there is root-owned and has one subdirectory.
- Don't commit `.claude/` or `.mcp.json`: they're sandbox mount placeholders.

### Phase 2: per-printer platform capabilities  *(L)*

- [ ] `PrinterSpec` and `manifest.py`: add `identify.system_package`. `soc_file_prefix`, `target_firmware` and `restore_sets` are optional when `qidi_firmware_delivery: false`, and the version format can be non-QIDI (`1.1.1`). Validate all of that strictly.
- [ ] `firmware.py`: when there's no manifest, look up `dpkg-query -W -f='${Version}' <system_package>` (the same approach as `usb/postinst:71-80`). Give `DetectedFirmware` `soc_file=None`, and fix its consumers (install_flow, runner, update_check, board_*, firmware_update, qidi_package, restore_helper, box_enablement, uninstall, `scripts/usb_drive_image.py`).
- [ ] Turn QIDI firmware delivery off: `firmware_update_plan` returns early with "not delivered", and `block_qidi_package_updates` returns None. The hourly update check reports Valve Oil updates only.
- [ ] Boards: `managed_boards: none` relaxes `validate_board_targets`. Guard the standalone tools: `thr_firmware.py:150,165` (currently raises) and `box_firmware.py:35,328` (would flash a Max 4 Box image onto a Q2 Box). `box-firmware.sh`, `mainboard-firmware.sh` and the THR flash refuse on the Q2.
- [ ] Services: `client_service` replaces the hard-coded `qidi-client` in service_priority, `moonraker_allowed_services`, `install_screen`, boot_screen, `firmware_update.SERVICES` and `box_firmware.SERVICES`. Leave out steps that need `QIDI_Client/` (`qidiclient_static_gifs`, `cpu_tuning`'s `qidi-tuning`, the boot_path dosfstools `.deb`, the `fluidd_filament_config` link, `qidiclient_firmware_popup`).
- [ ] `system_optimizations` gets a per-printer allow-list. Start with an empty list for the Q2, then add back the ones checked on it (apt_sources matches bullseye; wifi_wait and webcam_id add drop-ins to `makerbase-*` units that exist on the Q2).
- [ ] `usb_install: false`: the USB drive image and `postinst` refuse the Q2 cleanly, and the docs say SSH only.
- [ ] Tests: printer-matrix tests for each capability, and a test that an existing printer's plan is identical before and after.

### Phase 3: Q2 stock snapshot  *(S)*  ✅ done 2026-12-16

- [x] `installer/stock/qidi-q2-defaults/firmwares/1.1.1/config/`, 11 files, byte for byte from the mirror. The mirror was checked against QIDI's zip: it is identical to the SOC deb's `home/mks/printer_data/config` apart from the excluded `.bak`. Line endings are kept (`drying.conf` is CRLF), and there were no e-mails to redact.
  - Excluded: `saved_variables.cfg.bak`, and `box.cfg`, which `box_detect.so` rewrites from `~/cfg_with_<n>`, with a Box serial in it. `MCU_ID.cfg`, `saved_variables.cfg` and `timelapse.cfg` aren't shipped.
- [x] The snapshot `README.md` cites the mirror (<https://github.com/Robert-Kauth/Qidi-Q2-Defaults>), commit `c98876554b5e769dc2eba1f71d64b490dbe69e49`, and the archive and SOC hashes.
- [x] The "QIDI Q2" section in `openspec/observations/qidi-platform.md` covers the package, host, and Klipper and stock config. Per-file tree hashes live in the mirror itself, so they aren't copied here.
- Checks: `check_identifiers` and `check_stock_config` pass. The `openspec` CLI isn't installed here, so `openspec validate` hasn't run.

### Phase 4: preflight and patches for the Q2  *(M)*

- [ ] `preflight` `required_files`/`required_lines` become per printer or per macro layer, with no `klipper-macros-qd/*` for the Q2.
- [ ] Patch variants for `q2-1.1.1`:
  - Apply as-is: `stepper_z_homing_retract_dist`, `z_tilt_speed`, `board_fan_steppers`, `extruder_run_current`, `official_fila25_*`.
  - Need a Q2 variant: `stepper_x/y_homing_speed`, `printer_max_velocity`, `bed_mesh_speed`, `hotend_fan_tachometer_poll_interval`, `chamber_thermal_protection_sensor_max_temp`, `filament_switch_sensor` (hash `1995e74e…`).
  - Skip, because the options or files are missing: the second and retract homing speeds, `stepper_x/y_homing_retract_dist`, `timelapse_*`, `closed_loop_*`, `virtual_sdcard_on_error_gcode` (a new "add option" mechanism is out of scope for v1).
- [ ] Delete patches on `gcode_macro.cfg` for the macros Valve Oil replaces (CANCEL_PRINT, CUT_FILAMENT_1, MOVE_TO_TRASH, M106, M107, homing_override, RESUME), using the stock hashes.
- [ ] Host-file patchers: `klipper_box_config`, `klipper_print_stats_manager`, `box_config` and `fluidd_box_filaments` skip on the Q2 (gated by capability). The Moonraker patchers either get Q2 variants or are left off; `spoolman` and `file_manager` already match.
- [ ] `klipper_tree`: Valve Oil's Klipper isn't offered on the Q2 (no `qidi_modules` entry), and the UI and docs say so.

### Phase 5: Q2 macro layer  *(L, the core of the work)*

- [ ] `installer/klipper/printers/q2/{printer_profile,homing,nozzle_motion}.cfg`, using the values from the stock files:
  - Bed and limits: 270×270×260, centre 135,135, clear position X88 Y287.
  - Homing: sensorless Y-X-Y at `HOME_CUR` 0.9, back-off X-10 and Y+10. Z homes at the centre with probe_air, then Z+20.
  - Chute: X85, Y260, then Y287.5. Wiper: X90↔114, then a scrub at X130-140 Y280-283. Cutter: Y0.5 X15, then X-0.5 twice.
  - Prime staging X260 Y5, cancel park X265 Y5, z_tilt points 10,137 and 260,137.
- [ ] Compatibility layer for the legacy platform: a Q2 `_km_globals` equivalent (park_x/park_y, print_max are used in 17 places) and a no-op stand-in for `SET_PRINT_SUB_STATUS` (22 call sites). Shared macros that need v0.14, `box485` or `multi_color_controller` are gated off (15 extras).
- [ ] Resolve the clash between KAMP's `BED_MESH_CALIBRATE` override and Valve Oil's `bed_mesh.cfg`.
- [ ] Format the macros (`format_klipper_configs.py`). Add test stand-ins for QIDI's Q2 macros in `installer/tests/gcode_flow/qidi.py`.

### Phase 6: slicer G-code and path contracts  *(M)*

- [ ] `orcaslicer_gcode/q2/` (start, end, change_filament, layer_change, pause, timelapse) and `qidistudio_gcode/q2/`.
- [ ] Add q2 to `PRINTERS` in `scripts/check_slicer_macros.py:111` and to `scripts/klipper_macro_source.py:59-60`.
- [ ] Add `openspec/contracts/gcode-paths/start-print-q2.path.json` and the other paths, run `check_gcode_paths.py --write`, and check the output.

### Phase 7: package entry, docs, version  *(S)*

- [ ] Add the `package.yaml` Q2 entry (`support: community`) and update `supported_upgrade_sources.yaml`.
- [ ] README community-supported table: `QIDI Q2 | 1.1.1`. Update `docs/community-printers.md` requirement 2, which says a `qidi` user and a manifest are required, to describe the platform capabilities. Update `docs/under-the-hood.md`, `docs/install.md` (SSH only, no QIDI firmware delivery), `docs/firmware.md` (Q2 boards untouched) and `docs/settings.md`.
- [ ] Add an `openspec/changes/support-qidi-q2/` proposal and design, with spec deltas; check with `openspec validate --all --strict`.
- [ ] Run `bump_installer_version.py`, write the CHANGELOG section, and run `check_installer_known_versions.py`.

### Phase 8: verification

- [ ] Every check in AGENTS.md: core tests, gcode paths, macro formatting, slicer macros, stock config, identifiers, known versions, UI (only if touched), the bundle `--smoke-test`, and openspec.
- [ ] Diff the install plan for max4, plus5 and smart5 against `main`: it must not change.
- [ ] On the Q2. First back up `~/printer_data/config` and put the config back to stock v1.1.1 (see question 3).
  1. Run the dry run, and check its summary.
  2. Do a real install, then restart Klipper and Moonraker, and check Fluidd and the Valve Oil UI.
  3. Check homing, a print start, the end of a print, and a filament change on the external spool.
  4. Update Valve Oil to a second local build, uninstall, then run `restore.sh`. Collect the logs and the support bundle.
- [ ] Fill in the Review section below.

## Answered questions (user, 2026-11-25)

1. **QIDI Box:** the user has no Box on their Q2, so the Box stays `box: none`. Valve Oil's Box features are off on the Q2, QIDI's Box files are left untouched, and Box behaviour is untested.
2. **Stock mirror:** done. The mirror is <https://github.com/Robert-Kauth/Qidi-Q2-Defaults>, with tag `qidi-q2-firmware-1.1.1-4c7d0f5b…`, which points at commit `c98876554b5e769dc2eba1f71d64b490dbe69e49`.
3. **Testing:** the user agreed to back up the config, reset it to stock v1.1.1 for the Phase 8 test, and re-apply their changes afterwards. I'll give exact steps then.
4. **Live Klipper vs the release:** still open. A second read-only probe hashes the user's klippy and moonraker trees before Phase 4.
5. **Plan:** approved. Start with Phase 1; the user commits on `dev`.

## Review

(pending)
