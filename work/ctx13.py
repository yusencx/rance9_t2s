# -*- coding: utf-8 -*-
"""看这 13 个码位实际出现在什么句子里 —— 中文语境还是日文语境。"""
import struct, zlib, io, collections

R = r'<PROJECT_ROOT>'
TARGETS = {0x9550: '姫', 0x8C82: '撃', 0x95E0: '歩', 0x94D3: '晩', 0x8D95: '黒',
           0x9688: '毎', 0x93BF: '徳', 0x919D: '増', 0x8B43: '気', 0x94AD: '発',
           0x9250: '単', 0x984A: '労', 0x899E: '応'}

raw = open(R + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
sent = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    try:
        sent.append(dec(bytes(body[s:s + ln])).decode('cp932'))
    except Exception:
        pass

out = io.open(R + r'\work\dbg_13ctx.txt', 'w', encoding='utf-8')
for code, ch in sorted(TARGETS.items(), key=lambda x: -sum(1 for t in sent if x[1] in t)):
    b = bytes([code >> 8, code & 0xFF])
    hits = [t for t in sent if b in t.encode('cp932', errors='ignore') or ch in t]
    out.write('==== 0x%04X %s  命中 %d 条 ====\n' % (code, ch, len(hits)))
    for t in hits[:8]:
        try:
            j = t.index(ch)
        except ValueError:
            j = 0
        a = max(0, j - 14)
        out.write('   %s\n' % t[a:j + 16].replace('\n', '@'))
    out.write('\n')
out.close()
print('ok')
