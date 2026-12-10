# -*- coding: utf-8 -*-
import io
import json
p = r'<PROJECT_ROOT>\work\proof_full_v5.jsonl'
n = 0
keys = []
rep = io.open(r'<PROJECT_ROOT>\work\dbg_pipeline.txt', 'w', encoding='utf-8')
first = None
for ln in io.open(p, encoding='utf-8'):
    b = json.loads(ln)
    n += 1
    keys.append(b.get('key'))
    if first is None:
        first = b
rep.write('batches=%d\n' % n)
rep.write('keys first5=%s\n' % keys[:5])
rep.write('keys last5=%s\n' % keys[-5:])
rep.write('batch keys sample=%s\n' % sorted(set(keys))[:10])
r0 = first['rows'][0]
rep.write('row fields=%s\n' % list(r0.keys()))
rep.write('row0=%s\n' % json.dumps(r0, ensure_ascii=False)[:400])
rep.close()
print('batches=%d' % n, flush=True)
