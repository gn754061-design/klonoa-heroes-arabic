import json, sys
sys.stdout.reconfigure(encoding='utf-8')
r = json.load(open('build/translation_report.json', encoding='utf-8'))
e = {json.loads(l)['file']: json.loads(l) for l in open('build/recon/text_dump.jsonl', encoding='utf-8')}
seen = set()
for o in r['overflow']:
    t = e[o['file']]['text']
    if t in seen: continue
    seen.add(t)
    print(o['need'], '->', o['cap'], '|', repr(t[:70]))
