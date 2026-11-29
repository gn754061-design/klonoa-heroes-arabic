import sys, json, collections
sys.path.insert(0, 'scripts')
from translate_ar import translate

es = [json.loads(l) for l in open('build/recon/text_dump.jsonl', encoding='utf-8')]
rem = [e for e in es if not translate(e['text'])[1]]
print('remaining', len(rem), collections.Counter(e['file'].split('[')[0] for e in rem))
c = collections.Counter(e['text'] for e in rem)
for t, n in c.most_common(30):
    print(n, '|', repr(t[:80]))
