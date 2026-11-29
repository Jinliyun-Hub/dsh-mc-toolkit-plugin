---
name: mc-pack-sources
description: 当要挑选 mod 来源、核对许可证、下载并校验文件时使用。确保整合包可合法分发且文件完整。
---

# mod 来源与许可

## 什么时候用

选 mod、补下载、核对能否随包分发时。先查来源与许可证，再决定进包还是手动安装。

## 来源优先级

1. Modrinth：公开 API，无需 key；记录 project id、version id、下载 URL、sha1/sha512、依赖与 license。
2. CurseForge：需要 `CURSEFORGE_API_KEY`；先看 `allowModDistribution`，为 false 只能标“需手动安装”，不得绕过。
3. GitHub Releases：作者官方发布页，适合 Modrinth/CF 没有的包；核对 release 与 tag。
4. 其它站点只在作者官方链接指向时使用；不碰网盘、转载站、破解站。

## 下载与校验

- 下载到临时目录，文件名用 `<modid>-<version>.jar`，不覆盖已有文件。
- 校验 sha1/sha512 与文件大小；哈希不符就重下，仍不符就停。
- 校验加载器、MC 版本、依赖版本范围；不把 Forge 包塞进 Fabric 实例。
- 记录来源 URL、版本 id、哈希到 manifest/lock 文件，方便复现。
- 有 `tools/modpack.py` 时优先用其 `search` / `resolve` / `verify`，失败再手工查。

## 许可红线

- 不把他人 mod jar 打包进整合包再分发；许可证不允许时只给链接。
- 汉化补丁、资源包、数据包同样看原许可。
- 作者标注 All Rights Reserved 或禁止再分发时，一律手动安装。
- API key 只从环境变量读，绝不写进工程、技能或仓库。

## 输出

来源表：mod、版本、来源、下载页、哈希、许可证、可否随包分发、失败原因。最后单列“需手动安装”清单。
