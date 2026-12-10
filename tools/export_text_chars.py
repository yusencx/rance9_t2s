# -*- coding: utf-8 -*-
"""导出部署文本(ain)里出现的所有非ASCII字符 -> work/text_chars.json.
用于全量normalize: 文本里每个字都必须有自己的已画槽."""
import io, json, struct, zlib
AIN = r'<PROJECT_ROOT>\run\Rance9.ain'
OUT = r'<PROJECT_ROOT>\work\text_chars.json'
raw = open(AIN, 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
chars = set()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 4000:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    for c in t:
        if ord(c) >= 0x80:
            chars.add(c)
json.dump(sorted(chars), io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print('text_chars=%d -> %s' % (len(chars), OUT), flush=True)
