# التدقيق التقني — Klonoa Heroes (GBA JP)

> مصدر التدقيق: الكود المصدري المحلي في `tools/`. لا تعديل على أي ملف، ولا إنتاج أي نص مترجم.
> تاريخ التدقيق: 2026-11-29. يُستخدم هذا الملف كمرجع لـ `ROADMAP_AR.md` ولبوابتي G1/G2.

اختصارات المسارات:

- **[KH]** = `tools\BinarySerializer.Klonoa\src\BinarySerializer.Klonoa.KH\`
- **[BS]** = `tools\BinarySerializer.Klonoa\src\BinarySerializer.Klonoa\`
- **[PAT]** = `tools\KlonoaHeroesPatcher\src\KlonoaHeroesPatcher\`
- **[R1M]** = `tools\Ray1Map\Assets\Scripts\Games\KlonoaHeroes\`

---

## 1. بنية ROM والـ Packs

`[KH]KlonoaHeroesROM.cs:6-85` — الجذر يحتوي 8 packs + جدول كائنات، كلها تُقرأ عبر **مؤشرات معرَّفة مسبقاً** لا بالمسح:

```csharp
MenuPack, EnemyAnimationsPack, GameplayPack, ItemsPack,
UIPack, StoryPack, MapsPack, WorldMapPack, EnemyObjectDefinitions
```

`SerializeImpl` (24-63) ينفّذ `s.DoAt(s.GetRequiredPreDefinedPointer(...), ...)` لكل pack. الأداة تحمّل كل الـ packs عدا `MapsPack` (`[PAT]App\AppViewModel.cs:292-310`).

### صيغ الأرشيف

| الصيغة | الملف | الوصف |
|---|---|---|
| `Pf` | `[KH]FILE\Archive\PF_ArchiveFile.cs` | عدد 16-bit + جدول أحجام 32-bit + جدول إزاحات 32-bit نسبياً لـ anchor |
| `TP` | `[KH]FIELD\Archive\TP_ArchiveFile.cs` | عدد 32-bit + مؤشر لجدول الإزاحات |
| `KW` | `[BS]FILE\OffsetTable.cs:53-69` | مدخلات 16 بايت (`KH_KW_Entry`) |
| `WMAP` | `[BS]FILE\OffsetTable.cs:70-76` | مدخلات 16 بايت: اسم 4 حروف + ID + طول + إزاحة |
| BytePair | `[KH]FILE\Archive\BytePairEncoded_ArchiveFile.cs` | ضغط مخصص (ليس LZ77) — يُعاد ترميزه عند النقل |

### جدول المؤشرات الكامل (GBA JP) — `[KH]Pointers\DefinedPointers.cs:7-18`

| Pack | المؤشر |
|---|---|
| MenuPack | `0x08267940` |
| EnemyAnimationsPack | `0x08399F10` |
| GameplayPack | `0x088FDA70` |
| ItemsPack | `0x0825C880` |
| UIPack | `0x0828FD20` |
| StoryPack | `0x0873D350` |
| MapsPack | `0x08B30FD0` |
| WorldMapPack | `0x082F9870` |
| EnemyObjectDefinitions | `0x08068720` |

الأساس `0x08000000`؛ لا توجد سوى جدول JP واحد في هذه الأدوات.

عناوين ثابتة أخرى ذات صلة:

| العنوان | الغرض |
|---|---|
| `0x08FD5440` | `AppConfig.ROMEndPointer` — نقطة الإلحاق الافتراضية (`AppConfig.cs:410`) |
| `0x0802E84A` | موقع تPATCH روتين رسم النص (VWF) |
| `0x0802E85C` | مؤشر الروتين البديل (Thumb) |
| `0x08037EC0` | جدول تبديل نص المؤثرات SFX |
| `0x08037F26` / `0x08037F38` | عناوين العودة لـ SFX |
| `0x0804E428` | روتين فك الضغط (`BytePairEncoder.cs:22`) |
| `0x0825135C` | جدول أوامر المشاهد (Cutscene) |

### محتويات الـ Packs ذات الصلة بالتعريب

**MenuPack** (`[KH]...\MenuPack_ArchiveFile.cs`, PF، 12 ملفاً):
- 3: BestiaryUI (نص في 11،12،13)
- 4: Bestiary (مضغوط BytePair — كل مدخل: `Name` idx2، `Description` idx4)
- 5: `TextCommands_File`
- 8: Tutorials (أرشيف نصوص idx6 مضغوط)
- 9: MamettHouse (`TextCommands_File` idx3 + أرشيف نصوص idx4)
- 10: MomettHouse (أرشيف نصوص idx4)
- 11: CutsceneViewer (نصوص idx4/5/6)

**UIPack** (`[KH]...\UIPack_ArchiveFile.cs`, 78 ملفاً 0–77):
- **15/16/17: Font_0 / Font_1 / Font_2**
- 19: CharacterNames (رسوم أسماء، ليس نصاً)
- **42 + 63–72: `TextCommands_File`**
- 76: CustomizationAndShopsUI — الملفات 7..31 كلها `TextCommands_File`
- 77: File_77 — الملف 14 `TextCommands_File`

**StoryPack** (`[KH]...\StoryPack_ArchiveFile.cs`, 20 ملفاً):
- 3,10,11,14: Cutscenes_0/1، WorldNamesCutscene، Cutscenes_2 (`Cutscene_File`)
- **4: Speakers** — رسوم أسماء المتحدثين (69 مدخلاً: `CommandArgument <= 0x44`)
- **5: TextBox** — نافذة النص (`Graphics_File`)
- **6: TextGraphics** — رسوم نصوص القصة (مضغوطة)
- 8: TextBoxPrompt

**ItemsPack** (`[KH]...\ItemsPack_Archive.cs`): 0–4 = Weapons/Armor/Accessories/Consumables/KeyItems؛ كل عنصر يحمل 3 حقول نص (`Item.cs:51-103`).

**GameplayPack** (`[KH]...\GameplayPack_ArchiveFile.cs`): 12 PauseMenu، 15 GameHUD، 21 ShopBackgrounds، **23 `TextCollection_File`**، 24 StartMenu، 35 LevelTitles، 43 LevelCharacterPortraits.

**MapsPack / WorldMapPack / EnemyAnimationsPack**: خرائط وبيانات خام — لا حوار فيها.

---

## 2. ترميز النص وأكواد التحكم

### 2.1 الوحدة الأساسية — `[KH]FILE\Text\TextCommand.cs:3-47`

النص سلسلة من **كلمات 16-bit موقّعة** (little-endian):

```csharp
public bool IsCommand => FontIndex < 0;
public short FontIndex { get; set; }
public CommandType Command => (CommandType)FontIndex;
public short CommandArgument { get; set; }   // يُقرأ فقط إذا HasArgument(Command)
```

- القيمة غير السالبة = فهرس جليف.
- القيمة السالبة = أمر تحكم.
- الأوامر ذات المعامل تستهلك كلمة إضافية: `Speaker`, `CMD_07`, `BlankSpace`, `Speed`, `CMD_0D`.

**لا توجد ملفات `.tbl` إطلاقاً** في الأدوات الأربعة. لا Shift-JIS ولا ترميز متعدد البايت: اللعبة تستهلك فهارس 16-bit خاماً في جدول الخط.

### 2.2 جدول الأوامر الكامل — `TextCommand.cs:28-46` + `BaseTextFileEditorViewModel.cs:22-36`

| Token | Enum | Hex | معامل | المعنى |
|---|---|---|---|---|
| `[END]` | End | `0xFFFF` | لا | نهاية النص (دائماً أخير) |
| `[CLEAR]` | Clear | `0xFFFE` | لا | يمسح النص المرسوم |
| `[LINEBREAK]` | Linebreak | `0xFFFD` | لا | `y += 0x10` وإعادة x للبداية |
| `[SPEAKER:X]` | Speaker | `0xFFFC` | نعم | رسم اسم المتحدث كـ spriteين، `x += 0x20+8` |
| `[CMD_05]` | CMD_05 | `0xFFFB` | لا | غير معروف |
| `[CMD_06]` | CMD_06 | `0xFFFA` | لا | غير معروف |
| `[CMD_07:X]` | CMD_07 | `0xFFF9` | نعم | غير معروف |
| `[BLANKSPACE:X]` | BlankSpace | `0xFFF8` | نعم | بكسلات من المعامل؛ 0 ⇒ الافتراضي `0x28` |
| `[PROMPT]` | Prompt | `0xFFF7` | لا | انتظار ضغط زر |
| `[PAUSE]` | Pause | `0xFFF6` | لا | غير معروف |
| `[CMD_0B]` | CMD_0B | `0xFFF5` | لا | "Add to speed?" |
| `[Speed:X]` | Speed | `0xFFF4` | نعم | إطارات لكل حرف |
| `[CMD_0D:X]` | CMD_0D | `0xFFF3` | نعم | غير معروف |
| `[CMD_0E]` | CMD_0E | `0xFFF2` | لا | "Reset speed?" |
| `[CMD_0F]` | CMD_0F | `0xFFF1` | لا | غير معروف |

### 2.3 التخزين وال إنهاء

- `[KH]FILE\Text\TextCommands.cs:9-15` — المصفوفة تنتهي بـ `[END]`، وتُحشى بـ zero إلى `Pre_MaxLength` (بالكلمات).
- `TextCommands_File.cs` — ملف مستقل بلا رأس طول، ينتهي بـ `[END]`.
- `TextCollection_File.cs` — جدول فتحات ثابت: magic `"HM"`، `Count`، `TextOffset`، `TextSize`؛ كل فتحة `TextSize/2` كلمة.
- **Items**: الاسم 9 كلمات لكل فئة؛ الوصف 17/18/20؛ وصف المتجر 24/26 (`Item.cs:54-98`).
- **Cutscenes**: إشارة مزدوجة — `TextOffsetOffset*4` → `int TextOffset*4` → النص (`CutsceneCommand.cs:108-115,559-567`).

### 2.4 جدول الخط في `Config.json`

`[PAT]App\AppConfig.cs:17-405` — 360 فهرساً معرَّفاً: `0x000–0x0EC` (237) و`0x100–0x17A` (123)؛ 24 فهرساً غير معرَّف (`0x0ED–0x0FF`، `0x17B–0x17F`). القيم مصفوفات سلاسل للأسماء البديلة (مثلاً `0x0A2–0x0AB` للأرقام بصيغتي fullwidth و ASCII). المقارنة الافتراضية `InvariantCultureIgnoreCase` (`AppConfig.cs:406`).

### 2.5 المحرر ↔ البايتات — `BaseTextFileEditorViewModel.cs`

- `[0xNNNN]` ⇒ حقن فهرس خام (190-199).
- `[NAME]` / `[NAME:ARG]` ⇒ `Enum.TryParse<CommandType>`؛ **المعامل يُقرأ كـ hex** (`Convert.ToInt16(argStr,16)`) (203-237).
- `[END]` يكسر الحلقة (239-240)؛ أحرف غير مطابقة تُرفض (281-286)؛ يُضاف `[END]` تلقائياً إن غاب (301-305).
- **ت قص صامت** إذا تجاوز `Pre_MaxLength`: `textCmds.RemoveRange(...)` (307-311). ← خطر مباشر على العربية الأطول.
- كل apply يستدعي `RelocateTextCommands()` (315).

---

## 3. الخط و VWF

### 3.1 الجليفات

- `UIPack.Font_0` (15)، `Font_1` (16)، `Font_2` (17).
- صيغة `"CT"` (`[KH]FILE\Graphics\Graphics_File.cs:5-61`): BPP 4 أو 8، باليتات بـ 16 لوناً (`RGBA5551Color`).
- البلاطة 8×8 (`GBAConstants.TileSize`)؛ الحرف يشغل **بلاطتين رأسيتين = 8×16 px**. الأدلة:
  - `BaseTextFileEditorViewModel.cs:534-542` (`tileIndexTop` / `tileIndexBottom`).
  - `VariableWidthFontPatch.cs:48` (قسمة الارتفاع على `TileHeight*2`).
  - `Font_0` يستخدم `usesDoubleHeight: true`، `Font_1` false (44-48).
- الخريطة: **فهرس الحرف = فهرس زوج البلاطات**؛ لا جدول charset منفصل في ROM.

### 3.2 VWF — `[PAT]Patch\VariableWidthFont\VariableWidthFontPatch.cs`

```
0x0802E84A : استبدال 8 بايت من روتين الرسم الأصلي
0x0802E85C : مؤشر Thumb للروتين الجديد
0x3FF      : أقصى فهرس بلاطة (1024 بلاطة ⇒ 512 حرفاً مزدوج الارتفاع)
```

الروتين الجديد يقرأ الكود 16-bit من مخزن النص، ويأخذ العرض من جدول العروض `widthTable[charCode]`، ثم `x += width` و`tileIndex += 2`.

- `UpdateArraySize` (43-67): طول الجدول = عدد جليفات `Font_0`؛ العرض 0 ⇒ الافتراضي 8.
- واجهة المستخدم: `Minimum=1 Maximum=8`، الافتراضي 8.
- **قيد حاسم:** VWF يعمل فقط للنص المرسوم بـ sprites (المشاهد). القوائم/HUD/العناصر تُرسم بـ tilemaps بعرض ثابت 8 بكسل — جدول العروض لا يؤثر عليها (README:45-48).

### 3.3 الميزانية والقيود

- السقف النظري 512 حرفاً؛ المستخدم حالياً حتى `0x17A` (378)؛ 24 فهرساً فارغاً ضمن النطاق + `0x17B–0x1FF` حر.
- العدد الفعلي محدود بأبعاد tilemap في `Font_0` (بيانات ROM، ليس ثابتاً في الكود).
- الفهارس السالبة `-1..-15` محجوزة للأوامر ⇒ فهارس الجليفات يجب أن تكون `0..0x7FFF`.
- لا حماية نطاق في روتين اللعبة عند فهرسة جدول العروض بالكود الخام.

---

## 4. الإلحاق والحقن

### 4.1 الذيل — `[PAT]Binary\PatchedFooter.cs`

```
Magic = "EDIT" | CurrentEditorVersion = 3
PatchData  : { ID(4), DataPointer, DataSize }
RelocatedStruct : { OriginalPointer, NewPointer, ParentArchivePointer, DataSize }
```

الـ footer يُكتب في نهاية الملف ويُرصد من آخر 4 بايتات ثم `footerOffset` عند `length-12` (`TryReadFromEnd`).

### 4.2 إعادة التوجيه — `RelocatedData.cs`

`Relocate()` (102-138) ينقل الكائن إلى `ROMEndPointer`، يُعيد ترميز الأرشيف المضغوط عند اللزوم، ويستدعي `UpdateDataReferences` (28-100) الذي يحدّث جداول إزاحات الأنماط الخمسة (Default، PF، TP، KW، WMAP). الملفات داخل أرشيف مضغوط تُنقل مع الأرشيف كاملاً.

### 4.3 الحفظ — `AppViewModel.cs:437-529`

1. نسخ الأصل إن كان الحفظ في مسار آخر.
2. **ت قص الملف إلى `ROMEndPointer` ثم فرض طول `0x2000000` (32MB)** — يمحو كل بيانات ملحقة سابقة (459-464).
3. الإزاحة `0xFD5440` = 16,602,176 بايت ⇒ ~16.95MB متبقية حتى 32MB.
4. تطبيق/إلغاء الباتشات، ثم نقل كل الملفات المعدَّلة، ثم كتابة الـ footer.

---

## 5. أدوات غير متوفرة / قيود

- **لا يوجد محمّل ترجمة إنجليزية** ولا تصدير/استيراد نص بصيغة JSON/XML. الباتش الإنجليزي BPS يُنتَج بالأداة ولا يُستهلك فيها. `Config.json` هو الملف JSON الوحيد (جدول الخط + الإعدادات).
- تحرير النص داخل التطبيق فقط؛ التصدير الثنائي `.bin` متاح (`NavigationItemViewModel.cs:159-236`)؛ سكربتات المشاهد للقراءة فقط.
- الباتشات الموجودة فقط: `VWF` و`ModifiedSFXText` (`AppViewModel.cs:337-342`). إضافة تشكيل/RTL عربي تتطلب أصناف `Patch` جديدة وتعديل كود.
- `Ray1Map` مجرد عارض مستويات/أشياء — لا منطق خط أو نص.
- الضغط **BytePairEncoder مخصص** (كتل 1024 بايت، 16 مستوى recursion — `[BS]Encoder\BytePairEncoder.cs:11-20`) وليس LZ77. الأرشيفات النصية المضغوطة: `MenuPack.Bestiary`، `MenuPack.Tutorials.File_6`، `StoryPack.TextGraphics`، `GameplayPack.LevelTitles`، `UIPack StartMenu`.

---

## 6. قيود عربية مُشتقَّة من التدقيق (تُغذّي ROADMAP_AR.md)

1. لا دعم RTL/تشكيل في أي طبقة؛ x يتزايد رأسياً → عربية ستظهر معكوسة/غير متصلة دون معالجة مسبقة أو باتش جديد.
2. ميزانية الجليفات: ~512 كحد أقصى نظري؛ الأشكال العربية + اللام-ألف قد تتجاوز tilemap الحالي ⇒ إعادة بناء `Font_0/1/2` عبر استيراد الصور (خلايا 8×16، 4bpp، 16 لوناً) + إعادة تعريف `Config.json`.
3. الفهارس يجب أن تكون shorts موجبة (السالبة محجوزة).
4. **الحقول ذات الحجم الثابت أصعب قيد:** أسماء العناصر 9 كلمات، الأوصاف 17/18/20، وصف المتجر 24/26؛ فتحات `TextCollection_File`؛ والمحرر يقصّ التجاوز صامتاً. العربية يجب أن تناسب **عدد الكلمات** لا عرض البكسل.
5. VWF ليس عالمياً — قوائم/HUD/عناصر بثبات 8 بكسل.
6. هندسة نافذة النص: **240×64 px**؛ `[LINEBREAK]` يزيد y بمقدار `0x10` ⇒ ~4 أسطر؛ `[SPEAKER:X]` يزيح `0x28` ويرسم 32×32 px ⇒ ~25 جليفاً في السطر مطروحاً منه إزاحة المتحدث.
7. أسماء المتحدثين **رسوم** (`StoryPack.Speakers`، 69 مدخلاً) — تحتاج إعادة رسم، لا تحرير نص.
8. الأرقام fullwidth `0x0A2–0x0AB` بمرادفات ASCII — لا أرقام عربية-هندية؛ الترقيم محدود بأشكال يابانية/fullwidth.
9. كل تعديل يلحق نسخة كاملة من الملف/الأرشيف المعدَّل ⇒ استهلاك ~16.95MB؛ لا تنظيف سوى إصلاح التكرار للإصدار <3.
10. إضافة باتش عربي = كود C# جديد في `Patch/` (لا نظام plugin).
