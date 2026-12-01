---
name: mc-mod-patch
description: 当要修改现成 Forge/Fabric/NeoForge mod 的 jar（改 class、mixin、NBT、配置或资源）并重新打包时使用。先备份原 jar，Windows 下用 javac/jar/7z，不碰源文件，不跑 Linux 测试。
---

# 第三方 Mod Jar 补丁

## 什么时候用

- 手上只有 mod 的 jar，没有源码，但需要修 bug、做兼容、改行为。
- 要改一个 class、mixin、NBT、config、lang、贴图或结构文件。
- 改完要放回 PCL 实例或服务端验证。

不用于：

- 从零写 mod → `mc-mod-dev`
- 只读元数据 → `mc-jar-inspect`
- 升级 mod 版本 → `mc-mod-upgrade`

## 开工自检

| 检查 | 通过标准 | 缺失时 |
|---|---|---|
| JDK | 1.20.1 用 17，1.21+ 用 21；`javac -version` 有输出 | 停，给安装指引，不自动装 |
| `java` / `javac` / `jar` | 都能执行 | 指到 JDK 的 `bin` |
| 7-Zip | `7z` 或固定路径可用 | 用 `jar`/PowerShell 替代 |
| 原 jar | 路径存在，能读 | 让用户确认 |
| 目标版本 | MC / 加载器 / 构建号明确 | 先走 `mc-pack-target` |
| 磁盘 | 至少 5GB | 让用户清理，不代删 |

## 工作区

不要在原 jar 上改。建一个独立目录：

```text
work-scan/<名字>-patch-<YYYYMMDD-HHmm>/
  original/      原 jar 的只读副本
  src/           反编译/编辑后的源码
  out/           编译后的 class 与资源
  dist/          最终 patched jar
  PATCH.md       改动、哈希、测试、回滚
```

先记录原 jar 的 `sha256`，后面每一步都以它为基线。

## 定位改动点

1. `jar tf` 列出条目，确认 `META-INF/mods.toml`、`fabric.mod.json`、`*.mixins.json`。
2. 用 `jar tf | Select-String` 找目标 class、mixin、lang、config。
3. 只反编译目标 class，不要整包 dump；优先 CFR / Vineflower，没有就问用户，不自动下载。
4. 记录：modId、版本、目标 class、mixin 配置、原文件哈希。

## 三种补丁方式

### A. 资源 / 配置 / NBT

- JSON、TOML、lang、assets 直接改，改完做语法校验。
- NBT 用 Python（`nbtlib` 或工作区已有的 `nbt_dump.py`）读写，保留编码与压缩格式。
- 不把整个资源包读进对话，只读目标文件。

### B. 替换 class

- 反编译目标 class，复制到 `src/` 后修改。
- 编译时带上真实 classpath：实例的 `libraries/**/*.jar`、`versions/<版本>/<版本>.jar`、Forge universal/server jar。
- 示例：

```powershell
javac -encoding UTF-8 -cp "<classpath>" -d out src\Path\To\Target.java
```

- 只把编译出的 `.class` 和必要资源放回 jar；不要把源码、临时文件打进去。
- 改客户端类但服务端也要用时，确认没有引用客户端专属类。

### C. Mixin

- 优先复用原 jar 已有的 mixin 配置和 refmap。
- 新增 mixin 前先确认加载器会扫描到它：更新 `*.mixins.json` / `mods.toml` / `fabric.mod.json`。
- Forge 1.20.1 生产环境需要 refmap；没有构建环境生成 refmap 时，优先用直接 class 补丁，不要硬塞一个未映射的 mixin。
- 编译时带上 Mixin 库和 MC/加载器 classpath；改完检查注入点是否仍然存在。

## 重打包

```powershell
jar --create --file dist\<原名>-patch-<版本>.jar -C out .
```

- jar 根目录必须是 `META-INF/`、`assets/`、`data/` 等，不能多一层目录。
- 保留原 `MANIFEST.MF`、嵌套 jar、服务文件。
- 原 jar 如果带签名，修改后签名会失效；不要静默去掉签名，交付时明确说明。
- 用 `jar tf` 和 `javap` 验证 class 已替换、资源路径正确。

## 测试

- Windows 下把 patched jar 放进 PCL 实例的 `mods/` 测试；放之前先备份原 jar。
- 看 `logs/latest.log`、`crash-reports/`，确认改动生效且没有新异常。
- 不跑 Linux 命令，不默认跑服务端测试；用户明确要求时才做对应层级测试。
- 没有实际启动验证，就不能写“已测试通过”。

## 交付

- `dist/<原名>-patch-<版本>.jar`
- `PATCH.md`：
  - 原 jar / 新 jar 的 sha256
  - modId、版本、MC / 加载器
  - 改了哪些 class / mixin / 资源
  - 为什么改、测试结果、已知风险
  - 回滚：用原 jar 覆盖或移回 `_disabled/`
- 原 jar 始终保留，不覆盖、不删除。

## 护栏

- 不直接改源 jar，不删除原文件。
- 不把第三方 patched jar 公开分发，除非许可证允许；默认只给用户自己用。
- 不运行来源不明的脚本，不假装测试通过。
- 改完必须能回滚；没有 `PATCH.md` 视为未完成。

详细命令、classpath 与 `PATCH.md` 模板见 `references/mod-patch.md`。
