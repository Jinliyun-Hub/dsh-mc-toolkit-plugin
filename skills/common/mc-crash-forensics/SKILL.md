---
name: mc-crash-forensics
description: 当整合包或服务端启动失败、崩溃、卡加载、mixin 报错时使用。按四层矩阵取证，用隔离法定位，绝不用删除代替禁用。
---

# 崩溃取证与分层测试

## 四层测试矩阵

“启动成功”要分层验证，任一层失败都单独记录；不要用“能进主菜单”冒充“能玩”：

1. 主菜单能进——只证明加载器和界面起来了。
2. 能新建世界——证明 registry、数据包、地形大致可用。
3. 能加载存档——证明存档兼容、区块与结构没问题。
4. 服务端能启动并接受连接——证明没有客户端专属 mod、没有侧别错配。

**主菜单能进 ≠ 能建世界。**

## 证据顺序

`crash-reports/` 最新一份 → `logs/latest.log` → `logs/debug.log` → 启动器日志 / `hs_err_pid*.log`。先看第一个异常与 `Caused by` 链，不要只看报告顶部。

`debug.log` 关键词：`InjectionError`、`ModifyConstant conflict`、`MixinTransformerError`、`RegistryDataLoader`、`Failed to load registries`、`Missing registry`、`Unbound`、`NoSuchFieldError`、`EnumSet`/`JumboEnumSet`、`ExceptionInInitializerError`。

## 隔离

- 把可疑 jar 移到 `_disabled/`，一次只动一个，改前备份；**绝不用删除代替禁用**。
- 每次隔离后重跑对应层级，记录“改动 → 结果”。
- 客户端与服务端分开判断；客户端专属 mod 不进服务端。

## 输出

每层一行结论（通过 / 失败 / 未测），失败附证据行与下一步；不要贴整份日志。完整关键词表与隔离记录模板见 `references/crash-forensics.md`。
