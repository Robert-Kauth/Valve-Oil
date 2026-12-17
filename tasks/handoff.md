# Handoff: QIDI Q2 support in Valve Oil

Read this first, then `tasks/todo.md` (the full phase plan, the design and per-phase notes) and `tasks/lessons.md`. This file holds only what the repo and git history can't tell you.

## Goal

Someone can install Valve Oil on a QIDI Q2 running QIDI firmware `1.1.1`, over SSH, and the install succeeds. Updating, uninstalling and `restore.sh` must also work. The repo is the user's local clone of `thelegendtubaguy/valve-oil`. Work happens on the local branch `dev`. The user commits each checkpoint themselves; don't push or open a PR.

## State (2026-12-17)

- Done and committed: Phase 1 (printer user and home), Phase 3 (stock snapshot), and Phase 2 in two checkpoints, 2a and 2b. 2a covers dpkg identification, no QIDI firmware delivery and `managed_boards: false`. 2b covers the per-printer `system_optimizations` list, `client_service`, and refusing USB install. The last commit is `96394cf`. The user's full test run passed: 594 tests in 52 modules, after 2a's 592.
- **Next: Phase 4**, preflight and config patches for the Q2 stock files. See `tasks/todo.md`. After that, Phases 5–8 in order.
- **The real Q2 entry isn't in `installer/package.yaml` yet, on purpose.** It's added in Phase 7, once its macros and patches exist, so the installer never admits a half-supported Q2. Until then tests use the synthetic printer `DPKG_PRINTER` / `package_with_dpkg_printer()` in `installer/tests/helpers.py`.

## Decisions the user made

- **Tier and scope:** `support: community`, firmware `1.1.1` only.
  - Q2 boards stay on QIDI's firmware: never read or flashed.
  - Valve Oil doesn't deliver QIDI firmware updates to the Q2.
- **Box:** the user has no QIDI Box on their Q2. Box features are off for the Q2 and untested.
- **Stock mirror:** the user's own <https://github.com/Robert-Kauth/Qidi-Q2-Defaults>, tag `qidi-q2-firmware-1.1.1-4c7d0f5b…ecb7` at commit `c98876554b5e769dc2eba1f71d64b490dbe69e49`. I checked it byte for byte against QIDI's release.
- **Testing on the printer (Phase 8):** the user will back up `~/printer_data/config`, reset it to stock `1.1.1`, test, then re-apply their own changes.
  - The live config is heavily customised. For example `homing_override` moved to `printer.cfg`, PRINT_START, PAUSE and RESUME are in `custom_macros.cfg`, and every macro has `description:` lines.
  - Give them exact backup, reset and re-apply steps at Phase 8.
- **Markdown:**
  - Format only files the Q2 work creates or edits, not the whole repo.
  - Use the repo's `.markdownlint.json`, which turns off MD013, MD033, MD041 and MD060 and sets MD024 `siblings_only`.
  - Run `markdownlint --fix <file>` and then `markdownlint <file>` after every Markdown edit.
- **No root `package.json`:** OpenSpec is installed globally (`npm i -g @fission-ai/openspec`, v2.4.1). `openspec validate --all --strict` passes.
- **Don't commit** `.claude/`, `.mcp.json` or `tasks/*.tar.gz`. All three are gitignored. The first two are sandbox placeholders; the tarball is the user's private printer survey.

## Facts about the Q2 that only came from the printer or QIDI's package

- **Platform:**
  - User `mks`, home `/home/mks`. `/home/qidi` exists but is root-owned and holds only an empty `video/`.
  - Debian 11, aarch64, kernel `5.10.160 #1 SMP PREEMPT Thu Feb 27 14:22:34 CST 2025`, Python 3.9.2 everywhere.
- **Firmware identity:**
  - There's no `firmware_manifest.json` and no `~/update/`. The firmware shows only as the dpkg package `qidi-q2-system 1.1.1`.
  - The SOC prefix is `QD_Q2_SOC_`, whose derived package name `qd-q2-system` is wrong, so `system_package` is set explicitly.
- **Services:** the touchscreen is `makerbase-client.service`, run from `~/QD_Q2/bin/client`; there's no `qidi-client` and no `QIDI_Client/`. `klipper-mcu.service` and `algo_app.service` also run.
- **QIDI's real package is the release asset `Q2_V1.1.1.zip`**, not the "Source code" tarball (`QIDI_Q2-Q2_V1.1.1.tar.gz` in `~/claude`). The tarball's `drying.conf` and several klippy files differ from what the printer installs.
- **The Phase 4/5 patch and macro analysis in `todo.md` came from a subagent that read the source tarball.** For `config/` that's equivalent, since only `drying.conf` differs. Its Klipper and Moonraker findings, though, must be re-checked against the mirror's `klipper/klippy` and `moonraker/moonraker` before relying on them:
  - which patchers refuse;
  - the `homing.py` hash;
  - the `.so` comparisons.
- **The user's live `~/klipper/klippy/extras`** has `color_feeder.py` and `feed_slot.py`, which aren't in QIDI's package and are probably left over from earlier firmware. A second read-only probe hashing the live klippy and moonraker trees against the mirror is still open: question 4 in `todo.md`.
- **The user also runs** Spoolman through an nginx proxy on the Q2, OctoEverywhere and Mobileraker. These interact with `moonraker.conf`.

## Tried and didn't work (don't repeat)

- **The sandbox can't reach the printer (LAN) or GitHub over SSH** (`git fetch` on `github.com:22`). Get printer data by giving the user a read-only script (`tasks/q2-probe.sh` is the model). GitHub HTTPS (API, codeload, release downloads) works when listed in `allowed_domains`.
- **`installer/tests/firmware/test_firmware_update_flow.py` can't run in the sandbox** (`/tmp` is read-only and AF_UNIX sockets are blocked). Everything else can. Always ask the user to run `python3 scripts/run_installer_core_tests.py` outside the sandbox before a checkpoint is called done.
- **Test venv:** mise's `python3` is now 3.15.3, 3.12 is gone, and `build/test-venv` was rebuilt. Test in a clean venv built from `installer/tests/requirements.txt` only, without `--system-site-packages`; see `tasks/lessons.md`. A `--system-site-packages` venv hid a top-of-file `import yaml` bug that failed for the user.
- **Running `npx @fission-ai/openspec`** was blocked by the auto-mode classifier as an unapproved package download.
- **The sandbox won't let Claude write Claude Code settings files.** The PostToolUse markdownlint hook was handed to the user as JSON for `~/.claude/settings.json`; whether they installed it is unknown. If it isn't active, run markdownlint by hand.
- **`check_installer_known_versions.py`** always ends with "No release tags (v*)" in the sandbox; that's expected. Its README table parser was fixed in 2a to accept the reformatted `| --- |` delimiter.

## Open items already noted for later phases

- **Phase 7:**
  - Fill in the Q2's `system_optimizations` allow-list, with only what's been checked against its stock files.
  - The install still asks the AI-detection question even when the Q2's list leaves that service off.
  - The `remote_screen.py` `NGINX_QIDI_ROOT` (`root /home/qidi/fluidd;`) stock-text match and the `package.yaml` Fluidd asset `index-DlFvHGAh.js` are Max 4-specific. The Q2 has Fluidd `v1.30.4` at `/home/mks/fluidd`.
  - Update `docs/community-printers.md` requirement 2, which says a `qidi` user and a firmware manifest are required.
- **Upstreaming:** the maintainer will need a `thelegendtubaguy/Qidi-Q2-Defaults` mirror. `QIDI_PACKAGE_MIRRORS` doesn't apply, because the Q2 has no `target_firmware`. The user's README reformatting is unrelated to the Q2 and is better as its own PR.
