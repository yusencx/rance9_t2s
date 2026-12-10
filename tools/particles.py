# -*- coding: utf-8 -*-
"""盘点三类语气词: (1)呵呜/哦呜类叠音语气词; (2)阿(应作啊); (3)哩(句末语气)."""
import io, json, struct, zlib
from collections import Counter
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
rep = io.open(r'<PROJECT_ROOT>\work\dbg_particles.txt', 'w', encoding='utf-8')
cnt_hew = Counter()
cnt_ao = []
cnt_li = []
cnt_a = []
tot = 0
for idx in range(cnt):
    start, ln = slots[idx]
    if ln == 0 or ln > 4000:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    tot += 1
    # 阿(非阿字专名) 作语气
    if '阿' in t2:
        cnt_a.append((idx, t2[:60]))
    if t2.endswith('哩') or '哩' in t2:
        cnt_li.append((idx, t2[:60]))
    # 呵呜/哦呜/呼呜/呜呒 等
    for k in ['呵呜', '哦呜', '呼呜', '呜呒', '呜姆', '嗯呜']:
        if k in t2:
            cnt_hew[k] += 1
rep.write('total=%d\n' % tot)
rep.write('叠音语气词: %s\n' % dict(cnt_hew))
rep.write('\n=== 含 阿 的条目 %d 条(前30) ===\n' % len(cnt_a))
for idx, t in cnt_a[:30]:
    rep.write('[%d] %s\n' % (idx, t))
rep.write('\n=== 含 哩 的条目 %d 条(前30) ===\n' % len(cnt_li))
for idx, t in cnt_li[:30]:
    rep.write('[%d] %s\n' % (idx, t))
rep.close()
print('total=%d a=%d li=%d hew=%s' % (tot, len(cnt_a), len(cnt_li), dict(cnt_hew)), flush=True)
