---
name: mc-pack-server
description: 当用户要把整合包转成可运行服务端（删客户端 Mod、装服务端核心、写启动脚本）时使用。能力来自可选插件 dsh-zh-server 的 zh_analyze / zh_convert，没装就先指引安装或退回手动流程。
---

# 整合包转服务端

## 什么时候用

用户说“把这个包转服务端 / 开服 / 生成服务端目录”时。转换是**可选能力**，由独立插件 **dsh-zh-server** 提供，不是本工具箱自带的。

## 先查工具

看当前工具列表里有没有 `zh_analyze` 与 `zh_convert`。两个都没有＝没装。

## 有工具时

1. `zh_analyze` 分析源包：MC 版本、加载器、Java、Mod 统计、未知项。结论以它的报告为准，不要自己猜版本。
2. 问用户移除策略：`ai`（模型逐个判断，会多花一次模型调用）、`library`（只用移除库，推荐先试）、`none`（全部保留，仅整理目录）。
3. 调 `zh_convert`：`source`（必填，目录/.zip/.mrpack）、`dest`（可空，默认源包旁边）、`memory`（默认 4096）、`loader`（默认 auto）、`removalMode`、`eula`、`autoInstall`。第一次可先 `dryRun: true` 看计划。
4. 只回摘要：转换结果、移除/保留清单、报告路径。不要把完整日志或 jar 内容塞回对话。
5. 转换后按 `mc-crash-forensics` 的服务端层级测试：能启动、能连入；失败按该技能的隔离流程排查。

## 没有工具时

- 不要在对话里假装工具存在，也不要编造输出。
- 明确告诉用户：「需要先安装 dsh-zh-server 插件」，它同时提供面板和这两个工具。
- 未安装时退回手动流程：按加载器手动整理服务端目录、用 `mc-pack-distribute` 出包、按 `references/pcl-instance.md` 处理双端差异。

## 禁止

- 自己猜 MC/加载器版本。
- 直接删除客户端 Mod——只能移到 `_disabled/`（见 `references/backup-rollback.md`）。
- 把 jar 内容或整份日志发给模型。

## 踩坑

- 客户端专属 Mod 残留会让服务端直接崩；`removalMode=none` 时尤其要人工核对。
- 转换只改服务端副本，不动源整合包；先确认 `dest` 不是用户正在用的目录。
- 装了两个插件时工具在 mc-pack 里直接可用；本技能只挂在 mc-pack 预设下。
