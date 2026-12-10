# -*- coding: utf-8 -*-
"""列出 run/ain NAME 段里剩余含'出撃'的串, 确认均为日文/资源(不改)."""
import io
import struct
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
name_off = body.find(b'NAME')
q = name_off + 4
rep = io.open(r'<PROJECT_ROOT>\work\dbg_geki_left.txt', 'w', encoding='utf-8')
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            s = body[q:e].decode('cp932')
        except Exception:
            s = ''
        if '出撃' in s or '攻撃' in s:
            kana = any('\u3040' <= c <= '\u30fa' for c in s)
            path = any(c in s for c in '\\/＿_%')
            rep.write('%s %r\n' % ('[日文]' if kana else ('[路径]' if path else '[!!纯中文]'), s))
    q = e + 1
rep.close()
print('ok', flush=True)
