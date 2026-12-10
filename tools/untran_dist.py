# -*- coding: utf-8 -*-
"""未翻译(假名>50%)行的索引分布: 是否集中在开头(开发笔记)还是散布全文(真对白)."""
import io, json, struct, zlib, re
from collections import Counter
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

kana = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
un = [idx for idx in sorted(E) if len(E[idx]) >= 6 and len(kana.findall(E[idx])) / len(E[idx]) > 0.5]
rep = io.open(r'<PROJECT_ROOT>\work\dbg_untran_dist.txt', 'w', encoding='utf-8')
rep.write('untranslated=%d, index min=%d max=%d\n' % (len(un), min(un), max(un)))
buckets = Counter((idx // 500) * 500 for idx in un)
rep.write('buckets(每500): %s\n' % dict(sorted(buckets.items())))
rep.write('\n前 80 个索引: %s\n' % un[:80])
rep.write('\n最后 40 个索引: %s\n' % un[-40:])
# 这些行里是否含 シーン/※/（） 等笔记特征
n_note = sum(1 for idx in un if ('シーン' in E[idx] or '※' in E[idx] or '（' in E[idx]))
rep.write('\n含笔记特征(シーン/※/（）)的行: %d / %d\n' % (n_note, len(un)))
# 抽样最后几个(若散布, 可能是真对白)
rep.write('\n=== 未翻译行 抽样(中部/尾部) ===\n')
for idx in un[len(un) // 2:len(un) // 2 + 15] + un[-10:]:
    rep.write('[%d] %s\n' % (idx, E[idx][:70]))
rep.close()
print('untran=%d min=%d max=%d' % (len(un), min(un), max(un)), flush=True)
