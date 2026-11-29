import sys, json
sys.path.insert(0, 'scripts')
from translate_ar import translate
es = [json.loads(l) for l in open('build/recon/text_dump.jsonl', encoding='utf-8')]
for e in es:
    if not translate(e['text'])[1] and 'StoryPack' in e['file']:
        print(repr(e['text'][:100]))
