import sys
sys.path.insert(0, 'scripts')
from translate_ar import translate, SHORT
import arabic_render
for t in ['かやくのす[0x0040]て[END]', 'かやくのす[0x0040]て２[END]']:
    a, ch = translate(t)
    print(repr(t), '->', repr(a), ch, 'inSHORT', t in SHORT)
    print('words', arabic_render.encode(a, strict=False))
