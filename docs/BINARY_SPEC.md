# Klonoa Heroes — مواصفات ثنائية دقيقة (من الكود المصدري)

كل الحقول little-endian؛ المؤشرات 32-bit ومخزَّنة كإزاحة Relative إلى anchor.
`fileOffset = gbaPointer - 0x08000000` (ROM 16MB؛ البناء الموسَّع 32MB).

## 1. الأرشيفات (`OffsetTable.cs:31-95`)

| النوع | التخطيط |
|---|---|
| **Default** (UIPack، ItemsPack، StoryPack) | `i32 FilesCount` ثم `FilesCount × u32 offsets`؛ الإزاحة relative إلى بداية الأرشيف؛ صفر ⇒ ملف فارغ |
| **KH_PF** (MenuPack) | `"Pf"` (2) + `i16 FilesCount` (2) + `i32[N] sizes` + `i32[N] offsets` relative إلى `archive+4+8N` |
| **KH_TP** (GameplayPack، EnemyAnimationsPack، UIPack[76]/[77]) | `"TP\0\0"` (4) + `i32 FilesCount` + `u32 offsetsPointer` (=16) + `i32 OffsetTableLength` + `u32[N] offsets` relative إلى بداية الأرشيف |
| **KH_KW** (MapsPack) | `"KW\0\0"` + count + offsetsPointer + length + sharedDataPointer + 44 zero + 16-byte entries |
| **KH_WMAP** (WorldMapPack) | 16-byte entries حتى `FileLength == 0` |

**أحجام الملفات:** PF من جدول `sizes`؛ WMAP من `FileLength`؛ Default/TP = الفرق إلى المؤشر التالي حسب الترتيب العنواني (آخر ملف يحتاج `Pre_FileSize`). الملفات داخل الأرشيف محاذية إلى 4 بايت. البيانات المضغوطة BytePair (ليس LZ77) ويُحفظ حجمها *بعد* فك الضغط في `Pre_FileSize`.

## 2. النص (`TextCommand.cs:3-48`، `TextCommands.cs:3-16`)

- كل وحدة `i16`؛ موجب ⇒ فهرس جليف؛ سالب ⇒ أمر.
- الأوامر `-1..-15`؛ ذات المعامل: `Speaker(-4)`، `CMD_07(-7)`، `BlankSpace(-8)`، `Speed(-12)`، `CMD_0D(-13)` — كلمة ثانية.
- المصفوفة تنتهي بـ `End = -1` (`FF FF`) وتُحشى بأصفار إلى `Pre_MaxLength` كلمة إن وُجد.
- `TextCommands_File`: بلا رأس ولا حشو (ينتهي عند END فقط).
- `TextCollection_File` ("HM"): magic 4، `i16 Count`@4، `i16 TextOffset`@6، `i16 TextSize`@0x0E، 16 بايت حشو@0x10، ثم `Count` فتحات عند `file+TextOffset` بعرض `TextSize` بايت لكل فتحة (`Pre_MaxLength = TextSize/2`).
- المحرر يحول المعامل كـ **hex** ويقصّ صامتاً عند التجاوز (`RemoveRange`).

## 3. العناصر (`Item.cs:40-104`)

بادئة 8 بايت: `Type[2]`, `b2`, `b3`, `b4`, `pad`, `u16`. حقول نصية ثابتة بالكلمات:

| الفئة | الاسم | الوصف | وصف المتجر | حجم السجل |
|---|---|---|---|---|
| W | 9 | 17 | 26 | 120 |
| D | 9 | 17 | 26 | 120 |
| A | 9 | 17 | 24 | 128 |
| I | 9 | 18 | 24 | 116 |
| E | 9 | 20 | 24 | 116 |

إزاحات الحقول للعناصر (من بداية السجل):
- W/D: Name@8، Desc@30، Shop@68
- A: Name@8، Desc@44، Shop@80
- I: Name@8، Desc@32، Shop@68
- E: Name@8، Desc@28، Shop@68

## 4. المشاهد (`CutsceneCommand.cs`)

- رأس الأمر: `b SecondaryType`، `b PrimaryType`، `Type = Primary*100+Secondary`.
- `SetText` (`0A 00`): `i16 TextOffsetOffset`@2؛ كلمة `i32 TextOffset` عند `cmd+off*4`؛ النص عند `cmd+(off+TextOffset)*4` (عادة `TextOffset=1`).
- `SetTextMulti` (`18 03`): `i16 TextOffsetOffset`@2، `i16 DefaultTextIndex`@4، `i16 padding`@6؛ عند العنوان المحسوب أرشيف Default من النصوص.
- كل أمر يُحشى بـ `i16` إلى حد 4 بايت (`Arg_Padding` محفوظ).
- إعادة التجميع تضع النص بعد آخر أمر بمحاذاة 4 بايت وتحدّث `TextOffsetOffset`.

## 5. الخطوط (`Graphics_File.cs:26-60`)

رأس `CT` 0x20 بايت: magic(2)، width u16@2، height u16@4، BPP u8@6، palettes u8@7، PaletteOffset u32@8، TileSetWidth u16@0xC، TileSetHeight u16@0xE، TileSetLength u32@0x10، TileSetOffset u32@0x14، TileMapLength u32@0x18، TileMapOffset u32@0x1C.
- باليتة `PalettesCount × 16` مدخلات RGB5551 (16-bit).
- بلاطة 4bpp = 32 بايت؛ nibble منخفض للعمود الزوجي.
- جليف = بلاطتان رأسيتان؛ `fontWidth = TileMapWidth/8`؛ `tileTop = row*width+col`، `tileBottom = (row+1)*width+col`.
- `Font_0` في UIPack[15]: 256×192، 4bpp، 5 باليتات، 768 بلاطة ⇒ **384 جليفاً**.

## 6. باتش VWF (`VariableWidthFontPatch.cs`)

```
0x0802E84A : 04 48 38 F0 C4 FC 00 00        (استبدال 8 بايت)
0x0802E85C : u32 (newFunctionAddr | 1)
newFunction: 00B5 40B4 0449 2688 895D 6D18 0221 8A44 0248 40BC 00BD
then align4, u32 widthTablePtr (= current+12), u32 0x3FF, i32 length, byte[length]
```
الروتين يقرأ الكود من مخزن النص ويستخدم `widths[code]؛ الافتراضي 8`؛حد البلاطة `0x3FF`.

## 7. الذيل (`PatchedFooter.cs`)

Magic `"EDIT"`، الإصدار 3؛ سجلات `PatchData` و`RelocatedStruct`؛ يُكتشف من آخر 4 بايت + `footerOffset` عند `length-12`. الحفظ يقصّ إلى `ROMEndPointer=0x08FD5440` ثم يفرض `0x2000000`.
