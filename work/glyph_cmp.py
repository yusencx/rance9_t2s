import struct, zlib, sys
from PIL import Image
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

def load_faces(mm):
    pos = 16
    nr_fonts = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    faces = []
    for _ in range(nr_fonts):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            faces.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return faces

def get_glyph(mm, face, code):
    idx = fnl_char_to_index(code)
    if idx <= 0 or idx >= face['n']: return None
    p = face['table'] + idx * 10
    w, dp, cs = struct.unpack_from('<HII', mm, p)
    return w, dp, cs

def render(mm, face, code):
    g = get_glyph(mm, face, code)
    if not g: return None
    w, dp, cs = g
    if cs == 0 or w == 0: return None
    try: raw = zlib.decompress(mm[dp:dp+cs])
    except Exception: return None
    h = face['height']
    stride = (w + 31)//32*4
    im = Image.new('L', (w, h), 255)
    px = im.load()
    for y in range(h):
        # 行自下而上
        src_row = h - 1 - y
        base = src_row * stride
        for x in range(w):
            b = raw[base + x//8] if base + x//8 < len(raw) else 0
            if b & (0x80 >> (x % 8)):
                px[x, y] = 0
    return im

path = sys.argv[1]
mm = open(path, 'rb').read()
faces = load_faces(mm)
print('faces', len(faces), 'heights', [f['height'] for f in faces[:6]])
f0 = faces[0]
tests = [(0x82CC, '0x82CC no'), (0x9349, '0x9349 的'), (0x8FEE,'0x8FEE 情'), (0x95F1,'0x95F1 報'), (0x9796,'0x9796 蘭'), (0xE9DD,'0xE9DD 兰slot')]
ims = []
for code, lbl in tests:
    im = render(mm, f0, code)
    if im is None: print(lbl, 'no glyph'); continue
    print('%-16s w=%d h=%d' % (lbl, im.size[0], im.size[1]))
    ims.append((lbl, im))
W = sum(i.size[0]+10 for _, i in ims); H = max(i.size[1] for _, i in ims)
canvas = Image.new('L', (W, H), 200)
x = 0
for lbl, im in ims:
    canvas.paste(im, (x, 0)); x += im.size[0]+10
canvas = canvas.resize((W*3, H*3), Image.NEAREST)
canvas.save(r'<PROJECT_ROOT>\work\glyph_cmp.png')
print('saved')
