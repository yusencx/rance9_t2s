# -*- coding: utf-8 -*-
"""dump ain 中 '情報'/'リック'/'一覧' 的上下文 + NAME 段相关串."""
import io, struct, zlib, re

RUN = r'<PROJECT_ROOT>\run'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_btn2.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')

raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
msg1 = body.find(b'MSG1')
name = body.find(b'NAME')
w('MSG1@%d NAME@%d len=%d' % (msg1, name, len(body)))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


# MSG1 条目
cnt = struct.unpack_from('<I', body, msg1 + 4)[0]
p = msg1 + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
w('msg slots=%d' % len(slots))

for kw in ['情報', 'リック', 'キルティ', 'シャープ', '絞込み', '人物']:
    hits = []
    for i, (s, l) in enumerate(slots):
        try:
            t = dec(body[s:s + l]).decode('cp932')
        except Exception:
            continue
        if kw in t:
            hits.append((i, t))
    w('MSG1 "%s" 命中 %d 条' % (kw, len(hits)))
    for i, t in hits[:15]:
        w('   [%d] %s' % (i, t[:90]))

# NAME 段(NUL 分隔)
w('')
w('=== NAME 段含 情報/リック/一覧/キャラ ===')
nt = body[name:]
parts = nt.split(b'\x00')
w('NAME 条目=%d' % len(parts))
for x in parts:
    try:
        t = x.decode('cp932')
    except Exception:
        continue
    if any(k in t for k in ['情報', 'リック', '一覧', 'キャラ', '知識']):
        w('   %r' % t)

rep.close()
print('ok')
