# -*- coding: utf-8 -*-
"""决定性: 在解码后的 MSG1 / NAME 里搜知识页特征词."""
import io
import struct
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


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

rep = io.open(r'<PROJECT_ROOT>\work\dbg_know.txt', 'w', encoding='utf-8')
for tg in ['親衛隊', '小隊長', '性格', '野心', '劍士', '剣士', '目標', '最強', '王國', '充满', '充滿']:
    m = [(idx, t) for idx, t in ms1 if tg in t]
    n = [s for s in ns if tg in s]
    rep.write('%r : MSG1=%d NAME=%d\n' % (tg, len(m), len(n)))
    for idx, t in m[:3]:
        rep.write('    MSG1[%d] %s\n' % (idx, t[:70].replace('\n', '@')))
    for s in n[:3]:
        rep.write('    NAME %r\n' % s)
rep.close()
print('ok', flush=True)
