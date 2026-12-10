# -*- coding: utf-8 -*-
"""段结构 + 语气词角色归属分析."""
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_particles3.txt', 'w', encoding='utf-8')
rep.write('=== section headers ===\n')
for tag in [b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME']:
    j = body.find(tag)
    rep.write('%s @%#x  before=%s  after=%s\n' % (
        tag.decode(), j, body[max(0, j - 8):j].hex(), body[j:j + 16].hex()))

i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
entries = {}
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    entries[idx] = ''.join(inv.get(c, c) for c in t)
rep.write('\n=== 哩 出现的发言人(context: 上一条/本条/下一条) ===\n')
shown = 0
for idx in sorted(entries):
    t = entries[idx]
    if '哩' in t:
        prev = entries.get(idx - 1, '')
        nxt = entries.get(idx + 1, '')
        rep.write('[%d] prev=%s | THIS=%s | next=%s\n' % (idx, prev[:24], t[:50], nxt[:24]))
        shown += 1
        if shown >= 25:
            break

rep.write('\n=== 阿 后续字符统计(判断是否人名) ===\n')
nxt1 = Counter()
for idx, t in entries.items():
    for m in re.finditer('阿', t):
        k = m.start()
        nxt1[t[k + 1] if k + 1 < len(t) else '<EOL>'] += 1
for ch, c in nxt1.most_common(40):
    rep.write('%s : %d\n' % (ch, c))
rep.close()
print('done', flush=True)
