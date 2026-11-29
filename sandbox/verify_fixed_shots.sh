#!/bin/bash
set -e
W=/tmp/shotwork
rm -rf "$W"
mkdir -p "$W"
cp /sandbox/build/KLONOA_AR_fixed.gba "$W/KLONOA_AR.gba"
cp /sandbox/build/KLONOA_AR.ss1 "$W/KLONOA_AR.ss1"
cp /sandbox/build/KLONOA_AR.ss2 "$W/KLONOA_AR.ss2"

export DISPLAY=:99
export LIBGL_ALWAYS_SOFTWARE=1
export SDL_AUDIODRIVER=dummy

Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 1

press_key() {
    local k="$1"
    xdotool keydown --clearmodifiers "$k"
    sleep 0.22
    xdotool keyup --clearmodifiers "$k"
    sleep 0.35
}

snap() {
    xdotool key --clearmodifiers F12
    sleep 0.6
}

# --- Test 1: World Map (ss1) ---
rm -f "$W"/KLONOA_AR-*.png
mgba -1 -t "$W/KLONOA_AR.ss1" "$W/KLONOA_AR.gba" >/tmp/mgba1.log 2>&1 & MPID=$!
sleep 5
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 0.5
# Press Return twice to open & close Start menu (refreshes VRAM)
press_key Return
sleep 0.5
snap
press_key Return
sleep 0.5
snap
kill $MPID 2>/dev/null || true
wait $MPID 2>/dev/null || true

mkdir -p /sandbox/build/shots_fixed
rm -f /sandbox/build/shots_fixed/*.png
idx=1
for f in $(ls -1 "$W"/KLONOA_AR-*.png 2>/dev/null | sort); do
    cp "$f" "/sandbox/build/shots_fixed/wm_${idx}.png"
    idx=$((idx+1))
done

# --- Test 2: Sakura Pass Cutscene (ss2) ---
rm -f "$W"/KLONOA_AR-*.png
mgba -1 -t "$W/KLONOA_AR.ss2" "$W/KLONOA_AR.gba" >/tmp/mgba2.log 2>&1 & MPID=$!
sleep 5
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 0.5
# Advance 6 pages (1 per screenshot) to inspect RTL speakers and no-overflow
for i in 1 2 3 4 5 6; do
    press_key x
    sleep 0.4
    snap
done
# Now press x 35 times to advance through the entire 31-page cutscene past the old freeze point!
for i in $(seq 1 35); do
    press_key x
    sleep 0.15
done
sleep 1.0
snap
for i in 1 2 3 4; do
    press_key x
    sleep 0.5
    snap
done
kill $MPID 2>/dev/null || true
wait $MPID 2>/dev/null || true

kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true

idx=1
for f in $(ls -1 "$W"/KLONOA_AR-*.png 2>/dev/null | sort); do
    cp "$f" "/sandbox/build/shots_fixed/ss2_$(printf '%02d' $idx).png"
    idx=$((idx+1))
done
ls -la /sandbox/build/shots_fixed/
