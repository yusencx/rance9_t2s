# -*- coding: utf-8 -*-
"""截图人名句定位: 汉蒂/弗里克 在msg1_plain与ain.surgeon里的原文, 看proof是否覆盖."""
import io, json, ast
rep = io.open(r'<PROJECT_ROOT>\work\dbg_screenshot_names.txt', 'w', encoding='utf-8')
cands = []
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    try:
        t = ast.literal_eval(ms[1].strip())
    except Exception:
        continue
    if '弗里克' in t or '漢蒂' in t or '弗裏克' in t or '汉蒂' in t:
        cands.append((ms[0], t))
rep.write('cands=%d\n' % len(cands))
for idx, t in cands[:15]:
    rep.write('%s %s\n' % (idx, t))
# proof覆盖?
cov = set()
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        cov.add(r['id'])
rep.write('---coverage---\n')
for idx, t in cands[:15]:
    rep.write('%s in_proof=%s\n' % (idx, idx in cov))
rep.close()
print('cands=%d' % len(cands), flush=True)
