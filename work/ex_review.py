# -*- coding: utf-8 -*-
"""ex_review.py —— 27 个繁体残留字在 ex / ain 中的上下文, 供逐条判定."""
import io, struct, zlib, sys
from opencc import OpenCC

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
REP = WORK + r'\dbg_ex_review.txt'
cc = OpenCC('t2s')

CODES = ['88C5', '8C9B', '8E82', '8E8F', '8ECC', '91DD', '92D0', '92F7',
         '93BA', '94C4', '94CC', '94CD', '956D', '96E1', '96FC', '9774',
         '9868', '9940', '995B', '9CF0', 'E067', 'E597', 'E5B3', 'E5C1',
         'E64B', 'E654', 'E687']

rep = io.open(REP, 'w', encoding='utf-8')

# ---------- ex 字符串表 ----------
plain = open(WORK + r'\Rance9.ex.dec', 'rb').read()
ex_strs = []
q = 0
nx = len(plain)
while q < nx:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = nx
    seg = plain[q:e]
    if 2 <= len(seg) <= 4000:
        try:
            s = seg.decode('cp932')
            ex_strs.append((q, s))
        except Exception:
            pass
    q = e + 1

# ---------- ain 文本 ----------
raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
ain_strs = []
for i in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    if ln:
        d = bytes((x - k - 0x60) & 0xFF for k, x in enumerate(body[p:p + ln]))
        try:
            ain_strs.append((i, d.decode('cp932')))
        except Exception:
            pass
    p += ln
nv = body.find(b'NAME')
for j, part in enumerate(body[nv:].split(b'\x00')):
    if part:
        try:
            ain_strs.append(('N%d' % j, part.decode('cp932')))
        except Exception:
            pass

for code in CODES:
    ch = bytes.fromhex(code).decode('cp932')
    simp = cc.convert(ch)
    rep.write('\n===== 0x%s  %s -> %s =====\n' % (code, ch, simp))
    # ex
    hits = [(o, s) for o, s in ex_strs if ch in s]
    rep.write('  [ex] %d 处:\n' % len(hits))
    for o, s in hits[:4]:
        rep.write('     @0x%06X %s\n' % (o, s[:80]))
    # ain
    ahits = [(i, s) for i, s in ain_strs if ch in s]
    rep.write('  [ain] %d 处:\n' % len(ahits))
    seen = set()
    for i, s in ahits[:6]:
        if s in seen:
            continue
        seen.add(s)
        rep.write('     [%s] %s\n' % (i, s[:80]))
rep.close()
print('ok')
