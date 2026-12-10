# -*- coding: utf-8 -*-
"""截图两句定位: '如果可以的话' 与 '那就在脸上画点皱纹呗' 在ain.surgeon2里的字节."""
import io, struct, zlib
slot = __import__('json').load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.surgeon2', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
rep = io.open(r'<PROJECT_ROOT>\work\dbg_shot2.txt', 'w', encoding='utf-8')
n = 0
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 100:
        continue
    rawb = bytes(body[start:start + ln])
    try:
        t = dec(rawb).decode('cp932')
    except Exception:
        continue
    t2 = ''.join(inv.get(c, c) for c in t)
    if '如果可以的话' in t2 or '脸上画点' in t2:
        # 每个字符的码
        codes = []
        for c in t:
            o = ord(c)
            if o < 128:
                codes.append('%02X' % o)
            else:
                try:
                    codes.append(c.encode('cp932').hex().upper())
                except Exception:
                    codes.append('????')
        rep.write('[%d] %s\n  codes=%s\n' % (idx, t2, ' '.join(codes)))
        n += 1
        if n >= 6:
            break
rep.write('hits=%d\n' % n)
rep.close()
print('hits=%d' % n, flush=True)
