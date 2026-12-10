# -*- coding: utf-8 -*-
"""定位最后3行繁体残留的具体字符."""
import io, json, struct, zlib, sys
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_gap2.txt', 'w', encoding='utf-8')
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    conv = cc.convert(t2)
    if conv != t2:
        diffs = [(a, b) for a, b in zip(t2, conv) if a != b]
        rep.write('[%d] %s\n  conv=%s\n  diff=%s\n' % (idx, t2, conv, diffs))
rep.close()
print('ok', flush=True)
