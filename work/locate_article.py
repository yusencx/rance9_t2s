# -*- coding: utf-8 -*-
"""locate_article.py —— 定位豆知識正文(如"基爾蒂·夏普"页)的存储位置与用码."""
import io, json, struct, zlib

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_locate.txt', 'w', encoding='utf-8')

NEEDLE = '親衛隊小隊長'      # 正文特征串(假繁中=繁体形存码, 显示经 fnl 换皮成简体)
NEEDLE2 = '王国亲卫队'


def show(tag, blob, enc='cp932'):
    b = NEEDLE.encode(enc)
    idxs = []
    q = 0
    while True:
        i = blob.find(b, q)
        if i < 0:
            break
        idxs.append(i)
        q = i + 1
    rep.write('%s: 命中 %d 处 @ %s\n' % (tag, len(idxs), [hex(x) for x in idxs[:8]]))
    for i in idxs[:3]:
        # 找所在串边界(NUL)
        s = blob.rfind(b'\x00', max(0, i - 600), i)
        e = blob.find(b'\x00', i, i + 900)
        seg = blob[s + 1:e]
        rep.write('  --- @0x%X ---\n' % i)
        try:
            rep.write('  %s\n' % seg.decode('cp932', 'replace'))
        except Exception as ex:
            rep.write('  decode fail %s\n' % ex)
        # 逐字符列码位
        j = 0
        row = []
        while j < len(seg):
            b0 = seg[j]
            if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(seg):
                code = (b0 << 8) | seg[j + 1]
                ch = seg[j:j + 2].decode('cp932', 'replace')
                row.append('%02X%02X:%s' % (b0, seg[j + 1], ch))
                j += 2
            else:
                row.append('%02X:%s' % (b0, chr(b0) if 32 <= b0 < 127 else '.'))
                j += 1
        rep.write('  CODE: %s\n' % ' '.join(row))


# 1) .ex 解码体
ex = open(W + r'\Rance9.ex.dec', 'rb').read()
rep.write('=== Rance9.ex.dec (%d B) ===\n' % len(ex))
show('ex', ex)

# 2) ain
ain = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(ain[16:])
rep.write('\n=== ain 明文 (%d B) ===\n' % len(body))
show('ain(body)', body)
rep.close()
print('done')
