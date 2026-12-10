# -*- coding: utf-8 -*-
"""验证: 标点/假名/符号/数字槽, fixed 与 orig 的 dp 是否相同(即保留原字形)."""
import io, json, mmap, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index


def faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    out = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            out.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
    return out


def rec(F, code):
    fh = open(F, 'rb')
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    face = faces(mm)[0]
    idx = fnl_char_to_index(code)
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    mm.close(); fh.close()
    return (w, dp, dc)


O = r'<PROJECT_ROOT>\patch\original\Rance9Font.fnl'
N = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
samples = {'。': 0x8142, '，': 0x8143, '！': 0x8149, '？': 0x8148, '「': 0x8175, '」': 0x8176,
           '【': 0x8179, '】': 0x817A, '・': 0x8145, '゛': 0x814A, 'ー': 0x815B, '～': 0x8160,
           '…': 0x8163, '※': 0x81A6, '★': 0x819A, '●': 0x819C, 'あ': 0x82A0, 'ん': 0x82F1,
           'ア': 0x8341, '１': 0x8250, 'Ａ': 0x8260, '／': 0x815E, '×': 0x817E, '’': 0x8166}
rep = io.open(r'<PROJECT_ROOT>\work\dbg_symchk.txt', 'w', encoding='utf-8')
bad = 0
for ch, code in samples.items():
    ro = rec(O, code)
    rn = rec(N, code)
    same = ro == rn
    if not same:
        bad += 1
    rep.write('%s code=%04X orig=%s new=%s %s\n' % (ch, code, ro, rn, 'OK-保留' if same else 'CHANGED!'))
rep.write('\n符号类改动的=%d/%d\n' % (bad, len(samples)))
# 汉字确认已改
rep.write('\n汉字(应已改):\n')
for ch, code in {'爾': 0x8EA2, '的': 0x9349, '一': 0x88EA}.items():
    ro = rec(O, code)
    rn = rec(N, code)
    rep.write('%s code=%04X orig=%s new=%s %s\n' % (ch, code, ro, rn, 'OK-换皮' if ro != rn else '未改?'))
rep.close()
print('sym_changed=%d' % bad, flush=True)
