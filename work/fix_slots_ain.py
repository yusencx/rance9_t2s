# -*- coding: utf-8 -*-
"""fix_slots_ain.py —— 把成品 ain 里 14 个冲突槽的字节换成新槽 (等长).
- MSG1: 解密 -> 对齐替换 -> 重新加密
- NAME: 逐 NUL 条目, 跳过含路径符的 (资源名不能动)
产物: run/Rance9.ain.fixslot
"""
import io, json, struct, zlib

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
REP = WORK + r'\dbg_fix_slots_ain.txt'

OLD2NEW = {}
_old = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
        'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']
_new = ['E042', 'E044', 'E046', 'E048', 'E04A', 'E04B', 'E04C',
        'E04D', 'E050', 'E051', 'E053', 'E054', 'E057', 'E058']
for a, b in zip(_old, _new):
    OLD2NEW[a] = b

rep = io.open(REP, 'w', encoding='utf-8')


def replace_aligned(b):
    out = bytearray()
    i = 0
    n = len(b)
    while i < n:
        b0 = b[i]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and i + 1 < n and \
           (0x40 <= b[i + 1] <= 0x7e or 0x80 <= b[i + 1] <= 0xfc):
            k = '%04X' % ((b0 << 8) | b[i + 1])
            if k in OLD2NEW:
                out += bytes.fromhex(OLD2NEW[k]); i += 2; continue
            out += b[i:i + 2]; i += 2; continue
        out.append(b0); i += 1
    return bytes(out)


def has_path_sep(b):
    """对齐扫描: 只看真正的单字节 0x5C 和全角 '／'(0x81 0x5C). SJIS 双字节第二字节的 0x5C 不算."""
    i = 0
    n = len(b)
    while i < n:
        b0 = b[i]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and i + 1 < n and \
           (0x40 <= b[i + 1] <= 0x7e or 0x80 <= b[i + 1] <= 0xfc):
            if b0 == 0x81 and b[i + 1] == 0x5C:
                return True
            i += 2
            continue
        if b0 == 0x5C:
            return True
        i += 1
    return False


def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))

# ---------- MSG1 ----------
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
nmsg = 0
hit = 0
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    if ln:
        d = dec(bytes(body[p:p + ln]))
        nd = replace_aligned(d)
        if nd != d:
            body[p:p + ln] = enc(nd)
            hit += 1
        nmsg += 1
    p += ln
rep.write('MSG1 共 %d 条, 替换 %d 条\n' % (nmsg, hit))

# ---------- NAME ----------
nv = body.find(b'NAME')
seg = bytearray(body[nv:])
q = 0
nname = 0
while q < len(seg):
    e = seg.find(b'\x00', q)
    if e < 0:
        e = len(seg)
    blk = bytes(seg[q:e])
    if blk and not has_path_sep(blk):
        nb = replace_aligned(blk)
        if nb != blk:
            seg[q:e] = nb
            nname += 1
    q = e + 1
body[nv:] = seg
rep.write('NAME 替换 %d 条\n' % nname)

comp = zlib.compress(bytes(body), 9)
newf = bytearray(raw[:16])
newf[8:12] = struct.pack('<I', len(bytes(body)))
newf += comp
newf[12:16] = struct.pack('<I', len(newf) - 16)
open(RUN + r'\Rance9.ain.fixslot', 'wb').write(bytes(newf))
rep.write('写出 Rance9.ain.fixslot  %d B (原 %d B)\n' % (len(newf), len(raw)))
rep.close()
print('MSG1=%d NAME=%d' % (hit, nname))
