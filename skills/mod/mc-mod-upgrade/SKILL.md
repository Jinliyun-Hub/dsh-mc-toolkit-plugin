---
name: mc-mod-upgrade
description: 当要升级某个 mod、或核对 jar 真实版本与文件名是否一致时使用。以元数据版本为准，升级前后都要验证。
---

# 模组升级

## 什么时候用

用户说要升某个 mod、换构建号，或怀疑 jar 名与真实版本不符。

## 步骤

1. 读元数据版本：`META-INF/mods.toml`、`fabric.mod.json`，必要时 `MANIFEST.MF`。把元数据版本、文件名、目标版本三者对照；不一致就指出来，以元数据为准。
2. 查依赖闭包：它需要哪些前置、又被哪些 mod 依赖；缺一个都别升。
3. 校验加载器/MC 版本区间是否覆盖当前 `target.json`；没有 `target.json` 先走 `mc-pack-target`。
4. 看 mixin/config 变化：`*.mixins.json` 增删、config 键改名、默认值变化。需要时做**有界**的类/资源差异，只比清单与关键类，不要整包 dump。
5. 升级前把旧 jar 备份到 `_disabled/` 或带时间戳目录，不删除。
6. 升级后按 `mc-crash-forensics` 的对应层级测试；失败就回滚到备份并记录。
7. 输出：旧版本 → 新版本、依赖变化、测试结果、回滚命令。

## 护栏

以元数据为准，不凭文件名判断；不自动删除旧 jar；不跳测试。
