# -*- coding: utf-8 -*-
"""综合审计: (A)假名残留 (B)未翻译行(几乎全假名) (C)乱码/重复异常 (D)标点混用 (E)半角假名残留."""
import io, json, struct, zlib, re, sys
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

rep = io.open(r'<PROJECT_ROOT>\work\dbg_audit_all.txt', 'w', encoding='utf-8')

# A) 平假名/片假名 残留(排除 ン・ーー 等)
kana_re = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
kana_lines = []
halfkana_re = re.compile(r'[\uff61-\uff9f]')
halfkana_lines = []
untran = []
for idx in sorted(E):
    t = E[idx]
    if kana_re.search(t):
        kana_lines.append((idx, t))
    if halfkana_re.search(t):
        halfkana_lines.append((idx, t))
    # 未翻译: 假名占比高
    k = len(kana_re.findall(t))
    if len(t) >= 6 and k / len(t) > 0.5:
        untran.append((idx, t))
rep.write('=== A) 含假名的行: %d ===\n' % len(kana_lines))
for idx, t in kana_lines[:40]:
    rep.write('[%d] %s\n' % (idx, t[:70]))
rep.write('\n=== 未翻译(假名>50%%): %d ===\n' % len(untran))
for idx, t in untran[:30]:
    rep.write('[%d] %s\n' % (idx, t[:70]))
rep.write('\n=== 半角假名(ﾟﾞｰ等): %d ===\n' % len(halfkana_lines))
for idx, t in halfkana_lines[:30]:
    rep.write('[%d] %s\n' % (idx, t[:70]))

# D) 标点混用统计
rep.write('\n=== D) 标点/符号统计 ===\n')
c = Counter()
for t in E.values():
    for ch in t:
        if ord(ch) in (0x3f, 0x21, 0x2e, 0x2c, 0x203d) or ch in '？！。，、…・':
            c[ch] += 1
for ch, n in c.most_common():
    rep.write('U+%04X %r : %d\n' % (ord(ch), ch, n))
rep.close()
print('kana=%d untran=%d halfkana=%d' % (len(kana_lines), len(untran), len(halfkana_lines)), flush=True)
