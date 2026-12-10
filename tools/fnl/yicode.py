# -*- coding: utf-8 -*-
"""看'一'槽(0x88EA? 不, codes里 一=E5?? 查): [719]里'一'位字节88EA? 不对.
[719] codes: 如9440 果89CA 可89C2 以88C8 的9349 话EDE5 还EDDB 请EDF5 辅EDC6 导EDC5 一88EA 下89BA 剑EDC4 术EDC3 !8149
'一'位=88EA. 看fixed fnl里88EA槽画的什么(各面), 以及EDE5(话)/EDDB(还)槽."""
import mmap, struct, sys, zlib, json
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from PIL import Image
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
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
print('faces', len(faces), flush=True)
rep = open(r'<PROJECT_ROOT>\work\dbg_yicode.txt', 'w', encoding='utf-8')
for code, tag in [(0x88EA, 'yi?'), (0xEDE5, 'hua'), (0xEDDB, 'hai'), (0x9440, 'ru')]:
    idx = fnl_char_to_index(code)
    rep.write('code=%04X tag=%s slotowner=%s idx=%d\n' % (code, tag, inv.get(code, '-'), idx))
    for fi in [0, 30, 50, 75]:
        face = faces[fi]; H, TAB = face['h'], face['table']
        w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
        rep.write('  face%d H=%d w=%d dp=%d dc=%d\n' % (fi, H, w, dp, dc))
rep.close()
# 渲染 face0 的 88EA 看画的什么
face = faces[0]; H, TAB = face['h'], face['table']
tiles = []
for code in [0x88EA, 0x9440]:
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    raw = zlib.decompress(bytes(mm[dp:dp + dc]))
    stride = (w + 31) // 32 * 4
    im = Image.new('1', (stride * 8, H))
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = raw[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 1
    tiles.append(im)
W = max(t.width for t in tiles)
grid = Image.new('1', (len(tiles) * (W + 4), H + 8), 0)
for i, t in enumerate(tiles):
    grid.paste(t, (i * (W + 4), 4))
grid = grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\dbg_yicode.png')
print('saved', flush=True)
