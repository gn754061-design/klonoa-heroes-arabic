hands off

# Klonoa Heroes Arabic Localization — Handoff

## 1. Objective and constraints

- Goal: full Arabic localization of `Klonoa Heroes - Densetsu no Star Medal (Japan)` (GBA, No-Intro) deliverable as a verified BPS patch.
- Project root: `C:\Users\reva4\Desktop\game\research\klonoa-heroes\`
- Base ROM: `roms/base/KLONOA_JP.gba` — **read-only**. SHA1 `323465C8A36517A1E8B0DDE2D500BBCD4C396D4E`, SHA256 `cb3ff23f…`, 16,777,216 bytes.
- All outputs in `build/` only. No translated text may be produced before G1/G2 gates were proved (they are now proved).
- Never mark a gate passed without evidence. State lives in `ROMHACK.md`; task ledger in `TASKS.md`.

## 2. Verified state (do not redo)

| Gate | Evidence |
|---|---|
| G0 base | hash + No-Intro match |
| G1 encoding | 1418/1418 slots decode→re-encode byte-identical; unchanged reinsert reproduces ROM SHA256 (`build/recon/g1_full_roundtrip.json`) |
| G2 font/RTL | 142 Arabic glyphs in `Font_0`, VWF bytes `04 48 38 F0 C4 FC 00 00` at `0x0802E84A`, width table 384 entries, BiDi via `scripts/arabic_render.py` |
| G3/G4 build | 1418/1418 main text slots + 192/192 Bestiary strings, 0 overflow, build SHA256 below |
| G5 patch | flips-linux v198 apply on clean base = identical SHA256 |
| Runtime | mGBA debugger memory reads confirm title/VWF/font (`sandbox/runtime_verify.sh`) |
| Visual | mGBA 0.10.5 F12 screenshots captured inside Docker (`sandbox/mgba_shot.sh`) |

**Current artifacts:**
- `build/KLONOA_AR.gba` — SHA256 `260e6abc876ba6bb7739531258c47ad592bb6be2963e9e67392cc6ed08a4afde`, 32MB.
- `build/klonoa_ar.bps` — verified against clean base; `build/verify.gba` matches built ROM.
- `build/recon/text_dump.jsonl` (1418 slots), `build/recon/bestiary_dump.jsonl` (192 slots).
- `build/fonts/ar_font0.bin`, `glyph_map.json`, `vwf_widths.bin`, `assets/NotoSansArabic.ttf`.
- Arabic title graphics injected in place at `0xA28028`; `scripts/verify_title.py` proves bytes in ROM; screenshot `build/KLONOA_AR-20.png` shows Arabic title in-game.

## 3. Environment / how to run everything

Docker image: `gba-unified-sandbox:latest` (built from `sandbox/Dockerfile.unified`), contains:
- mGBA 0.10.5 (official AppImage, wrapper `/usr/local/bin/mgba`), old 0.10.1 at `/usr/games/mgba` for CLI debugger,
- Xvfb + xauth + openbox (required for F12 key delivery), xdotool,
- .NET 10 SDK + built `KlonoaBytePairEncoder` at `/opt/BytePair/src/bin/Release/net10.0/…`,
- flips-linux, Noto Sans Arabic, Python with `arabic_reshaper`/`python-bidi`/Pillow.

Run the full suite (ends with `ALL DOCKER TESTS PASS`):
```
docker run --rm --stop-timeout 20 -v <project>:/sandbox gba-unified-sandbox:latest bash /sandbox/sandbox/run_tests.sh
```

Pipeline order (in `run_tests.sh`): `extract_font_table.py` → `text_io.py` → `reinsert.py` → `build_arabic_font.py` → `arabic_render.py` → `build_final.py` → `dump_startmenu.py` + BytePair `-d` + `edit_title.py` + `inject_title.py` + `verify_title.py` → BytePair Bestiary + `dump_bestiary.py` + `inject_bestiary.py` + `verify_bestiary.py` → flips BPS → `runtime_verify.sh` → `mgba_shot.sh`.

## 4. Remaining work (specific, with entry points)

1. **HUD/status graphics** — `UIPack[1]` at file offset `0x029114C` contains Japanese labels `AT(こうげきりょく)`, `DF(ぼうぎょりょく)`, `AG(すばやさ)`. Needs small pixel Arabic or an 8px font. Use `scripts/render_ct.py` to preview and the tile-editing pattern from `scripts/edit_title.py`.
2. **«パラメータ» menu word** — visible in title menu screenshot but absent from `text_dump.jsonl` → likely graphics or rendered through Font_1/Font_2. Find its CT file via `scripts/graphics_inventory.py` + render.
3. **World/village name graphics and SFX letters** — RHDN readme says these used Wild Words / Segoe Script / Minnie fonts; still original.
4. **Full G2 canary matrix** — 5 sentences × each screen type (dialogue, menus, numbers, two-line, speaker). Screenshot automation works (`sandbox/canary_capture.sh`); navigating to a dialogue screen remains the hard part.
5. **EEPROM/SRAM save test** — not done; English patch has both variants, ours currently uses the base save path.

## 5. Files that matter

- `docs/AUDIT_AR.md`, `docs/BINARY_SPEC.md` — exact formats (archives, text commands, CT graphics, VWF patch bytes, footer).
- `docs/TOOLS_AND_DOCKER.md` — tool review, downloads, Docker tests.
- `docs/GLOSSARY_AR.md` — terms with length limits.
- `docs/DELIVERY_AR.md` — delivery report and honest limitations.
- `scripts/translate_ar.py` — HAND/SHORT/LEX dictionaries; all strings currently translate (0 untranslated).
- `TASKS.md` — completion ledger.

## 6. Ground rules for the next agent

- Do not modify the base ROM. Rebuild from `scripts/build_final.py` inside Docker.
- Preserve control codes verbatim (`[END]`, `[LINEBREAK]`, `[SPEAKER:X]`, `[0xNNNN]`, hex args).
- Fixed slots: item names 9 words (18 bytes), descriptions 17/18/20, shop 24/26 — check `translation_report.json` for overflow (currently 0).
- Keep gates evidence-based; update `ROMHACK.md` only with commands actually run.
