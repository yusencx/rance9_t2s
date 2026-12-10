# -*- coding: utf-8 -*-
"""核实: dict_expand2 相关规则; R10 官方名; 哩的说话人."""
import io, json, struct, zlib, re
from collections import Counter

WORK = r'<PROJECT_ROOT>\work'
d = json.load(io.open(WORK + r'\dict_expand2.json', encoding='utf-8'))
rep = io.open(WORK + r'\dbg_kbl_check.txt', 'w', encoding='utf-8')

rep.write('=== dict rules 涉及 喀/卡/罢/吧/哩/尔/兹/斯 ===\n')
for s, o, note, fake in d['rules']:
    if any(x in (s + o + str(fake)) for x in '喀卡罢吧哩尔兹斯'):
        rep.write('  %-10s -> %-10s fake=%-8s [%s]\n' % (s, o, fake, note))
rep.write('\n=== dict locks 涉及 ===\n')
for s, o, note in d['locks']:
    if any(x in (s + o) for x in '喀卡罢吧哩尔兹斯'):
        rep.write('  %-12s -> %-12s [%s]\n' % (s, o, note))

# R10 官方串里搜相关
r10 = io.open(WORK + r'\r10_strings.txt', encoding='utf-8', errors='replace').read().splitlines()
rep.write('\n=== R10 官方串 含 卡/喀/罢/吧 ===\n')
for kw in ['卡', '喀', '罢', '吧']:
    ls = [x for x in r10 if kw in x][:20]
    rep.write('  [%s] %d 命中, 样例: %s\n' % (kw, len(ls), ' | '.join(ls[:8])))

# 说话人
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {code: ch for ch, code in slot.items()}


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
DISP = {}
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    out = []
    for c in t:
        try:
            cd = struct.unpack('>H', c.encode('cp932'))[0]
        except Exception:
            cd = None
        out.append(code2char.get(cd, c) if cd is not None else c)
    DISP[idx] = ''.join(out)

rep.write('\n=== 哩 说话人分布 (前一位非空文本) ===\n')
spk = Counter()
for idx in sorted(DISP):
    if '哩' not in DISP[idx]:
        continue
    prev = ''
    for j in range(idx - 1, max(-1, idx - 8), -1):
        if j in DISP and DISP[j].strip():
            prev = DISP[j].strip()
            break
    spk[prev[:16]] += 1
for k, c in spk.most_common(25):
    rep.write('  %-20s %d\n' % (k, c))

rep.write('\n=== 罢 说话人分布 ===\n')
spk2 = Counter()
for idx in sorted(DISP):
    if '罢' not in DISP[idx]:
        continue
    prev = ''
    for j in range(idx - 1, max(-1, idx - 8), -1):
        if j in DISP and DISP[j].strip():
            prev = DISP[j].strip()
            break
    spk2[prev[:16]] += 1
for k, c in spk2.most_common(20):
    rep.write('  %-20s %d\n' % (k, c))
rep.close()
print('ok')
