#!/bin/bash
# Verify Title Screen banner + World Map localization live in mGBA 0.10.5
# using the user's save state (build/KLONOA_AR.ss1), moving to refresh VRAM!
set -e
cd /sandbox
rm -rf build/shots_wm
mkdir -p build/shots_wm
rm -f build/KLONOA_AR-*.png

export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb_wm.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm_wm.log 2>&1 & WMPID=$!
sleep 2

tap() {
  xdotool keydown --clearmodifiers "$1"
  sleep 0.22
  xdotool keyup "$1"
}

# 1. Capture Title Screen with dark subtitle banner
mgba -1 build/KLONOA_AR.gba >/tmp/mgba_wm1.log 2>&1 & MGPID=$!
sleep 11
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 0.5
tap Return
sleep 3
xdotool key --clearmodifiers F12
sleep 0.8
kill -TERM $MGPID 2>/dev/null || true
wait $MGPID 2>/dev/null || true

# 2. Load user's save state (KLONOA_AR.ss1) -> move to refresh VRAM -> open World Map menu
mgba -1 -t build/KLONOA_AR.ss1 build/KLONOA_AR.gba >/tmp/mgba_wm2.log 2>&1 & MGPID=$!
sleep 4
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 0.5
# Press B (z) in case menu is open, then move Right & Left to force VRAM reload of BG0V/BG0W!
tap z
sleep 0.8
tap Right
sleep 1.2
tap Left
sleep 1.2
xdotool key --clearmodifiers F12
sleep 0.8
# Press Start (Return) to open World Map Start Menu (تخصيص / حفظ / الدروس / الموسوعة)
tap Return
sleep 1.2
xdotool key --clearmodifiers F12
sleep 0.8

kill -TERM $MGPID 2>/dev/null || true
kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true

mv build/KLONOA_AR-*.png build/shots_wm/ 2>/dev/null || true
ls -la build/shots_wm/
