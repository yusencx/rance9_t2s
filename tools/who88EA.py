# -*- coding: utf-8 -*-
"""88EA槽: 原版字形解码是什么字? fixed画完又是什么? 看used里88EA对应哪个字符."""
import json
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
rep = open(r'<PROJECT_ROOT>\work\dbg_88EAwho.txt', 'w', encoding='utf-8')
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2 and (b[0] << 8 | b[1]) == 0x88EA:
        import opencc
        cc = opencc.OpenCC('t2s')
        rep.write('used char=%s t2s=%s\n' % (ch, cc.convert(ch)))
rep.close()
print('ok', flush=True)
