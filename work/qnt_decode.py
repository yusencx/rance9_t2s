# -*- coding: utf-8 -*-
"""解 QNT v2：定位 zlib 流，还原 727x601 的页面图，看标题是不是烤在图里。"""
import struct, zlib, os
from PIL import Image

OUT = r'<PROJECT_ROOT>\work'
blob = open(os.path.join(OUT, 'mamek_chil.qnt'), 'rb').read()
print('size=%d' % len(blob))
print('header:', ' '.join('%02X' % c for c in blob[:68]))
ver = struct.unpack_from('<I', blob, 4)[0]
w = struct.unpack_from('<I', blob, 20)[0]
h = struct.unpack_from('<I', blob, 24)[0]
print('ver=%d w=%d h=%d  期望 RGBA=%d' % (ver, w, h, w * h * 4))

# 找所有 zlib 流
cands = []
for i in range(0, len(blob) - 2):
    if blob[i] == 0x78 and blob[i + 1] in (0x01, 0x5E, 0x9C, 0xDA):
        try:
            d = zlib.decompressobj()
            out = d.decompress(blob[i:])
            if d.eof and len(out) > 1000:
                cands.append((i, len(out)))
        except Exception:
            pass
print('zlib 流候选:', cands[:20], '共', len(cands))

want = w * h * 4
target = [c for c in cands if c[1] == want]
print('长度==%d 的流: %s' % (want, target))
if not target:
    # 也试 RGB / 灰度 / 带 alpha 的其它尺寸
    for c in cands[:10]:
        n = c[1]
        print('   off=%d len=%d  (%d/%d/%d 字节每像素?)' % (c[0], n, n // (w * h) if w * h else 0,
              n // (w * h * 4) if w * h else 0, n // (w * h * 3) if w * h else 0))

sel = target or (cands[:1] and [max(cands, key=lambda x: x[1])])
if sel:
    off, n = sel[0]
    d = zlib.decompress(blob[off:])
    print('选中 off=%d len=%d' % (off, n))
    if n == want:
        im = Image.frombytes('RGBA', (w, h), d)
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        im.save(os.path.join(OUT, 'mamek_chil.png'))
        print('saved mamek_chil.png', im.size)
    else:
        open(os.path.join(OUT, 'mamek_chil.bin'), 'wb').write(d)
        print('dumped raw bin, 需要再判格式')
