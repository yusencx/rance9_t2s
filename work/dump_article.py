# -*- coding: utf-8 -*-
"""dump_article.py —— dump .ex 中豆知識正文区域, 并逐字判定"是否已被换皮".
判定法: 比对 原版fnl 与 当前fnl 的同一码位字形 —— 相同 = 未换皮(仍显示日文/繁体形).
"""
import io, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_article.txt', 'w', encoding='utf-8')

ex = open(W + r'\Rance9.ex.dec', 'rb').read()

A, B = 0xA6300, 0xA6A00
seg = ex[A:B]
rep.write('=== .ex @0x%X..0x%X ===\n' % (A, B))
# NUL 分段显示
q = 0
while q < len(seg):
    e = seg.find(b'\x00', q)
    if e < 0:
        e = len(seg)
    s = seg[q:e]
    if s:
        txt = s.decode('cp932', 'replace')
        if any(c.isprintable() and c != '\ufffd' for c in txt):
            rep.write('@0x%X len=%d  %s\n' % (A + q, len(s), txt))
    q = e + 1


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    fs = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            fs.append({'table': pos, 'n': ng}); pos += ng * 10
    return fs


mo = open(PROJ + r'\patch\original\Rance9Font.fnl', 'rb').read()
mc = open(PROJ + r'\run\Rance9Font.fnl', 'rb').read()
fo, fc = load_faces(mo), load_faces(mc)


def painted(code):
    """该码位在当前 fnl 中是否与原版不同(即被换皮)."""
    idx = fnl_char_to_index(code)
    if idx <= 0:
        return None            # 无序
    for fi in range(min(len(fo), len(fc))):
        tv, tc, n = fo[fi]['table'], fc[fi]['table'], fo[fi]['n']
        if idx >= n:
            continue
        w1, d1, c1 = struct.unpack_from('<HII', mo, tv + idx * 10)
        w2, d2, c2 = struct.unpack_from('<HII', mc, tc + idx * 10)
        if (w1, c1) != (w2, c2):
            return True
        if c1 and zlib.decompress(mo[d1:d1 + c1]) != zlib.decompress(mc[d2:d2 + c2]):
            return True
    return False


# 找出含"親衛隊"那条串的完整边界
key = '親衛隊小隊長'.encode('cp932')
i = ex.find(key)
s = ex.rfind(b'\x00', 0, i)
e = ex.find(b'\x00', i)
art = ex[s + 1:e]
rep.write('\n=== 含"親衛隊小隊長"的完整串 @0x%X len=%d ===\n' % (s + 1, len(art)))
rep.write(art.decode('cp932', 'replace') + '\n\n')

rep.write('逐字判定(码位 / 原字 / 是否已换皮):\n')
j = 0
unpainted = []
while j < len(art):
    b0 = art[j]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(art):
        code = (b0 << 8) | art[j + 1]
        ch = art[j:j + 2].decode('cp932', 'replace')
        p = painted(code)
        tag = {True: '已换皮', False: '★未换皮', None: '无序'}[p]
        if p is False:
            unpainted.append((code, ch))
        rep.write('  %04X  %s  %s\n' % (code, ch, tag))
        j += 2
    else:
        j += 1

rep.write('\n★ 该串中未换皮的码位 %d 个: %s\n' % (
    len(unpainted), ' '.join('%04X(%s)' % (c, h) for c, h in unpainted)))

from opencc import OpenCC
cc = OpenCC('t2s')
rep.write('\n这些字的 t2s 简体形 / ex 语境判定线索:\n')
for c, h in unpainted:
    rep.write('  %04X %s -> t2s=%s\n' % (c, h, cc.convert(h)))
rep.close()
print('done unpainted=%d' % len(unpainted))
