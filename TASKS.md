# Klonoa Heroes Arabic Localization — Task Ledger

الهدف: تعريب عربي كامل قابل للتسليم كباتش BPS مُتحقَّق منه. شعار العمل: لا نتوقف عند حاجز قبل استنفاد كل عمل مسموح.

## سجل الإنجاز (Completion ledger)

| # | المهمة | الحالة | الدليل / العائق | الخطوة التالية |
|---|---|---|---|---|
| T1 | تثبيت الأساس وحالته | verified | SHA1 323465C8… + 16MB مطابق No-Intro؛ `ROMHACK.md` G0 passed | — |
| T2 | تدقيق مصادر + خارطة طريق | verified | `docs/AUDIT_AR.md`، `ROADMAP_AR.md`، `docs/BINARY_SPEC.md` | — |
| T3 | G1: مُصدِّر/مُعيد إدخال نص دفعي + round-trip byte-identical | verified | `scripts/text_io.py`: 1418 slot، 1418/1418 codec-identical؛ `scripts/reinsert.py`: SHA256 مطابق تماماً (`build/recon/g1_full_roundtrip.json`) | — |
| T4 | G2: خط عربي (`Font_0`/`1`/`2`) + تشكيل/BiDi + VWF + كناري 5 جمل في mGBA | verified | إصلاح تخطيط `Font_0`/`Font_2` (2-tile-row) + بناء `Font_1` (8×8) + إصلاح مؤشر VWF (`0x08000000+p+12`)؛ لقطات mGBA 0.10.5 الخمس (`build/shots_canary/KLONOA_AR_canary-0..4.png`) تثبت الاتصال وBiDi والأرقام `12`/`350` والسطرين | — |
| T5 | G3: قاموس مصطلحات بحدود طول | verified | `docs/GLOSSARY_AR.md` + `scripts/translate_ar.py` (HAND/SHORT/LEX)، صفر تجاوز | — |
| T6 | ترجمة النصوص + رسوم الواجهة والعوالم + بناء ROM عربي | verified | 1418/1418 + افتتاحية `0x856D64` + 192/192 Bestiary؛ شاشة عنوان 8bpp شفافة (`كلونوا هيروز`)؛ 36 رسمة HUD/قوائم/حفظ/إيقاف مؤقت (`edit_ui_graphics.py`)؛ 49/49 بطاقات العوالم والقرى (`edit_level_titles.py`)، صفر تجاوز | — |
| T7 | G5: QA + حفظ EEPROM + BPS + تسليم | verified | BPS مطبَّق على نظيف = SHA256 مطابق (`5b49f306…`) داخل Docker؛ اختبار `EEPROM_V122` ناجح (`sandbox/save_test.sh`)؛ `docs/DELIVERY_AR.md` محدَّث | — |
| T8 | بيئة Docker موحّدة + أتمتة كاملة | verified | `gba-unified-sandbox` مع mGBA 0.10.5 + openbox + .NET 10 + flips-linux؛ `run_tests.sh` ينتهي بـ `ALL DOCKER TESTS PASS` | — |

## بوابات (لا تُصرَّح، تُثبَت)

- [x] **G0** الأساس مطابق — `ROMHACK.md` (2026-11-29).
- [x] **G1** dump أُعيد إدخاله دون تغيير = بايت-ببايت (1418 slot؛ SHA256 مطابق).
- [x] **G2** كناري 5 جمل سليم في mGBA (`build/shots_canary/KLONOA_AR_canary-0..4.png`) مع `Font_0`/`1`/`2` وVWF فعّال.
- [x] **G3** كل مصطلح له `Max_Length` (`docs/GLOSSARY_AR.md`)، صفر تجاوز.
- [x] **G4** بناء يقلع ويصل للافتتاحية والحوارات والقوائم دون قص/تداخل، 0 تجاوز.
- [x] **G5** `.bps` مطبَّق على نسخة نظيفة = SHA256 مطابق للبناء المختبَر (`5b49f3060e98f2af4e0c692c7534b4f1294d61093a36661f5dac392b797d2f1a`) + اختبار `EEPROM_V122`.

## قواعد العمل

1. الأساس للقراءة فقط؛ كل المخرجات في `build/`.
2. لا نُنتج نصاً عربياً قبل إثبات G1 وG2.
3. الأكواد (`[END]` إلخ) لا تُعدَّل ولا تُنقل داخل الكلمة.
4. كل بوابة تُسجَّل في `ROMHACK.md` بتاريخ + دليل فعلي.
5. عند حاجز: نسجّله بدقة ونواصل العمل المستقل المتاح.
