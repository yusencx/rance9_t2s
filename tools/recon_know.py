# -*- coding: utf-8 -*-
"""豆知识页面来源复核:
 A. 枚举游戏目录里的 .flat / .qnt, 打印文件头, 判定 .flat 是否 Flash(SWF)。
 B. 若 .flat 是 SWF: 走 tag 流, 找 DefineFont/DefineText/DefineEditText/Bitmap(按钮是否文字)。
 C. 在全目录搜按钮词(返回/快进/前页/次页/关闭/戻る/ページ...)的各编码形式。
 D. 从 .qnt 里抽 cp932 可读串(判定 .qnt 内有没有文字)。
输出 work\dbg_recon_know.txt
"""
import io, os, struct, zlib, re

WORK = r'<PROJECT_ROOT>\work'
GAME = r'<GAME_DIR>'
rep = io.open(WORK + r'\dbg_recon_know.txt', 'w', encoding='utf-8')


def w(s=''):
    rep.write(s + '\n')


def hx(b, n=48):
    return ' '.join('%02X' % c for c in b[:n])


# ---------- A. 枚举 ----------
flats, qnts = [], []
for root, dirs, files in os.walk(GAME):
    for f in files:
        p = os.path.join(root, f)
        e = os.path.splitext(f)[1].lower()
        if e == '.flat':
            flats.append(p)
        elif e == '.qnt':
            qnts.append(p)

w('=== A. .flat / .qnt 清单 ===')
w('flat 数=%d  qnt 数=%d' % (len(flats), len(qnts)))
for p in flats[:40]:
    b = open(p, 'rb').read(16)
    w('FLAT %-8d %s | %s' % (os.path.getsize(p), hx(b), p[len(GAME) + 1:]))
for p in qnts[:40]:
    b = open(p, 'rb').read(16)
    w('QNT  %-8d %s | %s' % (os.path.getsize(p), hx(b), p[len(GAME) + 1:]))

# ---------- B. SWF tag 流 ----------
def swf_walk(path, label):
    b = open(path, 'rb').read()
    sig = b[:3]
    if sig == b'CWS':
        body = zlib.decompress(b[8:])
        ver = b[3]
    elif sig == b'FWS':
        body = b[8:]
        ver = b[3]
    else:
        w('  [%s] 非 SWF (sig=%r)' % (label, sig))
        return
    w('  [%s] SWF ver=%d 解压后=%d' % (label, ver, len(body)))
    # body 开头是 rect + framerate + framecount
    p = 0
    nbits = body[0] >> 3
    p = 1 + (5 + 4 * nbits + 7) // 8
    p += 4  # frame rate(2) + frame count(2)
    tags = {0: 'End', 10: 'DefineFont', 11: 'DefineText', 20: 'DefineBitsLossless',
            21: 'DefineBitsJPEG2', 33: 'DefineText2', 36: 'DefineBitsLossless2',
            37: 'DefineEditText', 48: 'DefineFont2', 75: 'DefineFont3',
            34: 'DefineButton2', 39: 'DefineSprite'}
    seen = {}
    texts = []
    while p + 2 <= len(body):
        code = body[p] | (body[p + 1] << 6)
        ln = body[p + 1] >> 2
        p += 2
        if ln == 0x3F:
            ln = struct.unpack_from('<i', body, p)[0]
            p += 4
        if code == 0:
            break
        name = tags.get(code, 'tag%d' % code)
        seen[name] = seen.get(name, 0) + 1
        if name in ('DefineText', 'DefineText2', 'DefineEditText'):
            texts.append(body[p:p + min(ln, 400)])
        p += ln
        if p > len(body):
            break
    w('    tags: %s' % ', '.join('%s x%d' % (k, v) for k, v in sorted(seen.items())))
    for i, t in enumerate(texts[:6]):
        w('    text%d raw: %s' % (i, hx(t, 96)))


w('')
w('=== B. .flat 是否 Flash ===')
for p in flats:
    if 'まめ知識' in p or 'ページ' in p:
        swf_walk(p, p[len(GAME) + 1:])

# ---------- C. 全目录搜按钮词 ----------
w('')
w('=== C. 按钮词搜索(各编码) ===')
words = ['返回', '快進', '快进', '前頁', '前页', '次頁', '次页', '閉じる', 'とじる',
         '戻る', 'ページ', '前のページ', '次のページ', 'まめ知識', '豆知識',
         '親衛隊', '亲卫队', '對罷', '对罢', '對吧', '对吧']
encs = ['cp932', 'utf-8', 'utf-16-le', 'utf-16-be', 'gbk']
pats = []
for wd in words:
    for e in encs:
        try:
            pats.append((wd, e, wd.encode(e)))
        except Exception:
            pass

hits = {}
for root, dirs, files in os.walk(GAME):
    for f in files:
        p = os.path.join(root, f)
        try:
            if os.path.getsize(p) > 400 * 1024 * 1024:
                continue
            data = open(p, 'rb').read()
        except Exception:
            continue
        for wd, e, pat in pats:
            if pat in data:
                hits.setdefault((wd, e), []).append(p[len(GAME) + 1:])
for k in sorted(hits, key=lambda x: (x[0], x[1])):
    w('%s / %s -> %d 个文件: %s' % (k[0], k[1], len(hits[k]), hits[k][:4]))

# ---------- D. .qnt 内可读串 ----------
w('')
w('=== D. .qnt 内 cp932 可读串 ===')
for p in qnts:
    if 'チルディ' not in p and 'まめ知識' not in p:
        continue
    b = open(p, 'rb').read()
    runs = re.findall(rb'(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]){3,}', b)
    w('%s  size=%d  候选串数=%d' % (p[len(GAME) + 1:], len(b), len(runs)))
    for r in runs[:15]:
        try:
            w('   %r -> %s' % (r[:40], r.decode('cp932', 'replace')[:40]))
        except Exception:
            pass

rep.close()
print('ok')
