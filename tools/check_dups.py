# -*- coding: utf-8 -*-
"""数proof id重复 + 看[721]两次出现是否同batch/同内容."""
import io, json
from collections import Counter
c = Counter()
dups = {}
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    batch = json.loads(ln)
    for r in batch.get('rows', []):
        c[r['id']] += 1
        dups.setdefault(r['id'], []).append((batch.get('key'), r.get('status'), r.get('llm')))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_dups.txt', 'w', encoding='utf-8')
rep.write('total_ids=%d dup_ids=%d\n' % (len(c), sum(1 for v in c.values() if v > 1)))
for k, v in sorted(c.items(), key=lambda x: -x[1])[:10]:
    rep.write('%s x%d\n' % (k, v))
    for bkey, st, llm in dups[k][:4]:
        rep.write('  batch=%s status=%s llm=%s\n' % (bkey, st, llm))
rep.close()
print('total=%d dups=%d' % (len(c), sum(1 for v in c.values() if v > 1)), flush=True)
