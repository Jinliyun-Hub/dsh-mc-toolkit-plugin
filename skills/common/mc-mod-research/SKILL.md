---
name: mc-mod-research
description: 当要确认某个 mod 的可用版本、前置依赖、兼容性与许可证时使用。选 mod、换版本或排冲突前先查。
---

# 查 mod 版本与依赖

## 什么时候用

选 mod、换整合包版本、排查前置或确认许可证时。结论必须能落到具体版本号和下载页。

## 前置

- 先读工程的 `target.json`，确认 MC 版本、加载器、构建号；没有先走 `mc-pack-target` 推导，仍不确定就问，不猜。
- 升级已有 mod 时以 jar 内的元数据版本为准（`mods.toml` / `fabric.mod.json`），文件名只当线索；升级流程见 `mc-mod-upgrade`。
- 网络需能访问 Modrinth；CurseForge 需要环境变量 `CURSEFORGE_API_KEY`，没有就明确说只能手动安装。
- API key 只从环境变量读，绝不写进技能、工程或仓库。

## 查询顺序

1. Modrinth 为主：用项目 slug 或 modId 查 project，再查 version 列表，按 `game_versions`、`loaders` 过滤；记下 version id、下载地址、sha1/sha512、依赖和 license。
2. CurseForge 为辅：查项目与 files，注意 `allowModDistribution`；为 false 时标“需手动安装”，不得绕过。
3. GitHub 补充：看 release、README、issue 里的兼容说明；无 token 时限流 60 次/小时。
4. 中文资料与附属关系可查 MC 百科。
5. 每个结论附链接和查询日期；找不到就写“未确认”，不要编。

## 输出

表格列：mod、目标版本、加载器、必需前置、可选前置、不兼容项、许可证、来源、置信度（高/中/低）。最后列出缺口和替代方案。

## 踩坑

- 项目页支持某版本不等于某个 file 支持；必须看 version 级数据。
- 同名 mod 很多，先核对 modId 和作者。
- 快照版、Beta 版要单独标注，不默认推荐。
- 许可证不允许再分发时，只能给链接，不能把 jar 打进整合包。
