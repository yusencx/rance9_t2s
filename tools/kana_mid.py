# -*- coding: utf-8 -*-
"""真对白中的假名残留: 假名占比 1%-50% 且不在笔记块(0-1000,90000-91000,160500,174500)的行."""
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

kana = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')


def in_note(idx):
    return (idx < 1100) or (89900 <= idx <= 91000) or (160400 <= idx <= 161000) or (174500 <= idx <= 175000)


rep = io.open(r'<PROJECT_ROOT>\work\dbg_kana_mid.txt', 'w', encoding='utf-8')
mid = []
for idx in sorted(E):
    t = E[idx]
    if len(t) < 2:
        continue
    k = len(kana.findall(t))
    if k == 0:
        continue
    r = k / len(t)
    if 0.02 < r <= 0.5 and not in_note(idx):
        mid.append((idx, k, len(t), t))
rep.write('真对白区含假名行(2%%-50%%)=%d\n\n' % len(mid))
for idx, k, L, t in mid[:60]:
    rep.write('[%d] %d/%d %s\n' % (idx, k, L, t[:70]))
# 出现的假名字符统计
cc = Counter()
for idx, k, L, t in mid:
    for ch in kana.findall(t):
        cc[ch] += 1
rep.write('\n假名字符频次: %s\n' % dict(cc.most_common(40)))
# 全量含假名(任意比例)非笔记行
allk = [idx for idx in sorted(E) if kana.search(E[idx]) and not in_note(idx)]
rep.write('\n非笔记区含任意假名行=%d (索引 %d..%d)\n' % (len(allk), min(allk), max(allk)))
rep.close()
print('mid=%d allkana_nonnarr=%d' % (len(mid), len(allk)), flush=True)
