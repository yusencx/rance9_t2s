# -*- coding: utf-8 -*-
"""proof覆盖面分析: proof 26620句 vs 全179253条, 未覆盖的152633条是什么构成."""
import io, json, ast
cov = set()
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        cov.add(r['id'])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_coverage.txt', 'w', encoding='utf-8')
rep.write('covered=%d\n' % len(cov))
# 未覆盖条目采样: 有CJK的
n_nocjk = 0
samples = []
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    idx = ms[0]
    if idx in cov:
        continue
    try:
        t = ast.literal_eval(ms[1].strip())
    except Exception:
        continue
    import re
    if not re.search(r'[\u4e00-\u9fff]', t):
        n_nocjk += 1
        continue
    if len(samples) < 20:
        samples.append((idx, t))
rep.write('uncovered_nocjk=%d\n' % n_nocjk)
for idx, t in samples:
    rep.write('%s %s\n' % (idx, t))
rep.close()
print('covered=%d nocjk=%d' % (len(cov), n_nocjk), flush=True)
