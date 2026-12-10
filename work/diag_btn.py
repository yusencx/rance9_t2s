# -*- coding: utf-8 -*-
"""诊断「行动结束按钮消失」: 全量对比 prev97 vs 现状 的每一条字形记录。

关注点:
  A) 除 97 个目标码位外, 是否还有别的码位记录被改动 (= 意外破坏)
  B) 目标码位中, 是否有「原本 cs==0(无字形) 但现在被画了字」的面 (= 在不该有字的地方塞了字)
  C) 目标码位中, 是否有「原本有字形但这次没画」的面 (= 字形丢失)
  D) 所有记录的 dp+cs 是否都在文件内
"""
import io
import json
import mmap
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M

R = r'<PROJECT_ROOT>'
OLD = R + r'\work\Rance9Font.prev97.fnl'
NEW = R + r'\patch\fixed\Rance9Font.fnl'

rep = json.load(io.open(R + r'\work\variant_fix_report.json', encoding='utf-8'))
targets = {int(v['code'], 16): (k, v['target'], v['n']) for k, v in rep['report'].items()}

fo = open(OLD, 'rb'); mo = mmap.mmap(fo.fileno(), 0, access=mmap.ACCESS_READ)
fn = open(NEW, 'rb'); mn = mmap.mmap(fn.fileno(), 0, access=mmap.ACCESS_READ)
old_eof, new_eof = len(mo), len(mn)

fo2 = M.load_faces(mo)
fn2 = M.load_faces(mn)
faces_o, faces_n = M.load_faces(mo), M.load_faces(mn)

out = io.open(R + r'\work\dbg_btn_diag.txt', 'w', encoding='utf-8')

# ---- A) 全量记录对比 ----
changed_codes = set()
rec_diffs = 0
for idx in range(8994):
    for fi in range(len(faces_o)):
        ro = faces_o[fi]['table'] + idx * 10
        rn = faces_n[fi]['table'] + idx * 10
        a = mo[ro:ro + 10]
        b = mn[rn:rn + 10]
        if a != b:
            rec_diffs += 1
            changed_codes.add(idx)
out.write('A) 记录值与改前不同的 (码位索引, 非字符码) 个数 = %d\n' % len(changed_codes))
out.write('   记录条数 = %d\n' % rec_diffs)

# 把 idx 反解回字符码
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
import fnl_index
rev = {}
for code in list(range(0x8000, 0x10000)):
    try:
        rev.setdefault(fnl_index.fnl_char_to_index(code), code)
    except Exception:
        pass
# 更可靠: 直接用源码里的表
try:
    from fnl_index import fnl_char_to_index as f2i
    import inspect
    src = inspect.getsource(fnl_index)
    out.write('   (fnl_index 源码行数 %d)\n' % len(src.splitlines()))
except Exception as e:
    out.write('   %s\n' % e)

# 用 mass_build_surgeon 里可能存在的反向表
inv = None
for name in ('INDEX_TO_CHAR', 'IDX2CH', 'REV', 'index_to_char'):
    if hasattr(M, name):
        inv = getattr(M, name)
        out.write('   找到反向表: %s\n' % name)
        break
if inv is None:
    import fnl_index as FI
    for name in ('INDEX_TO_CHAR', 'IDX2CH', 'REV', 'index_to_char'):
        if hasattr(FI, name):
            inv = getattr(FI, name)
            out.write('   找到反向表(fnl_index): %s\n' % name)
            break

def idx2code(idx):
    if inv:
        v = inv.get(idx)
        if v is not None:
            return v
    for code in range(0x8000, 0x10000):
        try:
            if f2i(code) == idx:
                return code
        except Exception:
            pass
    return None

extra = []
for idx in sorted(changed_codes):
    if idx in targets_by_idx if False else False:
        pass
tgt_idx = {fnl_index.fnl_char_to_index(c) for c in targets}
for idx in sorted(changed_codes):
    if idx not in tgt_idx:
        extra.append(idx)
out.write('   其中属于 97 个目标码位的 = %d\n' % len(changed_codes & tgt_idx))
out.write('   **不属于目标的意外改动 = %d**\n' % len(extra))
for idx in extra[:40]:
    code = idx2code(idx)
    out.write('      idx=%d code=%s\n' % (idx, ('0x%04X' % code) if code else '?'))

# ---- B/C/D) 逐目标码位细查 ----
out.write('\nB/C/D) 逐目标码位:\n')
b_list, c_list, d_bad = [], [], []
for code, (ch, tgt, n) in sorted(targets.items(), key=lambda x: -x[1][2]):
    idx = fnl_index.fnl_char_to_index(code)
    nb = nc = 0
    for fi, face in enumerate(faces_n):
        wo, dpo, cso = struct.unpack_from('<HII', mo, faces_o[fi]['table'] + idx * 10)
        wn, dpn, csn = struct.unpack_from('<HII', mn, faces_n[fi]['table'] + idx * 10)
        if cso == 0 and csn != 0:
            nb += 1                     # 原本无字形 -> 现在有
        if cso != 0 and csn == 0:
            nc += 1                     # 原本有字形 -> 现在无
        if dpn and dpn + csn > new_eof:
            d_bad.append((code, fi))
        # 解压尺寸校验
        if csn:
            try:
                raw = zlib.decompress(bytes(mn[dpn:dpn + csn]))
                if len(raw) != ((wn + 31) // 32 * 4) * face['height']:
                    d_bad.append((code, fi, 'size'))
            except Exception:
                d_bad.append((code, fi, 'unzip'))
    if nb:
        b_list.append((code, ch, nb))
    if nc:
        c_list.append((code, ch, nc))
out.write('  B) 原本 cs==0 现被画上字的面 (码位, 字, 面数):\n')
for code, ch, nb in sorted(b_list, key=lambda x: -x[2]):
    out.write('     0x%04X %s : %d 面\n' % (code, ch, nb))
out.write('  B 合计码位 = %d\n' % len(b_list))
out.write('  C) 原本有字形现在变空的面 (码位, 字, 面数):\n')
for code, ch, nc in sorted(c_list, key=lambda x: -x[2]):
    out.write('     0x%04X %s : %d 面\n' % (code, ch, nc))
out.write('  C 合计码位 = %d\n' % len(c_list))
out.write('  D) 记录/尺寸异常 = %d\n' % len(d_bad))
for x in d_bad[:20]:
    out.write('     %s\n' % (x,))
out.close()
print('done')
