---
name: mc-mod-patch
description: 当要修改现成 Forge/Fabric/NeoForge mod 的 jar（class、mixin、NBT、配置、资源）并重新打包时使用。只改副本、留 PATCH.md、按许可决定能不能分发。
---

# 第三方 Mod Jar 补丁

## 什么时候用

只有 jar 没有源码，但要修 bug、做兼容、改行为、补汉化或换贴图。先考虑配置、数据包、资源包能不能绕过；绕不过才改代码。

不用于：从零写 mod → `mc-mod-dev`；只读元数据 → `mc-jar-inspect`；升级版本 → `mc-mod-upgrade`。

## 开工自检

| 检查 | 通过标准 | 缺失时 |
|---|---|---|
| JDK | 1.20.1 用 17，1.21+ 用 21，`javac -version` 有输出 | 停，给指引，不自动装 |
| `java` / `javac` / `jar` | 都能执行 | 指到 JDK 的 `bin` |
| 7-Zip | `7z` 或固定路径可用 | 用 `jar` / PowerShell 替代 |
| 原 jar | 路径存在、能读 | 让用户确认 |
| 目标版本 | MC / 加载器 / 构建号明确 | 先走 `mc-pack-target` |
| 许可 | 看过 `mods.toml` / `fabric.mod.json` 的 license | 不明就只做本地补丁 |

## 工作区

```
work-scan/<名字>-patch-<YYYYMMDD-HHmm>/
  original/   原 jar 只读副本
  src/        修改后的源码
  classes/    编译产物
  out/        解包后待回填的目录
  dist/       最终 patched jar
  PATCH.md    改动、哈希、测试、回滚
```

先记录原 jar 的 `sha256`，之后每一步都以它为基线。

## 三种补丁方式

- **资源 / 配置 / NBT**：JSON、TOML、lang、assets 直接改并做语法校验；NBT 用 Python 读写，保留编码与压缩格式；只读目标文件，不整包读进对话。
- **替换 class**：反编译目标类，改完 `javac -encoding UTF-8 -cp "<实例 libraries 与版本 jar>" -d classes <源码>`；只回填编译产物，不带源码和临时文件。
- **Mixin**：优先复用原 jar 的 mixin 配置与 refmap；新增 mixin 要更新 `*.mixins.json`（Forge 还有 `mods.toml` / Fabric 的 `fabric.mod.json`）并确认会被扫描；Forge 1.20.1 生产环境没有 refmap 时优先直接改 class，不要硬塞未映射的 mixin。

## 重打包

`jar --create --file dist/<原名>-patch-<版本>.jar -C out .`；jar 根必须是 `META-INF/`、`assets/`、`data/`，保留原 `MANIFEST.MF`、嵌套 jar 与服务文件。原 jar 带签名时改完签名失效，交付要说明，不要静默去签名。改完用 `jar tf` + `javap` 确认 class 已替换、路径正确。

## 测试

放进 PCL 实例或服务端的 `mods/`（放之前备份原 jar），看 `logs/latest.log` 与 `crash-reports/`；需要分层就按 `mc-crash-forensics`（主菜单 → 新建世界 → 加载存档 → 服务端）。没有实际启动验证，不能写“已测试通过”。

## 交付

`dist/*.jar` + `PATCH.md`：原/新 sha256、modId、版本、MC/加载器、改了哪些类与资源、原因、测试结果、回滚方法。原 jar 始终保留，不覆盖不删除。

分发边界：许可允许才随包放 patched jar；不允许就只给补丁源码 + 说明，或做成不含原 jar 的独立兼容 mod；不确定先问用户。

## 护栏

不直接改源 jar、不删原文件；不把整包或整段字节码灌进对话；不跑来源不明的脚本；没有 `PATCH.md` 视为未完成。命令、classpath 与模板见 `references/mod-patch.md`。