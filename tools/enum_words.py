# -*- coding: utf-8 -*-
"""枚举部署态 ain 里 罢/喀/吧/卡 的全部词(反投影后的显示文本), 用于制定精确规则."""
import io, json, struct, zlib, re
from collections import Counter

RUN = r'<PROJECT_ROOT>\run'
WORK = r'<PROJECT_ROOT>\work'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {}
for ch, code in slot.items():
    code2char[struct.pack('>H', code).decode('cp932', 'replace')] = ch


def reproject(t):
    return ''.join(code2char.get(c, c) for c in t)


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
rep = io.open(WORK + r'\dbg_words.txt', 'w', encoding='utf-8')

# ---- MSG1 ----
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
texts = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    try:
        texts.append(reproject(dec(body[p:p + ln]).decode('cp932')))
    except Exception:
        texts.append('')
    p += ln

# ---- NAME 段 ----
n = body.find(b'NAME')
parts = body[n:].split(b'\x00')
names = []
for x in parts:
    try:
        names.append(reproject(x.decode('cp932')))
    except Exception:
        pass


def words_with(alltexts, ch, ctx=2):
    c = Counter()
    for t in alltexts:
        for mt in re.finditer(re.escape(ch), t):
            i = mt.start()
            c[t[max(0, i - ctx):i + ctx + 1]] += 1
    return c


rep.write('=== MSG1: 含 罢 的词 (前2后2) ===\n')
for k, v in words_with(texts, '罢').most_common(60):
    rep.write('  %-14s %d\n' % (k, v))
rep.write('\n=== MSG1: 含 喀 的词 ===\n')
for k, v in words_with(texts, '喀').most_common(80):
    rep.write('  %-14s %d\n' % (k, v))
rep.write('\n=== NAME: 含 罢/喀/吧/卡/情报 ===\n')
for t in names:
    if any(x in t for x in '罢喀吧卡情報'):
        rep.write('  %r\n' % t)

rep.close()
print('ok')
