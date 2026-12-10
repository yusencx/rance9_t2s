# -*- coding: utf-8 -*-
"""查: paint map 里 0x8145 被分到哪个字 + 该字的 has_glyph."""
import io, json, os
import opencc
from PIL import Image, ImageDraw, ImageFont
cc = opencc.OpenCC('t2s')
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
text = json.load(open(r'<PROJECT_ROOT>\work\text_chars.json', encoding='utf-8'))
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
rep = open(r'<PROJECT_ROOT>\work\dbg_8145.txt', 'w', encoding='utf-8')
# used里谁映射8145
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2 and (b[0] << 8 | b[1]) == 0x8145:
        rep.write('used: %r -> cc %r\n' % (ch, cc.convert(ch)))
for ch in text:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2 and (b[0] << 8 | b[1]) == 0x8145:
        rep.write('text: %r -> cc %r\n' % (ch, cc.convert(ch)))


def has_glyph(ch):
    for size in (48, 40):
        ref = Image.new('L', (80, 80), 0)
        ImageDraw.Draw(ref).text((0, 0), '\ue123', font=ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', size), fill=255)
        im = Image.new('L', (80, 80), 0)
        ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', size), fill=255)
        if im.getbbox() is None:
            rep.write('  %r size%d no-bbox\n' % (ch, size))
            return False
        rep.write('  %r size%d eqnotdef=%s bbox=%s\n' % (ch, size, im.tobytes() == ref.tobytes(), im.getbbox()))
    return True


for ch in ['・', '·']:
    rep.write('has_glyph %r => %s\n' % (ch, has_glyph(ch)))
rep.close()
print('ok', flush=True)
