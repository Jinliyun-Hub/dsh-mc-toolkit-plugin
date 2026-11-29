---
name: mc-pack-merge
description: 只有当用户明确说“合并这几个包”时使用。先确认同 MC 版本同加载器，再按 modId 取并集、补依赖、出决策表。
---

# 整合包合并

## 前提

先确认所有源包**同 MC 版本、同加载器**；不同版本先走 `mc-pack-version`，不要一边合并一边升版本。用户没有明确说“合并”，不要主动合并。

## 步骤

1. `python tools/modpack.py scan` 逐包扫描，按 modId 取并集去重，记录每个 mod 的来源包与版本。
2. 同 modId 多版本：取最高构建号，或按目标包基线选；决策写进决策表，不静默替换。
3. 补依赖闭包：缺失的强制前置从源包带过来或在线解析；仍缺就列进待办。
4. 标注客户端/服务端 side；客户端专属 mod 不进服务端包。
5. 冲突范围：`config`、`defaultconfigs`、`kubejs`、`datapacks`、`resourcepacks`、FTB 任务、FancyMenu。逐项给“取 A / 取 B / 手工合并”。
6. 输出合并报告 + 决策表，写 `work-scan/merge-<时间>.md`。
7. 改前备份，保留可回滚的 `_disabled/` 与带时间戳目录。
8. 合并后必须跑 `mc-crash-forensics` 的四层测试，再走 `mc-pack-distribute` 出包。

## 护栏

不删用户文件；不做无授权的再分发；报告与决策表缺一视为流程未完成。完整流程与模板见 `references/merge-playbook.md`。
