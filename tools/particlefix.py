# -*- coding: utf-8 -*-
"""语气词修正: 呒/呜 语气词族 + 语气词 阿->啊.
用最长匹配逐位扫描, 避免重叠替换产生残缺(如 呒呜呒呜).
所有替换均为等长(字符数不变), 保证 .ain 字节长度不变."""
import io, json, struct

# 人名/词后缀: 阿 保留(不转啊)
PROTECT_AFTER = set('尔米里纳迪尼扎鲁利典呆什')

# 呒/呜 语气词族 (最长匹配优先, 由长到短)
_WU = [
    ('呵呵呜', '呵呵嗯'),
    ('呜唔呒', '唔嗯嗯'),
    ('呒呜', '嗯嗯'),
    ('呜呒', '嗯嗯'),
    ('呵呜', '嗯嗯'),
    ('哦呜', '哦哦'),
    ('呼呜', '呼呼'),
    ('呒', '嗯'),
]
_WU.sort(key=lambda kv: -len(kv[0]))


def fix_particles(s):
    # 1) 呒/呜族: 最长匹配逐位扫描
    out = []
    i = 0
    n = len(s)
    while i < n:
        for a, b in _WU:
            if s.startswith(a, i):
                out.append(b)
                i += len(a)
                break
        else:
            out.append(s[i])
            i += 1
    s2 = ''.join(out)
    # 2) 语气词 阿 -> 啊 (保护人名)
    out = []
    n = len(s2)
    for i, c in enumerate(s2):
        if c == '阿':
            nxt = s2[i + 1] if i + 1 < n else ''
            out.append('阿' if nxt in PROTECT_AFTER else '啊')
        else:
            out.append(c)
    return ''.join(out)


if __name__ == '__main__':
    tests = [
        '一直在呒呜呒呜些什么？', '嘸嗚……', '嗚唔嘸，赫爾曼的本地酒，', '呼嘸，看来攝取量果然還是',
        '嘸，大将，還有露希安。', '嘸唏呀嘸唏呀，叭咳叭咳。', '呼―嘸。', '嘸不唔……太囂張了……',
        '嘸呼……', '嘸ふ', '呵呜，梦是指？', '哦呜，早。', '呼呜……', '呵呵呜……？',
        '阿阿，加奈美小姐，', '阿尔喀涅兹', '阿呆', '呜唔呒……',
    ]
    rep = io.open(r'<PROJECT_ROOT>\work\dbg_pfix_test.txt', 'w', encoding='utf-8')
    for t in tests:
        rep.write('%s\n  -> %s\n' % (t, fix_particles(t)))
    rep.close()
    print('ok', flush=True)
