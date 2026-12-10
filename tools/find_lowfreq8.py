# -*- coding: utf-8 -*-
"""8条低频LLM修改定位: 在proof_full_v5.jsonl里找含这些差异字位的行, 输出原句/final."""
import io, json
targets = ['祢們都得', '仲介人', '被偶査明', '那麼想被殺', '其它男人', '那怕',
           '本大爺的忍者', '所做所為', '先端部分', '先端壓迫', '当在了面前', '不情愿']
rep = io.open(r'<PROJECT_ROOT>\work\dbg_lowfreq8.txt', 'w', encoding='utf-8')
n = 0
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    ln = ln.strip()
    if not ln:
        continue
    try:
        batch = json.loads(ln)
    except Exception:
        continue
    for r in batch.get('rows', []):
        src = r.get('src', '')
        for t in targets:
            if t in src:
                n += 1
                rep.write('[%s] status=%s\n  src=%s\n  t2s=%s\n  llm=%s\n' % (
                    r.get('id'), r.get('status'), src, r.get('t2s'), r.get('llm')))
                break
rep.write('hits=%d\n' % n)
rep.close()
print('hits=%d' % n, flush=True)
