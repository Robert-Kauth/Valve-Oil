from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .errors import FirmwareDetectionError, UnsupportedFirmwareError
from .models import Manifest, PrinterSpec

# The dpkg status a package has once it is fully installed and configured.
DPKG_INSTALLED = "install ok installed"


@dataclass(frozen=True)
class DetectedFirmware:
    version: str
    soc_file: str | None
    # The Debian package the version was read from, for a printer whose QIDI firmware has no firmware manifest
    # (PrinterSpec.firmware_source "system_package"); None when it was read from the firmware manifest.
    package: str | None = None


def read_firmware_manifest(path: Path) -> DetectedFirmware:
    """The SOC version and file QIDI's firmware_manifest.json at `path` gives."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise FirmwareDetectionError() from exc

    try:
        soc = raw["SOC"]
        version = soc["version"]
    except (KeyError, TypeError) as exc:
        raise FirmwareDetectionError() from exc
    if not isinstance(version, str) or not version:
        raise FirmwareDetectionError()
    soc_file = soc.get("file")
    return DetectedFirmware(version=version, soc_file=soc_file if isinstance(soc_file, str) else None)


def detect_firmware(paths, manifest: Manifest | None = None) -> DetectedFirmware:
    """The installed QIDI firmware: from the firmware manifest; only where that file doesn't exist, from the dpkg
    database's installed system package of one of `manifest`'s printers with firmware_source "system_package".

    Without `manifest` only the firmware manifest is read. A firmware manifest that exists but can't be read never
    falls back to dpkg, and neither does a printer whose firmware has a manifest.
    """
    path = Path(paths.firmware_manifest_path)
    if manifest is None or path.exists() or path.is_symlink():
        return read_firmware_manifest(path)
    packages = {printer.soc_package for printer in manifest.printers if printer.firmware_source == "system_package"}
    dpkg_status = getattr(paths, "dpkg_status_path", None)
    if not packages or dpkg_status is None:
        return read_firmware_manifest(path)
    found = installed_packages(Path(dpkg_status), packages)
    if len(found) != 1:
        raise FirmwareDetectionError()
    (package, version), = found.items()
    return DetectedFirmware(version=version, soc_file=None, package=package)


def installed_packages(status_path: Path, packages: set[str]) -> dict[str, str]:
    """The installed version of each of `packages` that the dpkg status file at `status_path` records with status
    "install ok installed"."""
    try:
        text = status_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise FirmwareDetectionError() from exc
    found: dict[str, str] = {}
    for paragraph in _dpkg_paragraphs(text):
        package = paragraph.get("package")
        version = paragraph.get("version")
        if package in packages and paragraph.get("status") == DPKG_INSTALLED and version:
            found[package] = version
    return found


def _dpkg_paragraphs(text: str):
    """The RFC 822-style paragraphs of a dpkg status file, each as its fields' values by lower-case name;
    continuation lines are left out, as no field read here has one."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            if fields:
                yield fields
            fields = {}
        elif not line[0].isspace() and ":" in line:
            name, value = line.split(":", 1)
            fields[name.strip().lower()] = value.strip()
    if fields:
        yield fields


def detect_firmware_version_best_effort(paths, manifest: Manifest | None = None) -> Optional[str]:
    """QIDI's SOC version as detected, without a printer's key prefix; for display only."""
    try:
        return detect_firmware(paths, manifest).version
    except FirmwareDetectionError:
        return None


def _package_printer(manifest: Manifest, package: str) -> PrinterSpec | None:
    return next((printer for printer in manifest.printers
                 if printer.firmware_source == "system_package" and printer.soc_package == package), None)


def _detected_printer(manifest: Manifest, detected: DetectedFirmware) -> PrinterSpec | None:
    """The printer the detected firmware names, by its system package or SOC file; None when it names none."""
    if detected.package is not None:
        return _package_printer(manifest, detected.package)
    if detected.soc_file is not None:
        return manifest.printer_for_soc_file(detected.soc_file)
    return None


def firmware_key(manifest: Manifest, detected: DetectedFirmware) -> str:
    """The detected firmware as the installer records it: the SOC version, with the printer's key prefix.

    Firmware the installer doesn't support keeps its printer's prefix when the SOC file or system package names a
    known printer, so a state record or backup from another printer's firmware never matches it.
    """
    printer = _detected_printer(manifest, detected)
    return printer.firmware_key(detected.version) if printer is not None else detected.version


def supported_printer(manifest: Manifest, detected: DetectedFirmware) -> PrinterSpec | None:
    if detected.package is not None or detected.soc_file is not None:
        printer = _detected_printer(manifest, detected)
        if printer is None or printer.firmware_key(detected.version) not in printer.firmware:
            return None
        return printer
    # Without a SOC file name, only a version that a single printer lists identifies the printer.
    candidates = [
        printer for printer in manifest.printers if printer.firmware_key(detected.version) in printer.firmware
    ]
    return candidates[0] if len(candidates) == 1 else None


def detect_supported_firmware(paths, manifest: Manifest) -> tuple[PrinterSpec, str]:
    detected = detect_firmware(paths, manifest)
    printer = supported_printer(manifest, detected)
    if printer is None:
        raise UnsupportedFirmwareError()
    return printer, printer.firmware_key(detected.version)


def detect_supported_firmware_best_effort(paths, manifest: Manifest) -> tuple[PrinterSpec, str] | None:
    try:
        return detect_supported_firmware(paths, manifest)
    except (FirmwareDetectionError, UnsupportedFirmwareError):
        return None


def detect_firmware_key_best_effort(paths, manifest: Manifest) -> Optional[str]:
    try:
        return firmware_key(manifest, detect_firmware(paths, manifest))
    except FirmwareDetectionError:
        return None
