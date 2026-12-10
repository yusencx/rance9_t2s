# -*- coding: utf-8 -*-
"""测 OpenCC t2s 对 NAME 段各类串的影响, 决定过滤条件.
关键: 纯日文串(全体量/選択色/戦闘定義)是否被改动? 中文串是否被正确简化?"""
import io
import opencc

cc = opencc.OpenCC('t2s')
tests = [
    # 日文系统/GUI 串(不应改)
    '全体量', '表示量', '選択色', '項目', '配置設定', '時間初期化許可／通常',
    '左右反転', '開始番号', '構築手順', '【警告】', '警告 : ', '左上', '中上',
    '戦闘定義_出撃キャンセル', '自軍_出撃数', 'サムネ／イベ／ランス出撃／かなみ',
    '未定義のシステムメッセージ【 %d 】をポップしました',
    # 汉化组中文 UI 串(应改)
    '這場戰斗的出撃角色@已被事先决定', '放弃此次出撃',
    '利克', '基爾蒂', '利薩斯将軍利克', '赤将利克？(蕾拉)', '中隊長', '副将克里姆',
    '黒杜鵑', '阿米托絲', '巴頓', '芙蕾雅', '奴隶商人',
]
rep = io.open(r'<PROJECT_ROOT>\work\dbg_cctest.txt', 'w', encoding='utf-8')
for t in tests:
    r = cc.convert(t)
    rep.write('%s\n  -> %s  [%s]\n' % (t, r, 'CHANGED' if r != t else 'same'))
rep.close()
print('ok', flush=True)
