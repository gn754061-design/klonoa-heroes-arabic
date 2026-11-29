#!/bin/bash
set +e
for t in python3 pip3 dotnet flips mgba mgba-sdl git curl unzip 7z node npm; do
  printf "%s: " "$t"
  command -v "$t" || echo MISSING
done
echo "--- python modules ---"
python3 - <<'PY'
mods = ['PIL', 'arabic_reshaper', 'bidi', 'numpy']
for m in mods:
    try:
        __import__(m)
        print(m, 'OK')
    except Exception as e:
        print(m, 'MISSING', e)
PY
echo "--- root dirs ---"
ls -la / | head -30
