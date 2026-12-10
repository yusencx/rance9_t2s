# -*- coding: utf-8 -*-
"""ex_residual.py —— 全量扫描 .ex 文本层: 找出"未换皮 且 OpenCC t2s 形不同"的字符,
即当前仍显示为繁体/日文形的残留, 并按语境(中文/日文)分类."""
import io, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
from opencc import OpenCC

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_ex_residual.txt', 'w', encoding='utf-8')
cc = OpenCC('t2s')

ex = open(W + r'\Rance9.ex.dec', 'rb').read()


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


mo = open(PROJ + r'\patch\original\Rance9Font.fnl', 'rb').read()
mc = open(PROJ + r'\run\Rance9Font.fnl', 'rb').read()
fo, fc = load_faces(mo), load_faces(mc)
NF = min(len(fo), len(fc))
_pcache = {}


def painted(code):
    if code in _pcache:
        return _pcache[code]
    idx = fnl_char_to_index(code)
    r = None
    if idx > 0:
        r = False
        for fi in range(NF):
            tv, tc, n = fo[fi]['table'], fc[fi]['table'], fo[fi]['n']
            if idx >= n:
                continue
            w1, d1, c1 = struct.unpack_from('<HII', mo, tv + idx * 10)
            w2, d2, c2 = struct.unpack_from('<HII', mc, tc + idx * 10)
            if (w1, c1) != (w2, c2):
                r = True
                break
            if c1 and zlib.decompress(mo[d1:d1 + c1]) != zlib.decompress(mc[d2:d2 + c2]):
                r = True
                break
    _pcache[code] = r
    return r


KANA = lambda s: any(0x3040 <= ord(c) <= 0x30FF for c in s)
CN_HINT = set('的了是在这那不有我你他们个与来时就都也很会被把让给对从而且但所以呢吧啊吗')
CN_PUNCT = set('，。！？、「」『』（）【】；：·')


def is_cn(s):
    if KANA(s):
        return False
    return bool(set(s) & CN_HINT) or bool(set(s) & CN_PUNCT)


# 拆 .ex 为 NUL 分隔串
strs = []
q = 0
n = len(ex)
while q < n:
    e = ex.find(b'\x00', q)
    if e < 0:
        e = n
    s = ex[q:e]
    if 2 <= len(s):
        try:
            strs.append((q, s.decode('cp932')))
        except Exception:
            pass
    q = e + 1
rep.write('.ex 串数 = %d\n' % len(strs))

# 统计: code -> set(语境类别)
hit_cn, hit_jp, hit_oth = {}, {}, {}
for off, s in strs:
    j = 0
    while j < len(s):
        ch = s[j]
        cp = ord(ch)
        is_cjk = (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF)
        if is_cjk and cc.convert(ch) != ch:
            # 找该字所在字节码
            code = None
            try:
                bb = ch.encode('cp932')
                if len(bb) == 2:
                    code = (bb[0] << 8) | bb[1]
            except Exception:
                pass
            if code is not None and painted(code) is False:
                d = hit_cn if is_cn(s) else (hit_jp if KANA(s) else hit_oth)
                d.setdefault(code, set()).add(s)
        j += 1

rep.write('\n=== 未换皮 且 t2s 可简化的 CJK 字符 ===\n')
rep.write('中文语境 %d 个 / 日文语境 %d 个 / 其他 %d 个\n\n' % (
    len(hit_cn), len(hit_jp), len(hit_oth)))


def dump(d, tag):
    rep.write('----- %s (%d) -----\n' % (tag, len(d)))
    for code in sorted(d):
        ch = bytes([code >> 8, code & 0xFF]).decode('cp932', 'replace')
        ctx = list(d[code])[:3]
        rep.write('%04X %s -> %s   出现%d串\n' % (
            code, ch, cc.convert(ch), len(d[code])))
        for c in ctx:
            rep.write('      | %s\n' % c[:80])
    rep.write('\n')


dump(hit_cn, '中文语境 -> 可换皮')
dump(hit_oth, '其他(无中文特征, 无假名) -> 待人工判')
dump(hit_jp, '日文语境 -> 勿动')
rep.close()
print('cn=%d jp=%d oth=%d' % (len(hit_cn), len(hit_jp), len(hit_oth)))
