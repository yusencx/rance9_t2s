# -*- coding: utf-8 -*-
"""哩 场景上下文 + 候选替换字码位可用性 + 现有语气词频次."""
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

rep = io.open(WORK + r'\dbg_li_spk.txt', 'w', encoding='utf-8')
rep.write('=== 窗口 895..920 ===\n')
for j in range(895, 921):
    if j in D and D[j].strip():
        rep.write('  [%d] %s\n' % (j, D[j][:60].replace('\n', '@')))
rep.write('\n=== 窗口 45030..45090 (含 哩) ===\n')
for j in range(45030, 45091):
    if j in D and D[j].strip():
        rep.write('  [%d] %s\n' % (j, D[j][:60].replace('\n', '@')))

rep.write('\n=== 候选字 cp932 / slot ===\n')
for c in '哩呢啦哦呀吧嘛呗哟喔呐咯哇':
    try:
        enc = c.encode('cp932').hex()
    except Exception:
        enc = '无'
    rep.write('  %s cp932=%s slot=%s\n' % (c, enc, hex(slot[c]) if c in slot else None))

rep.write('\n=== 现有语气词频次(显示字) ===\n')
for c in '哩呢啦哦呀吧嘛呗哟喔呐咯':
    n = sum(v.count(c) for v in D.values())
    rep.write('  %s : %d\n' % (c, n))
rep.close()
print('ok')
