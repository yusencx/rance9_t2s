# -*- coding: utf-8 -*-
"""覆盖缺口盘点: (1)仍有繁体残留的行数; (2)OpenCC转换后但无码/无槽的字."""
import io, json, struct, zlib, sys
from collections import Counter
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
import opencc
cc = opencc.OpenCC('t2s')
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
    E[idx] = ''.join(inv.get(c, c) for c in t)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_gap.txt', 'w', encoding='utf-8')
n_trad = 0
missing = Counter()
samples = []
for idx, t in E.items():
    conv = cc.convert(t)
    if conv != t:
        n_trad += 1
        if len(samples) < 20:
            samples.append((idx, t[:50]))
        for c in conv:
            if ord(c) < 128:
                continue
            try:
                c.encode('cp932')
                continue
            except Exception:
                pass
            if c not in slot:
                missing[c] += 1
rep.write('仍含繁体(OpenCC可改)的行数: %d / %d\n' % (n_trad, len(E)))
rep.write('缺失字(无码且无槽)种数=%d, 总出现=%d\n' % (len(missing), sum(missing.values())))
rep.write('缺失字: %s\n' % ''.join(sorted(missing)))
rep.write('\n样例:\n')
for idx, t in samples:
    rep.write('[%d] %s\n' % (idx, t))
rep.close()
print('trad_lines=%d missing_kinds=%d missing_total=%d' % (n_trad, len(missing), sum(missing.values())), flush=True)
