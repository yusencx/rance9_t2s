# -*- coding: utf-8 -*-
"""验证new ain: 重解MSG1, 确认标记码位置 + 条目数/长度一致."""
import io, json, struct, zlib
for tag, path in (('orig', r'<PROJECT_ROOT>\run\Rance9.ain'),
                  ('new', r'<PROJECT_ROOT>\run\Rance9.ain.new')):
    raw = open(path, 'rb').read()
    assert raw[:3] == b'AI2', tag
    f1, f2 = struct.unpack_from('<II', raw, 8)
    body = zlib.decompress(raw[16:])
    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    rep0 = io.open(r'<PROJECT_ROOT>\work\dbg_ainverify.txt', 'a', encoding='utf-8')
    rep0.write('%s file=%d f8=%d f12=%d real_dec=%d cnt=%d\n' % (tag, len(raw), f1, f2, len(body), cnt))
    rep0.close()
# 抽查: new里9条规则的标记码出现次数
markers = json.load(io.open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.new', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))
for k, code in markers.items():
    mb = struct.pack('>H', code)
    emb = enc(mb)
    rep2 = io.open(r'<PROJECT_ROOT>\work\dbg_markercount.txt', 'a', encoding='utf-8')
    rep2.write('%s %04X count=%d\n' % (k, code, bytes(body).count(emb)))
    rep2.close()
