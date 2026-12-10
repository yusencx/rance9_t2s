# -*- coding: utf-8 -*-
"""收尾细查: (1)4条笔记式行源文对比 (2)゛字符渲染/统计 (3)半角标点定位."""
import io, json, mmap, struct, zlib, re, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def load(path, rep_):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    E = {}
    for idx in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        s = p; p += ln
        if ln == 0:
            continue
        try:
            t = dec(bytes(body[s:s + ln])).decode('cp932')
        except Exception:
            continue
        E[idx] = ''.join(inv.get(c, c) for c in t) if rep_ else t
    return E


SRC = load(r'<PROJECT_ROOT>\patch\original\Rance9.ain', False)
CUR = load(r'<PROJECT_ROOT>\run\Rance9.ain', True)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_lastchk.txt', 'w', encoding='utf-8')

rep.write('=== 4条笔记式行 ===\n')
for idx in [70817, 84800, 84808, 84820]:
    rep.write('[%d]\n  SRC=%r\n  CUR=%r\n' % (idx, SRC.get(idx, '?'), CUR.get(idx, '?')))

# ゛ 统计与渲染
rep.write('\n=== ゛ 统计 ===\n')
nz = sum(t.count('\u309b') for t in CUR.values())
rep.write('总出现=%d\n' % nz)
rep.write('样例: ')
n = 0
for idx in sorted(CUR):
    if '\u309b' in CUR[idx]:
        rep.write('[%d]%s  ' % (idx, CUR[idx][:24]))
        n += 1
        if n >= 6:
            break
rep.write('\n')

# ゛ 在 fnl 里的字形
FN = r'<PROJECT_ROOT>\run\Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
TAB = pos
b = '\u309b'.encode('cp932')
code = (b[0] << 8) | b[1]
idx2 = fnl_char_to_index(code)
w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx2 * 10)
if dp:
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    ink = sum(1 for r in range(h) if any(raw[r * ((w + 31) // 32 * 4):(r + 1) * ((w + 31) // 32 * 4)]))
else:
    ink = -1
rep.write('\n゛ code=%04X idx=%d w=%d dp=%d inkrows=%d\n' % (code, idx2, w, dp, ink))
mm.close(); fh.close()

# 半角标点
rep.write('\n=== 半角标点所在行 ===\n')
for ch in [',', '.']:
    n = 0
    for idx in sorted(CUR):
        if ch in CUR[idx]:
            rep.write('[%d] %r\n' % (idx, CUR[idx][:60]))
            n += 1
            if n >= 6:
                break
rep.close()
print('ok', flush=True)
