---
name: mc-pack-scaffold
description: 当要从零搭建整合包工程、生成 target.json 与目录骨架时使用。先确认版本，不替用户猜。
---

# 整合包工程骨架

## 开工自检

| 检查 | 缺失时 |
|---|---|
| 工程内 `target.json` | 没有就先走 `mc-pack-target` 推导；推不出来再问用户 |
| Modrinth API 可达 | 说明无法在线校验 |
| 已设 `CURSEFORGE_API_KEY` | 只能手动安装 |
| 启动器实例路径存在 | 让用户确认 |
| 磁盘剩余 ≥ 2GB | 让用户清理，不代删 |

缺项就停并给指引，不自行安装软件。

## 步骤

1. 确认 MC 版本、加载器与构建号，写 `target.json`（`minecraft`/`loader`/`loaderVersion`/`packFormat`）。用户没给版本时先走 `mc-pack-target` 从实例/清单推导，推导不出再问；仍不确定就不写。
2. 建目录：`mods/`、`config/`、`defaultconfigs/`、`kubejs/`、`resourcepacks/`、`datapacks/`、`overrides/`、`docs/`。
3. `modrinth.index.json` 写 `formatVersion: 1`、`game: minecraft`、`versionId`、`name`、`files: []`，`dependencies` 填 `minecraft` 与加载器键（`forge`/`neoforge`/`fabric-loader`）。
4. `overrides/` 放要覆盖到实例根的文件：`config/`、`kubejs/`、`resourcepacks/`、`datapacks/`；不要拷整个实例。
5. 建 `docs/changelog.md`，校验 JSON 可解析、目录存在。

## 踩坑

- `overrides/` 内路径相对实例根，别多套一层。
- 客户端专属 mod 不能进服务端覆盖，mrpack 用 `client-overrides/` 区分。
- `defaultconfigs` 与 `config` 的优先级随加载器变化，查目标加载器文档。
- 归档内路径用 `/`；中文名可用，但避免空格和特殊符号。
