# -*- coding: utf-8 -*-
"""提取 チルディ.qnt, dump 结构 + 可读文本段."""
import io, os, struct, zlib, re

GAME = r'<GAME_DIR>'
WORK = r'<PROJECT_ROOT>\work'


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
            out = WORK + r'\childi.qnt'
            open(out, 'wb').write(blob)
            print('extracted', afa, nm, 'size', size, '->', out)
            break
    else:
        continue
    break

b = open(WORK + r'\childi.qnt', 'rb').read()
rep = io.open(WORK + r'\dbg_qnt_struct.txt', 'w', encoding='utf-8')
rep.write('size=%d\n' % len(b))
rep.write('head64=%s\n' % b[:64].hex())
rep.write('head ascii=%r\n\n' % b[:64])
# 全区间找连续可读 cp932 文本
txt = []
cur = bytearray()
curpos = 0
i = 0
n = len(b)
while i < n:
    c = b[i]
    # 可打印 ascii / 双字节
    if 0x20 <= c < 0x7f:
        if not cur:
            curpos = i
        cur += bytes([c]); i += 1
    elif (0x81 <= c <= 0x9f) or (0xe0 <= c <= 0xfc):
        if i + 1 < n:
            try:
                ch = b[i:i + 2].decode('cp932')
                if not cur:
                    curpos = i
                cur += b[i:i + 2]
                i += 2
                continue
            except Exception:
                pass
        if len(cur) >= 6:
            txt.append((curpos, bytes(cur)))
        cur = bytearray(); i += 1
    else:
        if len(cur) >= 6:
            txt.append((curpos, bytes(cur)))
        cur = bytearray(); i += 1
if len(cur) >= 6:
    txt.append((curpos, bytes(cur)))

rep.write('可读段数=%d\n' % len(txt))
for pos, t in txt[:200]:
    try:
        s = t.decode('cp932')
    except Exception:
        s = t.decode('cp932', 'replace')
    rep.write('@%d len=%d %r\n' % (pos, len(t), s))
rep.close()
print('readable runs=', len(txt))
