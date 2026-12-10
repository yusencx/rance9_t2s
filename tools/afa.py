# -*- coding: utf-8 -*-
"""AFA 解析: 头 + 解压文件表 + 打印条目名(先 eyeball 格式)."""
import io
import os
import struct
import zlib

rep = io.open(r'<PROJECT_ROOT>\work\dbg_afa.txt', 'w', encoding='utf-8')


def parse_afa(path, tag, dump_table_bytes=0):
    data = open(path, 'rb').read()
    magic = data[:4]
    hdr28 = struct.unpack_from('<I', data, 4)[0]
    ver = struct.unpack_from('<I', data, 16)[0]
    unk = struct.unpack_from('<I', data, 20)[0]
    data_start = struct.unpack_from('<I', data, 24)[0]
    info = data[28:32]
    csz = struct.unpack_from('<I', data, 32)[0] - 16
    usz = struct.unpack_from('<I', data, 36)[0]
    nrf = struct.unpack_from('<I', data, 40)[0]
    rep.write('=== %s ===\n' % tag)
    rep.write('magic=%r hdr28=%d ver=%d unk=%d data_start=%d info=%r csz=%d usz=%d nrf=%d filesize=%d\n' % (
        magic, hdr28, ver, unk, data_start, info, csz, usz, nrf, len(data)))
    tab = zlib.decompress(data[44:44 + csz])
    rep.write('table len=%d (expect %d)\n' % (len(tab), usz))
    if dump_table_bytes:
        rep.write('table head hex=%s\n' % tab[:dump_table_bytes].hex())
    # 试解析: [u32 A][u32 len][name][..]
    p = 0
    names = []
    try:
        for i in range(min(nrf, 2000)):
            a = struct.unpack_from('<I', tab, p)[0]
            ln = struct.unpack_from('<I', tab, p + 4)[0]
            nm = tab[p + 8:p + 8 + ln]
            p += 8 + ln
            # 试 has_number: no,unk0,unk1,off,size = 20 bytes
            no, unk0, unk1, off, size = struct.unpack_from('<IIIII', tab, p)
            p += 20
            try:
                nm_s = nm.decode('cp932')
            except Exception:
                nm_s = repr(nm)
            names.append((a, nm_s, off, size))
        rep.write('parsed %d entries (has_number)\n' % len(names))
        rep.write('remaining=%d\n' % (len(tab) - p))
        for a, nm, off, size in names[:40]:
            rep.write('  A=%d name=%r off=%d size=%d\n' % (a, nm, off, size))
    except Exception as e:
        rep.write('parse err at %d: %s\n' % (p, e))
    rep.write('\n')


for f in ['Rance9WA.afa', 'Rance9BA.afa', 'Rance9FlatEx.afa', 'Rance9追加Flat.afa']:
    fp = os.path.join(r'<GAME_DIR>', f)
    try:
        parse_afa(fp, f, dump_table_bytes=128)
    except Exception as e:
        rep.write('%s ERR %s\n' % (f, e))
rep.close()
print('ok', flush=True)
