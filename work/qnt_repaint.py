# -*- coding: utf-8 -*-
"""豆知識页标题重绘: 把 qnt 图里的「◇基爾蒂・夏普」改画成「◇基露蒂・夏普」。

流程: 解 qnt(RGB+alpha) -> 擦除原标题 -> 用圆体渲染新标题 + 投影 -> 重新 zlib
      -> 重建 qnt 头 -> 交给 afa_repack 替换成员。
字体本机无原件(HG丸ゴシック系), 用最接近的 HGRGE.TTC 近似, 已如实报告。
"""
import os
import struct
import sys
import zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, r'<PROJECT_ROOT>\work')

W = r'<PROJECT_ROOT>\work'
QNT_IN = os.path.join(W, 'mamek_chil.qnt')
QNT_OUT = os.path.join(W, 'mamek_chil_new.qnt')
FONT = r'C:\Windows\Fonts\HGRGE.TTC'
IW, IH = 727, 601
PW, PH = 728, 602

TEXT_OLD = '◇基爾蒂・夏普'
TEXT_NEW = '◇基露蒂・夏普'
SHADOW_DX, SHADOW_DY, SHADOW_A = 4, 5, 55

# 原图各字形单元(由列分析得到; 块A=4字 326..443, 块B=2字 470..530, ・在 452..461)
CELLS = [(326, 355), (355, 385), (385, 415), (415, 444),
         (452, 462),
         (470, 500), (500, 530)]
BOX = (312, 62, 544, 122)      # 擦除区(含投影)


def main():
    blob = open(QNT_IN, 'rb').read()
    hdr = bytearray(blob[:68])
    rgb = bytearray(zlib.decompress(blob[68:172111]))
    alp = bytearray(zlib.decompress(blob[172111:]))
    assert len(rgb) == PW * PH * 3 and len(alp) == PW * IH, (len(rgb), len(alp))

    RGB = Image.frombytes('RGB', (PW, PH), bytes(rgb))
    AL = Image.frombytes('L', (PW, IH), bytes(alp))

    # --- 0) 先量原墨盒(必须在擦除之前!) ---
    pa = AL.load()
    orig = []
    for (a, b) in CELLS:
        ys = [y for y in range(79, 118) for x in range(a, b) if pa[x, y] > 200]
        xs = [x for x in range(a, b) for y in range(79, 118) if pa[x, y] > 200]
        orig.append((min(xs), max(xs), min(ys), max(ys)) if ys else None)
    print('原墨盒:', [(o[0], o[2], o[1] - o[0] + 1, o[3] - o[2] + 1) if o else None for o in orig])

    # --- 1) 擦除原标题(含投影) ---
    x0, y0, x1, y1 = BOX
    blk = Image.new('L', (x1 - x0, y1 - y0), 0)
    AL.paste(blk, (x0, y0))
    RGB.paste(Image.new('RGB', (x1 - x0, y1 - y0), (0, 0, 0)), (x0, y0))

    # --- 2) 逐字渲染: 字号取"墨高最接近原字"者, 底边/左边对齐原墨盒 ---
    canvas = Image.new('L', (PW, IH), 0)          # 字形(不透明)
    for ch, (a, b), ob in zip(TEXT_NEW, CELLS, orig):
        if ob is None:
            continue
        cw = ob[1] - ob[0] + 1          # 原墨盒宽
        chh = ob[3] - ob[2] + 1         # 原墨盒高
        best = None
        for size in range(16, 90):
            f = ImageFont.truetype(FONT, size)
            bb = f.getbbox(ch)
            if not bb or bb[3] - bb[1] < 3 or bb[2] - bb[0] < 3:
                continue
            gw, gh = bb[2] - bb[0], bb[3] - bb[1]
            # 等比缩放到"能填满原墨盒"的字号: 取宽/高两个约束里更小的放大倍数
            best = (size, f, bb, gw, gh)
            if gw >= cw or gh >= chh:
                break
        if best is None:
            continue
        size, f, bb, gw, gh = best
        im = Image.new('L', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), 0)
        ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), ch, font=f, fill=255)
        t = im.crop(im.getbbox())
        # 居中于原墨盒
        px_ = ob[0] + (cw - t.width) // 2
        py_ = ob[2] + (chh - t.height) // 2
        canvas.paste(t, (px_, py_))

    # --- 3) 投影 + 合成 ---
    sh = canvas.filter(ImageFilter.GaussianBlur(2.0))
    sh = sh.point(lambda v: min(255, int(v * SHADOW_A / 255.0)))
    shadow = Image.new('L', (PW, IH), 0)
    shadow.paste(sh, (SHADOW_DX, SHADOW_DY))

    new_alpha = AL.copy()
    # 先铺投影, 再铺字形(字形覆盖投影); 擦除区之外的原像素保持不动
    new_alpha.paste(shadow, (0, 0), shadow.point(lambda v: 255 if v > 0 else 0))
    new_alpha.paste(canvas, (0, 0), canvas.point(lambda v: 255 if v else 0))

    # --- 4) 写回 plane ---
    rgb2 = RGB.tobytes()
    alp2 = new_alpha.tobytes()
    zr = zlib.compress(rgb2, 9)
    za = zlib.compress(alp2, 9)
    out = bytearray(hdr)
    struct.pack_into('<I', out, 36, len(zr))
    struct.pack_into('<I', out, 40, len(za))
    out += zr + za
    open(QNT_OUT, 'wb').write(bytes(out))
    print('qnt: %d -> %d B  (rgb_z %d, alpha_z %d)' %
          (len(blob), len(out), len(zr), len(za)))

    # --- 5) 自检: 重新解码 + 出对比图 ---
    b2 = open(QNT_OUT, 'rb').read()
    r2 = zlib.decompress(b2[68:68 + len(zr)])
    a2 = zlib.decompress(b2[68 + len(zr):])
    assert len(r2) == PW * PH * 3 and len(a2) == PW * IH, (len(r2), len(a2))
    RGB2 = Image.frombytes('RGB', (PW, PH), r2)
    A2 = Image.frombytes('L', (PW, IH), a2)
    for tag, RR, AA in (('old', Image.frombytes('RGB', (PW, PH), bytes(rgb)),
                         Image.frombytes('L', (PW, IH), bytes(alp))), ('new', RGB2, A2)):
        bg = Image.new('RGB', (PW, PH), (255, 255, 255))
        bg.paste(RR.crop((0, 0, PW, IH)), (0, 0), AA)
        c = bg.crop((300, 55, 560, 125))
        c = c.resize((c.width * 3, c.height * 3), Image.LANCZOS)
        c.save(os.path.join(W, 'v_title_%s.png' % tag))
    print('对比图: v_title_old.png / v_title_new.png')
    print('解码自检通过: rgb=%d alpha=%d' % (len(r2), len(a2)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
