---
name: mc-pack-version
description: 当用户明确要求切换或升级整合包版本时使用。没有“改版本/升级到/切回”这类触发词时绝不改动。
---

# 整合包版本切换

## 触发条件

只有用户明确说“改版本 / 升级到 / 切回 / 换到某版本”时才动 `target.json`。没有触发词，即使发现新版本也不改；不确定就先问。

## 步骤

1. 解析新目标：MC 版本、加载器、加载器构建号、所需 Java。核对加载器构建确实支持该 MC 版本；Java 常见对应为 1.20.1→17、1.21+→21，最终以官方要求为准。
2. 读当前 `target.json`，列出受影响范围：mod 清单、配置、资源包、数据包、存档兼容性。没有 `target.json` 时先走 `mc-pack-target` 推导当前基线，不靠记忆和文件名。
3. 逐个核对现有 mod 在新版本是否有对应版本，以 Modrinth 为主，CurseForge/GitHub 补充；输出三张清单：✅ 有新版、⚠️ 有替代、❌ 没有，等用户拍板。
4. 备份：`target.json` → `target.json.bak`，manifest → 带时间戳的备份；同时在 `docs/changelog.md` 记下旧值与待定项。
5. 写新 `target.json`，按确认结果调整 mod 清单；不自动删文件，不自动替换没确认的 mod。
6. 重新生成 `.mrpack`，按 `mc-pack-release` 出包；changelog 写清旧→新、增删 mod、需手动补装、已放弃项。
7. 给用户“需手动补装/已放弃”清单，提醒存档与客户端配置可能不兼容。跨大版本时在 README 注明“这是新包，不是升级”。

## 护栏

- 先备份后修改；改完必须重新出包，不能只改 `target.json`。
- 不自动删旧 jar、旧配置、旧存档。
- 加载器切换（Forge↔NeoForge↔Fabric）按跨大版本处理，先确认所有 mod 都有对应版本。
- 没有 `target.json.bak` 与 changelog 记录，视为流程未完成。
