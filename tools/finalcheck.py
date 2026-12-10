# -*- coding: utf-8 -*-
"""打包前终检: 部署ain里每个字符, 其槽是否已被重画(dp>=orig_size); 统计缺口."""
import io, json, mmap, struct, sys, zlib, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
ORIG = '<GAME_DIR>/Rance9Font.fnl'
osize = os.path.getsize(ORIG)
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
E = []
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    E.append(t)

fh = open(r'<PROJECT_ROOT>\run\Rance9Font.fnl', 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
face = faces[0]

rep = io.open(r'<PROJECT_ROOT>\work\dbg_finalcheck.txt', 'w', encoding='utf-8')
unpainted = {}
for t in E:
    for c in t:
        cp = ord(c)
        is_han = (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF)
        if not is_han:
            continue  # 非汉字保留原字形, 不检查
        # 该字符在文本里的实际编码: 若有cp932码用它, 否则用它自己的替罪羊码
        try:
            b = c.encode('cp932')
            if len(b) != 2:
                continue
            code = (b[0] << 8) | b[1]
        except Exception:
            code = slot.get(c)
            if code is None:
                unpainted[c] = unpainted.get(c, 0) + 1
                continue
        idx = fnl_char_to_index(code)
        if idx >= face['n']:
            unpainted[c] = unpainted.get(c, 0) + 1
            continue
        w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
        if dp < osize:
            unpainted[c] = unpainted.get(c, 0) + 1
rep.write('unpainted_kinds=%d total=%d\n' % (len(unpainted), sum(unpainted.values())))
for c, n in sorted(unpainted.items(), key=lambda kv: -kv[1]):
    rep.write('  U+%04X count=%d\n' % (ord(c), n))
rep.close()
print('unpainted_kinds=%d total=%d chars=%s' % (len(unpainted), sum(unpainted.values()), ''.join(sorted(unpainted))), flush=True)
