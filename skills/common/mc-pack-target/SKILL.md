---
name: mc-pack-target
description: 当整合包没有 target.json、或要确认某个实例的真实 MC 版本与加载器时使用。从启动器元数据推导版本，默认不写盘、不猜版本。
---

# 推导整合包版本

## 什么时候用

工程里没有 `target.json`，或要核对某个实例到底是哪个 MC / 加载器 / 构建号。**先推导、后动手**；推导结果默认只用于判断，不写盘。

## 读取顺序

1. `target.json`——最权威，有就直接用，来源记 `target.json`。
2. PCL：`versions/<名字>/<名字>.json`，必要时看 `PCL/config.json`；HMCL 用同名版本 JSON（结构兼容）；Prism 另读 `instances/<名字>/mmc-pack.json`。
3. `.mrpack`：`modrinth.index.json` 的 `dependencies`。
4. CurseForge：`manifest.json` 的 `minecraft.version` 与 `modLoaders[0].id`。

都没有就问用户，不猜。

## 解析规则

- MC 版本：`inheritsFrom`、`clientVersion`，或 `id` 里形如 `1.x.y` 的段。
- 加载器：`libraries` 中 `net.minecraftforge:forge`、`net.neoforged:neoforge`、`net.fabricmc:fabric-loader`、`org.quiltmc:quilt-loader`；CurseForge 的 `forge-47.2.0`、`neoforge-21.1.9`。
- 构建号：加载器 artifact 的版本段；Forge 形如 `1.20.1-47.2.0` 时取最后一段。
- `packFormat`：只从 `target.json` 或 `pack.mcmeta` 的 `pack_format` 取；都没有就输出 `null` 并说明要查对照表，**不要凭版本号猜**。

## 输出

一张表：`minecraft` / `loader` / `loaderVersion` / `packFormat` / `source`。多来源冲突时全部列出，并指出哪个更可信（`target.json` > 启动器元数据 > 清单）。

## 写不写文件

只有用户明确说“写成 target.json”才写，写前先备份旧文件；否则只报告。默认不写、不改版本。

## 工具

`python tools/modpack.py target <实例或包目录> [--json]` 自动按上面的顺序推导并打印来源。

## 踩坑

- 实例目录里可能同时有多个 `versions/*`，以正在用的那个或 `target.json` 为准。
- 版本 JSON 的 `id` 常被改花，别把它当 MC 版本。
- 整合包目录和启动器实例目录不是一回事：先问清路径。
