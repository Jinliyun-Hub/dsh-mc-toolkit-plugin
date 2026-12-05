---
name: mc-jar-inspect
description: 当需要查看某个 mod jar 的元数据、依赖、mixin 或语言文件时使用。用于识别 modId、前置与可汉化条目。
---

# 拆解 mod jar

## 什么时候用

确认一个 jar 的 modId、版本、前置、mixin 配置或语言文件时。先拆包看事实，别凭文件名猜。

## 准备

- 优先用 `F:\anzhuangbao\zip\7-Zip\7z.exe`，或 PATH 里的 `7z`。
- 先把 jar 复制到临时目录，绝不在原文件上改。
- 版本从工程 `target.json` 读；没有就先问用户。

## 步骤

1. 先列压缩包条目，确认加载器类型和关键文件。
2. Forge/NeoForge：读 `META-INF` 下的 `mods.toml` 或 `neoforge.mods.toml`，记录 modId、版本、许可证和依赖段，包括是否必需、版本范围与 side。旧包可能只有 `mcmod.info`。
3. Fabric/Quilt：读 `fabric.mod.json`，查看 id、版本、依赖、不兼容项、入口与 mixin 列表。
4. 看清单文件与 mixin 配置，确认兼容级别；遇到 jar-in-jar 先列清单，别急着展开。
5. 语言文件在 `assets/<modid>/lang/`，先看英文，再看中文；键名就是汉化对象。
6. 输出小表：modId、版本、加载器、硬依赖、可选依赖、许可证、语言文件；给出下一步建议。
7. 反汇编取证（只读）：`javap -p -c -classpath <jar> <类名>` 看方法调用与常量；只截命中行，不贴整段字节码。
8. 数据文件：`data/<ns>/` 下的 recipe、tags、loot_table、item 与 `assets/<ns>/lang` 是数据包/汉化的第一现场；先列清单，按需解单个文件。
9. mixin 配置：`*.mixins.json` 的 `package` / `mixins` / `client` / `server` / `refmap` 决定注入是否生效，`refmap` 缺失是最常见的静默失败。

## 踩坑

- 一个 jar 可能含多个 mod；以元数据为准，不只看文件名。
- 版本字段可能是占位符，真实版本看清单或构建信息。
- 各加载器的版本范围写法不同，别自己简化。
- 嵌套 jar 可能带依赖，先确认外层是否已合并。
- 路径含中文或空格时加引号；不要覆盖用户目录。
- 别把整包解到磁盘再全局 grep：先列清单，只解需要的几个条目。
- `javap` 输出很长，先按类名/方法名过滤再截行。