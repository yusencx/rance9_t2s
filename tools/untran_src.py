# -*- coding: utf-8 -*-
"""验证: 这些未翻译行在【原汉化】patch/original 里是否也是假名(即原汉化也没译=不显示)."""
import io, json, struct, zlib, re
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def load(path, rep_):
    raw = open(path, 'rb').read()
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
        E[idx] = ''.join(inv.get(c, c) for c in t) if rep_ else t
    return E


SRC = load(r'<PROJECT_ROOT>\patch\original\Rance9.ain', False)
CUR = load(r'<PROJECT_ROOT>\run\Rance9.ain', True)
kana = re.compile(r'[\u3040-\u309f\u30a0-\u30fa]')
un = [idx for idx in sorted(CUR) if len(CUR[idx]) >= 6 and len(kana.findall(CUR[idx])) / len(CUR[idx]) > 0.5]

rep = io.open(r'<PROJECT_ROOT>\work\dbg_untran_src.txt', 'w', encoding='utf-8')
rep.write('未翻译行=%d\n\n' % len(un))
same_kana = 0
for idx in un[:30]:
    s = SRC.get(idx, '?')
    sk = len(kana.findall(s)) / max(1, len(s))
    if sk > 0.5:
        same_kana += 1
    rep.write('[%d] 源假名占比=%.2f\n  SRC=%s\n  CUR=%s\n' % (idx, sk, s[:60], CUR[idx][:60]))
rep.write('\n抽样30条中, 源(原汉化)也是假名>50%% 的: %d\n' % same_kana)
# 全量
all_same = sum(1 for idx in un if len(kana.findall(SRC.get(idx, ''))) / max(1, len(SRC.get(idx, ''))) > 0.5)
rep.write('全部%d条中, 源也是假名>50%% 的: %d\n' % (len(un), all_same))
rep.close()
print('untran=%d src_also_kana=%d' % (len(un), all_same), flush=True)
