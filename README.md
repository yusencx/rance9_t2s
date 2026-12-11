# rance9_t2s

兰斯9（Rance IX）简体中文化补丁的**源码与工具存档**。

> 接手/继续开发：先读 **[HANDOVER.md](HANDOVER.md)**（环境、依赖、缺失文件、复现步骤、检查清单）。

这个仓库只保留脚本、文档、小型映射/报告；**不包含**游戏本体、字体/剧本/资源包、
`release` 中的大文件、`run` 目录、第三方参考代码和任何密钥/本机个人信息。

## 背景

- 引擎：AliceSoft System4（2014 日版）
- 原汉化：2016 哈尼喵拼字汉化（用日文字形拼出的“假繁体中文”）
- 方案：字库换皮（`.fnl` 位图重绘）+ 文本等长重写（`.ain` MSG1 / `NAME`、`.ex`）
- 本轮（2026-12-10）修正：
  - `鶏`（0x8C7B）→ 鸡、`歳`（0x8DCE）→ 岁（补画字库）
  - 人名 `基露蒂` → `琪尔蒂`（对齐 Rance10 中文资源串）
  - 详见 `AGENTS.md` 的 §6d
- 2026-12-11 修正：
  - 语气词 `巴` → `吧` 298 处、`黑/黒` → `嘿` 12 处
  - 新增替位码 `0xEA7C=嘿` 并补画字库
  - 详见 `AGENTS.md` 的 §6e

## 目录

- `HANDOVER.md`：接手说明（环境、缺失文件、复现/维护路径、检查清单）
- `AGENTS.md`：权威现状、技术路线、踩坑记录
- `CLAUDE.md`：交接原文
- `PLAN.md`：最初实施计划
- `requirements.txt`：Python 依赖（OpenCC、Pillow）
- `tools/`：ain/fnl/ex 解析、字库重建、校验、打包脚本
- `work/`：核心映射（`char_map_v3.json` / `simp_slot_map.json` / `dict_expand2.json`）、
  少量报告，以及实验脚本
- `release/README.md`、`release/manifest.json`、安装/卸载脚本：交付说明与包结构
- `patch/fixed/manifest.json`：字库元数据

## 重要说明

1. **不含游戏数据**：`Rance9.ain`、`Rance9.ex`、`Rance9Font.fnl`、`*.afa`、`*.exe`、`*.dll`
   以及 `run/`、`SEEACG Rance09_Chs/`、`完整汉化补丁/` 均未上传。
2. **路径已脱敏**：脚本里的本机绝对路径被替换为 `<PROJECT_ROOT>` / `<HOME>` / `<GAME_DIR>`，
   直接运行前需按你的环境替换（或改为相对路径/环境变量）。
3. **无密钥**：仓库不含 API key、token、密码、日志或第三方账号信息；
   历史 LLM 校对客户端（`tools/proof/`）与本地 `proj_proof/config.yaml` 已排除。
4. **版权**：本项目只包含自制工具与文档；游戏文本/字库/资源的版权归 AliceSoft 及原汉化组。
   请自行准备合法游戏本体。

## 复现大致流程

1. 准备日版游戏与 2016 哈尼喵汉化版（`Rance9.ain` / `Rance9Font.fnl` / `Rance9.ex`）。
2. 用 `tools/reclose.py`、`tools/slotmap_v2.py`、`tools/fnl/mass_build_surgeon.py` 重建字库。
3. 用 `tools/surgeon_writeback.py` / `tools/surgeon_pass2.py` 等长写回 MSG1。
4. 用 `work/ex_patch2.py` 处理 `.ex`，`tools/package.py` 打包，`tools/releasechk.py` 终检。
5. 2026-12-10 的两个补丁：`tools/fnl/patch_ji_sui_qi.py`、`tools/fix_r10_name.py`。

具体步骤与踩坑见 `AGENTS.md`。
