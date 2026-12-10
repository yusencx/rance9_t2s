# -*- coding: utf-8 -*-
"""呜类语气词例子 + 哩分布 + 阿X全量bigram统计(定保护名单)."""
import io, json, struct, zlib, re
from collections import Counter
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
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
    E[idx] = ''.join(inv.get(c, c) for c in t)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_wu.txt', 'w', encoding='utf-8')
for w in ['呵呜', '呼呜', '哦呜', '呜呒']:
    rep.write('=== %s ===\n' % w)
    n = 0
    for idx in sorted(E):
        if w in E[idx]:
            rep.write('  [%d] %s\n' % (idx, E[idx][:50]))
            n += 1
            if n >= 6:
                break

rep.write('\n=== 哩 idx 分布 ===\n')
li = [idx for idx in sorted(E) if '哩' in E[idx]]
rep.write('count=%d min=%d max=%d\n' % (len(li), min(li), max(li)))
# 分桶
buckets = Counter((idx // 5000) * 5000 for idx in li)
rep.write('buckets=%s\n' % dict(sorted(buckets.items())))

rep.write('\n=== 阿X bigram 全量计数(仅汉字X) ===\n')
bg = Counter()
for idx in sorted(E):
    t = E[idx]
    for m in re.finditer('阿', t):
        k = m.start()
        if k + 1 < len(t) and '\u4e00' <= t[k + 1] <= '\u9fff':
            bg['阿' + t[k + 1]] += 1
for k, c in bg.most_common():
    rep.write('%s : %d\n' % (k, c))
rep.close()
print('done', flush=True)
