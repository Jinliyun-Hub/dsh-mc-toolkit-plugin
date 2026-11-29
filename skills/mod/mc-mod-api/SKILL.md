---
name: mc-mod-api
description: 当要确认加载器 API、注册入口与版本对照时使用。查官方文档和实际依赖版本，不凭记忆写接口。
---

# 模组 API 对照

## 开工自检

查五项，缺一项就停，给“缺什么 / 怎么装 / 装完验证”清单，等用户处理；不代装软件。

| 检查 | 通过标准 |
|---|---|
| `javac -version` / `java -version` | JDK 17（或 target 要求）；Java 与 target 匹配（1.20.1 用 17，1.21+ 用 21） |
| `echo $env:JAVA_HOME` | 有值；缺失则用绝对路径 |
| 磁盘剩余 | ≥ 5GB |
| Maven 仓库 | Forge/Fabric 可达 |

`javac -version` 无输出或报错时，停止并回复：
「需要 JDK 17。下载：https://adoptium.net/temurin/releases/?version=17
安装时勾选 Set JAVA_HOME 和 Add to PATH，重启 DSH 后再试。」

## 查文档

1. 从 `target.json` 取 MC、加载器、构建号；没有就问。
2. 官方入口：Forge `docs.minecraftforge.net`，NeoForge `docs.neoforged.net`，Fabric `docs.fabricmc.net`。
3. 先确认映射（Mojmap/Yarn/Parchment）与依赖版本，再读对应版 javadoc/源码；方法名以实际依赖为准。
4. 注册入口：Forge `DeferredRegister`/`ForgeRegistries`，Fabric `Registry.register`，NeoForge `net.neoforged`；另查主类、事件、网络、配置、数据生成。
5. 版本对照以官方 Maven 元数据与 release notes 为准，不凭记忆写构建号；输出适用版本、来源、替代方案。

## 踩坑

- 包名/事件类随 MC 版本变，教程要对版本；映射不同方法名也不同。
- `@OnlyIn`、客户端类引用、网络包注册顺序是常见崩溃点；文档没写就读该版源码。
