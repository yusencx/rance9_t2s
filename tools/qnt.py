# -*- coding: utf-8 -*-
"""提取 まめ知識 的 .qnt 并搜索知识页文本."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_qnt.txt', 'w', encoding='utf-8')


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
        out.append((name[:A], vals[2], vals[3]))
    return data, ds, out


for afa in ['Rance9CGEx.afa', 'Rance9CG.afa']:
    data, ds, ents = open_afa(os.path.join(GAME, afa))
    for name, off, size in ents:
        try:
            nm = name.decode('cp932')
        except Exception:
            continue
        if 'まめ知識' in nm and 'チルディ' in nm:
            blob = data[ds + off:ds + off + size]
            rep.write('=== %s : %s off=%d size=%d head=%r ===\n' % (afa, nm, off, size, blob[:16]))
            variants = {'raw': blob}
            try:
                variants['zlib'] = zlib.decompress(blob)
            except Exception as e:
                variants['zlib'] = b''
            for vn, v in variants.items():
                for tg in ['親衛隊', '小隊長', '性格', '野心', '剣士', '王國', '哩', '基爾蒂', '夏普']:
                    try:
                        pat = tg.encode('cp932')
                    except Exception:
                        continue
                    c = v.count(pat)
                    if c:
                        j = v.find(pat)
                        rep.write('  [%s] %r x%d  @%d ctx=%r\n' % (vn, tg, c, j, v[max(0, j - 30):j + 50]))
            rep.write('\n')
rep.close()
print('ok', flush=True)
