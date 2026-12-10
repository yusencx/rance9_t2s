# -*- coding: utf-8 -*-
"""诊断: (A)呜/呒族所有 bigram 统计; (B)受影响行 源 vs 现; (C)阿残留10处的行; (D)原样SRC."""
import io, json, struct, zlib, re
from collections import Counter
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
        if rep_:
            t = ''.join(inv.get(c, c) for c in t)
        E[idx] = t
    return E


SRC = load(r'<PROJECT_ROOT>\patch\original\Rance9.ain', False)
CUR = load(r'<PROJECT_ROOT>\run\Rance9.ain', True)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_wudiag.txt', 'w', encoding='utf-8')
bg = Counter()
for t in CUR.values():
    for m in re.finditer('[呜呒唔]', t):
        k = m.start()
        bg[t[k:k + 2]] += 1
rep.write('=== 呜/呒族 bigram ===\n')
for k, c in bg.most_common(40):
    rep.write('%s : %d\n' % (k, c))

rep.write('\n=== 含 呒 的行: SRC vs CUR (前25) ===\n')
n = 0
for idx in sorted(CUR):
    if '呒' in CUR[idx]:
        rep.write('[%d]\n  SRC=%s\n  CUR=%s\n' % (idx, SRC.get(idx, '?')[:56], CUR[idx][:56]))
        n += 1
        if n >= 25:
            break

rep.write('\n=== 阿残留: SRC vs CUR (阿阿/阿，/阿―) ===\n')
n = 0
for idx in sorted(CUR):
    for m in re.finditer('阿', CUR[idx]):
        k = m.start()
        nx = CUR[idx][k + 1] if k + 1 < len(CUR[idx]) else ''
        if nx in ('阿', '，', '―'):
            rep.write('[%d] SRC=%s | CUR=%s\n' % (idx, SRC.get(idx, '?')[:50], CUR[idx][:50]))
            n += 1
            break
    if n >= 12:
        break
rep.close()
print('ok', flush=True)
