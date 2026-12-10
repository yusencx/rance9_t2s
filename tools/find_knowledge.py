# -*- coding: utf-8 -*-
"""定位 '豆知識' 页面文本来源: 在 MSG1 / NAME段 / 全文件 里搜 夏普/基尔蒂/喀拉之村/对罢."""
import io
import json
import os
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_find_knowledge.txt', 'w', encoding='utf-8')

targets = ['夏普', '基尔蒂', '基爾蒂', '喀拉之村', '喀拉', '对罢', '哩']

# MSG1
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
ms1 = []
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    ms1.append((idx, t))
rep.write('MSG1 entries=%d\n' % len(ms1))
for tg in targets:
    hits = [(idx, t) for idx, t in ms1 if tg in t]
    rep.write('\n=== MSG1 含 %r : %d ===\n' % (tg, len(hits)))
    for idx, t in hits[:6]:
        rep.write('  [%d] %s\n' % (idx, t[:80].replace('\n', '@')))

# NAME
name_off = body.find(b'NAME')
q = name_off + 4
ns = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            ns.append(body[q:e].decode('cp932'))
        except Exception:
            pass
    q = e + 1
for tg in targets:
    hits = [s for s in ns if tg in s]
    rep.write('\n=== NAME 含 %r : %d ===\n' % (tg, len(hits)))
    for s in hits[:8]:
        rep.write('  %r\n' % s)

# 全文件原始搜索
rep.write('\n=== 全文件原始字节搜索 ===\n')
RUN = r'<PROJECT_ROOT>\run'
for tg in ['夏普', '喀拉之村']:
    try:
        pat = tg.encode('cp932')
    except Exception:
        rep.write('-- %r 无cp932编码 --\n' % tg)
        continue
    rep.write('-- %r --\n' % tg)
    for f in sorted(os.listdir(RUN)):
        fp = os.path.join(RUN, f)
        if not os.path.isfile(fp):
            continue
        try:
            data = open(fp, 'rb').read()
        except Exception:
            continue
        c = data.count(pat)
        if c:
            rep.write('  %-24s %d\n' % (f, c))
rep.close()
print('ok', flush=True)
