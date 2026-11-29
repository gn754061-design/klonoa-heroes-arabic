import sys, json
sys.path.insert(0, 'scripts')
from translate_ar import translate
es = [json.loads(l) for l in open('build/recon/text_dump.jsonl', encoding='utf-8')]
rem = [e for e in es if not translate(e['text'])[1] and 'StoryPack' not in e['file']]
seen = set()
n = 0
for e in rem:
    t = e['text']
    if t in seen: continue
    seen.add(t); n += 1
    if n > 120: break
    print(repr(t[:70]))
