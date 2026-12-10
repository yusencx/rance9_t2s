# -*- coding: utf-8 -*-
"""ain结构终检."""
import struct, zlib
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
o = open(r'<PROJECT_ROOT>\patch\original\Rance9.ain', 'rb').read()
rep = open(r'<PROJECT_ROOT>\work\dbg_struct.txt', 'w', encoding='utf-8')
rep.write('size cur=%d orig=%d\n' % (len(raw), len(o)))
rep.write('head cur =%s\n' % raw[:16].hex())
rep.write('head orig=%s\n' % o[:16].hex())
rep.write('@8  cur=%d orig=%d\n' % (struct.unpack('<I', raw[8:12])[0], struct.unpack('<I', o[8:12])[0]))
rep.write('@12 cur=%d orig=%d\n' % (struct.unpack('<I', raw[12:16])[0], struct.unpack('<I', o[12:16])[0]))
b = zlib.decompress(raw[16:])
rep.write('decomp=%d (orig 11222650)\n' % len(b))
i = b.find(b'MSG1')
rep.write('MSG1 count=%d\n' % struct.unpack_from('<I', b, i + 4)[0])
# 段齐否
for tag in (b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME'):
    rep.write('%s@%#x ' % (tag.decode(), b.find(tag)))
rep.write('\n')
rep.close()
print('ok', flush=True)
