---
name: mc-mod-release
description: 当要给模组定版本号、写 changelog 并发布时使用。确认目标 MC 版本、加载器与许可证后再出包。
---

# 模组发布

## 出包前

- `target.json` 存在；MC/加载器/构建号明确。
- 按 `mc-mod-build` 做一次 `clean build` 并挑出主产物，客户端/服务端冒烟通过。
- 版本号、changelog、许可证已准备；第三方资源有授权。

## 步骤

1. 定版本：mod 版本用 SemVer，与 MC 版本分开；产物名建议 `<modid>-<modversion>+mc<mcversion>.jar`。
2. 改版本字段：`gradle.properties`、`build.gradle`、`mods.toml` / `fabric.mod.json`；确认构建后 jar 内版本正确。
3. 写 changelog：新增、修复、破坏性变更、已知问题、目标 MC/加载器、必需前置与版本范围。
4. 检查许可证与资源：附 LICENSE，确认纹理/音效/模型可分发；不把别的 mod 或未授权资源打进来。
5. 发布：Modrinth / CurseForge / GitHub Releases；上传主 jar，按需附 sources；CurseForge 注意 `allowModDistribution`，key 只读环境变量。
6. 记录 sha256、文件大小、release 链接；给用户一段可复制的发布说明。

## 踩坑

- 不要把 `-dev`、`-sources`、`-javadoc` 当主产物上传。
- 依赖写宽版本范围前，先确认实际兼容；不要写 `*`。
- 只改 mod 版本时别顺手改 MC 版本；跨版本发布要另开分支/版本。
- 构建缓存与 `runData` 生成物可能污染 jar，发布前干净构建一次。
- 没有 Git 时也要保留版本号与 changelog，不要用日期代替版本。
