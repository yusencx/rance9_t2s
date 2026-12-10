# -*- coding: utf-8 -*-
import struct
rep = open(r'<PROJECT_ROOT>\work\dbg_ainhead.txt', 'w', encoding='utf-8')
for f in [r'<PROJECT_ROOT>\patch\original\Rance9.ain',
          r'<PROJECT_ROOT>\run\Rance9.ain.surgeon']:
    raw = open(f, 'rb').read()
    comp_len = struct.unpack('<I', raw[8:12])[0]
    dec_len = struct.unpack('<I', raw[12:16])[0]
    rep.write('%s\n  filelen=%d comp_field=%d actual=%d match=%s dec_field=%d\n' % (
        f, len(raw), comp_len, len(raw) - 16, comp_len == len(raw) - 16, dec_len))
rep.close()
print('ok', flush=True)
