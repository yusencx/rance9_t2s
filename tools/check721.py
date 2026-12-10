# -*- coding: utf-8 -*-
"""查[721]拜·罗德三字 + [1564/2201]喀拉 在不在proof finals里(即proof是否覆盖)."""
import io, json
rep = io.open(r'<PROJECT_ROOT>\work\dbg_721.txt', 'w', encoding='utf-8')
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        if r.get('id') in ('[721]', '[1564]', '[2201]', '[2259]', '[3078]'):
            rep.write('%s status=%s\n  src=%s\n  t2s=%s\n  llm=%s\n' % (
                r['id'], r['status'], r['src'], r['t2s'], r['llm']))
rep.close()
print('ok', flush=True)
