# -*- coding: utf-8 -*-
"""高频异体字上下文取样 + 生成最终重绘目标表。"""
import io
import json
import struct
import zlib

R = r'<PROJECT_ROOT>'
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
raw = open(R + r'\release\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def render(d):
    out = []
    j = 0
    while j < len(d):
        b = d[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < len(d):
            code = (b << 8) | d[j + 1]; j += 2
            if code in sinv:
                out.append(sinv[code])
            else:
                try:
                    c = bytes([b, d[j - 1]]).decode('cp932')
                    out.append(cm.get(c, c))
                except Exception:
                    out.append('?')
        else:
            j += 1
            out.append(chr(b) if 32 <= b < 127 else '')
    return ''.join(out)


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
WANT = [0x9A63, 0x98F7, 0x966A, 0x93DB, 0x97EA, 0x8D9E, 0x9E53]
hits = {c: [] for c in WANT}
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    d = dec(bytes(body[s:s + ln]))
    for c in WANT:
        if len(hits[c]) < 5 and bytes([c >> 8, c & 0xFF]) in d:
            hits[c].append(render(d))

o = io.open(R + r'\work\dbg_variant_ctx.txt', 'w', encoding='utf-8')
for c in WANT:
    o.write('--- 0x%04X ---\n' % c)
    for t in hits[c]:
        o.write('  %s\n' % t[:60])
o.close()
print('ctx done')
