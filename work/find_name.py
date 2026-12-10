# -*- coding: utf-8 -*-
"""find_name.py —— 跨容器搜"夏普"/"蒂"等, 定位豆知識标题串来源, 并看其用码是否已换皮."""
import io, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_findname.txt', 'w', encoding='utf-8')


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
NF = min(len(fo), len(fc))
_pc = {}


def painted(code):
    if code in _pc:
        return _pc[code]
    idx = fnl_char_to_index(code)
    r = None
    if idx > 0:
        r = False
        for fi in range(NF):
            tv, tc, n = fo[fi]['table'], fc[fi]['table'], fo[fi]['n']
            if idx >= n:
                continue
            w1, d1, c1 = struct.unpack_from('<HII', mo, tv + idx * 10)
            w2, d2, c2 = struct.unpack_from('<HII', mc, tc + idx * 10)
            if (w1, c1) != (w2, c2):
                r = True; break
            if c1 and zlib.decompress(mo[d1:d1 + c1]) != zlib.decompress(mc[d2:d2 + c2]):
                r = True; break
    _pc[code] = r
    return r


def codes_of(s):
    out = []
    j = 0
    while j < len(s):
        b0 = s[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(s):
            out.append((b0 << 8) | s[j + 1]); j += 2
        else:
            out.append(b0); j += 1
    return out


def scan(tag, blob):
    for needle in ('夏普', '基爾蒂', '基尔蒂', '蒂·'):
        try:
            b = needle.encode('cp932')
        except Exception:
            continue
        q = 0
        while True:
            i = blob.find(b, q)
            if i < 0:
                break
            s = blob.rfind(b'\x00', 0, i)
            e = blob.find(b'\x00', i)
            seg = blob[s + 1:e]
            rep.write('[%s] "%s" @0x%X\n' % (tag, needle, i))
            rep.write('   raw : %s\n' % seg.decode('cp932', 'replace'))
            cs = codes_of(seg)
            rep.write('   code: %s\n' % ' '.join(
                ('%02X' % c) if c < 0x100 else ('%04X' % c) for c in cs))
            rep.write('   paint: %s\n' % ' '.join(
                ('%04X=%s' % (c, {True: '已换皮', False: '★未换皮', None: '无序'}[painted(c)]))
                if c >= 0x100 else '' for c in cs if c >= 0x100))
            q = i + 1
    rep.write('\n')


ex = open(W + r'\Rance9.ex.dec', 'rb').read()
ain = open(PROJ + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(ain[16:])
scan('ex', ex)
scan('ain', body)

# ain NAME 段
nv = body.find(b'NAME')
rep.write('NAME 段 @0x%X\n' % nv)
scan('ainNAME', body[nv:])
rep.close()
print('done')
