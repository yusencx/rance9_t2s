# -*- coding: utf-8 -*-
"""列出所有 AFA 的成员名(zlib解表), 找知识/角色数据库."""
import io
import os
import struct
import zlib

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_allafa.txt', 'w', encoding='utf-8')


def open_afa(path):
    data = open(path, 'rb').read()
    data_start = struct.unpack_from('<I', data, 24)[0]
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
    return data, data_start, out


for f in ['Rance9WA.afa', 'Rance9BA.afa', 'Rance9CG.afa', 'Rance9CGEx.afa',
          'Rance9Flat.afa', 'Rance9FlatEx.afa', 'Rance9追加CG.afa', 'Rance9追加Flat.afa']:
    fp = os.path.join(GAME, f)
    if not os.path.exists(fp):
        continue
    try:
        data, ds, ents = open_afa(fp)
    except Exception as e:
        rep.write('%s ERR %s\n' % (f, e))
        continue
    # 统计前缀
    from collections import Counter
    pref = Counter()
    szs = []
    for name, off, size in ents:
        try:
            nm = name.decode('cp932')
        except Exception:
            nm = repr(name)
        pref[nm.split('/')[0][:20]] += 1
        szs.append(size)
    rep.write('=== %s members=%d  total=%d ===\n' % (f, len(ents), os.path.getsize(fp)))
    for k, c in pref.most_common(30):
        rep.write('   %-24s %d\n' % (k, c))
    # 找 まめ/知識/キャラ/人物
    for name, off, size in ents:
        try:
            nm = name.decode('cp932')
        except Exception:
            continue
        if any(k in nm for k in ['まめ', '知識', 'キャラ', '人物', 'chara', 'mame', 'database', 'データ']):
            rep.write('   >>> %s off=%d size=%d\n' % (nm, off, size))
    rep.write('\n')
rep.close()
print('ok', flush=True)
