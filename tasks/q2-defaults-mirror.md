# Setting up a `Qidi-Q2-Defaults` mirror

Valve Oil's stock snapshots come from a mirror repository: one repo per printer that records exactly what QIDI shipped. Valve Oil's snapshot README then cites the mirror's commit and hashes. The model to copy is
[thelegendtubaguy/Qidi-Smart5-Defaults](https://github.com/thelegendtubaguy/Qidi-Smart5-Defaults).

## Which file is the source

Use QIDI's release asset **`Q2_V1.1.1.zip`** from
<https://github.com/QIDITECH/QIDI_Q2/releases/tag/Q2_V1.1.1>. Don't use the "Source code" tarball (`QIDI_Q2-Q2_V1.1.1.tar.gz`): its `drying.conf` and several Klipper files differ from what QIDI actually installs.

| File in the zip | What it is | SHA-256 |
| --- | --- | --- |
| `Q2_V1.1.1.zip` (137130401 bytes) | the release archive | `4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7` |
| `QD_Q2_SOC_V1.1.1_20260109_Release` | Debian package `qidi-q2-system` 1.1.1 | `fcb48d77cbf707079cee2ecc00913f539d80d2221e16935592738c449e6eb700` |
| `QD_Q2_MCU` | mainboard firmware | `eac766bab0ba71cff1ec4a09ea51ad4d80bd0f6996466d8818e02412ba90df70` |
| `QD_Q2_THR` | toolhead board firmware | `e114de22c629167381b68eb6e477b2a8dc93ee98fb2fbdb3c828f95a224c8f8b` |

## Repository layout (the same as the Smart 5 mirror)

```txt
Qidi-Q2-Defaults/
├── README.md               # scope, source, how to update (template below)
├── .gitignore              # *.DS_Store, __pycache__/
├── firmware-package.json   # identity of the package the files came from
├── config/                 # <deb>/home/mks/printer_data/config/, minus saved_variables.cfg.bak
├── klipper/klippy/         # <deb>/home/mks/klipper/klippy/, complete (.py, .so, chelper)
└── moonraker/moonraker/    # <deb>/home/mks/moonraker/moonraker/ (recommended, see note)
```

- Copy the files **byte for byte**. `drying.conf` is CRLF and the rest are LF. Make sure git doesn't rewrite them: add `* -text` to `.gitattributes`, or commit with `core.autocrlf=false`.
- Leave out `saved_variables.cfg.bak`, because the printer writes it at runtime. Valve Oil's snapshot also leaves out `MCU_ID.cfg`, `fluidd.cfg` and `saved_variables.cfg`, but the deb doesn't ship those anyway.
- **moonraker/**: the Smart 5 mirror doesn't include Moonraker. On the Q2 it's an older QIDI Moonraker that Valve Oil's patchers must be checked against, so mirroring it makes the record complete. It's 1.5 MB.
- Don't put your printer's live files in the mirror. It records QIDI's package only.

## Steps

Run these on your PC, not the printer. They need `unzip` and `dpkg-deb`, which come with `dpkg` on any Debian or Ubuntu system.

```bash
mkdir -p ~/q2-mirror-work && cd ~/q2-mirror-work
curl -fLO https://github.com/QIDITECH/QIDI_Q2/releases/download/Q2_V1.1.1/Q2_V1.1.1.zip
sha256sum Q2_V1.1.1.zip        # must be 4c7d0f5b…ecb7
unzip -d zip Q2_V1.1.1.zip
dpkg-deb -x zip/QD_Q2_SOC_V1.1.1_20260109_Release deb   # extracts only; runs no install scripts

git init -b main Qidi-Q2-Defaults && cd Qidi-Q2-Defaults
git config core.autocrlf false
printf '* -text\n' > .gitattributes
printf '*.DS_Store\n__pycache__/\n' > .gitignore
mkdir -p config klipper moonraker
cp -a ../deb/home/mks/printer_data/config/. config/ && rm -f config/saved_variables.cfg.bak
cp -a ../deb/home/mks/klipper/klippy klipper/
cp -a ../deb/home/mks/moonraker/moonraker moonraker/
find . -name __pycache__ -prune -exec rm -rf {} +
```

Then write `firmware-package.json`. It follows the Smart 5 schema, adapted because the Q2 has no firmware manifest:

```json
{
  "schema_version": 1,
  "printer": "q2",
  "version": "1.1.1",
  "source": "https://github.com/QIDITECH/QIDI_Q2/releases/tag/Q2_V1.1.1",
  "firmware_archive": {
    "filename": "Q2_V1.1.1.zip",
    "sha256": "4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7",
    "size": 137130401
  },
  "firmware_manifest": null,
  "soc_payload": {
    "filename": "QD_Q2_SOC_V1.1.1_20260109_Release",
    "sha256": "fcb48d77cbf707079cee2ecc00913f539d80d2221e16935592738c449e6eb700",
    "package": "qidi-q2-system",
    "package_version": "1.1.1"
  },
  "boards": {
    "mcu": {"filename": "QD_Q2_MCU", "sha256": "eac766bab0ba71cff1ec4a09ea51ad4d80bd0f6996466d8818e02412ba90df70"},
    "thr": {"filename": "QD_Q2_THR", "sha256": "e114de22c629167381b68eb6e477b2a8dc93ee98fb2fbdb3c828f95a224c8f8b"}
  }
}
```

Commit, tag and publish. The tag name follows the Smart 5 mirror's pattern, `qidi-<printer>-firmware-<version>-<archive sha256>`, because a version number alone doesn't uniquely identify a QIDI package:

```bash
git add -A && git commit -m "QIDI Q2 firmware 1.1.1 (Q2_V1.1.1.zip)"
TAG=qidi-q2-firmware-1.1.1-4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7
git tag "$TAG"
gh repo create Qidi-Q2-Defaults --public --source . --push
git push origin "$TAG"

# Release assets, as on the Smart 5 mirror: the archive plus its type, listing, and checksum.
cd .. && file Q2_V1.1.1.zip > Q2_V1.1.1.zip.file.txt
unzip -l Q2_V1.1.1.zip > Q2_V1.1.1.zip.contents.txt
sha256sum Q2_V1.1.1.zip > Q2_V1.1.1.zip.sha256
gh release create "$TAG" -R <you>/Qidi-Q2-Defaults --title "QIDI Q2 firmware 1.1.1" \
  Q2_V1.1.1.zip Q2_V1.1.1.zip.file.txt Q2_V1.1.1.zip.contents.txt Q2_V1.1.1.zip.sha256
```

QIDI publishes the release under GPLv3 (the LICENSE file in QIDITECH/QIDI_Q2), so it can be mirrored. Keep QIDI's LICENSE alongside it, and say in the README that these files are QIDI's.

## README template

```markdown
# QIDI Q2 Firmware Reference

This repository tracks package-owned files shipped in QIDI Q2 firmware. Use tags and commit history to compare package revisions.

## Scope
- `config/`: QIDI's shipped Klipper, Moonraker, macro, Box, and preset configuration (`/home/mks/printer_data/config/`).
- `klipper/klippy/`: the complete package-owned `/home/mks/klipper/klippy/` tree, including Python, C, and shared-object files.
- `moonraker/moonraker/`: the package-owned `/home/mks/moonraker/moonraker/` tree.
- `firmware-package.json`: the release archive, SOC package, and board image names and SHA-256s.
- `config/saved_variables.cfg.bak` isn't tracked.
- These files are reference material for QIDI's shipped firmware, not a drop-in profile for another machine.

## Source
QIDI's release asset `Q2_V1.1.1.zip` from https://github.com/QIDITECH/QIDI_Q2/releases, extracted from the SOC Debian package with `dpkg-deb -x`. QIDI's files are GPLv3; see LICENSE.
```

## Optional, later

The Smart 5 mirror has GitHub Actions that check QIDI's firmware endpoint every hour and sync new releases. For the Q2, QIDI publishes on GitHub (`QIDITECH/QIDI_Q2` releases), so a later workflow can watch that repo's releases instead. It isn't needed for v1.1.1.

## What I need back for Phase 3

The mirror's URL, the commit SHA the tag points at, and the tag name.

## Release title and notes

Title: `QIDI Q2 Firmware 1.1.1 (4c7d0f5b52d1)`

Notes: save the block below as `release-notes.md`, fill in `<release commit>`, and add `--notes-file release-notes.md` to the `gh release create` command.

```markdown
## Package Metadata
- Version: `1.1.1`
- Firmware archive: `Q2_V1.1.1.zip`
- Firmware archive SHA-256: `4c7d0f5b52d1a780f3e02b92bea6c7b751690c2b4da529eafd2ceb662241ecb7`
- Firmware archive size: `137130401 B`
- SOC payload: `QD_Q2_SOC_V1.1.1_20260109_Release` (Debian package `qidi-q2-system` 1.1.1)
- SOC payload SHA-256: `fcb48d77cbf707079cee2ecc00913f539d80d2221e16935592738c449e6eb700`
- Mainboard image: `QD_Q2_MCU`, SHA-256 `eac766bab0ba71cff1ec4a09ea51ad4d80bd0f6996466d8818e02412ba90df70`
- Toolhead board image: `QD_Q2_THR`, SHA-256 `e114de22c629167381b68eb6e477b2a8dc93ee98fb2fbdb3c828f95a224c8f8b`
- Firmware manifest: none (the Q2 package doesn't ship one)
- Release commit: `<release commit>`
- Original QIDI release: https://github.com/QIDITECH/QIDI_Q2/releases/tag/Q2_V1.1.1
- Original QIDI package URL: https://github.com/QIDITECH/QIDI_Q2/releases/download/Q2_V1.1.1/Q2_V1.1.1.zip

## Offline Update Instructions
1. Create a folder named `QD_Update` in the top level of your USB drive.
2. Download the attached firmware package asset `Q2_V1.1.1.zip` from this release.
3. Extract the zip, and put all of its files (`QD_Q2_SOC_V1.1.1_20260109_Release`, `QD_Q2_MCU`, and `QD_Q2_THR`) directly in the `QD_Update` folder.
4. Insert the USB drive into the printer, tap **Check for updates**, and follow the prompts.

QIDI doesn't support updating from a higher version to a lower one.

Source: QIDI Q2 GitHub release `Q2_V1.1.1`. QIDI's files are licensed GPLv3.
```
