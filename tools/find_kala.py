# -*- coding: utf-8 -*-
import io, ast
n = 0
hits = []
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    try:
        t = ast.literal_eval(ms[1].strip())
    except Exception:
        continue
    if '喀拉' in t:
        hits.append((ms[0], t[:50]))
        n += 1
rep = io.open(r'<PROJECT_ROOT>\work\dbg_kala.txt', 'w', encoding='utf-8')
rep.write('total=%d\n' % n)
for idx, t in hits[:10]:
    rep.write('%s %s\n' % (idx, t))
rep.close()
print('total', n)
