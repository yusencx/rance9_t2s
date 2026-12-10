# -*- coding: utf-8 -*-
"""check_names.py —— 人名对齐现状盘点: ain 与 ex 中旧译名/新译名的出现情况."""
import io, json, zlib, os

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_names.txt', 'w', encoding='utf-8')

ex = open(W + r'\Rance9.ex.dec', 'rb').read()
ain = open(PROJ + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(ain[16:])

PAIRS = [
    ('利克', '里克'),
    ('基爾蒂', '基露蒂'),
    ('基尔蒂', '基露蒂'),
    ('爾', '露'),
]


def cnt(blob, s):
    try:
        b = s.encode('cp932')
    except Exception:
        return -1
    n = 0
    q = 0
    while True:
        i = blob.find(b, q)
        if i < 0:
            break
        n += 1
        q = i + 1
    return n


rep.write('%-10s %-10s %8s %10s %10s\n' % ('旧', '新', 'ex', 'ain(body)', 'ain/NAME'))
nv = body.find(b'NAME')
for a, b in PAIRS:
    rep.write('%-10s %-10s %8d %10d %10d\n' % (
        a, b, cnt(ex, a), cnt(body, a), cnt(body[nv:], a)))

# 人名表
rep.write('\n=== work 下的人名/词典文件 ===\n')
for f in sorted(os.listdir(W)):
    if 'dict' in f.lower() or 'name' in f.lower() or 'role' in f.lower():
        rep.write('  %s\n' % f)

for cand in ('dict_expand2.json', 'role_names.json'):
    p = W + '\\' + cand
    if os.path.exists(p):
        d = json.load(io.open(p, encoding='utf-8'))
        rep.write('\n--- %s (type=%s, keys=%s) ---\n' % (
            cand, type(d).__name__, list(d)[:8] if isinstance(d, dict) else len(d)))
        txt = json.dumps(d, ensure_ascii=False)
        for kw in ('基爾', '基露', '利克', '里克', '基尔'):
            rep.write('  含 "%s": %s\n' % (kw, kw in txt))
rep.close()
print('done')
