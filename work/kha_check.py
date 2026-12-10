# -*- coding: utf-8 -*-
"""kha_check.py —— 列出 .ex 显示文本里所有含"喀"的串, 看是否有 README 修正表未覆盖的."""
import io, json

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_kha.txt', 'w', encoding='utf-8')
cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))
plain = open(W + r'\Rance9.ex.dec', 'rb').read()

q = 0
n = len(plain)
seen = []
while q < n:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = n
    if e > q:
        try:
            s = ''.join(cmap.get(c, c) for c in plain[q:e].decode('cp932'))
        except Exception:
            s = None
        if s and '喀' in s:
            seen.append((q, s))
    q = e + 1

rep.write('含"喀"的串 %d 个\n\n' % len(seen))
combo = {}
for off, s in seen:
    i = 0
    while True:
        i = s.find('喀', i)
        if i < 0:
            break
        combo[s[i:i + 2]] = combo.get(s[i:i + 2], 0) + 1
        i += 1
    rep.write('@0x%X  %s\n' % (off, s[:75]))
rep.write('\n=== "喀X" 组合统计 ===\n')
for k, v in sorted(combo.items(), key=lambda x: -x[1]):
    rep.write('  %s  x%d\n' % (k, v))
rep.close()
print('done  n=%d' % len(seen))
