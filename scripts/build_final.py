#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Arabic ROM: Font_0/1/2 + VWF + translated slots.

Crash-safe injection rules:
  - Fixed-size slots (ItemsPack, GameplayPack[23]): capacity = slot_bytes (zero-padded).
  - Variable-length slots (StoryPack, UIPack, MenuPack): capacity = used_bytes ONLY
    (never overwrite past original [END] into adjacent cutscene commands/pointers!).
  - Skip heuristic false-positive non-text matches in StoryPack (binary bytecode).
  - Never truncate away [END] (0xFFFF): if a translated string exceeds capacity,
    keep the original bytes or trim text cleanly before [END].
"""
from __future__ import annotations
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_render
from translate_ar import translate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
OUT = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
FONTS = os.path.join(ROOT, 'build', 'fonts')
DUMP = os.path.join(ROOT, 'build', 'recon', 'text_dump.jsonl')
REPORT = os.path.join(ROOT, 'build', 'translation_report.json')
FONT0_OFFSET = 0x29666C
FONT1_OFFSET = 0x29C72C
FONT2_OFFSET = 0x29E7EC
VWF_FUNC = 0x2E84A
VWF_PTR = 0x2E85C
APPEND = 0x0FD5440
ROM_SIZE = 0x2000000
PATCH_BYTES = bytes.fromhex('044838f0c4fc0000')
NEW_FUNC = bytes.fromhex('00B540B404492688895D6D1802218A44024840BC00BD')
HAS_ARG = {-4, -7, -8, -12, -13}


def is_fixed_slot(file_label: str) -> bool:
    return file_label.startswith('ItemsPack[') or file_label.startswith('GameplayPack[23][')


def is_false_positive_story(e: dict) -> bool:
    if not e['file'].startswith('StoryPack'):
        return False
    t = e['text']
    if 'ああああ' in t or 'あけかあ' in t or 'かあえいこいあ' in t:
        return True
    # Must contain at least one control code besides [END] or real Japanese/punctuation
    if e['used_bytes'] <= 24 and '[SPEAKER:' not in t and '[PROMPT]' not in t and '[LINEBREAK]' not in t:
        return True
    return False


def trim_words_to_cap(words: list[int], max_words: int) -> list[int]:
    """Trim a word sequence to <= max_words while keeping command+arg pairs intact and ending with -1."""
    if len(words) <= max_words:
        return words
    out: list[int] = []
    i = 0
    limit = max(0, max_words - 1)  # reserve 1 word for [END] = -1
    while i < len(words):
        w = words[i]
        if w == -1:
            break
        step = 2 if (w in HAS_ARG and i + 1 < len(words)) else 1
        if len(out) + step > limit:
            break
        out.extend(words[i:i + step])
        i += step
    out.append(-1)
    return out


def wrap_line_px(seg: str, max_px: int, widths: bytes) -> str:
    """Auto-wrap a single text segment (no LINEBREAK/CLEAR/PROMPT) so rendered VWF width <= max_px."""
    import re
    if not seg or not arabic_render.has_arabic(seg):
        return seg
    # Preserve [SPEAKER:XXXX] and [PAUSE] while measuring text words
    spk_m = re.search(r'\[SPEAKER:[0-9A-Fa-f]+\]', seg)
    spk = spk_m.group(0) if spk_m else ''
    clean = re.sub(r'\[SPEAKER:[0-9A-Fa-f]+\]', '', seg).strip()
    eff_max = (max_px - 42) if spk else max_px

    def measure(s: str) -> int:
        ws = arabic_render.encode(s, strict=False, rtl_speaker=False)
        px = 0
        i = 0
        while i < len(ws):
            w = ws[i]
            if w == -1:
                break
            if w < 0:
                i += 2 if w in HAS_ARG else 1
                continue
            px += widths[w] if w < len(widths) else 8
            i += 1
        return px

    if measure(clean) <= eff_max:
        return seg

    # Word-wrap into <= eff_max lines
    tokens = clean.split(' ')
    lines: list[str] = []
    cur = ''
    for tok in tokens:
        cand = (cur + ' ' + tok).strip() if cur else tok
        limit = eff_max if not lines else max_px
        if cur and measure(cand) > limit:
            lines.append(cur)
            cur = tok
        else:
            cur = cand
    if cur:
        lines.append(cur)
    if spk:
        lines[0] = f'{spk}{lines[0]}'
    return '[LINEBREAK]'.join(lines)


def wrap_dialogue_text(text: str, widths: bytes, max_px: int = 204) -> str:
    """Ensure every line in a dialogue string fits inside the 224px GBA text box."""
    import re
    seg_re = re.compile(r'(\[(?:LINEBREAK|PROMPT|CLEAR|END)\])')
    parts = seg_re.split(text)
    out = []
    for p in parts:
        if not p or seg_re.fullmatch(p):
            out.append(p)
        else:
            out.append(wrap_line_px(p, max_px, widths))
    return ''.join(out)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data = bytearray(open(BASE, 'rb').read()) + bytearray(ROM_SIZE - os.path.getsize(BASE))

    font0 = open(os.path.join(FONTS, 'ar_font0.bin'), 'rb').read()
    data[FONT0_OFFSET:FONT0_OFFSET + len(font0)] = font0
    font1_p = os.path.join(FONTS, 'ar_font1.bin')
    if os.path.isfile(font1_p):
        font1 = open(font1_p, 'rb').read()
        data[FONT1_OFFSET:FONT1_OFFSET + len(font1)] = font1
    font2_p = os.path.join(FONTS, 'ar_font2.bin')
    if os.path.isfile(font2_p):
        font2 = open(font2_p, 'rb').read()
        data[FONT2_OFFSET:FONT2_OFFSET + len(font2)] = font2

    # VWF patch + width table (with proper 0x08000000 ROM base pointer!)
    data[VWF_FUNC:VWF_FUNC + len(PATCH_BYTES)] = PATCH_BYTES
    struct.pack_into('<I', data, VWF_PTR, (APPEND + 0x08000000) | 1)
    p = APPEND
    data[p:p + len(NEW_FUNC)] = NEW_FUNC
    p += len(NEW_FUNC)
    p += (-p) % 4
    struct.pack_into('<I', data, p, 0x08000000 + p + 12)
    struct.pack_into('<I', data, p + 4, 0x3FF)
    widths = open(os.path.join(FONTS, 'vwf_widths.bin'), 'rb').read()
    struct.pack_into('<i', data, p + 8, len(widths))
    data[p + 12:p + 12 + len(widths)] = widths

    gmap = arabic_render.load_map()
    em_idx = gmap.get('\u2003')
    sp_idx = gmap.get(' ')

    def right_align_words(words: list[int], max_words: int, target_px: int = 196) -> list[int]:
        """Right-align each dialogue line in a StoryPack slot using 8px EM spaces + 4px spaces,
        strictly respecting max_words so overflow is mathematically impossible."""
        if em_idx is None or sp_idx is None:
            return words
        # Split into lines preserving trailing delimiters (-1, -2, -3, -9)
        lines: list[tuple[list[int], list[int]]] = []
        cur: list[int] = []
        i = 0
        while i < len(words):
            w = words[i]
            if w in (-1, -2, -3, -9):
                delims = []
                while i < len(words) and words[i] in (-1, -2, -3, -9):
                    delims.append(words[i])
                    i += 1
                lines.append((cur, delims))
                cur = []
            elif w < 0:
                cur.append(w)
                if w in HAS_ARG and i + 1 < len(words):
                    cur.append(words[i + 1])
                    i += 2
                else:
                    i += 1
            else:
                cur.append(w)
                i += 1
        if cur:
            lines.append((cur, []))

        def line_width(lw: list[int]) -> int:
            px = 0
            j = 0
            while j < len(lw):
                w = lw[j]
                if w == -4:
                    px += 34
                    j += 2
                elif w < 0:
                    j += 2 if w in HAS_ARG else 1
                else:
                    px += widths[w] if w < len(widths) else 8
                    j += 1
            return px

        for tgt in (target_px, 176, 156):
            out: list[int] = []
            for lw, delims in lines:
                lpx = line_width(lw)
                if lpx > 0 and lpx < tgt:
                    pad = tgt - lpx
                    n_em = pad // 8
                    n_sp = (pad % 8) // 4
                    out.extend([em_idx] * n_em)
                    out.extend([sp_idx] * n_sp)
                out.extend(lw)
                out.extend(delims)
            if len(out) <= max_words:
                return out
        return words

    entries = [json.loads(l) for l in open(DUMP, encoding='utf-8')]
    report = {'total_slots': len(entries), 'translated': 0, 'unchanged': 0,
              'skipped_false_positive': 0, 'trimmed': 0, 'overflow': [], 'unmapped': {}}
    for e in entries:
        if is_false_positive_story(e):
            report['skipped_false_positive'] += 1
            continue
        ar, changed = translate(e['text'])
        if not changed:
            report['unchanged'] += 1
            continue
        if e['file'].startswith('StoryPack'):
            ar = wrap_dialogue_text(ar, widths, max_px=196)
        words = arabic_render.encode(ar, strict=False)
        cap = e['slot_bytes'] if is_fixed_slot(e['file']) else e['used_bytes']
        max_words = cap // 2
        if len(words) > max_words:
            if is_fixed_slot(e['file']):
                report['overflow'].append({'file': e['file'], 'need': len(words) * 2, 'cap': cap})
            words = trim_words_to_cap(words, max_words)
            report['trimmed'] += 1
        elif e['file'].startswith('StoryPack'):
            words = right_align_words(words, max_words, target_px=196)
        payload = b''.join(struct.pack('<h', w) for w in words)
        start = int(e['offset'], 16)
        data[start:start + cap] = payload.ljust(cap, b'\x00')
        report['translated'] += 1

    # Hand-crafted fluent Arabic translations for World 1 opening cutscenes.
    # CRITICAL: Must match the EXACT count of [CLEAR] and [PROMPT] commands of the original
    # Japanese script so parallel cutscene timers/animations NEVER softlock!
    HAND_CUTSCENES = {
        0x856D64: (
            'ميدالية البطل اللامعة.[PROMPT][CLEAR]'
            'حلم كل طفل وعلامة البطولة.[LINEBREAK]'
            'وسام المجد للجميع.[PROMPT][CLEAR]'
            'كل بطل يمتلك واحدة![LINEBREAK]'
            'وبدونها لست بطلا![PROMPT][CLEAR]'
            'تلك هي ميدالية البطل.[LINEBREAK]'
            'وذلك هو حلمي.[PROMPT][CLEAR]'
            'ويقال في الأساطير...[PROMPT][CLEAR]'
            'إن هناك ميدالية نادرة،[LINEBREAK]'
            'تحمل بريق النجوم...[PROMPT][CLEAR]'
            'يوما ما بالتأكيد![LINEBREAK]'
            'سأصبح بطلا!![PROMPT][CLEAR]'
            'تلك هي ميدالية البطل...[LINEBREAK]'
            'وذلك حلمي...[PROMPT][CLEAR][END]'
        ),
        0x85830C: (
            # 31 [CLEAR] pages matching original 0x85830C 1:1 (compact to fit 2290 bytes)
            'السماء التي كانت غائمة[PAUSE][LINEBREAK]أشرقت صافية هذا الصباح...[PROMPT][CLEAR]'
            'كان يوما رائعا[PAUSE][LINEBREAK]لبداية رحلتنا.[PROMPT][CLEAR]'
            '[SPEAKER:0009]أخي،[PAUSE] هل أنت بخير؟[PROMPT][LINEBREAK][SPEAKER:0000]بخير![LINEBREAK]سأصل قريبا...[PROMPT][CLEAR]'
            '[SPEAKER:0009]ستتأذى إن سقطت![PROMPT][LINEBREAK][SPEAKER:0000]اعتدت ذلك.[PAUSE][LINEBREAK]قليلا بعد...[PROMPT][CLEAR]'
            '[SPEAKER:0009]احترس![PAUSE][LINEBREAK]الغصن ينحني بشدة![PROMPT][LINEBREAK][SPEAKER:0000]قليلا بعد...[PROMPT][CLEAR]'
            'طرق![PAUSE][CLEAR]'
            '[SPEAKER:0000]وااااه![PAUSE][CLEAR]'
            'بوووم!![PAUSE][CLEAR]'
            '[SPEAKER:0000]آخ آخ...[LINEBREAK][SPEAKER:0009]رأسي يدور...[PROMPT][CLEAR]'
            '[SPEAKER:0009]مؤلم...[PAUSE] لماذا سقطت[LINEBREAK]فوقي...[PROMPT][LINEBREAK][SPEAKER:0000]آسف![PAUSE] أنقذتني.[PROMPT][CLEAR]'
            '[SPEAKER:0009]وأنا لا...[PAUSE] آه.[PROMPT][LINEBREAK][SPEAKER:0000]لكن انظر![PROMPT][CLEAR]'
            '[SPEAKER:0009]زهرة الساكورا![PAUSE] وجدتها؟![PROMPT][CLEAR]'
            '[SPEAKER:0000]هيهي،[PAUSE] وعدتك![PROMPT][LINEBREAK][SPEAKER:0009]مذهل![PAUSE] يا أخي![PROMPT][CLEAR]'
            'بعد أيام الربيع،[PAUSE][LINEBREAK]ينبت أول برعم[PAUSE][LINEBREAK]لزهرة الساكورا.[PROMPT][CLEAR]'
            'برعم لا يتفتح أبدا،[PAUSE][LINEBREAK]غريب لكنه حقيقي.[PROMPT][CLEAR]'
            'إن تفتح صدفة...[PAUSE][LINEBREAK]يجلب الحظ السعيد[PAUSE][LINEBREAK]لمن تحبه.[PROMPT][CLEAR]'
            'أسطورة قديمة[PAUSE][LINEBREAK]في قرية بريغال.[PROMPT][CLEAR]'
            'لا أؤمن بالخرافات،[PAUSE][LINEBREAK]لكن اليوم مميز.[PROMPT][CLEAR]'
            'يوم[PAUSE] مميز حقا.[PROMPT][CLEAR]'
            '[SPEAKER:0009]سيفرح بها![PROMPT][LINEBREAK][SPEAKER:0000]أتمنى[PAUSE] ذلك.[PROMPT][CLEAR]'
            '[SPEAKER:0004]كلونوا![PAUSE][LINEBREAK][SPEAKER:0000]هاه؟[PAUSE][LINEBREAK][SPEAKER:0009]بوبكا.[PROMPT][CLEAR]'
            '[SPEAKER:0000]ما الأمر؟[PAUSE][LINEBREAK]أليس موعدنا مساء؟[PROMPT][CLEAR]'
            '[SPEAKER:0004]هاه...[PAUSE] الأمر خطير![PAUSE][LINEBREAK]القرية في ورطة![PROMPT][CLEAR]'
            '[SPEAKER:0000]ورطة؟[PROMPT][CLEAR]'
            '[SPEAKER:0004]ظهرت وحوش صغيرة[LINEBREAK]في كل مكان[PAUSE] فوضى[PAUSE] عارمة![PROMPT][CLEAR]'
            '[SPEAKER:0000]فوضى[PAUSE] عارمة؟[PAUSE][LINEBREAK][SPEAKER:0004]فوضى[PAUSE] عارمة![PROMPT][CLEAR]'
            '[SPEAKER:0004]العمدة حذرنا.[PAUSE][LINEBREAK]أغلقوا بيوتكم![PROMPT][CLEAR]'
            '[SPEAKER:0009]حقا؟[PAUSE] هذا خطير![PROMPT][CLEAR]'
            '[SPEAKER:0000]وحوش صغيرة...[PAUSE] هيهي.[PROMPT][LINEBREAK][SPEAKER:0009]هاه،[PAUSE] أنت سعيد؟[PAUSE][LINEBREAK]حقا؟[PROMPT][CLEAR]'
            '[SPEAKER:0000]لنعد للقرية![PAUSE][LINEBREAK]سأجرب خاتم الرياح[PAUSE][LINEBREAK]الذي أعطاني جدي![PROMPT][CLEAR]'
            '[SPEAKER:0009]يا أخي![PROMPT][LINEBREAK][SPEAKER:0004]هل سيكون بخير...[PAUSE] إنه[LINEBREAK]متهور جدا...[PROMPT][CLEAR][END]'
        ),
        0x858F68: (
            # 8 [CLEAR] pages matching original 0x858F68 1:1 (<= 536 bytes)
            '[SPEAKER:0000]انتهى؟[PROMPT][CLEAR]'
            '[SPEAKER:0009]سريع يا أخي![PROMPT][LINEBREAK][SPEAKER:0000]هيهي![PROMPT][CLEAR]'
            '[SPEAKER:0000]لنهزم كل الوحوش[PAUSE][LINEBREAK]بالقرية![PROMPT][LINEBREAK][SPEAKER:0009]مستحيل! خطر![PROMPT][CLEAR]'
            '[SPEAKER:0009]سأعود للبيت،[LINEBREAK]إخوتي قلقون![PAUSE][LINEBREAK][SPEAKER:0000]ممل...[PROMPT][CLEAR]'
            '[SPEAKER:0004]عد للبيت،[PAUSE][LINEBREAK]جدك قلق![PROMPT][LINEBREAK][SPEAKER:0000]آه...[PROMPT][CLEAR]'
            '[SPEAKER:0000]لا بأس.[PAUSE] جدي[LINEBREAK]يقلق دائما.[PROMPT][CLEAR]'
            '[SPEAKER:0000]مغامرة،[PAUSE][LINEBREAK]لنستكشف قليلا.[PROMPT][CLEAR]'
            '[SPEAKER:0004]أرجو أنه بخير...[PROMPT][CLEAR][END]'
        ),
    }
    max_line_px_seen = 0
    for e in entries:
        off_i = int(e['offset'], 16)
        if off_i in HAND_CUTSCENES:
            ar_c = HAND_CUTSCENES[off_i]
            orig_t = e['text']
            assert ar_c.count('[CLEAR]') == orig_t.count('[CLEAR]'), (
                f"0x{off_i:X} [CLEAR] mismatch: ar={ar_c.count('[CLEAR]')} orig={orig_t.count('[CLEAR]')}"
            )
            assert ar_c.count('[PROMPT]') == orig_t.count('[PROMPT]'), (
                f"0x{off_i:X} [PROMPT] mismatch: ar={ar_c.count('[PROMPT]')} orig={orig_t.count('[PROMPT]')}"
            )
            ar_c = wrap_dialogue_text(ar_c, widths, max_px=196)
            cap_c = e['used_bytes']
            w_c = arabic_render.encode(ar_c, strict=False)
            if off_i != 0x856D64:
                w_c = right_align_words(w_c, cap_c // 2, target_px=196)
            assert len(w_c) * 2 <= cap_c, f"0x{off_i:X} hand cutscene overflow {len(w_c)*2} > {cap_c}"
            p_c = b''.join(struct.pack('<h', w) for w in w_c)
            data[off_i:off_i + cap_c] = p_c.ljust(cap_c, b'\x00')
            # Verify max rendered line width in pixels
            line_px = 0
            i = 0
            while i < len(w_c):
                w = w_c[i]
                if w in (-1, -2, -3, -9):
                    if line_px > max_line_px_seen:
                        max_line_px_seen = line_px
                    line_px = 0
                    i += 1
                elif w == -4:
                    line_px += 40
                    i += 2
                elif w < 0:
                    i += 2 if w in HAS_ARG else 1
                else:
                    line_px += widths[w] if w < len(widths) else 8
                    i += 1
    print(f'HAND CUTSCENES PASS — exact [CLEAR]/[PROMPT] sync verified, max_line_px={max_line_px_seen}/224')

    with open(OUT, 'wb') as f:
        f.write(data)
    with open(REPORT, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != 'overflow'}, ensure_ascii=False))
    print('overflow', len(report['overflow']), 'sha256', hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
