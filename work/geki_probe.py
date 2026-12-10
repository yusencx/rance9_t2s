# -*- coding: utf-8 -*-
"""击/撃 排查：码位、映射、ain 实际用法、fnl 字形。"""
import json, io, zlib, struct, re, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image

ROOT = r'<PROJECT_ROOT>'
rep = io.open(ROOT + r'\work\dbg_geki.txt', 'w', encoding='utf-8')


def w(s=''):
    rep.write(s + '\n')


w('=== 1. 相关字的 cp932 码 ===')
for ch in ['撃', '擊', '击', '遊', '游', '攻', '突', '打']:
    try:
        b = ch.encode('cp932')
        w('  %s (U+%04X) cp932=0x%02X%02X' % (ch, ord(ch), b[0], b[1]))
    except Exception as e:
        w('  %s (U+%04X) 无 cp932 码' % (ch, ord(ch)))
for code in (0x8C82, 0x9756, 0x9FE0):
    w('  code 0x%04X -> %r' % (code, bytes([code >> 8, code & 0xFF]).decode('cp932', 'replace')))

w('')
w('=== 2. char_map_v3 / simp_slot_map ===')
cm = json.load(io.open(ROOT + r'\work\char_map_v3.json', encoding='utf-8'))
slot = json.load(io.open(ROOT + r'\work\simp_slot_map.json', encoding='utf-8'))
sinv = {c: ch for ch, c in slot.items()}
for ch in ['撃', '擊', '击', '遊', '游']:
    w('  char_map_v3[%s] = %r' % (ch, cm.get(ch)))
for ch in ['击', '游', '遊', '撃']:
    c = slot.get(ch)
    w('  simp_slot_map[%s] = %s' % (ch, ('0x%04X' % c) if c else None))
w('  slotinv 显示为「击」的码: %s' % [('0x%04X' % c) for c, ch in sinv.items() if ch == '击'])
w('  slotinv 显示为「擊」的码: %s' % [('0x%04X' % c) for c, ch in sinv.items() if ch == '擊'])

w('')
w('=== 3. 部署版 ain 里的 撃/遊撃/游击 ===')
raw = open(ROOT + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
texts = []
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0 or ln > 2000:
        continue
    try:
        texts.append((idx, dec(bytes(body[s:s + ln])).decode('cp932')))
    except Exception:
        pass
w('  MSG1 条数=%d' % len(texts))

for label, needle in [('撃', '撃'), ('遊撃', '遊撃'), ('游击', '游击'), ('攻击', '攻击'), ('撃破', '撃破')]:
    hits = [(ix, t) for ix, t in texts if needle in t]
    w('  「%s」命中 %d 条' % (label, len(hits)))
    for ix, t in hits[:6]:
        w('      [%d] %s' % (ix, t[:70].replace('\n', '@')))
        for m in list(re.finditer(re.escape(needle), t))[:2]:
            a = max(0, m.start() - 1)
            seg = t[a:m.start() + len(needle) + 1]
            w('          ctx=%r  codes=%s' % (seg, ' '.join('0x%04X' % ((ord(c) if ord(c) > 0xFF else ord(c))) for c in seg)))

w('')
w('=== 4. NAME 段里的 撃 ===')
no = body.find(b'NAME')
q = no + 4
ns = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            ns.append(body[q:e].decode('cp932'))
        except Exception:
            pass
    q = e + 1
gk = [s for s in ns if '撃' in s]
w('  NAME 含撃 = %d 条: %s' % (len(gk), gk[:20]))

w('')
w('=== 5. 函数：某码显示成什么 ===')


def fnl_glyph(path, code, face=42):
    d = open(path, 'rb').read()
    p = 16
    nrf = struct.unpack_from('<I', d, p)[0]; p += 4
    faces = []
    for _ in range(nrf):
        nfa = struct.unpack_from('<I', d, p)[0]; p += 4
        for _ in range(nfa):
            h, uk, ng = struct.unpack_from('<III', d, p); p += 12
            t = p; p += ng * 10
            faces.append((h, ng, t))
    h, ng, t = faces[face]
    idx = fnl_char_to_index(code)
    if idx >= ng:
        return None
    ww, dp, cs = struct.unpack_from('<HII', d, t + idx * 10)
    if not cs:
        return None
    raw = zlib.decompress(d[dp:dp + cs])
    st = (ww + 31) // 32 * 4
    hh = len(raw) // st
    im = Image.new('L', (ww, max(hh, 1)), 0)
    px = im.load()
    for y in range(hh):
        for x in range(ww):
            if raw[y * st + x // 8] >> (7 - x % 8) & 1:
                px[x, hh - 1 - y] = 255
    return im


tiles = []
CODES = [('0x8C82', 0x8C82), ('0x9756遊', 0x9756), ('0xE9CF', 0xE9CF)]
for lab, code in CODES:
    a = fnl_glyph(ROOT + r'\patch\original\Rance9Font.fnl', code)
    b = fnl_glyph(ROOT + r'\release\Rance9Font.fnl', code)
    w('  %s: 原版=%s 成品=%s  index=%d' % (lab, None if a is None else a.size, None if b is None else b.size, fnl_char_to_index(code)))
    tiles.append(a); tiles.append(b)
CW = max(t.width for t in tiles if t)
CH = max(t.height for t in tiles if t)
out = Image.new('L', (CW * len(tiles), CH), 40)
for k, t in enumerate(tiles):
    if t:
        out.paste(t, (k * CW, 0))
out.save(ROOT + r'\work\geki_cmp.png')
w('  已存 work/geki_cmp.png  顺序: 8C82原/8C82新, 9756原/9756新, E9CF原/E9CF新')
rep.close()
print('ok')
