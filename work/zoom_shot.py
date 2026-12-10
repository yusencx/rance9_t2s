# -*- coding: utf-8 -*-
"""放大截图里的标题区与按钮区，判定「基爾蒂」还是「基露蒂」。"""
from PIL import Image
import os

SRC = r'<HOME>\Desktop\屏幕截图 2026-09-11 201336.png'
OUT = r'<PROJECT_ROOT>\work'
im = Image.open(SRC).convert('RGB')
W, H = im.size
print('size =', W, H)

regions = {
    'crop_title': (0.25, 0.17, 0.95, 0.30),   # ◇人名・姓 标题带
    'crop_btn':   (0.72, 0.00, 1.00, 0.07),   # 右上角按钮
    'crop_body1': (0.20, 0.33, 1.00, 0.48),   # 正文前几行
}
for name, (a, b, c, d) in regions.items():
    box = (int(a * W), int(b * H), int(c * W), int(d * H))
    cr = im.crop(box)
    s = 4 if name != 'crop_body1' else 2
    cr = cr.resize((cr.width * s, cr.height * s), Image.LANCZOS)
    p = os.path.join(OUT, name + '.png')
    cr.save(p)
    print(name, box, '->', cr.size, p)
