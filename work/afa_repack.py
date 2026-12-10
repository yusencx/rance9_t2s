# -*- coding: utf-8 -*-
"""AFA (AliceArch, magic 'AFAH') 重打包。

格式(实测 Rance9CGEx.afa, 609 项)
--------------------------------
  [0]  'AFAH'
  [4]  u32 header_size = 28
  [8]  'AliceArch'
  [16] u32 = 2
  [20] u32 = 1
  [24] u32 data_start            (45056 = 0xB000)
  [28] 'INFO'
  [32] u32 info_csize            zlib 压缩后长度
  [36] u32 info_usize            解压后长度
  [40] u32 nr_files
  [44] zlib(info_usize)          文件表
  [data_start + off]              成员数据
  [data_start] 起前 8 字节为保留前缀, 首个成员 off=8
成员表项(变长, 共 A+24 字节... 实测):
  u32 A = 名称字节数 ; u32 B = A + 4 (名称块含 4 字节 0 填充)
  name[A] ; pad[4] ; u64 stamp(常量) ; u32 off ; u32 size
  -> 项长 = 8 + B + 16 = A + 28
"""
import os
import struct
import sys
import zlib

HDR_RESERVED = 45056          # data_start, 实测常量
DATA_PREFIX = 8                # 数据区起始的保留字节


def parse(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'AFAH', d[:4]
    assert d[8:16] == b'AlicArch', d[8:16]
    hdr_size = struct.unpack_from('<I', d, 4)[0]
    ds = struct.unpack_from('<I', d, 24)[0]
    csz, usz, nrf = struct.unpack_from('<III', d, 32)
    tab = zlib.decompress(d[44:44 + csz])
    assert len(tab) == usz, (len(tab), usz)
    ents = []
    p = 0
    for _ in range(nrf):
        p0 = p
        A, B = struct.unpack_from('<II', tab, p)
        name = tab[p + 8:p + 8 + A].decode('cp932', 'replace')
        q = p + 8 + B
        stamp, off, size = struct.unpack_from('<QII', tab, q)
        p = q + 16
        ents.append({'name': name, 'stamp': stamp, 'off': off, 'size': size,
                     'A': A, 'B': B, 'hdr': bytes(tab[p0:q])})
    assert p == len(tab), (p, len(tab))
    return d, ds, ents


def build_table(ents):
    """名称块原样复用(原表 B 并非恒为 A+4 的容量字段, 重算会改变表长)。"""
    out = bytearray()
    for e in ents:
        hdr = e.get('hdr')
        if hdr is None:
            nb = e['name'].encode('cp932')
            A = len(nb)
            hdr = struct.pack('<II', A, A + 4) + nb + b'\0\0\0\0'
        out += hdr
        out += struct.pack('<QII', e['stamp'], e['off'], e['size'])
    return bytes(out)


def repack(src, dst, repl):
    """repl: {name: new_bytes}. 其余成员原样搬运。返回校验信息。"""
    d, ds, ents = parse(src)
    prefix = d[ds:ds + DATA_PREFIX]

    data = bytearray()
    report = []
    for e in ents:
        blob = repl.get(e['name'])
        if blob is None:
            blob = d[ds + e['off']:ds + e['off'] + e['size']]
            changed = False
        else:
            changed = True
        e['off'] = DATA_PREFIX + len(data)
        e['size'] = len(blob)
        data += blob
        report.append((e['name'], e['size'], changed))

    tab = build_table(ents)
    tz = zlib.compress(tab, 9)
    if 44 + len(tz) > ds:
        raise RuntimeError('新表 %d B 超出保留区 %d' % (44 + len(tz), ds))

    hdr = bytearray(d[:44])
    struct.pack_into('<I', hdr, 32, len(tz))
    struct.pack_into('<I', hdr, 36, len(tab))

    with open(dst, 'wb') as f:
        f.write(bytes(hdr))
        f.write(tz)
        f.write(b'\0' * (ds - 44 - len(tz)))
        f.write(prefix)
        f.write(bytes(data))
        # 数据区尾部若有零填充也保留(实测 max(off+size) == 文件尾, 无填充)
    return len(ents), report, len(d), os.path.getsize(dst)


if __name__ == '__main__':
    SRC = r'<GAME_DIR>/Rance9CGEx.afa'
    DST = r'<PROJECT_ROOT>/work/CGEx_identity.afa'
    n, rep, so, no = repack(SRC, DST, {})
    print('identity repack: %d ents  %d -> %d B' % (n, so, no))

    # 自测: 重新解析输出, 逐成员与原版比对
    d2, ds2, e2 = parse(DST)
    d1, ds1, e1 = parse(SRC)
    assert [x['name'] for x in e1] == [x['name'] for x in e2], '名称序列不一致'
    bad = 0
    for a, b in zip(e1, e2):
        ba = d1[ds1 + a['off']:ds1 + a['off'] + a['size']]
        bb = d2[ds2 + b['off']:ds2 + b['off'] + b['size']]
        if ba != bb:
            bad += 1
            if bad <= 5:
                print('  MISMATCH', a['name'])
    print('成员逐字节比对: %d/%d 不一致 -> %s' % (bad, len(e1), '通过 ✔' if bad == 0 else '失败 ✘'))
