# مراجعة المصادر والأدوات + الاختبار في Docker Sandbox (2026-11-29)

## 1. المصادر التي رُوجعت

| المصدر | النتيجة |
|---|---|
| RHDN #6491 (Wayback 2022/2023) | KMCTT، Fully Playable، v1.1.8/v1.1.9 + SRAM؛ README مستعاد محلياً؛ لا يوجد تعريب عربي منشور |
| `RayCarrot/KlonoaHeroesPatcher` (GitHub API) | أحدث إصدار **1.8.1.0** (2022-02-02) — هو نفسه الموجود محلياً؛ لا يوجد إصدار أحدث يحل مشكلة RTL أو التصدير الجماعي |
| `RayCarrot/BinarySerializer.Klonoa` | مكتبة الصيغ المستخدمة بالفعل في التدقيق |
| `RayCarrot/KlonoaBytePairEncoder` | أداة مستقلة لفك/ضغط BytePair — **نُزّلت واستُخدمت** |
| `Sir-Walrus/Flips` v198 (`flips-linux.zip`) | بديل Linux لأداة BPS — **نُزّل واستُخدم** |
| `google/fonts` — NotoSansArabic | خط عربي حر (OFL) — **نُزّل واستُخدم** بدل خط Windows ليعمل البناء داخل Linux/Docker |
| بحث GitHub عن "Klonoa Heroes translation script dump" | **صفر نتائج** — لا توجد نصوص إنجليزية جاهزة للتنزيل |

## 2. الأدوات التي نُزّلت

- `tools/KlonoaBytePairEncoder.zip` + مجلد مستخرج — بُني داخل Docker بـ .NET 10 بعد تعديل TargetFramework من net6 إلى net10 (المكتبات المحلية تستهدف net10).
- `tools/flips-linux.zip` + `tools/flips-linux/flips` — يعمل بعد تثبيت `libgtk-3-0`.
- `assets/NotoSansArabic.ttf` (844KB) — خط محمول يجعل بناء الخط العربي يعمل في Docker وWindows.

## 3. Sandbox المستخدم (بعد التطوير)

- **`gba-unified-sandbox:latest`** — الصورة الموحّدة النهائية، مبنية من `g2-sandbox` عبر `sandbox/Dockerfile.unified`. تحتوي **كل** ما تحتاجه الاختبارات:
  - mGBA 0.10.1 + Xvfb + xdotool + xauth (Sandbox Game Boy الأصلي).
  - .NET 10 SDK (لأداة BytePair) + `libgtk-3-0` (لـ flips-linux).
  - `flips` و`NotoSansArabic.ttf` وPython مع `arabic_reshaper`/`python-bidi`/Pillow.
  - **لا يعتمد أي اختبار على المضيف** بعد الآن.
- الصور السابقة (`gba-dotnet-sandbox`) محفوظة للرجوع فقط.

### استبدال mGBA 0.10.1 بـ 0.10.5

- نُزّل `mGBA-0.10.5-appimage-x64.appimage` (25MB) من إصدار GitHub الرسمي 0.10.5 (الأحدث).
- استُخرج AppImage داخل الصورة إلى `/opt/mgba105` دون FUSE، وأُنشئ غلاف `/usr/local/bin/mgba` يعمل على `mgba-qt 0.10.5` مع `LD_LIBRARY_PATH` الصحيح.
- ثُبّت `libegl1`/`libgles2`/`libxkbcommon-x11-0` و**openbox** (مدير نوافذ خفيف) — بدونه لا تُوصَّل مفاتيح X11 إلى نافذة mGBA.
- **F12 يعمل الآن داخل Docker**: أُنتجت لقطات `build/KLONOA_AR-0.png` و`-1.png` بتباين غير صفري (240×160) — لقطة شعار Klonoa ولقطة مشهد البداية.
- الإصدار القديم 0.10.1 بقي في `/usr/games/mgba` ويُستخدم فقط لفحص الذاكرة عبر `mgba -d` (مُصحّح 0.10.5 لا يقبل الأوامر المُمرَّرة عبر stdin بنفس الشكل).

### الفحص التشغيلي داخل الحاوية

`-C scripting.script=` لم يحمّل Lua، وGDB stub توقفت عند قراءات VRAM/الباليت. الحل المعتمد للذاكرة: **مُصحّح mGBA 0.10.1 السطري (`/usr/games/mgba -d`)** يقرأ عبر `x/1` — المخرجات:
```
x/1 0x080000A0 → KLONOAHEROESAK7JAF   (عنوان اللعبة)
x/1 0x0802E84A → 04 48 38 F0 C4 FC 00 00 (باتش VWF)
x/1 0x0829666C → 43 54 00 01 C0 00 04 05 (رأس الخط العربي CT)
```
هذا يثبت أن ROM المبني محمّل فعلياً في المحاكي وأن الباتشات حية. سكربتات المحاولات السابقة محفوظة في `sandbox/` للعلم.

## 4. نتائج الاختبارات داخل Docker (كلها PASS)

```
G0  SHA1 323465C8… مطابق                         PASS
G1  1418 slot، 1418/1418 codec-identical          PASS
G1  reinsert → ROM SHA256 مطابق                   PASS
G2  142 جليفاً عربياً + جدول عروض 384              PASS
G3/G4  1418/1418 slot مترجمة، 0 تجاوز               PASS
G5  flips create+apply → SHA256 مطابق              PASS
BytePair: فك أرشيف Bestiary (96 مدخلاً)            PASS
Bestiary: 192 سلسلة مستخرجة + 168 مترجمة           PASS
Bestiary: إعادة ضغط + نقل إلى 0xFD6000 وتحقق       PASS
Graphics: شاشة عنوان عربية محقونة في مكانها         PASS
RUNTIME: mGBA -d reads title + VWF + font header   PASS
VISUAL : mGBA 0.10.5 F12 screenshots (4 non-blank)  PASS
```

الأمر: `docker run --rm --stop-timeout 20 -v <project>:/sandbox gba-unified-sandbox:latest bash /sandbox/sandbox/run_tests.sh` — ينتهي بـ `ALL DOCKER TESTS PASS`.

## 5. ما أضافه استخدام الأدوات

- أداة BytePair استخرجت **192 سلسلة نصية مخفية** في `MenuPack.Bestiary` كانت خارج نطاق مُصدِّر النص السابق (الملفات المضغوطة). سُجِّلت في `build/recon/bestiary_dump.jsonl`.
- `flips-linux` جعل إنشاء الباتش والتحقق منه جزءاً من الاختبار الآلي داخل الحاوية.
- الخط الحر NotoSansArabic جعل البناء قابلاً للتكرار داخل الحاوية (لا يعتمد على خط Windows).

## 6. ملاحظات

- إعادة ضغط BytePair ليست بايت-ببايت (107,794 بايت مقابل 89,848 الأصلية)، لذا حقن نصوص Bestiary يحتاج إلحاقاً وتحديث إزاحة الأرشيف الأم — لم يُنفَّذ بعد.
- اللقاطات المرئية تعمل الآن عبر mGBA 0.10.5 + openbox (F12). ما زال **كناري الـ5 جمل في كل نمط شاشة** غير مكتمل — اللقطات الحالية تُظهر شعار البداية والمشهد الافتتاحي فقط. سكربتات المحاولات القديمة (`sandbox/qa.lua`، `sandbox/gdb_*`) محفوظة للرجوع.
- فحص الذاكرة لا يزال يستخدم 0.10.1 لأن مُصحّح 0.10.5 لا يستقبل الأوامر عبر stdin.
