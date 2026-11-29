---
name: mc-pack-distribute
description: 当要把整合包发布成多种格式（.mrpack / PCL 实例 / CurseForge 安装包）、或做整合包品牌图与主菜单主题迁移时使用。一份源生成多份产物。
---

# 整合包分发与品牌

## 什么时候用

出包、换发布格式、补品牌图、迁移主菜单主题时。默认只生成产物，不改用户实例。

## 一份源，多种格式

统一从 `modrinth.index.json` + `overrides/` 生成，三种格式共用同一份 mod/配置源，不要手写多套脚本：

| 格式 | 产物 | 要点 |
|---|---|---|
| `.mrpack` | `pack.mrpack` | `tools/modpack.py pack <源> <输出>` |
| PCL 实例 | `*.zip` | `.minecraft/versions/<名字>/` 结构 + `mods/`、`config/` |
| CurseForge | `*.zip` | `manifest.json` + `overrides` |

- 用 `python tools/modpack.py pack <源> <输出> --format mrpack|pcl|curseforge` 一次生成。
- CurseForge 的 `files` 需要 projectID/fileID；`modrinth.index.json` 里没有，缺少时只能把 jar 放进 `overrides/` 并提示手动安装，不要伪造 ID。

## 固定步骤

1. 先跑 `mc-pack-qa`（含 `modpack.py scan` 与四层测试），未过不发布。
2. 生成产物，计算 `sha256`。
3. 写 changelog：版本、MC/加载器、增删 mod、已知问题。
4. 按 `references/launcher-import.md` 写导入说明。
5. 发布前保留上一版产物。

## 品牌 / UI（可选）

整合包图标、`pack.png`、PCL 实例图标；FancyMenu 或主菜单主题、资源包、`options.txt` 与按键绑定迁移。覆盖前备份用户现有主题；不复制无授权的主题或材质。细节见 `references/pack-branding.md`。

这里是**整合包**品牌图，不是 DSH 插件图标——插件包不加 icon。

## 护栏

不删用户文件，不改用户实例；`overrides/` 里有 jar 时提醒许可证风险；产物体积、文件数、sha256 都要进报告。
