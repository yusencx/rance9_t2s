# -*- coding: utf-8 -*-
"""测: SimHei里 '·' '・' '' 等的has_glyph判定 + 墨盒特征."""
from PIL import Image, ImageDraw, ImageFont
rep = open(r'<PROJECT_ROOT>\work\dbg_tofu.txt', 'w', encoding='utf-8')
f48 = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 48)
f40 = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 40)
for ch in ['·', '・', '　', '・', '一', '口', '日', '。', '，']:
    im = Image.new('L', (64, 64), 0)
    ImageDraw.Draw(im).text((0, 0), ch, font=f48, fill=255)
    bb = im.getbbox()
    im2 = Image.new('L', (64, 64), 0)
    ImageDraw.Draw(im2).text((0, 0), ch, font=f40, fill=255)
    bb2 = im2.getbbox()
    rep.write('%r U+%04X bb48=%s bb40=%s\n' % (ch, ord(ch), bb, bb2))
rep.close()
print('ok', flush=True)
