# 兰斯9 → 简体中文化 项目笔记（Command Code 用）
# 工作目录 <PROJECT_ROOT>\ ｜ 入口文档：CLAUDE.md（交接原文）、PLAN.md（实施计划）、本文件（权威现状+技术路线）
# 回复语言：简体中文。全自动执行，不接管用户鼠标/窗口，不写杀进程工具，不动原游戏目录（run 副本先行验证）。

## 0. 一句话
把 `<GAME_DIR>`（2014 日版引擎 + 2016 哈尼喵拼字汉化）的游戏内对话从假繁中变成**标准简体中文、人名对齐 R10 官中**。
**路线 = 字库换皮 + 文本等长重写（双管齐下，均已交付）**。成品 `release/` 已打包，run 副本实机验证通过。

## 1. 成品与状态（2026-12-11 修订）
- **`release/`**（最终交付包）：
  - `Rance9.ain` 4,199,430 B sha `9c1064f167e09ac9…`；`Rance9.ex` 146,439 B sha `395f756d967f223f…`；
    `Rance9Font.fnl` 277,014,750 B sha `25c94db220b79867…`（完整 sha 见 `release/manifest.json`）。
  - `backup/*.orig` 为原版备份（与游戏原目录逐字节相同，sha 见 manifest.json）。
  - `README.md`（说明）+ `安装.bat` / `卸载.bat` + `manifest.json`。
  - 结构自洽：ain 头/段偏移与原版**完全相同**（`VERS/KEYC/CODE/FUNC/STRT/MSG1/MAIN/NAME` 逐段同位），
    MSG1 条目 180053；fnl 头 filesize 自洽、6 fonts / 76 faces。
- `patch/fixed/{Rance9.ain,Rance9.ex,Rance9Font.fnl}` = `release/*` = `run/*`（2026-12-11 同步）；
  fnl 4176 码 × 76 面（含本次补画 4 码）。
- `patch/original/{Rance9.ain,Rance9.ex,Rance9Font.fnl}`：原版备份（sha 见 manifest）。
- 部署工具：`tools/fnl/patch_apply.py apply/rollback/verify [--game]`（默认只动 `run/`，`--game` 才动原目录）。
- 交付脚本：`tools/package.py`（生成 release/）、`tools/releasechk.py`（发布包终检）。
- 2026-12-10 修订工具：`tools/fnl/patch_ji_sui_qi.py`（字库 3 码位）、
  `tools/fix_r10_name.py`（ain/ex 人名）、`tools/sync_r10_name_maps.py`（同步映射/词典）。
- 2026-12-11 修订工具：`tools/fix_bahei.py`（巴→吧 / 黑→嘿 文本）、
  `tools/fnl/patch_hei.py`（字库 0xEA7C=嘿）。
- **`run/` 现状（2026-12-10）**：三个补丁文件已同步为 release 版；但 `run/Data`、`run/DLL`
  是指向 `<GAME_DIR>` 的 **junction**，原游戏删除后已失效 →
  **run 目前不能直接启动**（缺 `DLL\DrawMovie3.dll` 等）。恢复原游戏目录后 junction 自动可用。
  诊断用的 `run/winmm.dll`/`winmm_orig.dll` 已改名为 `.filemon_bak`，正常游玩不应保留。

## 1b. 最终管线（7 步，全部等长/可重复）
1. `tools/reclose.py` → 由部署文本算出目标字符集 `work/text_chars.json` + 需替位字 `work/need_chars.json`。
2. `tools/slotmap_v2.py` → 无码字分配替位槽 `work/simp_slot_map.json`（三重校验：文本零出现、
   非单字节半角假名区 `A0–DF`、与已用码无冲突；末尾硬校验保证全部 2 字节可解码）。
3. `tools/fnl/mass_build_surgeon.py` → 从原版 fnl 全新重绘（8 进程并行，~55 s）：同面统一 SimHei
   字号 + 统一基线（以 `爾` 墨盒底边为锚，`anchor='ls'`）；tofu 过滤；EOF 追加 + 改 10B 记录。
4. `tools/surgeon_writeback.py`（proof 覆盖的 26620 句）+ `tools/surgeon_pass2.py`（其余
   147219 句）→ 等长写回，含人名整词规则 + 语气词修正 + 反投影 roundtrip 硬校验。
5. `tools/verify_surgeon_all.py`（逐句一致）、`tools/finalcheck.py`（字形覆盖）、
   `tools/nameaudit.py` + `tools/r10check.py`（人名 vs R10 官中）、`tools/gap.py`（繁体残留）。
6. （2026-12-10 补丁）`tools/fnl/patch_ji_sui_qi.py`（0x8C7B→鸡、0x8DCE→岁、0xEE4C→琪）
   + `tools/fix_r10_name.py`（基露蒂→琪尔蒂：MSG1 1756 + NAME 2 + ex 15）
   + `tools/package.py`（重建 release）。
7. （2026-12-11 补丁）`tools/fix_bahei.py --apply`（巴→吧 298、黑/黒→嘿 12、新增槽 0xEA7C）
   + `tools/fnl/patch_hei.py`（补画 0xEA7C=嘿）+ `tools/package.py`。

## 2. 路由判定 G1 = 路由B（位图字库，不走 GDI）
- v2 探针（IAT hook CFA/TextOutA/GetTextExtentPoint32A，延迟线程 + 全模块扫描）在标题 + 开场对白
  （`赫爾曼国境附近的小村庄。`）全程只抓到 4 个 1 字节 TextOutA（`0518` 版本号类）+ 1 个 CFA（charset=128），**对白零命中**。
- filemon v3（hook CreateFileA/W）证实引擎启动即打开 `run/Rance9Font.fnl`。
- 导入表：Rance9.exe 的 GDI32 只有 CreateFontIndirectA/TextOutA/GetTextExtentPoint32A/BitBlt 等，
  无 GDI+/DWrite；DrawMovie3.dll 还要 winmm 的 timeKillEvent——探针 def 必须是从真 winmm 导出生成的
  **192 全转发**（`tools/probe/winmm_probe_v2.def`），最简 4 转发会弹“无法找到入口 timeKillEvent”。
- 勘误：Rance10_CN **没有** `.fnl`（用 CreateFontA），早前“官方中文版也换 fnl”的推测是错的；
  Rance10 只用作人名/官方译名参考源（`work/r10_strings.txt` 8499 条）。

## 3. 语料：MSG1 解密（官方算法，一次打通）
- `Rance9.ain`（4171847 B）：`AI2` 头 16 字节后 zlib → 11222650 B 明文，段
  `CODE/FUNC/MSG1/STRT/MAIN/NAME`（System4 标准结构，见 haniwa ain4）。
- **MSG1（Rance IX 起加密）**：180053 条 = `u32 len + bytes`，解密 `data[i] -= i; data[i] -= 0x60`，
  再 CP932 解码。179253 非空，152008 条 CJK≥4，其中 **53674 条高密度汉字行（CJK≥10、假名≤2）**
  就是拼字汉化正文 → 去重 **CJK 3222 字**（总去重 3444，`work/used_chars.json`）。
  勘误：早前“MSG1 全是二进制 blob、对话不在 ain”的结论是错的——漏了这步解密。
- 脚本：`tools/ain_dump/dump_ain.py`（旧暴力扫描，已废）、解密版见 scratchpad `msg1_dec.py`、
  成品语料 `work/msg1_plain.txt`；内存只读 dump 工具 `tools/ain_dump/memdump.py`（VirtualQueryEx，
  曾用于定位开场行内存记录，现备用）。

## 4. 字库格式（按 libsys4/xsystem4 官方实现，实测吻合）
- 头 16 B：`FNA\0` + uk=0 + filesize@8 + index_size；纹理区起点 = 16+index_size（本文件 0x6850AC）。
- 索引块：nr_fonts=6 → fonts[nr_faces → faces[height, uk, nr_glyphs, glyphs[10B]]]。
  共 **76 面**，高度 80..224（步 8），每面 8994 字形，总计 683544 条记录。
- 字形记录 10 B = **u16 width + u32 data_pos + u32 data_compsize**（勘误：早前把 width 误读成
  SJIS 码，由此产生的“直接/间接 run”模型及标记实验 1–4 全是修偏槽位，特此作废）。
- 查字：`index = fnl_char_to_index(SJIS_BE)`（libsys4 `src/fnl.c` 公式，已抄入 `tools/fnl/fnl_index.py`），
  同一 index 在 76 面各有一份位图（`font_fnl.c`：渲染尺寸 = 全尺寸 / denominator 1..12 就近）。
- 位图：zlib → 1-bit MSB-first，行跨度 `(width+31)//32*4`（32-bit 对齐），**行自下而上存放**，
  字 advance = glyph.width。`writeTexture` 写回时需补 32-bit 宽 + 垂直翻转（本项目 cell 天然对齐）。
- 实现参考已引入：`tools/_ref_FNLib`（C# 读写）、`tools/_ref_xsystem4`（含 libsys4 子模块）。

## 5. 文本层：等长重写（权威版）
- MSG1 每条 = `u32 len + bytes`，解密 `data[i]-=i; data[i]-=0x60` 后 CP932 解码。
  **所有替换等长**（1 字符 = 原字节数）→ 段偏移/长度/槽宽全不变。
- 编码规则：ASCII 1 字节；有 CP932 码的字用其原码；无码简体字用替位码（见 §1b-2）。
- 写回前硬校验：反投影（替位码还原成简体字）必须与目标逐字一致，否则跳过——防替位码
  落在 `A0–DF` 单字节假名区导致字节错位（曾出 `玛利亚`→`ﾟﾜ利ﾟﾛ` 这类灾难）。
- 内容修正：人名/专名（`work/dict_expand2.json`，rules 整词替换 + locks 锁定）、
  语气词（`tools/particlefix.py`：`阿`→`啊`，人名中的阿保留；`呜呒/呒呜/呵呜/哦呜/呼呜`→`嗯嗯/哦哦/呼呼`）。
- **保留**：角色方言助词 `哩`（原汉化刻意设计，1530 处）；`♪`/`・`/全角空格保留原字形（SimHei 无）。

## 5b. UI 文本：ain 的 NAME 段（2026-09-10，易漏！）
- ain 尾部 **NAME 段**（`@0xa8ad1f` 起，至文件末）是 **NUL 分隔字符串表**（6940 条），
  含 **UI 显示文本**（人名/战斗界面/配置文本）、**日文参数名**（`攻撃最小`、`戦闘定義`）、
  **资源路径**（`やすべ\...\出撃\T_Sally.jaf`）。**后两类绝不能改**——游戏按名匹配，改了崩。
- 只改 MSG1 会漏掉所有 UI（出击/人名/菜单），表现为「台词对了但界面没变」。
- 安全转换（`tools/nameconv2.py`）：跳过含 假名 / ASCII 标识符字符(`_\ / . % : ; < >` 等) /
  全角字母数字 / 路径符(`／`) 的串；**触发 = 含中文虚词/标点/`@` **或** 词表命中**
  （`dict_expand2` 的 rules+locks，源用假繁形）；再叠**战斗数据键黑名单**
  （`攻撃最小/最大`、`装備最大`、`最終段階`、`移動速/遅/無`…，因含"最/大"等虚词字易误触）。
- 变换 = 词表整词替换 + OpenCC t2s + `撃→击`（日文新字体 OpenCC 不转，需显式）。
- 写回：`tools/name_writeback.py`（等长原位，基于 MSG1 最终版 `Rance9.ain.surgeon2`）；
  新缺码字先用 `tools/slot_append2.py` 追加替位码（从**最高位**取，避开 used/text/slotmap
  与任何 NAME 串）→ 重绘 fnl。本例新增仅 `滤/辑`。
- 校验：`tools/verify_name2.py`（替位码**反投影**后再统计新旧译名）；`tools/geki_left.py`
  （确认剩余 `出撃/攻撃` 均为日文/资源串）。

### 5b-1. ★NAME 段改字节要极其克制（2026-09-12，用户报「战斗结束行动按钮消失」揪出）★
- **症状**：放上补丁版 `Rance9.ain` 后，战斗界面右下角的行动结束按钮**整个消失**，
  按 Esc 也**完全失效**。只放 ain 就复现（与 fnl 无关）。
- **根因**：NAME 段 `@106696` 的 **`行動終了`** 被当「显示文本」简体化成了 `行动终了`。
  它是**引擎的战斗命令表条目**（同表：`次のターンへ / 溜める / 魔球 / 特殊技 / 動作カット /
  カメラ動 / 移動無`），引擎**按字符串内容查找** → 查不到 → 按钮不创建 → Esc 绑定一并消失。
  **该表里唯一含繁体的条目就是 `行動終了`，唯一被脚本改的也是它，唯一消失的也是它。**
  - 旧文档 §5b 的过滤规则（跳假名/ASCII/路径符 + 战斗键黑名单）**漏掉了全汉字的命令名**。
  - 另：`行動終了` 在 body 里共 7 处，其中 6 处在**结构区**（`粧戦_行動終了` 这类脚本函数名，旁有
    `nUnitNo/nCharaRet` 参数名），那 6 处从未被改，只有 NAME 段那处被改。
- **★核心机制（本案的关键认知）★**：**游戏显示什么字由「字库」按码位决定，不由 NAME 段字节决定。**
  `char_map_v3` 决定 fnl 里每个码位画什么字形；NAME 段字节里写 `終`(0x8F49)，字库就把 0x8F49 画成「终」。
  → 因此**改 NAME 字节对「字形繁→简」这件事是冗余的**，改不改显示都一样，白白承担破坏查找键的风险。
  → **只有「换字」才必须改字节**：如人名 `基尔蒂→基露蒂`（`爾→露` 不是字形映射，字库给不了）。
    同理 `濾→滤`（char_map 无此映射）。
- **判据（可复用）**：对 NAME 段每条改动，比较
  `disp(原字节)` 与 `disp(改后字节)`（`disp` = 替位槽反查 + char_map_v3）：
  - **两者相同 → 冗余改动 → 一律还原**；
  - 两者不同且**原串含假名 → 日文资源名/参数名被误伤 → 还原**
    （实例：`ボス／地震蟲／戦闘中`→`地震线`、`罠にかかる`→`谜にかかる`，`地震蟲→地震线` 是硬错）；
  - 两者不同且是中文人名/术语 → 保留。
- **处置结果**：NAME 段 196 处改动中 **还原 175 处、保留 21 处**（全部是人名译名 + 3 处 `过滤`）。
  还原后与原版的差异仅来自 MSG1；**逐码位验证 486 个相关码位中 133 个汉字码位字形均已是简体，
  不符 = 0 → 还原不影响任何显示**。
- 工具（可复用）：
  - `work/find_btn.py`、`work/dbg_name_diff.txt`（NAME 段逐条 diff）
  - `work/dbg_revert_inventory.txt`（196 条分类清单）
  - `work/dbg_name_redundant.txt`（冗余/必要二分）
  - `.ex` 正确解码 = `table[data[24] csize]`（**位置置换表**，见 `work/btn_list.py`），
    不是 LZSS；`行動結束` 只在 .ex 明文里有 3 处，**全是帮助文本**，不是按钮文字。
- 产物：`Rance9.ain` 4,199,363 B，sha256
  `6820F054F4D449E1...`；回滚 `work/Rance9.ain.prevnamefix.ain`（196 条全改版）。

### 5b-2. ★NAME 段 = AFA 资源名索引（2026-09-12，按钮消失案的确切机制 + 全量功能审查）★
- **确切机制（推翻 §5b-1 的"引擎命令表"推测，更准确）**：战斗按钮**不是文字、是图片**，
  AFA 里的 `.qnt` 资源：
  ```
  Rance9CGEx.afa  シス／戦闘／ボタン／行動終了.qnt   7020 B  (204x72, QNT v2 RGBA)
                  シス／戦闘／ボタン／必殺技.qnt / 溜める.qnt / 特殊技.qnt / 次のターンへ.qnt / 攻略断念.qnt
  ```
  **NAME 段的字符串就是这些 AFA 资源名**。引擎按 `行動終了` 去 AFA 找 `シス／戦闘／ボタン／行動終了.qnt`
  → 名字被改成 `行动终了` → 找不到图 → 按钮不绘制 → Esc 绑定一并失效。
  （`Rance9CGEx.afa` 有 609 成员、147 个 `ボタン/システム/コンフィグ` UI 资源，`Rance9CG.afa` 另有 216 个。）
- **按钮文字能否改**：能——重绘 `行動終了.qnt`（同 §8d 的 QNT v2 流程）。但**性价比低，已决定不改**
  （用户 2026-09-12：按钮繁中可接受）；**只需保证 NAME 段那一条字符串不被改**。
- **全量功能审查（三文件，方法论可复用）**：
  | 文件 | 检查项 | 结果 |
  |---|---|---|
  | `ain` 结构区 (0..6308204) | 逐字节 diff | **0** ✔ |
  | `ain` STRT / MSGF | 逐字节 diff | **0** ✔ |
  | `ain` MSG1 | 长度字段一致 + 段内等长 | 180053 条全等长 ✔ |
  | `ain` NAME | 改动条目的原串是否含假名(=标识符特征) | 当前 21 条**全是纯中文** ✔ |
  | `.ex` | 改动串是否含 ASCII/下划线/路径 | 71 串**全是显示文本**，0 资源名 ✔ |
  | `Rance9Font.fnl` | 只改字形记录，不动结构 | 仅影响显示 ✔ |
  → **唯一影响"游戏功能"的改动 = NAME 段的查找键**，已还原 175 条。
- **`.ex` 的正确解码**（重要，别再当 LZSS）：
  `table = perm_table()`（256 位置换，`bin(i).count('1')` 奇偶决定左右旋）；
  `plain = zlib.decompress(bytes(table[b] for b in d[32:32+csize]))`，`csize=u32@24`，`usize=u32@28`。
- **`.ex` 改动审查**：差异 79 处 / 174 字节 / 71 串，全是章节名、胜利条件、人物介绍、`○○的情報`、人名。
  改动后的"生僻字"（`澹/鮖/鰛/鴿`）是**替位槽码经 cp932 解码的假象**——显示层反查后是
  `尔/卡/兹/份`，全部正确。**审查 .ex 必须用显示层规则解码，否则满屏假乱码。**
- 审查脚本：`work/dbg_ex_changes.txt`（.ex 逐串前后对比）、`work/dbg_name_redundant.txt`（NAME 二分）。

## 6. 重绘：统一字号 + 统一基线 + **只画汉字**（权威版，2026-09-10）
- **只重画汉字**：绘制集合里的字符须满足 CJK 统一表意（4E00-9FFF / 3400-4DBF / F900-FAFF）；
  假名/标点/符号/全角数字字母**一律保留原版日文字形**（换皮只为改汉字形；重画标点会改变
  字体风格，曾致 `゛`(0x814A) 变形、标点异样）。**例外**：替位槽(908)无条件绘制——
  替位槽本就是为无码字准备的，且部分无码字是非汉字（如中点 `·` U+00B7）。
- **关键**：同面所有字共用同一 SimHei 字号与同一基线，用 `anchor='ls'` 直接画在 cell 上，
  **不逐字 refit、不按原槽墨盒对位**——逐字调会带来字号/粗细/位置抖动（曾反复踩坑）。
- 基线校准：`face_base[fi]` = 让 SimHei 的 `尔` 墨盒底边恰好等于原版 `爾` 墨盒底边
  （face0 两者都是 14..67，face50 都是 36..127）；实测 32 字底边散布与原版差 ≤1–2px。
- **全字符覆盖**：绘制集合 = `used_chars` ∪「部署文本全字符集」∪「替位槽」。
  保留集必须取自**部署文本实际出现的码**(`tools/export_from_ain.py` 从 run/ain 反投影导出)，
  不能取自预测文本——否则会出现「有码字的码被征用为替位槽」的漏网冲突（曾出 `凜` 0xEAA3）。
- 回写（mugen 手术式）：ORIG 字节为底，新 zlib 流一律 EOF 追加，原地只改 10B 记录的
  (data_pos, data_compsize) + 头 filesize；表不扩容、无级联。8 进程并行 ~55 s。
- 验证：`verify_fixed.py`（头长/76 面/40 抽样）、`ptrscan.py`（全量指针越界+解压）、
  `finalcheck.py`（文本每**汉字**是否已绘）、`symchk.py`（符号/假名/数字未被改动）、
  `nonhan2.py`（确认无非汉字被画）。
- 工具：`tools/fnl/{fnl_index.py,mass_build_surgeon.py（权威）,verify_fixed.py,ptrscan.py,
  yiall.py/line2.py/perchar.py/sents.py（对齐目视）,patch_apply.py}`；
  探针：`tools/probe/{winmm_probe_v2.c/.def/.dll,winmm_filemon.c,winmm_diag.*}`。

## 6b. 日文新字体漏网（2026-09-11，用户报「击 显示成 擊」揪出）
- **症状**：游戏里「攻擊/襲擊/撃破/希拉姫/散歩/晩安/毎一个/猛増/気/発/単/労/応」显示为日文形。
- **根因**：§6 的绘制集合用 `cc.convert(ch)`（OpenCC t2s）决定目标字形，而 **OpenCC 的 t2s
  只做「繁体→简体」，不认「日文新字体→简体」**，对 `撃/姫/歩/晩/黒/毎/徳/増/気/発/単/労/応`
  原样返回 → 这些码位从未进入 `paint` → 字库保留原版日文形；而文本层 `char_map_v3` 明确要求
  显示简体 → 二者不一致。**注意**：历史文档曾把这现象写成「有意保留日文新字体」，实为遗漏。
- **规模**：`work/glyph_mismatch2.py` 全量排查 = 非替位槽中恰好 **13 个码位 / 3892 处**。
- **修法（两处）**：
  1. `tools/fnl/mass_build_surgeon.py` 加 `JA_SHINJITAI` 补表，在 `used_chars` 分支里
     `if simp == ch: simp = JA_SHINJITAI.get(ch, ch)` —— 仅当 OpenCC 无操作时启用，
     故**不影响** OpenCC 能转的字（`遊→游` 等仍由 OpenCC 负责）。
  2. 成品 fnl 已存在，重跑会走断点续跑分支，而该分支的脏读保护
     `if dp > orig_size: continue`（`orig_size` = 原版 186,700,750）会跳过这 13 个槽——
     因为它们在成品里的载荷是上一轮**追加到尾部**的（偏移 > orig_size），于是 `tasks=0`。
     故另写外科手术 `tools/fnl/patch_ja_shinjitai.py`：在成品上追加 13×76=988 条新载荷并重指向。
- **验证**（`work/{judge_shinjitai.py,strict_check_shinjitai.py}`）：
  - 新字形与 `SimHei(简体目标)` 的 IoU = **1.000**（逐位一致），旧字形与 `SimHei(日文原字)` = 1.000；
  - 全量字节比对：差异 5145 B **全部**落在 988 条记录的 `[rec+2, rec+10)` 与 header filesize 内，
    **区间外零改动** → 严格满足「不影响已经好了的文本」。
- 回滚：`work/build_state.json.bak_pre13`、`work/Rance9Font.prev13.fnl`（改前成品）。
- 产物（历史版本，已被 §6c/§6d 覆盖）：`patch/fixed/Rance9Font.fnl` = `release/Rance9Font.fnl` = 游戏目录，274,716,421 B，
  sha256 `DA863687885953F0A8677DCDA788B662A86850441FEF45BE87DA0133E0BF9AAF`。
- **副作用（已知、可接受）**：少数**未翻译的日文残留句**（如「すぐに発つぞ」「気がする」）里的
  这几个字也会显示成简体形。这些句子本就是日文残留，非中文语境损失可忽略。

## 6c. 日文**异体字/旧字体**漏网（2026-09-11，用户报「躲/值 仍是异体字」）
- **症状**：游戏里「躲藏」显示成「躱藏」、「值得」显示成「値得」，还有偸/頬/呑/隷/戸/汚/朶…
- **排查方法**（`work/gb_scan.py`）：对部署版 `release/Rance9.ain` 的 MSG1 逐码位统计，
  筛出「有 cp932 码、非替位槽、是汉字、**GB2312 编不出**」的码位 → 嫌疑；
  再比对成品 fnl 画出的字形 vs `SimHei(原字)`，判定它是否仍是日文形。
- **根因**：§6b 只修了 OpenCC 能识别的**日文新字体**（撃/姫/歩…13 个）。而 OpenCC 的
  `t2s` **和** `jp2t` 对**日文异体字/旧字体**同样无操作：`値/躱/偸/頬/呑/隷/戸/汚/朶/搾/
  焔/妬/痺/倶/喩/閙/砲/駄/姉/娯/劵/隣/躙/鼈/喞/覊` 等原样返回 → 这些码位从未进入 `paint`。
  注意 `躲`(替位槽 0xE2DC) / `值`(槽 0xE9E2) 本身画得没错，是文本里另用了 `躱`(0xE75D, 54 次)
  / `値`(0x926C, 159 次) 这两个**异体码位**，字库把异体码位照字面画成了异体。
- **规模**：**107 个码位**（总出现 ~3000 次），清单 `work/dbg_unfixed.txt`，全表 `work/dbg_gb_suspects.txt`。
  高频：喞559 値159 偸141 頬134 髪104 呑101 歴83 頼68 戦64 浄64 隷55 躱54 縁50 様43。
- **修法**：`tools/fnl/patch_variants.py`（同 `patch_ja_shinjitai.py` 的 append+重指向机制，
  同样**不做** `dp>orig_size` 脏读保护）。目标字推导 = `OVERRIDE.get(ch) or t2s(jp2t(ch))`；
  97 个重绘、**10 个保留**（`込/働/揃/丼/琲/皀/瞭/薙/襌/戻` —— 日语国字或中文合法字，无对应简体）。
  - `OVERRIDE` 有两类：① OpenCC 两步链覆盖不到的异体字（26 个，如 `値→值 躱→躲 頬→颊 喞→唧`）；
    ② **会转错的**（`郷`：`t2s(jp2t('郷'))='鄕'` 不是简体，必须覆盖为 `乡`）。
  - `喞(559)` 依上下文「喞呀啊啊」「叭喞―」判为拟声，取异体正字 `唧`。
- **验证**（`work/strict_check_variants.py`，以改前版 `release/Rance9Font.fnl`(sha DA863687) 为基准）：
  - 全量逐字节比对 274,716,421 B：差异 **38,050 B 全部**落在 97 个目标码位的记录体
    `[rec+2, rec+10)` 内，**越界 = 0** → 严格满足「不影响已经好了的文本」；
  - 重指向到新增区的记录 = **7372 = 97×76**；有记录指向新增区的码位数 = 97；
  - 抽样 11 字（face42）新字形 vs `SimHei(目标字)` IoU = 0.882~0.912，且均 **>** vs `SimHei(原字)`。
- 回滚：`work/Rance9Font.prev97.fnl`（改前成品 = DA863687）；再往前 `work/Rance9Font.prev13.fnl`。
- 产物（历史版本，已被 §6d 覆盖）：`patch/fixed/Rance9Font.fnl` = `release/Rance9Font.fnl` = 游戏目录，**276,934,361 B**，
  sha256 `91F60A2E59C5DBADB9A8F1DACE03E8B6694535EAE6723ECE93354C4C7E8F84D4`。
- **副作用（同 §6b，可接受）**：日文残留句里这些字也显示简体形。

## 6d. 日文新字体漏网 2 + 人名对齐修正（2026-12-10，玩家反馈）
- **症状**：玩家反馈「兰斯×露希安好感度1 H 剧情的『鸡』还是繁体」；另指出「基露蒂在兰斯10
  其实不叫基露蒂」。
- **根因 1（鸡/岁）**：`0x8C7B 鶏`、`0x8DCE 歳` 都是 OpenCC `t2s` **不转**的日文新字体。
  §6b 的 13 字补表、§6c 的 97 字清单**都没有覆盖**：
  - gb_scan 的「换皮=是」只表示成品字形 ≠ 原版字形；mass_build 把 `鶏/歳` 重画成了
    **SimHei(鶏/歳)**（仍是日文形），所以「换皮=是」不能证明目标简体正确。
  - 当时 `dbg_unfixed.txt`（107）因此漏掉这两个码位；`鶏` 在第 19 行、`歳` 第 29 行，
    都因 `成品≈SimHei(原字)=否`（字体风格 IoU 未过 0.85）被误排除了。
- **根因 2（基露蒂）**：`work/r10_strings.txt`（R10 中文资源串）里是 **琪尔蒂**（12 次，
  含 `全裸 琪尔蒂`），**基露蒂 0 次**。旧 `r10check.py` 的 rules 判定是
  `cnt or 'R10' not in note` → 0 命中且 note 不含 "R10" 时被当成 OK，属于假阴性。
- **修法 1**：`tools/fnl/patch_ji_sui_qi.py`（同 §6c 的 append+重指向机制）补画
  **0x8C7B→鸡、0x8DCE→岁、0xEE4C→琪**，3 码 × 76 面 = 228 流；输出
  `patch/fixed/Rance9Font.fnl`。
- **修法 2**：`tools/fix_r10_name.py` 等长替换 `基露蒂`→`琪尔蒂`
  （`8AEE 9849 E4DA` → `EE4C E057 E4DA`；琪=CP932 IBM 扩展区 0xEE4C，尔=替位槽 0xE057，
  蒂=0xE4DA）：MSG1 **1756** 处 / NAME **2** 处 / ex **15** 处 = **1773** 处。
  `琪` 的 0xEE4C 在 MSG1/NAME/ex 均零占用，故不需要新替位槽。
- **验证**：
  - 字库：旧区差异全部落在 3 码位的 76 面记录体 `[rec+2, rec+10)` 与头 filesize，越界 **0**；
    76 面逐面「目标 IoU > 原字 IoU」全部成立；face42 IoU：鸡 0.884 / 岁 0.909 / 琪 0.904。
  - ain：MSG1 180053 条长度/槽位全等；差异 7032 B 全部在 1756 条人名与 NAME 2 条内；
    8 个段标签位置全等；解压回读一致。
  - ex：明文等长 1,879,408 B；差异 60 B 全部在 15 处人名内；逆置换回读一致。
  - 显示层：`基露蒂` 残留 **0**，`琪尔蒂` **1773**；H 剧情样例「鸡巴在响」「鸡鸡热起来」
    已显示简体；`歳` 37 处显示「岁」。
- **有意保留**：`闘`（0x93AC，20 处）全在日文残留句（戦闘/闘将/闘神）；`戻`（0x96DF，12 处）
  全是日文，按 §8b 原则保留。最终 OpenCC 扫描剩 3 行 `坏→坯` 是 OpenCC 误报，不是残留。
- **回滚**：`work/Rance9Font.prev_ji_sui_qi.fnl`（=318F 前的 91F60A2E）、
  `work/Rance9.ain.prev_r10name`、`work/Rance9.ex.prev_r10name`。
- **产物 sha256**（历史版本，已被 §6e 覆盖）：ain `43344023FEA690FB…`、ex `395F756D967F223F…`、
  fnl `318F67366E16DFAA…`（完整值见 `release/manifest.json`）。

## 6e. 语气词 巴→吧 / 黑(黒)→嘿（2026-12-11，玩家反馈）
- **症状**：米拉库露第一个 H 里用「巴」代替「吧」、「黑」代替「嘿」；要求顺带检查其他 H。
- **根因**：原汉化把句末 `吧` 写成 `巴`（`吧` 当时无码），把 `嘿` 写成 `黑/黒`。
  文本层实际码位：`巴`=0x9462、`黒`=0x8D95（显示层经 `char_map_v3` 映射成 `黑`），
  所以**上下文判断必须用“显示文本”**，不能只看原始码位。
- **修法**：`tools/fix_bahei.py` 等长替换：
  - 巴→吧 **298 处**：句末/标点前 + 「巴你」（`没事巴你`→`没事吧你`）+ `看巴看巴`→`看吧看吧`。
  - 黑/黒→嘿 **12 处**：`耶黑黑`、`黑ーーー`、`黑休黑休`（米拉库露 H 等 6 个场景/重复段）。
  - 保留实词：`鸡巴`（原始是 `鶏巴`）、`泥巴`、`嘴巴`、`尾巴`、`下巴`、`阿米巴`；
    保留人名口吃 `巴，巴顿`、`巴，巴修`、`巴，巴……`。
  - 新增替位码 **0xEA7C = 嘿**（原字 `黥`；原版ain/成品ain/ex/NAME 均零占用）。
- **字库**：`tools/fnl/patch_hei.py` 在成品 fnl 上补画 0xEA7C 的 76 面（append+重指向）。
- **验证**：
  - MSG1 180053 条长度/槽位全等；解压明文差异 **620 B = (298+12)×2**，全部落在替换处，越界 0。
  - 显示层：`吧` 1090、`嘿` 12、`巴` 1730、`黑` 298、`黒` 0；
    `鸡巴` 30 / `下巴` 22 / `嘴巴` 60 / `尾巴` 4 / `泥巴` 4 未变。
  - 字库：76 面新记录重指向；旧区差异 0；新字形 vs SimHei(嘿) 逐面均优于原字（min 0.731 / avg 0.852）。
- **回滚**：`work/Rance9.ain.prev_bahei`、`work/Rance9Font.prev_bahei.fnl`。
- **注意**：`fix_bahei.py` 的 `EXPECT_SHA` 是 `43344023…`（2026-12-10 版），
  `patch_hei.py` 是 `318F6736…`；当前成品为 `9C1064F1…` / `25C94DB2…`，**不要对当前成品重跑**。
- **产物 sha256**：ain `9C1064F167E09AC9…`、fnl `25C94DB220B79867…`（完整值见 `release/manifest.json`）。

## 7. 参考项目当时怎么解同类问题（本项目取用）
- yuri `winmm_translate6.cpp` + `make_runtime_mapping.py`：IAT 全模块扫描、整句优先三级映射、
  唯一码本消“复用污染”——本项目碰撞无害故简化为逐槽重绘，但抄了它的全模块 IAT 框架。
- mugen `tools/fontfix/winmm.c` + `build_multi.py`：不碰系统 DLL 头、原版字节上从后往前换段——
  本项目 fnl 回写照办（只改表项 off + 头长）。
- 11eyes `scan_text/calib/build_font/patch_utils.py`：**全量 normalize**（不管转没转形都重画）+
  固定字号固定基线（`anchor='ls'`）+ notdef 位图比对过滤缺字 + manifest/sha256——本项目照搬
  （4374 码、统一基线、\`_notdef_ref\` 比对）。
- GalTransl：AI 翻译后端，本项目用本地 LLM 逐句校对（26620 句）+ 确定性规则兜底（147219 句）。

## 8. 踩坑（血泪，勿重蹈）
1. 最简 4 转发 def → DrawMovie3 报缺 timeKillEvent；必须 192 全转发（由真 winmm 导出生成）。
2. DllMain 里直接 PatchIAT（loader-lock）→ 崩；改延迟线程。v1 的 MyBitBlt 签名错参、SelectObject
   返回类型错——v2 已修；对白仍零命中才定路由B。
3. 标记实验 1–4（直接/间接 run 全块/摧毁）无变化——根因是表项字段读错（width 当 code），
   真模型是“公式 index”，与 run 无关。
4. MSG1 不解密就当二进制——漏官方 `-i/-0x60` 算法，白走 CODE/FLAT 弯路（.flat=Flash 部件无对白）。
5. run 副本缺资源（Data/DLL/afa）→ junction + 硬链接补齐，零拷贝；junction 建 symlink 要管理员，
   用 `mklink /J` + `/H`。
6. SendKeys/光标控制抢用户鼠标——已停用；探针日志先清后读；`taskkill`/自写杀进程工具会被拦截，
   只等自然退出（`psutil` 查 `Rance9.exe`）。
7. PowerShell 5.1 无 `head/tail/grep/&&/||`，多行 python 传 `-c` 易炸引号——长脚本一律写文件再跑。
8. `.ain` 头 `@8`=**明文长**（11222650）、`@12`=**filelen-16**（不是压缩流长）；写反 → 引擎「ain 展开失败」。
9. 替位码若落在 **`A0–DF`**（单字节半角假名区）→ 引擎单读一字节，整句字节错位
   （`玛利亚`→`ﾟﾜ利ﾟﾛ`）。候选池只许 `88–9F` / `E0–EA`，且必须反投影 roundtrip 硬校验。
10. 只重绘 `used_chars` → 漏掉 861 个简化字（用自己的 JIS 槽）→ SimHei 与日文字体混排，
    表现为「字号/粗细/位置全不一致」。必须按**部署文本全字符集**重绘。
11. 逐字 refit / 按原槽墨盒对位 → 字号粗细抖动；必须**同面统一字号 + 统一基线**（见 §6）。
12. `has_glyph` 只判 `getbbox()` 不为空 → SimHei 缺字返回 **notdef 空框**被当有效，
    画进去变方块。必须与 notdef 参考位图逐字节比对（`_notdef_ref`）。
13. 人名规则只加在 pass2（未覆盖句）→ proof 覆盖句残留旧译名（`喀拉`/`希拉`）。
    规则必须在**两条写回路径都**应用。
14. 语气词用简单 `str.replace` 会撞重叠模式（`呒呜呒呜`→`嗯嗯呜` 残缺），必须**最长匹配**扫描。
15. 重画时把标点/假名/符号也一起画 → 字形风格变化（`゛` 0x814A 变形、标点异样）。
    换皮只画**汉字**；`symchk.py` 逐一比对符号槽 dp 是否未变。
16. 保留集取自**预测文本** → 漏掉部署文本里实际用到的码，该码被征用为替位槽后
    显示成别的字（`凜` 0xEAA3 被 `·` 占用）。必须用 `export_from_ain.py` 从 run/ain 反投影导出。
17. 替位槽若也按 `is_han` 过滤 → 无码的**非汉字**（中点 `·`）不画，该槽保留原字形显示成 `凜`。
    替位槽必须**无条件绘制**。
18. **替位槽只查了 ain 文本，没查 `Rance9.ex` → 与 ex 的日语本义撞车（2026-09-11 修复）**。
    ex 的 HLL 常量池里 `0xE8B9` 是怪物名 `雹うさぎ`(雹兔)、`0xE5B3` 是 `地震蟲`、`0xE3A9` 是 `罠`，
    而我们把这三槽分别画成了 `尔`/`线`/`谜` → 这些名字全变怪字。共 **14 个槽撞车**
    （`E0D1獏 簔 E3A9罠 翆 苺 菽 蝸 蟲 蠱 諛 豼 戝 雹 鮹`）。
    **判据修正**：候选槽必须在 **[原版ain] ∪ [成品ain] ∪ [ex常量] 三者皆(对齐)零出现**。
    严格对齐扫描（不能 `bytes.count`，SJIS 第二字节可为 `0x5C`/`0xE5`，未对齐搜索假阳性）。
    另：只看 `文本层`——`ain`/`ex` 的**二进制段**（CODE/FUNC 字节码）会产生大量假占用，曾把候选池算成 0。
19. **gb_scan 的「换皮=是」不能证明目标简体正确**：mass_build 会把 OpenCC 不转的日文新字体
    重画成 **SimHei(原日文字)**，字形确实变了，但仍是日文形（`鶏/歳` 就是这样漏掉的）。
    判据必须是「成品字形 vs SimHei(目标简体)」，不能只看「成品 ≠ 原版」。
20. **人名核对不能把「0 命中」当 OK**：`r10check.py` 旧逻辑 `cnt or 'R10' not in note`
    放过了 `基露蒂`（R10 串里实际是 `琪尔蒂`）。0 命中必须显式标红/人工复核。
21. **上下文替换要按“显示文本”判断，不能按原始码位**：文本里的「黑」实际存的是日文新字体
    「黒」0x8D95（`char_map_v3` 才把它显示成「黑」）；「鸡巴」原始是「鶏巴」0x8C7B。
    按原始码位做 黑→嘿、巴→吧 的白名单会漏掉/误伤。`tools/fix_bahei.py` 已统一先做显示映射。

## 8b. `.ex` 是第三个文本容器（2026-09-11 发现）
- `Rance9.ex` = **查表置换 + zlib**（不是 LZSS！）：`HEAD(0) EXTF(8) nr_blocks@16 DATA(20) csize@24 usize@28`，
  数据 @32。解码 = 每字节过 256 项置换表（`libsys4/src/ex.c` 的 `ex_decode_table`：按 popcount 做循环移位），再 zlib。
  工具：`work/ex_official.py` → `work/Rance9.ex.dec`（1879408 B）。
- 内含 **HLL 源码常量池**：`豆知識` 各页说明文、**「◯◯的情報」按钮标签**（`@0xA3EFC` 起 31 条）、
  战斗/技能说明、`シス/…` 资源名。**豆知識页按钮文字就在这里**（此前误判为"按钮是图、改不了"）。
- ★**按钮显示简体的机制**：ex 常量是**假繁中拼字**（`蘭斯的情報` 用的是日文码位 `報`=0x95F1）。
  fnl 换皮把 `0x95F1` 画成简体「报」后，**ex 一个字节都不用改**，按钮即显示「兰斯的情报」。
  这就是"只放 fnl、不换 ain，豆知識按钮就变简体"的原因。
- 已知残留：ex 常量里剩 **16 个**繁体/日文字本轮有意保留（`闇捨貸漬汎販範貰癒葉鷲蟲蝸蠱僉誌`）——
  它们只出现在**日文语境/资源名/参数名**（`闇烏`/`捨て身の爆襲`/`肩を貸す`/`表示範囲`/`言葉もない`/
  `地震蟲`/`蝸牛人`/`エンディング／汎用`…），换皮会破坏日文原文。ain 的 **67 个日文新字体**同理保留。
  **判据**：候选字必须「只出现在中文语境」才换皮（`work/ex_lang_class.py`：串内无假名 且 含中文虚词/标点）。
  另：`AIN`/`EX` 的**二进制段**（CODE/FUNC 字节码）含大量假码位，统计必须只取**文本层**——
  曾把 `0x8FB8昇` 算成日文残留，实为字节码噪声（文本里其实用 `0x8FB8` 的另一个字）。

## 8c. `.ex` 人名对齐（2026-09-11，重要遗漏的补做）
- **坑**：人名/专名修正规则**只作用于 `.ain`**（`surgeon_writeback`/`name_writeback`），
  `.ex` 从未被处理。而豆知識的**正文与页面标题**（不只是按钮！）都在 `.ex` 里 →
  同一角色在剧本里是「里克」、在豆知識里仍是「利克」。
- **定位**：`work/ex_name_scan.py`（用 `dict_expand2` 第 4 项"假繁形"去搜）、
  `work/ex_showscan.py`（转成**显示文本**再搜，判据最准）。
- **替换**：`work/ex_patch2.py` —— 明文 → token → **显示文本** → 替换 → 回字节 → zlib → **逆置换**。
  比字节硬拼稳，天然保证对齐+等长。
  - 编码 = `明文 → zlib → 逆置换`；解码 = `置换 → zlib解压`。置换表**双射**（已验证），逆表 `inv[tab[i]] = i`。
  - 头布局：`HEAD(0) EXTF(8) nr_blocks@16 DATA(20) csize@24 usize@28`，数据 @32；写完要更新 `@24/@28`。
- **无码字**：`卡`/`份`/`库` 无 CP932 码 → 用替位槽 `E9B9`/`E9F9`/`E89A`。**必须先查该槽码在 `.ex` 原明文中是否已出现**。
- **验证**：`work/verify_ex.py` —— 原始 vs 新版各还原成**玩家看到的文本**（替位槽查 `simp_slot_map` 反表，
  其余过 `char_map_v3`）逐字符比对，差异片段必须 100% 落在预期人名里。
  ★ 教训：只查 `char_map` 不够——替位码在 `char_map` 里查不到，会显示成 CP932 的生僻字（`E9B9`→「鮖」），
  必须叠加替位槽反查才是真实显示。
- **本轮结果**：12 组 74 处（皮古→琵歌 17 / 基尔蒂→基露蒂 15 / 利克→里克 13 / 希拉→席拉 6 /
  身分→身份 5 / 喀拉→卡拉 5 / 阿尔喀涅兹→阿尔卡涅兹 4 / 喀斯塔姆→卡斯塔姆 3 / 喀丽特→卡丽特 2 /
  托喀勒→托卡勒 2 / 喀斯塔德→卡斯塔德 1 / 喀勒明克→卡勒明克 1）；`ain` 正文另 1 处同名同步改。
  - **2026-12-10 更正**：`基露蒂` 并非 R10 中文写法，R10 资源串实为 **琪尔蒂**（见 §6d）；
    成品已全部改为「琪尔蒂」（MSG1 1756 + NAME 2 + ex 15）。
- **更正**：「阿尔喀涅兹」原按旧例保留，经用户确认官方译名为 **「阿尔卡涅兹」**，本轮全部改掉（不再有例外）。
- 工具：`work/{ex_official.py(解),ex_patch2.py(改),verify_ex.py(验),ain_patch.py(ain 同步),ex_residual.py(残留扫描)}`。

## 8d. `.afa` + `.qnt`：豆知識页标题在图片里（2026-09-11）
- **发现**：豆知識页的标题「◇基爾蒂・夏普」不在文本里，而是**烤进 qnt 位图**。
  全游戏目录 3312.9 MB 原始字节扫描，任何编码下均无该串；来源 = `Rance9CGEx.afa` 的
  成员 `シス／まめ知識／ページ／チルディ.qnt`。按钮与正文在 `.ex`/`.ain`（已修），仅标题是图。
- **AFA 格式**（`AFAH`/`AlicArch`，非文档早期的布局；实测 609 项）：
  `@4 u32 hdr_size=28`｜`@16 u32=2 @20 u32=1`｜`@24 u32 data_start=45056`｜`@28 'INFO'`
  `@32 u32 csize @36 u32 usz @40 u32 nrf`｜`@44 zlib(table)`｜`data_start+off` = 成员。
  表项 = `u32 A(名长) u32 B(名块容量) name[A] pad[B-A] u64 stamp(全表常量) u32 off u32 size`，
  项长 `A+28`。**坑**：`B` 不是常量 `A+4`，部分项更小 → 重算 B 会让表变长 1176 B；
  正解 = **名称块原样复用**（`tools/…/afa_repack.py` 存 `hdr=tab[p0:q]`）。且部分名字非合法
  CP932，解码须 `errors='replace'`（只作 dict key，字节以 hdr 保留）。
- **QNT v2**（68 B 头）：`'QNT\0' @4 ver=2 @20 w=727 @24 h=601 @28=24`
  `@36 u32 rgb_csize @40 u32 alpha_csize`；随后 `zlib(RGB 728×602×3)` + `zlib(alpha 728×601)`。
  「透明底彩噪」是正常量化噪声（透明区 RGB 无意义），白底合成即为干净画面。
- **重绘**：`work/qnt_repaint.py` — 擦除原标题(含 alpha 8–50 的投影) → 用近似字体逐字
  重画（等比放大填满原墨盒、居中）→ 补投影 `(dx,dy)=(4,5)` → 回写两 plane。
  **坑**：量原墨盒必须在擦除**之前**，否则量到全空（曾出一版完全空白）。
  **坑**：`Image.composite(black, alpha, alpha)` 是乘性的，会把新 alpha 压暗 → 别写。
- **字体未定案**：原字为丸ゴシック/圆体系（笔画端为圆头），本机无原件，最接近 = `HGRGE.TTC`
  （IoU 仅 ~0.50，该分辨率区分度弱）。**这是本次试点最大不确定项**，交付需说明。
- **打包**：`work/afa_repack.py`（恒等重打包已验证：表逐字节一致、609 成员全同、大小不变）。
- **回滚**：`release/backup/Rance9CGEx.afa.orig`（sha `AF5EBEB3…`，208,213,974 B）。
- **受影响的 3 页**：`チルディ`（爾→露）、`リック`（利→里）、`アルカネーゼ`（爾→尔、喀→卡、茲→兹）。
- **结论（2026-09-11）：已放弃，不做了。** 曾对 `チルディ` 做 1 页试点并装进游戏，用户判定
  改图效果不佳（字体无原件，见上），且标题影响不大 → **已还原**原版 afa，
  `patch/fixed/Rance9CGEx.afa` 已删除。工具保留（`work/{afa_repack.py,qnt_repaint.py,...}`），
  若日后要做另 2 页可复用；**但已知的字体不吻合问题必须先解决**（需找到丸ゴシック原件）。
  游戏目录当前 afa = 原版，sha `AF5EBEB3…`，208,213,974 B。

## 9. 引用
- [The AIN file format (System 4) - haniwa.technology](https://haniwa.technology/tech/ain4.html)
- [User blog:Cookiewukk/Tsumamigui 3 font file structure - AliceSoft Wiki](https://alicesoft.miraheze.org/wiki/User_blog:Cookiewukk/Tsumamigui_3_font_file_structure)
- [FNLib — Core Library](https://deepwiki.com/marcussacana/FNLib/2-fnlib-core-library)
- [FNA File Format & Data Structures](https://deepwiki.com/marcussacana/FNLib/2.1-fna-file-format-and-data-structures)
