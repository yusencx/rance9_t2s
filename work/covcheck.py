# -*- coding: utf-8 -*-
"""covcheck.py —— 验收: ain(MSG1+NAME) 文本中每个 CJK 码位是否已被重绘(fixed!=orig).
并统计 ex 的 CJK 残留.
"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
ORIG = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
FIXED = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
REP = WORK + r'\dbg_cov.txt'
rep = io.open(REP, 'w', encoding='utf-8')


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces


def rec(mm, face, code):
    idx = fnl_char_to_index(code)
    if idx <= 0 or idx >= face['n']:
        return None
    return struct.unpack_from('<HII', mm, face['table'] + idx * 10)


mo = open(ORIG, 'rb').read()
mf = open(FIXED, 'rb').read()
fo = load_faces(mo)
ff = load_faces(mf)
face_o = fo[0]
face_f = ff[0]


def codes_of(b):
    out = set()
    i = 0
    n = len(b)
    while i < n - 1:
        b0, b1 = b[i], b[i + 1]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            out.add((b0 << 8) | b1); i += 2; continue
        i += 1
    return out


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
txt = set()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    if ln:
        txt |= codes_of(dec(body[p:p + ln]))
    p += ln
txt |= codes_of(body[body.find(b'NAME'):])

# 只关心 CJK
cjk = set()
for c in txt:
    try:
        ch = bytes([c >> 8, c & 0xFF]).decode('cp932')
    except Exception:
        continue
    if len(ch) == 1 and 0x4e00 <= ord(ch) <= 0x9fff:
        cjk.add(c)

nd = 0
missing = []
for c in sorted(cjk):
    ro = rec(mo, face_o, c)
    rf = rec(mf, face_f, c)
    if ro and rf and (ro[1], ro[2]) != (rf[1], rf[2]):
        nd += 1
    else:
        missing.append(c)

rep.write('ain 文本 CJK 码位 = %d, 已重绘 = %d, 未重绘 = %d\n' % (len(cjk), nd, len(missing)))
if missing:
    rep.write('未重绘清单:\n')
    for c in missing:
        rep.write('  0x%04X %s\n' % (c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')))

# ---------- ex 残留 ----------
plain = open(WORK + r'\Rance9.ex.dec', 'rb').read()
ex_cjk = set()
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
        except Exception:
            s = None
        if s and any(0x3040 <= ord(ch) <= 0x9fff for ch in s):
            for c in codes_of(seg):
                try:
                    ch = bytes([c >> 8, c & 0xFF]).decode('cp932')
                except Exception:
                    continue
                if len(ch) == 1 and 0x4e00 <= ord(ch) <= 0x9fff:
                    ex_cjk.add(c)
    q = e + 1


def iso_han(c):
    ch = bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')
    # 日文新字体/繁体字判别: 用 OpenCC 判断该字是否有简体差异
    try:
        from opencc import OpenCC
        s = OpenCC('t2s').convert(ch)
        return s != ch, s
    except Exception:
        return False, ch


ex_miss = []
for c in ex_cjk:
    ro = rec(mo, face_o, c)
    rf = rec(mf, face_f, c)
    if not (ro and rf and (ro[1], ro[2]) != (rf[1], rf[2])):
        diff, s = iso_han(c)
        if diff:
            ex_miss.append((c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace'), s))

rep.write('\nex 常量 CJK 未重绘且可简化 = %d 个:\n' % len(ex_miss))
for c, ch, s in sorted(ex_miss):
    rep.write('  0x%04X %s -> %s\n' % (c, ch, s))
rep.close()
print('ain CJK=%d 已绘=%d 未绘=%d | ex 可简化残留=%d' % (len(cjk), nd, len(missing), len(ex_miss)))
