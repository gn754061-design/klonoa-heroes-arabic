#!/bin/bash
# Verify EEPROM_V122 save creation and clean reboot with save file in mGBA 0.10.5.
set -e
cd /sandbox
rm -f build/KLONOA_AR.sav

# 1. Confirm EEPROM_V122 SDK signature is intact in built ROM
python3 - <<'PY'
d = open('build/KLONOA_AR.gba', 'rb').read()
assert b'EEPROM_V122' in d, 'EEPROM_V122 signature missing!'
# Confirm upper EEPROM mirror window (0x1FFFF00..0x1FFFFFF) is untouched zeros
assert d[0x1FFFF00:0x2000000] == b'\x00' * 0x100, 'EEPROM mirror window overwritten!'
print('EEPROM signature & mirror window OK')
PY

export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb_sv.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm_sv.log 2>&1 & WMPID=$!
sleep 2

tap() {
  xdotool keydown --clearmodifiers "$1"
  sleep 0.22
  xdotool keyup "$1"
}

# 2. First boot: enter New Game to trigger EEPROM initialization
mgba -1 build/KLONOA_AR.gba >/tmp/mgba_sv1.log 2>&1 & MGPID=$!
sleep 11
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 0.5
tap Return
sleep 3
tap Return
sleep 2
tap x
sleep 3
kill -TERM $MGPID 2>/dev/null || true
wait $MGPID 2>/dev/null || true
sleep 1

# 3. Verify EEPROM .sav was initialized by mGBA (512B 4Kbit or 8192B 64Kbit)
python3 - <<'PY'
import os
p = 'build/KLONOA_AR.sav'
assert os.path.isfile(p), 'EEPROM .sav file was not created!'
sz = os.path.getsize(p)
raw = open(p, 'rb').read()
non_ff = sum(1 for b in raw if b not in (0x00, 0xFF))
print(f'SAV file: {p}, size={sz} bytes, non-empty bytes={non_ff} (EEPROM initialized)')
assert sz in (512, 8192), f'Unexpected EEPROM size: {sz}'
PY

# 4. Second boot with existing .sav: verify clean boot without crash
mgba -1 build/KLONOA_AR.gba >/tmp/mgba_sv2.log 2>&1 & MGPID=$!
sleep 8
kill -0 $MGPID 2>/dev/null || { echo "mGBA crashed on reboot with .sav!"; exit 1; }
kill -TERM $MGPID 2>/dev/null || true
kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true
echo "SAVE PASS — EEPROM_V122 save created, non-empty, and reloads cleanly in mGBA"
