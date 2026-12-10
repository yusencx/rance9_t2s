# -*- coding: utf-8 -*-
"""核对残留: 阿(应全人名)/呜类剩12处/啊的分布."""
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

rep = io.open(r'<PROJECT_ROOT>\work\dbg_pfix_check.txt', 'w', encoding='utf-8')
bg = Counter()
for t in E.values():
    for m in re.finditer('阿', t):
        k = m.start()
        bg['阿' + (t[k + 1] if k + 1 < len(t) else '<EOL>')] += 1
rep.write('残留 阿X: %s\n\n' % dict(bg.most_common()))
n = 0
for idx in sorted(E):
    if '呜' in E[idx] and ('呒' in E[idx] or '呵呜' in E[idx] or '哦呜' in E[idx] or '呼呜' in E[idx]):
        rep.write('[%d] %s\n' % (idx, E[idx][:60]))
        n += 1
        if n >= 15:
            break
rep.write('\n--- 抽样 啊 句子 ---\n')
m2 = 0
for idx in sorted(E):
    if '啊' in E[idx]:
        rep.write('[%d] %s\n' % (idx, E[idx][:56]))
        m2 += 1
        if m2 >= 12:
            break
rep.close()
print('ok', flush=True)
