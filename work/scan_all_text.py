# -*- coding: utf-8 -*-
"""扫描 ain 全部 MSG 段(MSG1/MSGF), 解出显示文本, 搜按钮关键词; 并把命中串的码位列出。"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
R = r'<PROJECT_ROOT>'
slot = json.load(io.open(R + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
cm = json.load(io.open(R + r'\work\char_map_v3.json', encoding='utf-8'))
rep = json.load(io.open(R + r'\work\variant_fix_report.json', encoding='utf-8'))
tgt = {int(v['code'], 16): v['target'] for v in rep['report'].values()}
KEYS = ['行動', '終了', '結束', 'ターン', '行动', '结束']

body = zlib.decompress(open(R + r'\release\Rance9.ain', 'rb').read()[16:])

def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))

def render(d):
    out = []; codes = []
    j = 0
    while j < len(d):
        b = d[j]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and j + 1 < len(d):
            code = (b << 8) | d[j+1]; j += 2; codes.append(code)
            if code in sinv: out.append(sinv[code])
            else:
                cb = bytes([code >> 8, code & 0xFF])
                try: out.append(cm.get(cb.decode('cp932'), cb.decode('cp932')))
                except Exception: out.append('\ufffd')
        else:
            j += 1; out.append(chr(b) if 32 <= b < 127 else ''); codes.append(None)
    return ''.join(out), codes

o = io.open(R + r'\work\dbg_btn_text.txt', 'w', encoding='utf-8')
total = 0
for tag in [b'MSG1', b'MSGF']:
    i = body.find(tag)
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    hits = 0
    o.write('=== %s 条数=%d @%d ===\n' % (tag.decode(), cnt, i))
    for n in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        s = p; p += ln
        if ln == 0 or ln > 6000:
            continue
        d = dec(bytes(body[s:s+ln]))
        try: txt, codes = render(d)
        except Exception: continue
        for k in KEYS:
            if k in txt:
                hits += 1
                o.write('  [#%d] %s\n    %s\n' % (n, k, txt[:90]))
                h = [('0x%04X->%s' % (c, tgt[c])) for c in codes if c in tgt]
                o.write('    重绘码位: %s\n' % (h if h else '无'))
                break
    o.write('  -- 命中 %d --\n\n' % hits)
    total += hits
o.close()
print('hits=%d' % total)
