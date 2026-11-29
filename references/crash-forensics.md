# 崩溃取证手册

## 四层测试矩阵

| 层级 | 通过标准 | 失败常见原因 |
|---|---|---|
| 1 主菜单 | 窗口出现、可点按钮 | 加载器/Java 不匹配、核心库缺失 |
| 2 新建世界 | 生成进度走完、能进去 | registry 重复/缺失、数据包、 biome 报错 |
| 3 加载存档 | 旧存档能进、区块正常 | 存档版本、结构 mod、注册表变更 |
| 4 服务端 | 启动完成、能连上 | 客户端专属 mod、side 错配、EULA、端口 |

每层单独记录“通过 / 失败 / 未测 + 证据”，不允许合并成一句“能启动”。

## 证据顺序

1. `crash-reports/crash-<时间>-<端>.txt` 最新一份
2. `logs/latest.log`
3. `logs/debug.log`（信息最全，也最容易被截断）
4. 启动器日志、`hs_err_pid*.log`（JVM 崩溃才是这类）

看第一个异常与完整 `Caused by` 链；报告顶部的 `Description` 常常只是表象。

## debug.log 关键词对照

| 关键词 | 多半指向 |
|---|---|
| `InjectionError` | mixin 注入点不存在（版本不符/被别的 mod 改了目标） |
| `ModifyConstant conflict` | 两个 mod 改同一常量，冲突 |
| `MixinTransformerError` | mixin 转换失败，常伴随上面两条 |
| `RegistryDataLoader` / `Failed to load registries` | 注册表重复或缺失 |
| `Missing registry` / `Unbound` | 引用了不存在的注册项 |
| `NoSuchFieldError` / `NoSuchMethodError` | 对不上版本的 API |
| `EnumSet` / `JumboEnumSet` | 枚举超限，常见于大量注册 |
| `ExceptionInInitializerError` | 静态初始化炸了，往上看它的 `Caused by` |

## 隔离记录模板

```
改动：mods/xxx.jar → _disabled/xxx.jar
层级：2 新建世界
结果：仍失败 / 已通过
证据：registry 重复：minecraft:xxx 由 a.jar 与 b.jar 同时提供
下一步：再隔离 b.jar
```

规则：一次只移一个；移动不删除；改前备份；每步都重跑对应层级。

## 侧别判断

- 客户端专属：小地图、光影、视角、按键宏。装到服务端会直接崩。
- 服务端专属：权限、经济、反作弊。装到客户端常无事但无意义。
- 双端：内容类 mod。两端版本必须一致。
