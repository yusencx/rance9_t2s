# -*- coding: utf-8 -*-
"""FNL builder v1 (spec-correct):
For each used SJIS code: index = fnl_char_to_index(code) (libsys4 formula).
For EVERY face (76) × glyph[index]: render simp glyph into that face's cell
(height from face, width kept? engine: glyph_w = stride*8, advance = glyph.width).
Render: SimHei fitted so ink height matches ORIGINAL ink height, same bbox origin;
pack 1-bit MSB-first with stride=(width+31)//32*4, flip VERTICAL (bottom-up!),
zlib, append at EOF; update glyph (data_pos, data_compsize) in place (10B each,
same size). Header filesize updated. No table resize, no offset cascade.
mugen-style: original bytes base, in-place field updates + EOF appends only.

Cells: stride from glyph.width (stored u16). declen = stride*height.
Verify: 爾 index glyphs across faces: read orig bitmap, check ink rows.
"""


def fnl_char_to_index(code):
    if code < 0x20:
        return 0
    if code < 0x7F:
        return code - 0x20
    if code < 0xA1:
        return 0
    if code < 0xE0:
        return code - 0x42
    fst = code >> 8
    snd = code & 0xFF
    if snd < 0x40 or snd == 0x7F or snd > 0xFC:
        return 0
    snd_index = snd - (0x40 + (1 if snd > 0x7F else 0))
    if fst < 0x81:
        return 0
    elif fst < 0xA0:
        fst_index = fst - 0x81
    elif fst < 0xE0:
        return 0
    elif fst < 0xFD:
        fst_index = (fst - 0xE0) + 31
    else:
        return 0
    return 158 + fst_index * 188 + snd_index


if __name__ == '__main__':
    # 爾 SJIS BE bytes 8E A2 -> code u16 = 0x8EA2
    print('爾 index:', fnl_char_to_index(0x8EA2))
    print('あ index:', fnl_char_to_index(0x82A0))
    print('A index:', fnl_char_to_index(0x41))
    print('0 index:', fnl_char_to_index(0x30))
