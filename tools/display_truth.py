# -*- coding: utf-8 -*-
"""显示真值: 部署 ain -> 玩家实际看到的字.
规则: cp932解码得到字 c -> 取 c 的 cp932 码 -> 若该码是替位槽, 显示槽字, 否则显示 c.
(因为补丁把每个槽码/汉字码都重绘成了"该码位应表达的字".)
输出 work/dbg_display_truth.txt"""
import io, json, struct, zlib
from collections import Counter

WORK = r'<PROJECT_ROOT>\work'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))  # char -> code
code2char = {}
for ch, code in slot.items():
    code2char[code] = ch


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def codes_of(ch):
    try:
        return struct.unpack('>H', ch.encode('cp932'))[0]
    except Exception:
        return None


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
        cd = codes_of(c)
        out.append(code2char.get(cd, c) if cd is not None else c)
    DISP[idx] = ''.join(out)

rep = io.open(WORK + r'\dbg_display_truth.txt', 'w', encoding='utf-8')
rep.write('entries=%d\n' % len(DISP))
for tg in '哩罢卡吧喀对':
    hits = [idx for idx in DISP if tg in DISP[idx]]
    rep.write('\n=== 显示字 "%s": %d 行 ===\n' % (tg, len(hits)))
    ctx = Counter()
    for idx in hits:
        for j, c in enumerate(DISP[idx]):
            if c == tg:
                ctx[DISP[idx][max(0, j - 3):j + 3]] += 1
    for k, c in ctx.most_common(15):
        rep.write('  %s : %d\n' % (k, c))
    for idx in hits[:10]:
        rep.write('  [%d] %s\n' % (idx, DISP[idx][:60].replace('\n', '@')))
rep.close()
print('ok')
