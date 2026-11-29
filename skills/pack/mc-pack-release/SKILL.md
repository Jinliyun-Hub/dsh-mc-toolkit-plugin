---
name: mc-pack-release
description: 当要把整合包打成 .mrpack 并写导入说明与 changelog 时使用。出包后按启动器逐条给导入步骤。
---

# 整合包发布

## 出包前

- `target.json` 存在，MC/加载器/构建号与 manifest 一致。
- 所有 mod 文件都有来源与哈希，`verify` 全过；`allowModDistribution=false` 的已列入手动安装。
- changelog 已写；没有未确认的版本改动。
- 磁盘 ≥ 2GB。

## 步骤

1. 读 `target.json` 与 manifest，生成 `modrinth.index.json`：`formatVersion: 1`、`game: minecraft`、`versionId`、`name`、`files`、`dependencies`。
2. 打包 `.mrpack`（本质是 zip）：`modrinth.index.json` 放在根目录，`overrides/` 放配置与资源；不要把工程目录或启动器实例整个打进去。
3. 校验包内路径用 `/`，没有多余顶层目录；文件哈希与 index 一致；排除未授权 jar。
4. 命名为 `<整合包名>-<版本>.mrpack`，计算 sha256，记录文件大小。
5. 生成 `.mrpack` 后，读 `references/launcher-import.md` 并按其给用户写导入说明；新启动器要联网核实当前步骤，不凭记忆写。
6. 写 `docs/changelog.md`：版本、MC/加载器、增删 mod、配置变更、手动安装、已知问题。
7. 交付：`.mrpack`、sha256、导入说明、手动安装清单、回滚方式。

## 踩坑

- index 不在 zip 根目录会导致启动器无法识别。
- `overrides/` 路径相对实例根，多套一层会放错位置。
- 客户端专属 mod 不要进服务端覆盖；必要时用 `client-overrides/`。
- 不要为了“完整”把 jar 塞进 overrides，许可证与体积都不允许。
- 出包后不要再改 `target.json`；改了必须重出并更新哈希。
