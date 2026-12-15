---
name: mc-mod-build
description: 当要构建 mod 工程产出可分发 jar 时使用，也用于构建“卡住没动静”、首次冷缓存、产物挑错的情况。先自检工具链并声明冷启动预期，用日志判断进度，不中途杀构建。
---

# 构建 mod 并挑产物

## 什么时候用

要把工程打成 jar，或构建看起来“卡住了”。只写代码 → `mc-mod-dev`；发版 → `mc-mod-release`；改现成 jar → `mc-mod-patch`。

## 开工自检

| 检查 | 通过标准 | 缺失时 |
|---|---|---|
| Gradle | 工程有 `gradlew.bat`，或 PATH 里有 `gradle` | 有 wrapper 优先用它；都没有就停下问用户 |
| JDK | 与 `target.json` 匹配（1.20.1 用 17，1.21+ 用 21），`JAVA_HOME` 指向 JDK | 停，给安装指引，不自动装 |
| `GRADLE_USER_HOME` | 固定目录（如工程下 `.gradle-home`） | 显式设置，别每次换 |
| 磁盘 | ≥ 5GB | 让用户清理 |
| 网络 | `curl -I --max-time 10` 能连 `plugins.gradle.org`、`maven.minecraftforge.net` | 提示可能很慢，先配镜像 |
| 路径 | 尽量 ASCII；含中文时先 `chcp 65001` | 见“踩坑”里的编码 |

## 冷启动预期（先说出来）

首次构建要下载 Gradle 发行包、Forge/NeoForge userdev、`mcp_config` 和几十个依赖，**0.5–1 GB、5–30 分钟属正常**。把这句话先告诉用户，别把“没输出”当卡死。

## 启动构建

```powershell
$env:JAVA_HOME = '<JDK>'
$env:GRADLE_USER_HOME = '<工程>\.gradle-home'
chcp 65001 | Out-Null
& .\gradlew.bat build --console=plain --stacktrace *> build.log
```

- **不要** `--no-daemon`；`gradle.properties` 的 `org.gradle.jvmargs` 要与启动参数一致，否则每次都是 single-use daemon。
- 一次构建只起一个后台 job；**绝不在中途 kill**，要停就用 `gradlew --stop`，再用同一命令重试（缓存已热）。
- 第二次起可加 `--offline`；慢就开 `org.gradle.parallel=true`、`org.gradle.caching=true`。

## 判断进度（不靠猜）

- `build.log` 在变长、`$GRADLE_USER_HOME/daemon/<版本>/daemon-*.out.log` 在写 = 在干活。
- 下载阶段日志长得慢正常；**连续 3 分钟两边都不动**才怀疑。
- 真失败先看 daemon 日志里的 `Could not resolve`、`OutOfMemory`、`reobfJar` 报错，别直接重启。

## 镜像

国内网络慢时，在 `init.gradle`（用户级或工程级）加阿里云 Maven，只影响依赖解析，不改工程文件。模板见 `references/build-gradle.md`。

## 挑产物

- `build/libs/*.jar` 里排除 `-dev`、`-sources`、`-javadoc`。
- Forge 认 `reobfJar` 之后的 jar；NeoForge/Fabric 认 `jar`/`remapJar` 产物；按 `archiveBaseName` / `archiveVersion` 对文件名。
- `jar tf` 确认主类、`META-INF/mods.toml`（或 `fabric.mod.json`）、`pack.mcmeta` 都在。
- 记录 sha256 与字节数，写进交付说明。

## 交付

产物路径、构建耗时、`build.log` 位置、校验结果。部署回实例前先备份旧 jar，回滚方法见 `mc-mod-patch`。

## 踩坑

- 中文路径 + GBK 控制台 → 日志花屏，判断全凭猜；先 `chcp 65001` 再构建。
- 用 `Start-Sleep` 猜进度、反复 kill 重启 → 每次都回到冷缓存，越等越慢。
- `--no-daemon` + JVM 参数不一致 → single-use daemon，初始化翻倍。
- `gradlew` 首次运行还会下载 wrapper 自己的 Gradle 发行包（可能 100 MB+）。
- `build/` 里的旧产物会混进来，发布前用 `clean build`。
