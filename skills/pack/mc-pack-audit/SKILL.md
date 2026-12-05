---
name: mc-pack-audit
description: 当要盘点单个整合包或对比多个整合包的 mod 差异时使用。按 modId 归一化，输出本体、附属、公共、独有与冲突；完整报告落盘，对话只回摘要。
---

# 整合包盘点与差异

## 什么时候用

盘点一个包、对比多个包，或为“保留/删除/合并”做决策时。只出报告，不删用户文件；报告文件可以新建。

## 输入

`.mrpack` 读 `modrinth.index.json`；CurseForge 读 `manifest.json` 与 `overrides/`；PCL/HMCL/Prism 读 `versions/<版本>/<版本>.json` 和 `mods/`。读不到清单就问用户，不猜。

## 步骤

1. 逐包解析清单：MC 版本、加载器、构建号、mod 文件列表。多包对比每包一个子代理或新会话，父会话只收摘要；预设没有 subagent 就直接让用户开新会话。
2. 按 modId 归一化，不看文件名：`python tools/modpack.py scan <包> [--hashes]` 拆 jar 读 `mods.toml` / `fabric.mod.json`，取 modId、版本、side、依赖；要核对字节差异就加 `--hashes`。
3. 分类：本体（被依赖的主 mod）、附属、公共 mod、各包独有、modId 版本冲突、加载器/MC 版本不一致。
4. 附属识别顺序：jar 元数据依赖 → 名称启发式 → MC 百科附属页 / CurseForge related → 都没有就标“疑似附属，未确认”。
5. 非 mod 差异只做摘要：`config/`、`kubejs/`、`datapacks/`、`resourcepacks/` 的文件数、变更文件、关键键差异。
6. 完整报告写文件：`work-scan/audit-<时间>.md` 或用户指定目录，含每包概览、公共/独有矩阵、版本冲突、附属证据、配置差异、建议（保留/删除/合并）。
7. 用户明确说“合并这几个包”时，才写 `references/merge-playbook.md`（同版本前提、并集去重、依赖闭包、配置冲突、出包验收）；否则不写。

## 三类哈希对照

1. **同名 jar 不同字节**：两个包都跑 `scan --hashes`，同名 jar 的 sha1 不一致就是被替换或重打包过，列 jar 名与两侧 sha1 前 8 位。
2. **index 与 overrides 不一致**：`python tools/modpack.py verify <modrinth.index.json|.mrpack> --root <实例>`，声明哈希对不上就是文件被改过。
3. **扩展包 vs 主体包**：`python tools/modpack.py diff A B --hashes`，看「同名 jar 内容不同」「同 modId 同版本但内容不同」两段，标出扩展覆盖了哪些主体 mod。

报告里这三类各占一节，写清 jar 名、两侧哈希与结论；不要只写“有差异”。

## 对话里只回摘要

包数、每包 mod 数、公共/独有/冲突数量、前 20 条关键差异。不贴完整 mod 表；要细节请用户看报告文件。

## 读取有界

`read` 必带 offset/limit，先 `grep` 定位再读；不整份倾倒 `config/`、`lang/`、`latest.log`、`debug.log`；不重复读已生成的报告，要引用就取行。单个工具结果别超约 5 万字符。

## 上下文预算

压力超约 60% 先 `/compact`；超约 75%，或已报 `CONTEXT_WINDOW_EXCEEDED`，就停下让用户开新会话，不要重试。多包对比不要堆在一个会话。

## 踩坑

文件名和显示名会骗人，以 modId 为准；不同构建号也算冲突，不能只看主版本；jar-in-jar 里的依赖可能不在 `mods/` 顶层；客户端/服务端 side 不同要标注；配置先看文件数和关键键，别整份读二进制。