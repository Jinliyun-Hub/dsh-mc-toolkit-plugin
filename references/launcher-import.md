# 整合包导入说明

> 只在出包后读这一页。导入步骤会随启动器版本变化，新启动器先查官方文档。

## 通用步骤

1. 下载 `.mrpack` 文件，先校验发布时给出的 sha256。
2. 打开启动器，找到「导入整合包 / Import Modpack / Import」。
3. 选择文件，等待启动器下载 mod 与加载器；不要中途关闭。
4. 导入完成后启动游戏；首次启动会解压配置，可能较慢。

## PCL2

版本列表 → 导入整合包 → 选 `.mrpack`；也可把文件拖到版本列表区域。管理员权限下拖拽可能失效，改用菜单导入。

## HMCL

主界面 → 版本列表 → 安装/导入整合包（不同版本入口名略有差异）；或把 `.mrpack` 拖入 HMCL 主窗口，按向导创建独立实例。若当前版本没有入口，升级 HMCL 或改用 Prism Launcher / Modrinth App。

## Prism Launcher

Add Instance → Import → 选择 `.zip` 或 `.mrpack`，按向导完成。官方说明：<https://prismlauncher.org/wiki/getting-started/download-modpacks/>

## Modrinth App

点左上角 `+`（Add Instance）→ 选 `From File` / `Import from file`（部分版本叫 Import Modpack）→ 选 `.mrpack`，等待下载完成。

## 其它或新出现的启动器

查该启动器官方文档，关键词：导入整合包 / Import modpack / `.mrpack`。
若明确不支持，退回：

- CurseForge zip 格式；或
- 手动把 `mods/`、`config/` 等复制进实例目录（先备份）。

## 导入后检查

- 实例的 MC 版本、加载器与 `target.json` 一致。
- 标为“需手动安装”的 mod 已放进 `mods/`，版本与前置正确。
- 启动失败先看 `logs/latest.log` 与 `crash-reports/`，按 `mc-pack-qa` 排查。
