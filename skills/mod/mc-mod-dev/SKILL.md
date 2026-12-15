---
name: mc-mod-dev
description: 当要新建或修改 Forge/Fabric/NeoForge 模组工程时使用。先确认 target.json 与 JDK，再动代码。
---

# 模组开发

## 开工自检

查五项，缺一项就停，给“缺什么/怎么装/怎么验证”清单，等用户处理；不自行安装软件。

| 检查 | 通过标准 |
|---|---|
| `javac -version` | 有 17 |
| `java -version` | 与 `target.json` 匹配（1.20.1 用 17，1.21+ 用 21） |
| `echo $env:JAVA_HOME` | 有值；缺失则用绝对路径 |
| 磁盘剩余 | ≥ 5GB |
| Maven 仓库 | Forge/Fabric 可达 |

`javac -version` 无输出或报错时，停止并回复：
「需要 JDK 17。下载：https://adoptium.net/temurin/releases/?version=17
安装时勾选 Set JAVA_HOME 和 Add to PATH，重启 DSH 后再试。」

## 步骤

1. 读 `target.json` 确认 MC、加载器、构建号；没有就问。
2. 新工程用对应 MDK/模板，改 `mod_id`、`version`、`license`；改现有工程先读 `build.gradle` 对齐依赖。
3. Forge 用 `@Mod` + `DeferredRegister`，Fabric 用 `ModInitializer` + `Registry.register`，NeoForge 用 `net.neoforged`；资源放 `assets/<modid>/`，数据放 `data/<modid>/`。
4. 构建交给 `mc-mod-build`（冷启动预期、进度判据、产物挑选）；构建后跑 `runClient`/`runServer`，检查注册、mixin、资源错误。
5. 输出改动文件、产物路径、测试结果。

## 踩坑

- JRE 不能编译，`JAVA_HOME` 必须指向 JDK。
- Forge 1.20.1 与 NeoForge 1.21+ 包名不同，教程要对版本；`pack_format` 随 MC 版本变。
- 路径含中文/空格、代理、Gradle 缓存损坏都会伪装成代码错误。
