#!/bin/bash
set -e

WORK=/tmp/work
rm -rf "$WORK"
mkdir -p "$WORK/build/recon/startmenu" "$WORK/build/recon/bp" "$WORK/build/shots_fixed"
ln -s /sandbox/roms "$WORK/roms"
ln -s /sandbox/scripts "$WORK/scripts"
ln -s /sandbox/assets "$WORK/assets"
ln -s /sandbox/tools "$WORK/tools"
ln -s /sandbox/sandbox "$WORK/sandbox"
cp /sandbox/roms/base/KLONOA_JP.gba "$WORK/build/base.gba"
cp /sandbox/build/recon/bp/menu_4.bp "$WORK/build/recon/bp/menu_4.bp"

cd "$WORK"

echo "=== G0 base ROM ==="
python3 - <<'PY'
import hashlib
h = hashlib.sha1(open('roms/base/KLONOA_JP.gba','rb').read()).hexdigest()
print('SHA1', h.upper())
assert h == '323465c8a36517a1e8b0dde2d500bbcd4c396d4e'
print('G0 PASS')
PY

echo "=== G1 dump + roundtrip ==="
python3 scripts/extract_font_table.py
python3 scripts/text_io.py
python3 scripts/reinsert.py

echo "=== G2 Arabic font + shaping ==="
python3 scripts/build_arabic_font.py
python3 scripts/arabic_render.py

echo "=== G3/G4 build ==="
python3 scripts/build_final.py

BP=/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll

echo "=== Graphics: Arabic title screen (in-place) ==="
python3 scripts/dump_startmenu.py
dotnet "$BP" -d build/recon/startmenu/sm_1.bin build/recon/startmenu/sm_1.dec 2>&1 | tail -1
python3 scripts/edit_title.py
python3 scripts/inject_title.py
python3 scripts/verify_title.py

echo "=== Graphics: Title Menu Buttons GP[47] (in-place) ==="
python3 scripts/edit_title_menu.py

echo "=== Graphics: World Map BG0B / BG0W / BG0V (in-place) ==="
python3 scripts/edit_worldmap_graphics.py

echo "=== Graphics: StoryPack Speakers (47) & Location Banners (in-place) ==="
python3 scripts/edit_story_graphics.py

echo "=== Graphics: HUD / Menu / Save / Pause UI (in-place) ==="
python3 scripts/edit_ui_graphics.py

echo "=== Graphics: 49/49 Vision & Village LevelTitles (in-place) ==="
python3 scripts/edit_level_titles.py

echo "=== Graphics: Floating Combat SFX GP[14] (in-place) ==="
python3 scripts/edit_sfx_graphics.py

echo "=== Bestiary: BytePair decompress -> translate -> recompress -> relocate ==="
dotnet "$BP" -d build/recon/bp/menu_4.bp build/recon/bp/menu_4.dec 2>&1 | tail -2
python3 scripts/dump_bestiary.py
python3 scripts/inject_bestiary.py
python3 scripts/verify_bestiary.py

echo "=== G5 BPS create + apply + verify ==="
chmod +x /sandbox/tools/flips-linux/flips
cd "$WORK/build"
/sandbox/tools/flips-linux/flips --create --bps --exact base.gba KLONOA_AR.gba klonoa_ar.bps
/sandbox/tools/flips-linux/flips --apply --exact klonoa_ar.bps base.gba verify.gba
cd "$WORK"

python3 - <<'PY'
import hashlib
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
a=sha('build/KLONOA_AR.gba')
b=sha('build/verify.gba')
c=sha('build/klonoa_ar.bps')
print('ROM_SHA256', a)
print('VER_SHA256', b)
print('BPS_SHA256', c)
assert a==b, 'BPS verification FAILED'
print('G5 PASS')
PY

echo "=== Copy outputs to /sandbox/build ==="
cp "$WORK/build/KLONOA_AR.gba" /sandbox/build/KLONOA_AR_fixed.gba
cp "$WORK/build/klonoa_ar.bps" /sandbox/build/klonoa_ar.bps
cp "$WORK/build/verify.gba" /sandbox/build/verify.gba
cp "$WORK/build/translation_report.json" /sandbox/build/translation_report.json
if cp "$WORK/build/KLONOA_AR.gba" /sandbox/build/KLONOA_AR.gba 2>/dev/null; then
    echo "UPDATED /sandbox/build/KLONOA_AR.gba"
else
    echo "LOCKED /sandbox/build/KLONOA_AR.gba (use KLONOA_AR_fixed.gba)"
fi

echo "=== LIVE mGBA 0.10.5 VERIFICATION ==="
bash /sandbox/sandbox/verify_fixed_shots.sh
