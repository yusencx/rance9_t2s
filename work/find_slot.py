# -*- coding: utf-8 -*-
"""find_slot.py —— 从 ain 实文本反推无码字(卡/库/份)实际使用的替位码."""
import io, json, zlib, glob, os

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_findslot.txt', 'w', encoding='utf-8')

ain = open(PROJ + r'\run\Rance9.ain', 'rb').read()
body = zlib.decompress(ain[16:])


def codes(blob):
    """对齐扫描 -> 码序列 (2字节返回int>0xFF, 单字节返回原值)."""
    out = []
    j = 0
    n = len(blob)
    while j < n:
        b0 = blob[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < n:
            out.append((b0 << 8) | blob[j + 1])
            j += 2
        else:
            out.append(b0)
            j += 1
    return out


def probe(word, key_ch):
    """在 ain 里找 key_ch, 打印其前一个双字节码."""
    try:
        kb = key_ch.encode('cp932')
    except Exception:
        return
    if len(kb) != 2:
        return
    kcode = (kb[0] << 8) | kb[1]
    # 找 word 的字节序列
    try:
        wb = word.encode('cp932')
    except Exception:
        return
    prev = {}
    q = 0
    while True:
        i = body.find(wb, q)
        if i < 0:
            break
        # 前一个双字节
        if i >= 2:
            c = (body[i - 2] << 8) | body[i - 1]
            if 0x8800 <= c <= 0x9FFF or 0xE000 <= c <= 0xEAFF:
                prev[c] = prev.get(c, 0) + 1
        q = i + 1
    rep.write('  词"%s"(找%s): 前驱码 %s\n' % (
        word, key_ch, {('%04X' % k): v for k, v in sorted(prev.items(), key=lambda x: -x[1])[:6]}))


rep.write('=== 从 ain 反推替位码 ===\n')
for w, k in [('拉', '卡'), ('拉', '库'), ('露', '库'), ('鲁', '库'), ('希尔', '份'), ('身', '份')]:
    try:
        probe(w, k)
    except Exception as ex:
        rep.write('  %s/%s err %s\n' % (w, k, ex))

# 直接搜含"卡"语境的词
rep.write('\n=== 搜"卡拉/库鲁库"字节 ===\n')
for w in ('卡拉', '库鲁库', '庫魯庫', '库鲁库'):
    try:
        wb = w.encode('cp932')
    except Exception as ex:
        rep.write('  "%s" 编码失败\n' % w)
        continue
    i = body.find(wb)
    rep.write('  "%s" @%s\n' % (w, hex(i) if i >= 0 else '未命中'))

# 所有 json 里 value 含 卡/库/份
rep.write('\n=== work/tools 下 json 中含 卡/库/份 的映射 ===\n')
for p in glob.glob(W + r'\*.json') + glob.glob(PROJ + r'\tools\**\*.json', recursive=True):
    try:
        d = json.load(io.open(p, encoding='utf-8'))
    except Exception:
        continue
    if not isinstance(d, dict):
        continue
    for k, v in d.items():
        if isinstance(v, str) and v in ('卡', '库', '份'):
            rep.write('%s : %s -> %s\n' % (os.path.basename(p), k, v))
rep.close()
print('done')
