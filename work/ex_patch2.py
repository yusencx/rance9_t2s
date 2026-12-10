# -*- coding: utf-8 -*-
"""ex_patch2.py —— 按"显示文本"替换 .ex 人名 (等长), 重新压缩.
方法: 明文 -> token(每 token 一字) -> 显示文本(char_map) -> 替换 -> 回字节 -> zlib -> 逆置换.
比字节硬拼更稳, 且天然保证对齐与等长.
"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_expatch2.txt', 'w', encoding='utf-8')

SRC = PROJ + r'\run\Rance9.ex'
OUT = W + r'\Rance9.ex.new'

# ---- 置换表 ----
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

data = open(SRC, 'rb').read()
csize = struct.unpack_from('<I', data, 24)[0]
usize = struct.unpack_from('<I', data, 28)[0]
plain = zlib.decompress(bytes(tab[b] for b in data[32:32 + csize]))
rep.write('原明文 %d B (声明 %d)\n' % (len(plain), usize))

slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))    # 字->码
cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))      # 字->显示字

def enc_ch(ch):
    """显示目标字 -> 2 字节码 (cp932 优先, 否则替位槽)."""
    try:
        b = ch.encode('cp932')
        if len(b) == 2 and b[0] >= 0x81:
            return b, 'cp932'
    except Exception:
        pass
    c = slot.get(ch)
    if c is None:
        return None, None
    return bytes([c >> 8, c & 0xFF]), 'slot'


# ---- 解析明文为 token ----
toks = []     # (字节, 显示字)
i = 0
n = len(plain)
while i < n:
    b0 = plain[i]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and i + 1 < n:
        b = plain[i:i + 2]
        try:
            sh = cmap.get(b.decode('cp932'), b.decode('cp932'))
        except Exception:
            sh = None
        toks.append((b, sh))
        i += 2
    else:
        toks.append((plain[i:i + 1], chr(b0)))
        i += 1
rep.write('token %d\n' % len(toks))
s = ''.join(t[1] if t[1] else '\x00' for t in toks)

# ---- 替换表 (显示文本层) ----
REPL = [
    ('皮古', '琵歌'), ('基尔蒂', '琪尔蒂'), ('基露蒂', '琪尔蒂'), ('利克', '里克'),
    ('希拉', '席拉'), ('身分', '身份'), ('喀拉', '卡拉'),
    ('喀斯塔姆', '卡斯塔姆'), ('喀斯塔德', '卡斯塔德'),
    ('喀丽特', '卡丽特'), ('喀勒明克', '卡勒明克'),
    ('托喀勒', '托卡勒'), ('阿尔喀涅兹', '阿尔卡涅兹'),
]

# 预先算好目标字节
enc_cache = {}
for src, dst in REPL:
    assert len(src) == len(dst), src
    bs = []
    ok = True
    for ch in dst:
        b, how = enc_ch(ch)
        if b is None:
            ok = False
            break
        bs.append(b)
    enc_cache[dst] = (bs, ok)
    rep.write('[%s -> %s] 目标可编码: %s\n' % (src, dst, ok))

# 显示文本 -> token 索引 映射
# 注意: 显示文本 s 与 toks 一一对应 (cmap 单字对单字)
assert len(s) == len(toks), (len(s), len(toks))

buf = list(toks)
rep.write('\n=== 替换 ===\n')
total = 0
for src, dst in REPL:
    bs, ok = enc_cache[dst]
    if not ok:
        rep.write('[%s] 目标无法编码, 跳过\n' % dst)
        continue
    cnt = 0
    pos = 0
    while True:
        p = s.find(src, pos)
        if p < 0:
            break
        # 替换 buf[p:p+len(src)]
        for k in range(len(src)):
            buf[p + k] = (bs[k], dst[k])
        cnt += 1
        pos = p + len(src)      # 不重叠扫描, 避免同一段被重复覆盖
    rep.write('[%s -> %s] %d 处\n' % (src, dst, cnt))
    total += cnt
rep.write('合计 %d 处\n' % total)

new_plain = b''.join(t[0] for t in buf)
rep.write('新明文长 %d (原 %d, %s)\n' % (
    len(new_plain), len(plain), '等长' if len(new_plain) == len(plain) else '★不等长'))

# 差异统计
diffs = [k for k in range(len(plain)) if plain[k] != new_plain[k]]
rep.write('差异字节 %d\n' % len(diffs))

# ---- 压缩 ----
new_enc = bytes(inv[b] for b in zlib.compress(new_plain, 9))
head = bytearray(data[:32])
struct.pack_into('<I', head, 24, len(new_enc))
struct.pack_into('<I', head, 28, len(new_plain))
newfile = bytes(head) + new_enc
open(OUT, 'wb').write(newfile)

# ---- 回解验证 ----
chk = zlib.decompress(bytes(tab[b] for b in newfile[32:32 + struct.unpack_from('<I', newfile, 24)[0]]))
rep.write('回解一致: %s\n' % (chk == new_plain))
rep.write('新 .ex %d B (原 %d B, %+d)\n' % (len(newfile), len(data), len(newfile) - len(data)))

# ---- 替位码占用检查 ----
_used = set()
j = 0
while j < len(plain):
    b0 = plain[j]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(plain):
        _used.add((b0 << 8) | plain[j + 1]); j += 2
    else:
        j += 1
_sv = set(slot.values())
rep.write('\n=== 用到的替位码是否与 .ex 原有内容冲突 ===\n')
conf = 0
for src, dst in REPL:
    bs, ok = enc_cache[dst]
    if not ok:
        continue
    for k, b in enumerate(bs):
        c = (b[0] << 8) | b[1]
        if c in _sv and c in _used:
            rep.write('  ★ %s 用 %04X 已占用\n' % (dst[k], c)); conf += 1
rep.write('冲突 %d\n' % conf)

# ---- 替换后回读 ----
rep.write('\n=== 替换后回读显示文本 ===\n')
t1 = []
i = 0
while i < len(new_plain):
    b0 = new_plain[i]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and i + 1 < len(new_plain):
        try:
            t1.append(cmap.get(new_plain[i:i + 2].decode('cp932'), '?'))
        except Exception:
            t1.append('?')
        i += 2
    else:
        t1.append(chr(b0)); i += 1
s2 = ''.join(t1)
for src, dst in REPL:
    rep.write('  "%s" 残留 %d 次 | "%s" 出现 %d 次\n' % (src, s2.count(src), dst, s2.count(dst)))
rep.close()
print('done  total=%d  newsize=%d' % (total, len(newfile)))
