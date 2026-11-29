import sys, json
sys.path.insert(0, 'scripts')
from translate_ar import translate
for l in open('build/recon/bestiary_dump.jsonl', encoding='utf-8'):
    e = json.loads(l)
    a, ok = translate(e['text'])
    if not ok:
        print(repr(e['text'][:140]))
