# -*- coding: utf-8 -*-
"""找出「行動結束」按钮文字用的是哪些码位, 并检查它们是否落在本次 97 个重绘目标里。"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

R = r'<PROJECT_ROOT>'
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))
rep = json.load(io.open(R + r'\work\variant_fix_report.json', encoding='utf-8'))
tgt_codes = {int(v['code'], 16) for v in rep['report'].values()}
tgt_map = {int(v['code'], 16): (v['target'], v['n']) for v in rep['report'].values()}

KEYS = ['行動結束', '行動終了', '行動', '終了', '結束', '結束行動', '行動結束（', 'Esc']

def render(raw_bytes):
    """把 MSG1 原始字节按项目规则渲染成显示串, 同时保留 (码位) 序列"""
    out, codes = [], []
    j = 0
    while j < len(raw_bytes):
        b = raw_bytes[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < len(raw_bytes):
            code = (b << 8) | raw_bytes[j+1]; j += 2
            codes.append(code)
            if code in sinv:
                out.append(sinv[code])
            else:
                try: out.append(cm.get(bytes([code >> 8, code & 0xFF]).decode('cp932'),
                                       bytes([code >> 8, code & 0xFF]).decode('cp932')))
                except Exception: out.append('\ufffd')
        else:
            j += 1
            out.append(chr(b) if 32 <= b < 127 else '')
            codes.append(None)
    return ''.join(out), codes

def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))

raw = open(R + r'\release\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
found = []
for n in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 4000:
        continue
    d = dec(bytes(body[s:s + ln]))
    txt, codes = render(d)
    for k in KEYS:
        if k in txt:
            found.append((n, k, txt, codes, d))
            break

o = io.open(R + r'\work\dbg_btn_text.txt', 'w', encoding='utf-8')
o.write('命中 %d 条\n\n' % len(found))
for n, k, txt, codes, d in found[:40]:
    o.write('[#%d] key=%s\n  txt=%s\n' % (n, k, txt[:80]))
    o.write('  bytes=%s\n' % d.hex())
    hits = [(('0x%04X' % c), tgt_map.get(c)) for c in codes if c and c in tgt_codes]
    o.write('  **含重绘码位**: %s\n' % (hits if hits else '无'))
    o.write('\n')
o.close()
print('found=%d' % len(found))
