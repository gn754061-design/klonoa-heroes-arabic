#!/bin/bash
# FULL localization test suite — executed inside the Docker Game Boy sandbox.
set -e
cd /sandbox
echo "=== SANDBOX ==="
cat /etc/os-release | head -2
python3 --version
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
echo "=== G5 BPS create + apply + verify (flips-linux v198) ==="
chmod +x tools/flips-linux/flips
cd build
../tools/flips-linux/flips --create --bps --exact base.gba KLONOA_AR.gba klonoa_ar.bps
../tools/flips-linux/flips --apply --exact klonoa_ar.bps base.gba verify.gba
cd /sandbox
python3 - <<'PY'
import hashlib
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
a=sha('build/KLONOA_AR.gba'); b=sha('build/verify.gba')
print('built  ', a)
print('applied', b)
assert a==b, 'BPS verification FAILED'
print('G5 PASS')
PY
echo "=== RUNTIME: live mGBA (CLI debugger memory read) ==="
bash /sandbox/sandbox/runtime_verify.sh
echo "=== VISUAL: mGBA 0.10.5 screenshots inside Docker ==="
bash /sandbox/sandbox/mgba_shot.sh
echo "=== SAVE: EEPROM_V122 save/reload test in mGBA 0.10.5 ==="
bash /sandbox/sandbox/save_test.sh
echo "=== ALL DOCKER TESTS PASS ==="
