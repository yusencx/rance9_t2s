# -*- coding: utf-8 -*-
"""最终一轮: (1)゛槽 orig vs new 字形比对 (2)重复/乱码行 (3)繁体残留(独立大字符集) (4)fnl 76面完整性."""
import io, json, mmap, struct, zlib, re, sys, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
E = {}
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    E[idx] = ''.join(inv.get(c, c) for c in t)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_final_audit.txt', 'w', encoding='utf-8')

# 2) 异常重复: 同一字符连续 8+ 次(排除 …/ー/唔/啊 等语气)
rep.write('=== 连续重复 8+ 次的字符(排除 .,…,ー,♪,～,　) ===\n')
allow = set('…ー♪～　・。，！？')
n = 0
for idx in sorted(E):
    for m in re.finditer(r'(.)\1{7,}', E[idx]):
        if m.group(1) in allow:
            continue
        rep.write('[%d] %r\n' % (idx, E[idx][:60]))
        n += 1
        break
    if n >= 10:
        break

# 3) 繁体残留(独立检测: 常用繁体字形表)
trad = set('們爲與這來時說個國會後過對開實現發學會點種樣點幾내無關係內外邊點')
# 用 OpenCC 反向: s2t 后不同 = 该字是简体; 这里找"含繁体特有字"
TRAD_ONLY = set('們爲與這來時說個國會後過對開實現發學會點種樣幾內無關係邊點錯區門間問題語話資訊電腦網絡遊戲員運動聲響樂書寫讀課認識樂')
n_trad = 0
samp = []
for idx in sorted(E):
    for ch in E[idx]:
        if ch in TRAD_ONLY:
            n_trad += 1
            if len(samp) < 15:
                samp.append((idx, E[idx][:50]))
            break
rep.write('\n=== 繁体特有字残留: %d 行 ===\n' % n_trad)
for idx, t in samp:
    rep.write('[%d] %s\n' % (idx, t))

# 4) fnl 完整性
FN = r'<PROJECT_ROOT>\run\Rance9Font.fnl'
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
size = os.path.getsize(FN)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
rep.write('\n=== fnl ===\nsize=%d magic=%s\nfonts=%d\n' % (size, mm[:4], nr))
faces = 0
bad = 0
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces += 1
        if ng <= 0 or h <= 0:
            bad += 1
        pos += ng * 10
rep.write('faces=%d bad=%d index_end=%#x\n' % (faces, bad, pos))
# 头 filesize
rep.write('header_filesize=%d match=%s\n' % (struct.unpack_from('<I', mm, 8)[0], struct.unpack_from('<I', mm, 8)[0] == size))
mm.close(); fh.close()

# 1) ゛ 槽 orig vs new
rep.write('\n=== 0x814A(゛) orig vs new face0 ===\n')
for F, tag in [(r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl', 'orig'),
               (r'<PROJECT_ROOT>\run\Rance9Font.fnl', 'new')]:
    fh = open(F, 'rb')
    m = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    ps = 16
    nr2 = struct.unpack_from('<i', m, ps)[0]; ps += 4
    nf2 = struct.unpack_from('<i', m, ps)[0]; ps += 4
    h2, uk2, ng2 = struct.unpack_from('<iii', m, ps); ps += 12
    T = ps
    idx = fnl_char_to_index(0x814A)
    w, dp, dc = struct.unpack_from('<HII', m, T + idx * 10)
    if dp:
        r2 = zlib.decompress(bytes(m[dp:dp + dc]))
        st = (w + 31) // 32 * 4
        rows = sum(1 for r3 in range(h2) if any(r2[r3 * st:(r3 + 1) * st]))
        rep.write('%s w=%d dc=%d inkrows=%d\n' % (tag, w, dc, rows))
    m.close()
rep.close()
print('trad=%d dup=%d' % (n_trad, n), flush=True)
