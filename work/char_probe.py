# -*- coding: utf-8 -*-
"""把标题逐字切出来放大，确认第 4 字到底是「爾」还是「露」，并对比正文字体风格。"""
from PIL import Image
import os

SRC = r'<HOME>\Desktop\屏幕截图 2026-09-11 201336.png'
OUT = r'<PROJECT_ROOT>\work'
im = Image.open(SRC).convert('RGB')
W, H = im.size

# 标题带大致 y=130..160；逐字横切
y0, y1 = 122, 168
xs = {'c1_q': 300, 'c2_ji': 330, 'c3_x': 360, 'c4_di': 390, 'c5_dot': 420, 'c6_xia': 450, 'c7_pu': 480}
for name, x in xs.items():
    box = (x, y0, x + 34, y1)
    cr = im.crop(box)
    cr = cr.resize((cr.width * 10, cr.height * 10), Image.LANCZOS)
    cr.save(os.path.join(OUT, 't_' + name + '.png'))
    print('t_%s -> %s' % (name, cr.size))
# 整条标题带超高放大
cr = im.crop((280, 118, 530, 172))
cr = cr.resize((cr.width * 6, cr.height * 6), Image.LANCZOS)
cr.save(os.path.join(OUT, 't_all.png'))
print('t_all ->', cr.size)
# 正文一个字的放大（作字体风格对照）
cr = im.crop((180, 210, 250, 245))
cr = cr.resize((cr.width * 8, cr.height * 8), Image.LANCZOS)
cr.save(os.path.join(OUT, 'b_all.png'))
print('b_all ->', cr.size)
