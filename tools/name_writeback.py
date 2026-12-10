# -*- coding: utf-8 -*-
"""把 name_conv.json 的替换写入 run/Rance9.ain 的 NAME 段(等长, 原位).
输出 run/Rance9.ain.named"""
import io
import json
import struct
import zlib

AIN = r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2'
OUT = r'<PROJECT_ROOT>\run\Rance9.ain.named'
conv = json.load(io.open(r'<PROJECT_ROOT>\work\name_conv.json', encoding='utf-8'))

raw = open(AIN, 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
n = 0
for e in conv:
    off = e['off']
    old = bytes.fromhex(e['oldb'])
    new = bytes.fromhex(e['newb'])
    assert len(old) == len(new), e
    assert bytes(body[off:off + len(old)]) == old, 'mismatch @%d %r' % (off, e['old'])
    body[off:off + len(new)] = new
    n += 1

comp = zlib.compress(bytes(body), 9)
newf = bytearray(raw[:16])
newf[8:12] = struct.pack('<I', len(bytes(body)))
newf += comp
newf[12:16] = struct.pack('<I', len(bytes(newf)) - 16)
io.open(OUT, 'wb').write(bytes(newf))
print('applied %d replacements, out=%s size=%d' % (n, OUT, len(newf)), flush=True)
