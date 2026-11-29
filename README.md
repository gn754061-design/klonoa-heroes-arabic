![Banner](screenshots/repo_banner.png)

# كلونوا هيروز: أسطورة الميدالية النجمية — التعريب العربي
# Klonoa Heroes: Densetsu no Star Medal (GBA) — Arabic Localization

[![Release](https://img.shields.io/github/v/release/gn754061-design/klonoa-heroes-arabic?label=Download%20BPS%20Patch&color=blue)](https://github.com/gn754061-design/klonoa-heroes-arabic/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Font: SIL OFL 1.1](https://img.shields.io/badge/Font-Rooyin%20OFL%201.1-orange.svg)](assets/Rooyin-OFL.txt)

تعريب عربي كامل ومُتحقَّق منه بصرياً وتقنياً للعبة **Klonoa Heroes: Densetsu no Star Medal** على جهاز **Game Boy Advance (GBA)**.  
يشمل المستودع أدوات البناء، خط **Rooyin** العربي البكسلي النقي، محرك العرض من اليمين لليسار (RTL/BiDi) مع جدول عروض متغيرة (VWF)، تعريب جميع القوائم والرسوم واللافتات، وباتش الفروقات القياسي `.bps`.

---

## تحميل الباتش / Download Patch

- **التحميل المباشر من الإصدار الرسمي:** [GitHub Release v1.0.0 — `klonoa_heroes_ar.bps`](https://github.com/gn754061-design/klonoa-heroes-arabic/releases/tag/v1.0.0)
- **المسار داخل المستودع:** [`patch/klonoa_heroes_ar.bps`](patch/klonoa_heroes_ar.bps)
  - `SHA256`: `bc9c11aa712f282dafea1883313271d5995326ed4c1d28772d9ae305fefa0fd2`

### النسخة الأساسية المطلوبة (Base ROM — No-Intro)
يُطبَّق الباتش باستخدام [Floating IPS (Flips)](https://github.com/Alcaro/Flips) أو [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) على نسختك القانونية النظيفة من:

| الحقل | القيمة |
|---|---|
| **الاسم** | `Klonoa Heroes - Densetsu no Star Medal (Japan).gba` |
| **الحجم** | `16,777,216` بايت (16 MB) |
| **CRC32** | `E7EADDCC` |
| **MD5** | `46D2A77E4FD8429E6B7BF79C0679770E` |
| **SHA1** | `323465C8A36517A1E8B0DDE2D500BBCD4C396D4E` |
| **SHA256 الناتج بعد التطبيق** | `9cd4ec94c3c81d5714f9c99d3817b085a1a9bc4ce353e20dab670acab26d9730` |

---

## أبرز المميزات / Key Features

- **خط Rooyin العربي البكسلي النقي (3 خطوط):** بناء `Font_0` (8×16 للحوار)، `Font_1` (8×8 للواجهة)، و`Font_2` (8×16 الثانوي) مع 151 جليفاً، جميع أشكال اللام ألف الثمانية (`لا/لأ/لإ/لآ`)، فصل النقاط الدقيق (`#.#`)، وفراغ `1px` تلقائي للحروف غير المتصلة باليسار (`ا/أ/إ/آ/د/ذ/ر/ز/و/ة/لا`).
- **محرك عرض RTL/BiDi وجدول عروض متغيرة (VWF):** ترقيع VWF في `0x0802E84A` مع جدول عروض بكسلي دقيق، نقل أسماء المتحدثين مع نقطتين رأسيتين (`تشيبل:` / `كلونوا:`) إلى اليمين، محاذاة نصوص الحوارات داخل الإطار مع التفاف تلقائي ومنع أي تجاوز (`overflow=0`)، وحفظ تزامن `[CLEAR]` و`[PROMPT]` بالكامل (`1:1`).
- **تعريب شامل للنصوص:** `1,472/1,472` خانة نصية + مشاهد القصة + `192/192` مدخل موسوعة الوحوش (Bestiary، مضغوطة بـ BytePair ومنقولة إلى `0xFD6000`).
- **تعريب كامل للرسوم والقوائم في مكانها (In-Place):**
  - شعار شاشة العنوان العربي `كلونوا هيروز — أسطورة الميدالية النجمية` + أزرار القائمة الرئيسية (`لعبة جديدة` / `متابعة` / `الموسيقى`).
  - خريطة العالم (`WorldMapPack`): أسماء الشخصيات، شريط `START: القائمة`/`عودة`، قائمة البداية، النوافذ المنبثقة، شارات العوالم الـ 9، ولافتات القرى الـ 21.
  - رسوم المشاهد (`StoryPack`): جميع أسماء المتحدثين الـ 47 ولافتات الأماكن الزرقاء.
  - واجهات اللعب والحفظ وقائمة الإيقاف المؤقت (`UIPack` & `GameplayPack[12]`) + بطاقات العناوين الـ 49 (`LevelTitles`) + المؤثرات القتالية المتطايرة الـ 16 (`GameplayPack[14]`).
- **التحقق الكامل:** اجتياز جميع البوابات `G0–G5`، التحقق البصري الحي داخل `mGBA 0.10.5`، واختبار الحفظ وإعادة الإقلاع `EEPROM_V122`.

---

## لقطات من المحاكي / Screenshots

| الحوار (RTL + خط Rooyin) | قائمة البداية (`لعبة جديدة`) | قائمة الإيقاف المؤقت (`START`) |
|---|---|---|
| ![Dialogue](screenshots/dialogue_rtl.png) | ![Title Menu](screenshots/title_menu.png) | ![Pause Menu](screenshots/pause_menu.png) |

---

## إعادة البناء من الصفر / Building from Source

ضع نسختك النظيفة من اللعبة في `roms/base/KLONOA_JP.gba` ثم شغّل حزمة البناء والتحقق داخل Docker:

```bash
docker run --rm -v "$(pwd):/sandbox" gba-unified-sandbox:latest bash /sandbox/sandbox/run_tests.sh
```

راجع التقارير الهندسية والتوثيق الكامل في:
- [`ROMHACK.md`](ROMHACK.md) — سجل البوابات والأدلة
- [`docs/BINARY_SPEC.md`](docs/BINARY_SPEC.md) — التوصيف الثنائي للمحرك والأرشيفات
- [`docs/GLOSSARY_AR.md`](docs/GLOSSARY_AR.md) — القاموس المعتمد
- [`docs/DELIVERY_AR.md`](docs/DELIVERY_AR.md) — تقرير التسليم النهائي

---

## Legal & Copyright Notice / إخلاء المسؤولية القانونية

- This repository contains **ONLY** original localization tools, scripts, documentation, open-licensed font assets, and a binary difference patch (`.bps`).
- **NO** copyrighted ROM files, game code, proprietary assets, BIOS images, or third-party binaries are distributed in this repository.
- Users must legally own and dump their own copy of *Klonoa Heroes: Densetsu no Star Medal (Japan)* to apply the `.bps` patch.
- *Klonoa* and *Klonoa Heroes* are trademarks of **Bandai Namco Entertainment Inc.** This is a non-commercial fan localization project with no affiliation with or endorsement by Bandai Namco Entertainment or Nintendo.
- Localization code and Arabic translations are licensed under the [MIT License](LICENSE). The Rooyin Arabic font is licensed under the [SIL Open Font License 1.1](assets/Rooyin-OFL.txt).
