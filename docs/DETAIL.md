# 我的世界工具箱

为 DSH 增加两个 Agent 预设：整合包工程与模组开发。技能随包分发，只在这两个预设中可见。

## 我的世界整合包（`mc-pack`）

负责 mod 选型、前置依赖、整合包盘点、配置调优、手动版本切换与 `.mrpack` 发布。版本以工程内 `target.json` 为准，用户未明确要求时不改版本。

## 我的世界模组开发（`mc-mod-dev`）

负责 Forge、NeoForge、Fabric 模组的新建与修改、API 对照、汉化与发布。写代码前检查 JDK、Java、磁盘与 Maven 连通性。

## 长会话与上下文

两个预设都自带 compaction：压力升高时自动把旧历史压成摘要，也能随时 `/compact`；超长工具结果会被裁剪后再交给模型。单会话压力超约 60% 先压缩，超约 75% 或报 `CONTEXT_WINDOW_EXCEEDED` 请新开会话。多包对比建议每包一个子代理或新会话，完整报告写入 `work-scan/`，对话只留摘要。

## 技能与工具

22 个技能：整合包（目标推导、盘点、崩溃取证、合并、分发、任务书、版本、发布、来源、骨架、服务端转换）、模组（开发、构建、API、升级、发布）、通用（物品查询、jar 拆解与补丁、汉化、查版本、排错）。工具：`tools/modpack.py`（search / resolve / verify / target / scan / diff / pack）与 `tools/quests.py`（FTB 任务书尽力校验）。

## 上下文与更新

两个预设都带 compaction：压力升高时自动压缩历史，另有 `/compact` 与超长工具结果裁剪；`mc-pack` 还带子代理与 workflow 组，多包对比可以拆开跑。从 npm / 私有 registry 安装后插件页会出现 Update；`.tgz` 安装不能一键更新，迁移步骤见 `docs/UPDATE.md`。

## 版本要求

DSH `>=0.2.2-rc.1 <0.4.0-0`，Node `^22.19.0 || >=24.0.0`。整合包需要联网访问 Modrinth；CurseForge 需要 `CURSEFORGE_API_KEY`。模组开发另需 JDK 17（1.21+ 可能需要 21）。