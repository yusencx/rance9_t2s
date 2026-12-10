# -*- coding: utf-8 -*-
"""为每个 '阿X' 组合取例子, 判断是语气词还是人名; 并定位 哩 的说话人."""
import io, json, struct, zlib, re
from collections import defaultdict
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

rep = io.open(r'<PROJECT_ROOT>\work\dbg_aparticles.txt', 'w', encoding='utf-8')
ex = defaultdict(list)
for idx in sorted(E):
    t = E[idx]
    for m in re.finditer('阿', t):
        k = m.start()
        if k + 1 < len(t):
            nxt = t[k + 1]
            if nxt == '阿' or nxt in '，。！？…ー―～」・':
                key = '<punct/rep>'
            else:
                key = nxt
            if len(ex[key]) < 3:
                ex[key].append((idx, t[:52]))
rep.write('=== 阿X 例子 ===\n')
for key in sorted(ex, key=lambda k: -len(ex[k])):
    rep.write('--- X=%s ---\n' % key)
    for idx, t in ex[key]:
        rep.write('  [%d] %s\n' % (idx, t))

rep.write('\n=== 哩 说话人(向前找最近【】) ===\n')
n = 0
for idx in sorted(E):
    if '哩' not in E[idx]:
        continue
    spk = '?'
    for j in range(idx - 1, max(-1, idx - 25), -1):
        if j in E and E[j].startswith('【') and E[j].endswith('】'):
            spk = E[j]
            break
    rep.write('[%d] speaker=%s | %s\n' % (idx, spk, E[idx][:50]))
    n += 1
    if n >= 25:
        break
rep.close()
print('done', flush=True)
