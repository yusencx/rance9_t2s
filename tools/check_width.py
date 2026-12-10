# -*- coding: utf-8 -*-
"""验槽宽: 849替罪羊槽原宽 vs 简体字实际墨盒宽(同面字号), 看裁剪风险."""
import mmap, struct, sys, json, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image, ImageDraw, ImageFont
FN = '<GAME_DIR>/Rance9Font.fnl'
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
face = faces[0]; H, TAB = face['h'], face['table']
SIMHEI = 'C:/Windows/Fonts/simhei.ttf'
# face0校准字号: 爾墨盒高->SimHei字号(沿用mass_build逻辑简化: 直接试58)
size = 58
fnt = ImageFont.truetype(SIMHEI, size)
rep = open(r'<PROJECT_ROOT>\work\dbg_width.txt', 'w', encoding='utf-8')
tight = 0
for simp, code in sorted(slot.items(), key=lambda x: x[1]):
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    im = Image.new('L', (200, 200), 0)
    ImageDraw.Draw(im).text((0, 0), simp, font=fnt, fill=255)
    bb = im.getbbox()
    need = (bb[2] - bb[0]) if bb else 0
    # surgeon算法: dx=max(1,(w-cw)//2), 若dx+cw>w则裁
    dx = max(1, (w - need) // 2)
    crop = max(0, dx + need - w)
    flag = 'CROP-%dpx' % crop if crop else 'ok'
    if crop:
        tight += 1
    rep.write('%s slot=%04X w=%d need=%d dx=%d %s\n' % (simp, code, w, need, dx, flag))
rep.write('tight=%d/%d\n' % (tight, len(slot)))
rep.close()
print('tight=%d/%d' % (tight, len(slot)), flush=True)
