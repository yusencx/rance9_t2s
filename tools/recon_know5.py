# -*- coding: utf-8 -*-
"""定位 CGEx.afa/BA.afa 中 '王國'/'王国'/'親衛'/'カラ' 所在成员 + 上下文."""
import io, os, struct, zlib, re

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_recon5.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')
def hx(b, n=48):
    return ' '.join('%02X' % c for c in b[:n])


def open_afa(path):
    data = open(path, 'rb').read()
    ds = struct.unpack_from('<I', data, 24)[0]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    nrf = struct.unpack_from('<I', data, 40)[0]
    tab = zlib.decompress(data[44:44 + csz])
    out = []
    p = 0
    for i in range(nrf):
        A = struct.unpack_from('<I', tab, p)[0]
        B = struct.unpack_from('<I', tab, p + 4)[0]
        name = tab[p + 8:p + 8 + B]
        q = p + 8 + B
        vals = struct.unpack_from('<IIII', tab, q)
        p = q + 16
        out.append((name[:A].decode('cp932', 'replace'), vals[2], vals[3]))
    return data, ds, out


TARGETS = [('王國', 'cp932'), ('王国', 'gbk'), ('王国', 'utf-16-le'),
           ('親衛', 'cp932'), ('親衛隊', 'cp932'), ('カラの村', 'cp932'),
           ('キルティ', 'cp932'), ('キャラクター', 'cp932')]

for fn in ['Rance9CGEx.afa', 'Rance9CG.afa', 'Rance9BA.afa', 'Rance9Flat.afa']:
    fp = os.path.join(GAME, fn)
    if not os.path.exists(fp):
        continue
    data, ds, ents = open_afa(fp)
    w('=== %s ===' % fn)
    seen_ptr = set()
    for name, off, size in ents:
        blob = data[off:off + size]
        for wd, enc in TARGETS:
            try:
                pat = wd.encode(enc)
            except Exception:
                continue
            i = blob.find(pat)
            if i >= 0:
                key = (name, wd, enc)
                if key in seen_ptr:
                    continue
                seen_ptr.add(key)
                ctx = blob[max(0, i - 40):i + 40]
                w('  %-46s off=%-9d size=%-8d %s/%s @%d' % (name, off, size, wd, enc, i))
                w('      head=%s' % hx(blob[:24]))
                w('      ctx =%s' % hx(ctx, 80))
                try:
                    w('      ctxcp932=%r' % ctx.decode('cp932', 'replace'))
                except Exception:
                    pass
    w('')

rep.close()
print('ok')
