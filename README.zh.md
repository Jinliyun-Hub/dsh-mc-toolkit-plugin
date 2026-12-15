# 我的世界工具箱（Minecraft Toolkit，中文版）

给 DeepSeek Harness 的两个 Agent 预设：一个做整合包，一个写模组。技能随插件包分发，只在这两个预设里出现。

作者：运

## 两个预设

| 预设 | 适合做什么 |
|---|---|
| 我的世界整合包（`mc-pack`） | 选 mod、查前置、盘点差异、推导版本、崩溃取证、多格式分发（mrpack / PCL / CurseForge）、备份回滚、jar 补丁（mixin，mc-mod-patch）、可选服务端转换（需装 dsh-zh-server） |
| 我的世界模组开发（`mc-mod-dev`） | 新建或修改 Forge、NeoForge、Fabric 模组，构建出包，改现成 jar / mixin 补丁，升级、汉化，发布 |

## 安装

1. 打开 DSH 的「插件」页。
2. 点「添加插件」，选择下载到的 `dsh-mc-toolkit-<版本>.tgz`（例如 `dsh-mc-toolkit-1.0.8.tgz`）；或按 [docs/UPDATE.md](docs/UPDATE.md) 从 registry 安装，之后可一键更新。
3. 安装完成后重启 DSH，或按页面提示刷新。

安装会把包写入当前 profile 的 `node_modules`，由插件管理器维护 profile，不要手改 profile 的 `package.json` 或 `cordis.patch.yml`。安装过程会在 Host 进程执行插件行，DSH 可能要求 Full access 或批准。

## 使用

新建会话时，在模式/预设选择里选「我的世界整合包」或「我的世界模组开发」。会话创建后不能切换预设；需要另一个模式就新建会话。

## 示例

- 做包：「从零搭一个 1.20.1 Forge 整合包，先确认 target.json 和目录，再列 mod 清单。」
- 对比：「对比 A、B 两个整合包，按 modId 列出公共、独有、附属和版本冲突。」
- 物品：「XX 物品怎么获得？」会先查 MC 百科，查不到会明确说没找到。
- 改版本：「把整合包升级到 1.21.1 NeoForge」才会走版本切换；不说就不动 `target.json`。
- 打补丁：「用 mc-mod-patch 改这个 jar，先备份原 jar，改完给我 patched jar 和 PATCH.md，不要跑 Linux 测试。」

## 需要什么

- DSH `>=0.2.2-rc.1 <0.4.0-0`，Node `^22.19.0 || >=24.0.0`。
- 网络能访问 Modrinth；CurseForge 需要环境变量 `CURSEFORGE_API_KEY`（没有就只能手动安装）。
- 整合包出包需要磁盘 ≥ 2GB；模组开发需要 JDK 17（1.21+ 可能要 21）与 ≥ 5GB 磁盘。
- 改现成 jar 需要 JDK（与目标 MC 匹配）与 7-Zip；只读元数据不需要 JDK。
- 7-Zip 可选，默认路径 `F:\anzhuangbao\zip\7-Zip\7z.exe`，也可用 PATH 里的 `7z`。
- 长对比会话很吃上下文：两个预设已自带 compaction；单个会话压力超过约 60% 请 `/compact`，超过约 75% 或报 `CONTEXT_WINDOW_EXCEEDED` 请新开会话。

## 常见问题

**看不到两个模式？** 确认插件包已安装并在插件页启用；重启 DSH 后新建会话再看。预设只影响新会话。

**`.mrpack` 导入失败？** 先校验 sha256；确认启动器支持 `.mrpack` 且版本较新；换 Prism Launcher 或 Modrinth App 试。具体步骤见 [references/launcher-import.md](references/launcher-import.md)。

**mod 装不上？** 看是否是 CurseForge `allowModDistribution=false` 的包，这类只能手动安装；再检查加载器、MC 版本和前置依赖是否与 `target.json` 一致。

**没有 JDK 怎么办？** 装 Temurin 17：<https://adoptium.net/temurin/releases/?version=17> 。安装时勾选 Set JAVA_HOME 和 Add to PATH，重启 DSH 后运行 `javac -version` 验证。不会自动替你安装。

**长对比会话报 `CONTEXT_WINDOW_EXCEEDED`？** 说明上下文已经塞满，重试无效。先 `/compact` 压缩历史；已经报错了就新开会话，让 `mc-pack-audit` 把完整报告写到 `work-scan/`，对话里只留摘要。

## 省 token 建议

`mc-pack` / `mc-mod-dev` 默认挂 compaction：压力升高时自动把旧历史压成摘要，另带 `/compact` 手动命令和超长工具结果裁剪。这些只是机制，不保证一定省钱——压缩本身要一次模型请求，也压不掉系统提示与工具定义。

- 长会话先 `/compact`；多包对比按“一个包一个会话或子代理”拆开，父会话只收摘要。
- 工具结果超过约 5 万字符时，先裁剪或落盘再引用（`read` 带 offset/limit、先 `grep` 定位）。
- 报告、日志、语言文件写进文件，别整份读进对话。
- 需要时调低 reasoning effort / `maxTokens`；同一会话的稳定前缀还能命中 prompt cache，新开会话会重置。
- 简单任务用新会话，往往比在长会话里继续更省。

## 可选：服务端转换

把整合包转成可运行服务端需要额外安装 **dsh-zh-server** 插件，它提供 `zh_analyze` / `zh_convert` 两个工具和一个面板。

- 不装也能正常用本工具箱；`mc-pack` 里问“转服务端”时，技能会先提示安装，然后再走手动流程。
- 装上后这两个工具在会话里直接可用，`mc-pack` 的 `mc-pack-server` 技能会告诉你参数怎么填。
- 转换是可选能力，本包不声明对它的依赖，卸载后预设照常工作。

## 更新

- 从 npm 或私有 registry 安装的包，插件页会出现 **Update**，点一下即可升级。
- 从 `.tgz` 或目录链接安装的包没有版本源，**不能一键更新**：需要 Remove 后从 registry 重装一次。
- 首次迁移、私有 registry 配置与常见问题见 [docs/UPDATE.md](docs/UPDATE.md)。
- 旧会话不会自动换成新预设；升级后请新建会话。

## 许可

MIT。第三方 mod、材质、汉化文本仍归原作者，按各自许可证使用；本包不附带任何 mod jar。
