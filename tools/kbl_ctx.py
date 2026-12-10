# -*- coding: utf-8 -*-
"""上下文: 给若干 哩/罢 命中行, 打印前后各2条; 并统计 喀 的所有词."""
import io, json, struct, zlib
from collections import Counter

WORK = r'<PROJECT_ROOT>\work'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {c: ch for ch, c in slot.items()}


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
D = {}
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    o = []
    for c in t:
        try:
            cd = struct.unpack('>H', c.encode('cp932'))[0]
        except Exception:
            cd = None
        o.append(code2char.get(cd, c) if cd is not None else c)
    D[idx] = ''.join(o)

rep = io.open(WORK + r'\dbg_kbl_ctx.txt', 'w', encoding='utf-8')
li = [k for k in sorted(D) if '哩' in D[k]]
rep.write('哩行数=%d\n\n=== 前若干处的上下文 ===\n' % len(li))
for k in li[:8] + li[400:404] + li[1200:1204]:
    rep.write('--- idx %d ---\n' % k)
    for j in range(k - 3, k + 2):
        if j in D and D[j].strip():
            rep.write('  %s[%d] %s\n' % ('>>' if j == k else '  ', j, D[j][:58].replace('\n', '@')))
    rep.write('\n')

# 喀 的所有词
rep.write('\n=== 喀 的所有二字词/三元组 ===\n')
w2 = Counter(); w3 = Counter()
for k in sorted(D):
    t = D[k]
    for j, c in enumerate(t):
        if c == '喀':
            w2[t[j:j + 2]] += 1
            w3[t[j:j + 3]] += 1
rep.write('2字:\n')
for k, c in w2.most_common(40):
    rep.write('  %s : %d\n' % (k, c))
rep.write('3字(前20):\n')
for k, c in w3.most_common(20):
    rep.write('  %s : %d\n' % (k, c))
rep.close()
print('ok')
