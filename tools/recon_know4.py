# -*- coding: utf-8 -*-
"""全局搜'亲卫队/利萨王国'的繁体/日文形式 + dump Rance9.ex 字符串."""
import io, os, re

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_recon4.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')

words = ['親衛隊', '親衛', '利薩斯', '利萨斯', 'カラの村', 'カラ村', 'キルティ', 'シャープ',
         '王国', '王國', 'リザス', '衛隊', '村', '豆知識', 'まめ知識', 'キャラクター',
         'character', 'ページ', '次へ', '前へ', '戻る', '閉じる']
encs = ['cp932', 'utf-8', 'utf-16-le', 'gbk']
pats = []
for wd in words:
    for e in encs:
        try:
            pats.append((wd, e, wd.encode(e)))
        except Exception:
            pass

w('=== 全目录搜索(繁体/日文形式) ===')
for root, dirs, files in os.walk(GAME):
    for f in files:
        p = os.path.join(root, f)
        try:
            sz = os.path.getsize(p)
            if sz > 250 * 1024 * 1024:
                continue
            data = open(p, 'rb').read()
        except Exception:
            continue
        for wd, e, pat in pats:
            if pat in data:
                w('%-22s %-12s -> %s' % (wd, e, p[len(GAME) + 1:]))

# Rance9.ex 字符串
w('')
w('=== Rance9.ex 字符串 ===')
ex = open(os.path.join(GAME, 'Rance9.ex'), 'rb').read()
w('size=%d' % len(ex))
seen = set()
for m in re.finditer(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc]){3,}', ex):
    try:
        t = m.group().decode('cp932')
    except Exception:
        continue
    if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', t) and t not in seen:
        seen.add(t)
        if len(seen) <= 150:
            w('  %s' % t)
w('  ... 共 %d 条' % len(seen))

rep.close()
print('ok')
