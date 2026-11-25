#!/bin/bash
# Read-only survey of a QIDI Q2 for adding Valve Oil support.
# Changes nothing on the printer: no services are stopped and no boards are read.
# Serial numbers, CAN UUIDs, MACs, Wi-Fi credentials and API keys are redacted.
# Output: ~/q2-probe.tar.gz
set +e
OUT="$(mktemp -d)/q2-probe"
mkdir -p "$OUT/config"
H="$HOME"
redact() { sed -E \
  -e 's#(/dev/serial/by-(id|path)/)[^ "]+#\1REDACTED#g' \
  -e 's#^([[:space:]]*(canbus_uuid|serial|uuid|psk|password|api_key|token)[[:space:]]*[:=]).*#\1 REDACTED#Ig' \
  -e 's#([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}#MAC-REDACTED#g'; }

{
  echo "== identity"; id; hostname; uname -a; cat /etc/os-release; cat /etc/debian_version
  echo "== home"; echo "HOME=$H"; ls -la "$H"; ls -la /home
  echo "== python"
  for p in python3 python3.9 "$H"/klippy-env/bin/python "$H"/moonraker-env/bin/python; do
    printf '%s: ' "$p"; "$p" --version 2>&1; done
  ls -d "$H"/*env* /home/*/*env* 2>/dev/null
  echo "== printer_data"; ls -la "$H"/printer_data "$H"/printer_data/* 2>/dev/null | head -100
  echo "== firmware manifests"; find / -xdev -name 'firmware_manifest*.json' 2>/dev/null
  echo "== update dir"; ls -laR "$H"/update 2>/dev/null | head -80
  echo "== packages"; dpkg -l | grep -iE 'soc|system|qidi|klipper|moonraker|fluidd|mks|makerbase'
  echo "== services"; systemctl list-units --type=service --all --no-pager | grep -vE '^\s*$'
  for s in klipper moonraker qidi-client algo_app makerbase-webcam makerbase-wlan0 nginx; do
    echo "--- unit $s"; systemctl cat "$s" --no-pager 2>&1 | head -40; done
  echo "== klipper"; for d in "$H"/klipper /home/*/klipper; do echo "-- $d";
    git -C "$d" log -1 --format='%H %cd %s' 2>&1; git -C "$d" status --short 2>&1 | head -30;
    ls "$d"/klippy/extras 2>/dev/null | tr '\n' ' '; echo; done
  echo "== moonraker"; git -C "$H"/moonraker log -1 --format='%H %cd %s' 2>&1
  echo "== web"; ls -la /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null
  ls -la "$H"/fluidd "$H"/mainsail 2>/dev/null | head; cat "$H"/fluidd/release_info.json 2>/dev/null
  echo "== disk"; df -h; free -h
  echo "== usb/tty (names only)"; ls /dev/tty{S,USB,ACM}* 2>/dev/null; ls /dev/serial/by-id 2>/dev/null | sed -E 's/_[0-9A-Fa-f]{8,}.*//'
} > "$OUT/survey.txt" 2>&1

for m in $(find / -xdev -name 'firmware_manifest*.json' 2>/dev/null); do
  cp "$m" "$OUT/$(echo "$m" | tr / _)"; done
# Config files, minus files that hold board identifiers.
CFG="$H/printer_data/config"
if [ -d "$CFG" ]; then
  (cd "$CFG" && find . -type f \( -name '*.cfg' -o -name '*.conf' -o -name '*.json' \) \
     ! -name 'MCU_ID.cfg' ! -name 'saved_variables.cfg' ! -path '*/.git/*') |
  while read -r f; do mkdir -p "$OUT/config/$(dirname "$f")"; redact < "$CFG/$f" > "$OUT/config/$f"; done
  ( cd "$CFG" && sha256sum $(find . -type f ! -path '*/.git/*') 2>/dev/null ) > "$OUT/config-sha256.txt"
fi
tar -czf "$H/q2-probe.tar.gz" -C "$(dirname "$OUT")" q2-probe && echo "Wrote $H/q2-probe.tar.gz"
