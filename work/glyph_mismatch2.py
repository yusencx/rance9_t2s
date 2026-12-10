# -*- coding: utf-8 -*-
"""找出所有「文本想显示 A，但字库画的是 B」的**非替位槽**码位 —— 撃 那一类。"""
import struct, zlib, json, io, collections, opencc

R = r'<PROJECT_ROOT>'
cc = opencc.OpenCC('t2s')
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))

raw = open(R + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
codes = collections.Counter()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    d = dec(bytes(body[s:s + ln]))
    j = 0; n = len(d)
    while j < n:
        b = d[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < n:
            codes[(b << 8) | d[j + 1]] += 1; j += 2
        else:
            j += 1


def is_han(c):
    cp = ord(c)
    return (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF) or (0xF900 <= cp <= 0xFAFF)


bad = []
for code, n in codes.items():
    if code in sinv:          # 替位槽，脚本另行无条件绘制
        continue
    b = bytes([code >> 8, code & 0xFF])
    try:
        src = b.decode('cp932')
    except Exception:
        continue
    if not is_han(src):
        continue
    disp = cm.get(src, src)     # 文本层想显示的
    tgt = cc.convert(src)       # 脚本实际画的（OpenCC t2s）
    if tgt != src:
        continue                # OpenCC 转过 = 已换皮，正常
    if disp == src:
        continue                # 文本也没要求改，正常
    bad.append((n, code, src, disp))
bad.sort(reverse=True)

out = io.open(R + r'\work\dbg_glyphmismatch2.txt', 'w', encoding='utf-8')
out.write('非替位槽中「字库所画 != 文本想显示」的码位，共 %d 个，总出现 %d 次\n\n' %
          (len(bad), sum(x[0] for x in bad)))
out.write('%-7s %-8s %-5s %-5s %-5s\n' % ('次数', '码位', '源字形', '应显示', 't2s结果'))
for n, code, src, disp in bad:
    out.write('%-7d 0x%04X   %-5s %-5s %-5s\n' % (n, code, src, disp, cc.convert(src)))
out.close()
print('bad=%d total=%d' % (len(bad), sum(x[0] for x in bad)))
