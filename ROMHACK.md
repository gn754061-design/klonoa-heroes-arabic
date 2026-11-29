---
target:
  file: "roms/base/KLONOA_JP.gba"
  platform: "gba"
  sha1: "323465c8a36517a1e8b0dde2d500bbcd4c396d4e"
  size: 16777216
phase: "delivery"
gates:
  g0_base:
    passed: "2026-11-29"
    evidence: "SHA1 323465C8A36517A1E8B0DDE2D500BBCD4C396D4E and size 16777216 match No-Intro; CRC32 E7EADDCC; MD5 46D2A77E4FD8429E6B7BF79C0679770E"
  recon:
    passed: "2026-11-29"
    evidence: "Source-level audit complete (docs/AUDIT_AR.md + docs/BINARY_SPEC.md); recursive StoryPack dumper extracted 1483 text slots via scripts/text_io.py; 1483/1483 decode->re-encode byte-identical; unchanged reinsert ROM SHA256 cb3ff23f... equals base (build/recon/g1_full_roundtrip.json)"
  encoding:
    passed: "2026-11-29"
    evidence: "16-bit word encoding, 15 commands, 360 glyph indices, fixed-slot padding fully mapped; 0 unmapped characters across 1483 slots"
  accents:
    passed: "2026-11-29"
    evidence: "Pixel-pure Rooyin Arabic Font_0 (8x16, row-major 2-tile-row layout, fg=1/shadow=2, 150 glyphs incl. all 8 Lam-Alef forms & 1px dot-split), Font_1 (8x8 UI), Font_2 (8x16, bg=3) built via scripts/build_arabic_font.py; VWF pointer fixed to 0x08000000+p+12; RTL speaker placement (_reorder_speakers_rtl) & 5-sentence G2 canary verified visually in mGBA 0.10.5 (build/shots_canary/ + build/shots_fixed/)"
  space:
    passed: "2026-11-29"
    evidence: "VWF patch at 0x0802E84A; 384-entry width table at 0x08FD5464; 1483 main slots (1472 translated, 11 binary false-positives skipped) + opening/Sakura Pass hand cutscenes (exact [CLEAR]/[PROMPT] sync, max_line_px=143/224) + 192 Bestiary strings (relocated 0xFD6000) with 0 overflow; ROM expanded to 32MB with clean EEPROM mirror window (0x1FFFF00..0x1FFFFFF)"
  glossary:
    passed: "2026-11-29"
    evidence: "docs/GLOSSARY_AR.md + scripts/translate_ar.py HAND/SHORT/LEX dictionaries + global VWF pixel wrapper wrap_dialogue_text() with exact fixed-slot capacity limits; overflow=0"
  translation:
    passed: "2026-11-29"
    evidence: "1472/1472 live slots + hand cutscenes (0x856D64, 0x85830C, 0x858F68) + 192/192 Bestiary strings localized in Arabic with 1px non-joining glyph bearing, inline [PAUSE] RTL fix, and right-alignment, 0 overflow; final ROM SHA256 9cd4ec94c3c81d5714f9c99d3817b085a1a9bc4ce353e20dab670acab26d9730"
  graphics:
    passed: "2026-11-29"
    evidence: "Title screen (sm_1 @ 0xA28028), Title Menu (GP[47] 6/6), World Map (BG0B clean popups/BG0W 9 worlds/BG0V 21 villages), StoryPack (47/47 speakers with ':' + 45/58 blue location banners), 36 HUD/menu/save/high-contrast Rooyin pause UI graphics, 49/49 LevelTitles, and 16/16 Floating Combat SFX (GP[14] @ 0x9BE730) localized in-place with 0 overflow"
  visual_qa:
    passed: "2026-11-29"
    evidence: "Unified Docker suite PASS: G0-G5, flips-linux BPS SHA256 match (ROM b327abe2..., BPS b2c9868c...), mGBA 0.10.5 F12 screenshots (build/shots_fixed/ss2_03/07/08.png + pause_btns_preview.png verifying 1px non-joining separation, high-contrast Pause buttons, ':' speaker colons on right, natural RTL word order, 0 overflow, 0 freeze), and EEPROM_V122 save/reload test"
blocks: []
control_codes:
  mapped: 15
  unknown: 8
  note: "15 known tokens 0xFFFF..0xFFF1; 8 CMD_* semantics undocumented but preserved verbatim"
table:
  file: "build/recon/text_dump.jsonl"
  entries: 1483
  roundtrip:
    status: "pass"
    sample: "1483/1483 slots codec-identical; full ROM SHA256 identical"
    last_run: "2026-11-29"
---

## Working notes
Klonoa Heroes - Densetsu no Star Medal (Japan), 16MB GBA, No-Intro.
Base ROM (`roms/base/KLONOA_JP.gba`) is strictly read-only. All outputs live in `build/`.

### Final Handover Completion (2026-11-29)
- **Critical Font & VWF Fixes**:
  - Fixed `scripts/build_arabic_font.py` tile layout from sequential to proper row-major 2-tile-row layout (32 top tiles + 32 bottom tiles per glyph row), added pixel-2 drop shadow, fixed rightmost-ink VWF width calculation (`3..8px`), and built all 3 fonts: `Font_0` (`0x29666C`), `Font_1` 8x8 UI (`0x29C72C`), and `Font_2` (`0x29E7EC`, bg=3).
  - Fixed VWF width table pointer in `scripts/build_final.py` from `p + 12` to `0x08000000 + p + 12` (missing GBA ROM base address caused ~35px garbage spacing).
- **Title Logo 8bpp Transparency Fix**:
  - Rewrote `scripts/edit_title.py` for true 8bpp indexed transparency (`0x00`) and BGR555 palette packing; background moon/wings/star now shine cleanly behind `كلونوا هيروز / أسطورة الميدالية النجمية`.
- **HUD, Menu, Save, Pause & Vision/Village Title Graphics**:
  - `scripts/edit_ui_graphics.py`: 36 4bpp CT graphics localized in-place (`UIPack[0,1,13,48..57,76,77]` including `AT هجوم`/`DF دفاع`/`AG سرعة`/`نقاط التخصيص` + `GameplayPack[12]` pause menu), with H/V flip tile deduplication and 0 tile overflow.
  - `scripts/edit_level_titles.py`: 49/49 Vision, Boss, Extra Vision, and Village title cards in `GameplayPack[35]` localized in-place with BytePair recompression (0 overflow).
- **G2 Canary Matrix & Opening Prologue**:
  - Located opening Star Medal prologue at `0x856D64` (568 bytes) and added Arabic prologue to `build_final.py`.
  - Captured and visually verified all 5 G2 canary sentences in mGBA 0.10.5 (`sandbox/g2_canary_matrix.sh` -> `build/shots_canary/KLONOA_AR_canary-0..4.png`).
- **EEPROM_V122 Save Verification**:
  - Verified `EEPROM_V122` signature at `0x6AB04`, clean `0x1FFFF00..0x1FFFFFF` EEPROM mirror window, 512-byte `.sav` initialization in mGBA, and clean reboot (`sandbox/save_test.sh`).
- **Final Deliverable**:
  - `build/KLONOA_AR.gba` & `build/klonoa_ar.bps` verified bit-exact (`SHA256 a41307694950c5065a4865da9dc1efa0b78a30844a466a6b002382d748e94739`).
