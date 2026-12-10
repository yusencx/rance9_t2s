# -*- coding: utf-8 -*-
"""ex_patch.py —— 把 ain 的人名规则应用到 .ex 文本层, 重新压缩 .ex.
不部署: 只产出 work/Rance9.ex.new 并做往返验证.
编码 = 明文 -> zlib -> 逆置换; 解码 = 置换 -> zlib解压 (libsys4/ex.c).
"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_expatch.txt', 'w', encoding='utf-8')

SRC = PROJ + r'\run\Rance9.ex'
OUT = W + r'\Rance9.ex.new'


def make_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = (i & 0x55) + ((i >> 1) & 0x55)
        tmp = (tmp & 0x33) + ((tmp >> 2) & 0x33)
        tmp = (tmp & 0x0F) + ((tmp >> 4) & 0x0F)
        if (tmp & 1) == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


tab = make_table()
inv = bytearray(256)
for i, v in enumerate(tab):
    inv[v] = i
rep.write('tab 双射: %s (len(set)=%d)\n' % (len(set(tab)) == 256, len(set(tab))))

data = open(SRC, 'rb').read()
nr_blocks = struct.unpack_from('<I', data, 16)[0]
csize = struct.unpack_from('<I', data, 24)[0]
usize = struct.unpack_from('<I', data, 28)[0]
rep.write('nr_blocks=%d csize=%d usize=%d filesize=%d avail=%d\n' % (
    nr_blocks, csize, usize, len(data), len(data) - 32))
rep.write('head=%s\n' % ' '.join('%02X' % b for b in data[:32]))

# --- 往返基准: 解 -> 编 -> 解 ---
enc0 = data[32:32 + csize]
plain = zlib.decompress(bytes(tab[b] for b in enc0))
rep.write('原明文 %d B (头声明 usize=%d %s)\n' % (
    len(plain), usize, 'OK' if len(plain) == usize else '★不符'))

re_enc = bytes(inv[b] for b in zlib.compress(plain, 9))
re_plain = zlib.decompress(bytes(tab[b] for b in re_enc))
rep.write('往返(重压缩) 一致: %s  新压缩长=%d (原 %d)\n' % (
    re_plain == plain, len(re_enc), csize))

# --- 目标字在 fnl 中是否已绘制 ---
sys.path.insert(0, W)
TARGETS = [('琵', 0x94FA), ('歌', 0x89CC), ('露', 0x9849), ('里', 0x97A2),
           ('席', 0x90C8), ('份', 0xE9F9), ('卡', 0xE9B9), ('库', 0xE89A)]


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    fs = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            fs.append({'table': pos, 'n': ng}); pos += ng * 10
    return fs


mc = open(PROJ + r'\run\Rance9Font.fnl', 'rb').read()
fc = load_faces(mc)
rep.write('\n=== 目标字在当前 fnl 中是否已绘制 ===\n')
for ch, code in TARGETS:
    idx = fnl_char_to_index(code)
    drawn = 0
    for f in fc:
        if 0 <= idx < f['n']:
            w, dp, cs = struct.unpack_from('<HII', mc, f['table'] + idx * 10)
            if cs:
                drawn += 1
    rep.write('  %s %04X  绘于 %d/76 面 %s\n' % (ch, code, drawn, 'OK' if drawn > 0 else '★未绘制!'))

# --- 应用替换 ---
REPL = [
    ('皮古', '琵歌', bytes.fromhex('94E78CC3'), bytes.fromhex('94FA89CC')),
    ('基爾蒂', '基露蒂', bytes.fromhex('8AEE8EA2E4DA'), bytes.fromhex('8AEE9849E4DA')),
    ('利克', '里克', bytes.fromhex('97988D8E'), bytes.fromhex('97A28D8E')),
    ('希拉', '席拉', bytes.fromhex('8AF39D66'), bytes.fromhex('90C89D66')),
    ('身分', '身份', bytes.fromhex('906795AA'), bytes.fromhex('9067E9F9')),
    ('喀拉', '卡拉', bytes.fromhex('9A5C9D66'), bytes.fromhex('E9B99D66')),
    ('喀斯塔姆', '卡斯塔姆', bytes.fromhex('9A5C8E7A93839B47'), bytes.fromhex('E9B98E7A93839B47')),
    ('喀丽特', '卡丽特', bytes.fromhex('9A5C97ED93C1'), bytes.fromhex('E9B997ED93C1')),
    ('米拉庫爾', '米拉库露', bytes.fromhex('95C49D668CC98EA2'), bytes.fromhex('95C49D668CC99849')),
]

# --- 目标替位码在 .ex 原明文中的占用检查 ---
_sm = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))
_slotvals = set(_sm.values())
_used = set()
_j = 0
while _j < len(plain):
    _b0 = plain[_j]
    if (0x81 <= _b0 <= 0x9F or 0xE0 <= _b0 <= 0xFC) and _j + 1 < len(plain):
        _used.add((_b0 << 8) | plain[_j + 1]); _j += 2
    else:
        _j += 1
rep.write('\n=== 本批替换用到的替位码, 在 .ex 原明文中是否已占用 ===\n')
_conf = 0
for src, dst, sb, tb in REPL:
    for k in range(0, len(tb), 2):
        c = (tb[k] << 8) | tb[k + 1]
        if c in _slotvals:
            if c in _used:
                _conf += 1
                rep.write('  ★ %s 的码 %04X 已占用!\n' % (dst[k // 2], c))
            else:
                rep.write('  %s 的码 %04X: OK 未占用\n' % (dst[k // 2], c))
rep.write('替位码冲突 %d 个\n' % _conf)

# 对齐边界集合
bounds = set()
j = 0
n = len(plain)
while j < n:
    bounds.add(j)
    b0 = plain[j]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < n:
        j += 2
    else:
        j += 1
bounds.add(n)
rep.write('\n对齐边界 %d 个\n' % len(bounds))

buf = bytearray(plain)
rep.write('\n=== 替换 ===\n')
grand = 0
for src, dst, sb, tb in REPL:
    assert len(sb) == len(tb), src
    hits = []
    q = 0
    while True:
        i = buf.find(sb, q)
        if i < 0:
            break
        if i in bounds and (i + len(sb)) in bounds:
            hits.append(i)
        else:
            rep.write('  [%s] @0x%X 非对齐, 跳过\n' % (src, i))
        q = i + 1
    for i in hits:
        buf[i:i + len(tb)] = tb
    rep.write('[%s -> %s] 替换 %d 处\n' % (src, dst, len(hits)))
    grand += len(hits)
rep.write('合计 %d 处\n' % grand)

new_plain = bytes(buf)

# --- 编码新 .ex ---
new_enc = bytes(inv[b] for b in zlib.compress(new_plain, 9))
head = bytearray(data[:32])
struct.pack_into('<I', head, 24, len(new_enc))
struct.pack_into('<I', head, 28, len(new_plain))
newfile = bytes(head) + new_enc
open(OUT, 'wb').write(newfile)
rep.write('\n新 .ex: %d B (原 %d B, %+d)\n' % (
    len(newfile), len(data), len(newfile) - len(data)))

# --- 验证: 解新文件 -> 应等于 new_plain ---
chk_enc = newfile[32:32 + struct.unpack_from('<I', newfile, 24)[0]]
chk = zlib.decompress(bytes(tab[b] for b in chk_enc))
rep.write('新文件回解一致: %s\n' % (chk == new_plain))
# 与旧明文的差异统计
diff = sum(1 for a, b in zip(plain, new_plain) if a != b)
rep.write('新旧明文差异字节 = %d (预期 = 各处替换字节数之和)\n' % diff)

# 替换后回读, 确认目标串出现
for src, dst, sb, tb in REPL:
    try:
        db = dst.encode('cp932')
    except Exception:
        db = tb
    rep.write('  目标"%s" 出现 %d 次\n' % (dst, new_plain.count(tb)))
rep.close()
print('done  replaced=%d  newsize=%d' % (grand, len(newfile)))
