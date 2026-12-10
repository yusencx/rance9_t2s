import struct, re, sys

d = open(r'<GAME_DIR>\Rance9.ex', 'rb').read()
print('file size', len(d))
src = d[32:]
target = struct.unpack_from('<I', d, 28)[0]
print('data len', len(src), 'target', target)

def lzss_okumura(data, size):
    N, F, TH = 4096, 18, 2
    text = bytearray(N + F - 1)
    out = bytearray()
    i = 0
    flags = 0
    r = N - F
    def getc():
        nonlocal i
        if i >= len(data): return None
        c = data[i]; i += 1; return c
    while len(out) < size:
        flags >>= 1
        if (flags & 0x100) == 0:
            b = getc()
            if b is None: break
            flags = b | 0xFF00
        if flags & 1:
            c = getc()
            if c is None: break
            out.append(c)
            text[r] = c; r = (r + 1) & (N - 1)
        else:
            b1 = getc(); b2 = getc()
            if b1 is None or b2 is None: break
            j = b1 | ((b2 & 0xF0) << 4)
            n = (b2 & 0x0F) + TH
            for k in range(n):
                c = text[(j + k) & (N - 1)]
                out.append(c)
                text[r] = c; r = (r + 1) & (N - 1)
    return bytes(out)

# 尝试几种变体
for name, fn in [('okumura/F=18/N=4096', lzss_okumura)]:
    try:
        raw = fn(src, target)
        print(name, '->', len(raw))
        open(r'<PROJECT_ROOT>\work\ex_dec.bin', 'wb').write(raw)
        ss = re.findall(rb'(?:[\x20-\x7e\x81-\x9f\xe0-\xfc][\x40-\xfc]){2,}|[\x20-\x7e]{4,}', raw)
        txt = []
        for s in ss:
            try: t = s.decode('cp932')
            except Exception: continue
            if re.search(r'[぀-ゟ゠-ヿ一-鿿]', t) and t not in txt: txt.append(t)
        print('含日文/汉字串', len(txt))
        for t in txt[:60]: print('   %r' % t)
    except Exception as e:
        print(name, 'ERR', e)
