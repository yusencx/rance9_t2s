# -*- coding: utf-8 -*-
"""ex_lang_class.py —— 对候选码位按"出现语境的语言"分类: 中文(可换皮) vs 日文(勿动)."""
import io, json

WORK = r'<PROJECT_ROOT>\work'
plain = open(WORK + r'\Rance9.ex.dec', 'rb').read()
REP = WORK + r'\dbg_ex_lang.txt'
rep = io.open(REP, 'w', encoding='utf-8')

CODES = ['88C5', '8C9B', '8E82', '8E8F', '8ECC', '91DD', '92D0', '92F7',
         '93BA', '94C4', '94CC', '94CD', '956D', '96E1', '96FC', '9774',
         '9868', '9940', '995B', '9CF0', 'E067', 'E597', 'E5B3', 'E5C1',
         'E64B', 'E654', 'E687']

# ex 串表
strs = []
q = 0
nx = len(plain)
while q < nx:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = nx
    seg = plain[q:e]
    if 2 <= len(seg) <= 4000:
        try:
            strs.append(seg.decode('cp932'))
        except Exception:
            pass
    q = e + 1

KANA = lambda s: any(0x3040 <= ord(c) <= 0x30FF for c in s)
CN_HINT = set('的了是在这那不有我你他们个与来时就都也很会被把让给对从而且但所以呢吧啊吗')
CN_PUNCT = set('，。！？、「」（）【】；：')


def is_cn(s):
    """不含假名, 且含中文虚词或中文标点 -> 视为中文串."""
    if KANA(s):
        return False
    return bool(set(s) & CN_HINT) or bool(set(s) & CN_PUNCT)


rep.write('%-6s %-4s %6s %6s %6s   判定\n' % ('code', '字', 'CN', 'JP', '其他'))
cn_only, jp_only, mixed, other = [], [], [], []
keep = {}
for code in CODES:
    ch = bytes.fromhex(code).decode('cp932')
    hits = [s for s in strs if ch in s]
    cn = [s for s in hits if is_cn(s)]
    jp = [s for s in hits if KANA(s)]
    oth = len(hits) - len(cn) - len(jp)
    if cn and not jp:
        verdict = '中文 -> 换皮'
        cn_only.append(code)
        keep[code] = True
    elif jp and not cn:
        verdict = '日文 -> 不动'
        jp_only.append(code)
    elif cn and jp:
        verdict = '混合 -> 保守不动'
        mixed.append(code)
    else:
        verdict = '无中文特征 -> 不动'
        other.append(code)
    rep.write('%-6s %-4s %6d %6d %6d   %s\n' % (code, ch, len(cn), len(jp), oth, verdict))

rep.write('\n=== 汇总 ===\n')
rep.write('纯中文(换皮): %s\n' % ' '.join('%s(%s)' % (c, bytes.fromhex(c).decode('cp932')) for c in cn_only))
rep.write('纯日文(不动): %s\n' % ' '.join('%s(%s)' % (c, bytes.fromhex(c).decode('cp932')) for c in jp_only))
rep.write('混合   (不动): %s\n' % ' '.join('%s(%s)' % (c, bytes.fromhex(c).decode('cp932')) for c in mixed))
rep.write('其他   (不动): %s\n' % ' '.join('%s(%s)' % (c, bytes.fromhex(c).decode('cp932')) for c in other))

# 输出"只换中文"的新 paint 表
from opencc import OpenCC
cc = OpenCC('t2s')
paint = {}
for code in cn_only:
    ch = bytes.fromhex(code).decode('cp932')
    s = cc.convert(ch)
    if len(s) == 1:
        paint[code] = s
json.dump(paint, io.open(WORK + r'\ex27_paint.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
rep.write('\n新的 ex27_paint.json = %d 条: %s\n' % (
    len(paint), ' '.join('%s->%s' % (bytes.fromhex(c).decode('cp932'), v) for c, v in sorted(paint.items()))))
rep.close()
print('ok  cn_only=%d jp_only=%d mixed=%d other=%d' % (len(cn_only), len(jp_only), len(mixed), len(other)))
