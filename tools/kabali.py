# -*- coding: utf-8 -*-
"""扫描解码后 MSG1: (A)含'喀'的词; (B)'罢'的上下文; (C)'哩'的说话人分布."""
import io
import re
import struct
import zlib
from collections import Counter

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
E = {}
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    E[idx] = t

rep = io.open(r'<PROJECT_ROOT>\work\dbg_ka_ba_li.txt', 'w', encoding='utf-8')

# A) 含 喀 的词
w = Counter()
for t in E.values():
    for m in re.finditer('喀', t):
        k = m.start()
        w[t[k:k + 2]] += 1
rep.write('=== 含"喀"的词 (共%d种) ===\n' % len(w))
for k, c in w.most_common():
    rep.write('  %s : %d\n' % (k, c))
rep.write('\n样例:\n')
n = 0
for idx in sorted(E):
    if '喀' in E[idx]:
        rep.write('  [%d] %s\n' % (idx, E[idx][:60].replace('\n', '@')))
        n += 1
        if n >= 15:
            break

# B) 罢 上下文
rep.write('\n=== "罢" 上下文 ===\n')
wc = Counter()
for t in E.values():
    for m in re.finditer('罢', t):
        k = m.start()
        wc[t[max(0, k - 2):k + 2]] += 1
for k, c in wc.most_common(30):
    rep.write('  %r : %d\n' % (k, c))
n = 0
for idx in sorted(E):
    if '罢' in E[idx]:
        rep.write('  [%d] %s\n' % (idx, E[idx][:60].replace('\n', '@')))
        n += 1
        if n >= 15:
            break

# C) 哩 说话人
rep.write('\n=== "哩" 说话人分布 ===\n')
spk = Counter()
for idx in sorted(E):
    if '哩' not in E[idx]:
        continue
    s = '?'
    for j in range(idx - 1, max(-1, idx - 40), -1):
        if j in E and E[j].startswith('【') and E[j].endswith('】'):
            s = E[j]
            break
    spk[s] += 1
for k, c in spk.most_common(30):
    rep.write('  %-18s %d\n' % (k, c))
rep.close()
print('ok', flush=True)
