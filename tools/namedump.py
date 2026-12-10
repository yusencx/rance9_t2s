# -*- coding: utf-8 -*-
"""解析 ain 的 NAME 段: dump 利克/基爾蒂 命中点上下文, 判断字符串结构."""
import io
import struct
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_namedump.txt', 'w', encoding='utf-8')

name_off = body.find(b'NAME')
rep.write('NAME@%d (%#x)\n' % (name_off, name_off))
rep.write('NAME header: %s\n' % body[name_off:name_off + 32].hex())
# NAME 之后的内容 前 256 字节
rep.write('NAME body head(hex)=%s\n' % body[name_off:name_off + 256].hex())
rep.write('NAME body head(sjis)=%r\n' % body[name_off:name_off + 256].decode('cp932', errors='replace'))

# 已知命中点上下文
for off in [11078755, 11078770, 11087109]:
    seg = body[off - 40:off + 60]
    rep.write('\n=== @%d ===\n' % off)
    rep.write('sjis=%r\n' % seg.decode('cp932', errors='replace'))
    rep.write('hex =%s\n' % seg.hex())
    # 前面找可读串边界
    s = off
    while s > 0 and body[s - 1] >= 0x80 or (0x20 <= body[s - 1] < 0x7f):
        s -= 1
        if off - s > 60:
            break
    rep.write('backtrack=%d\n' % s)

# 搜 NAME 段里所有 4-12 字节的可读 SJIS 串(含CJK), 看是否成表
rep.write('\n=== NAME段里的 CJK 串(抽样) ===\n')
import re
start = name_off
seg = body[start:]
pos = 0
found = []
while pos < len(seg) - 2:
    if 0x81 <= seg[pos] <= 0x9f or 0xe0 <= seg[pos] <= 0xfc:
        # 尝试读一段
        j = pos
        buf = bytearray()
        while j < len(seg) - 1:
            b1 = seg[j]
            if 0x81 <= b1 <= 0x9f or 0xe0 <= b1 <= 0xfc:
                b2 = seg[j + 1]
                if (0x40 <= b2 <= 0x7e) or (0x80 <= b2 <= 0xfc):
                    buf += bytes([b1, b2])
                    j += 2
                    continue
            break
        if len(buf) >= 4:
            try:
                txt = buf.decode('cp932')
            except Exception:
                txt = ''
            if txt and any('\u4e00' <= c <= '\u9fff' for c in txt):
                found.append((start + pos, txt))
                pos = j
                continue
    pos += 1
rep.write('CJK串数=%d\n' % len(found))
for off, txt in found[:60]:
    rep.write('  @%d %r\n' % (off, txt))
rep.close()
print('NAME段CJK串=%d' % len(found), flush=True)
