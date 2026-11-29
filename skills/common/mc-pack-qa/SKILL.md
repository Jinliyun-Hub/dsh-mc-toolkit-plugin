---
name: mc-pack-qa
description: 当整合包启动失败、崩溃或出现依赖冲突时使用。也用于出包前的启动与完整性检查。
---

# 整合包检查与排错

## 开工自检

先用一张小表确认，缺项就停并给指引，不自行安装软件：

| 检查 | 依据 | 缺失时 |
|---|---|---|
| 版本基线 | 工程内是否有 `target.json` | 先走 `mc-pack-target` 推导；推不出再问用户 |
| Modrinth | 访问 api.modrinth.com 是否成功 | 说明无法在线校验，转本地核对 |
| CurseForge | 是否设置 `CURSEFORGE_API_KEY` | 只能手动安装，明确告知 |
| 实例路径 | 若要写入启动器实例，路径是否存在 | 让用户确认路径 |
| 磁盘 | 剩余空间是否 ≥ 2GB | 让用户清理，不代删 |

## 排错步骤

0. 先按 `mc-crash-forensics` 的四层矩阵定位失败层级（主菜单 / 新建世界 / 加载存档 / 服务端）；**主菜单能进 ≠ 能建世界**。
1. 读 `target.json`，确定 MC、加载器、构建号与所需 Java；没有就先走 `mc-pack-target`。
2. 收集证据：`crash-reports/` 最新文件、`logs/latest.log`、启动器日志、`hs_err_pid*.log`；先看第一个异常和 `Caused by` 链。
3. 按 modId 归一化 mod 清单，检查缺前置、前置版本不符、重复 mod、加载器不符、Java 版本不符、mixin 冲突、内存不足、配置损坏。先用 `python tools/modpack.py scan <包>` 生成 `mods.csv`（modId/版本/jar/side/依赖，附带重复、缺失强制前置、无效 jar、jar-in-jar），不要手写临时扫描脚本。
4. 分类给出最小修复：补依赖、换版本、移除重复项、调 Java/内存、回滚配置；一次只改一类，改前备份。
5. 启动测试要有超时，记录退出码和日志最后 50 行；失败就回到第 2 步，不重复猜。
6. 输出：问题、证据、修复、风险、置信度；不自动删除用户文件。改前按 `references/backup-rollback.md` 备份，移除只移到 `_disabled/`。

## 踩坑

- 崩溃报告顶部不一定是根因，优先看 `Caused by` 和第一个 mod 栈帧；`debug.log` 关键词表与隔离流程见 `mc-crash-forensics`。
- 客户端专属 mod 装进服务端会直接崩，两端要分开验证。
- “Duplicate mods”通常是两个 jar 提供同一 modId，不看文件名。
- Java 17 与 21 不能混用；1.20.1 多为 17，1.21+ 多为 21，仍以 `target.json` 为准。
- 路径含中文/空格、OneDrive 同步、权限不足都会伪装成 mod 问题。
