# 备份与回滚

## 备份什么

改任何文件之前，先备份这几类：

| 对象 | 位置示例 | 说明 |
|---|---|---|
| `target.json` | 工程根 | 版本基线 |
| 清单 | `modrinth.index.json` / `manifest.json` | 发布源 |
| mods 清单 | `mods/*.jar` 列表 + `modpack.py scan` 的 `mods.csv` | 用来对账 |
| 配置 | `config/`、`defaultconfigs/`、`kubejs/` | 冲突高发 |
| 任务书 | `config/ftbquests/` | 结构一改就难回滚 |
| 主题 | `config/fancymenu/`、`options.txt` | 品牌迁移前 |

## 备份目录

```
backups/<YYYYMMDD-HHmm>/
  target.json
  modrinth.index.json
  mods.csv
  config/
  fancymenu/
  options.txt
  ROLLBACK.md        # 本次改了哪些文件、每条回滚命令
```

- 时间戳只增不改；不要覆盖上一条备份。
- 备份与产物分开：`backups/` 不进发布包。

## 禁用而不是删除

- 移除 mod 只移到 `mods/_disabled/`，保留原文件；JVM 不会加载子目录里的 jar。
- 禁用配置改名为 `*.disabled`，不删。
- 需要彻底清理时由用户确认后再删，agent 不主动删。

## 回滚命令（写进 ROLLBACK.md）

```powershell
# 还原单个文件
Copy-Item -Force 'backups\20260101-1200\target.json' 'target.json'
# 还原目录
Copy-Item -Recurse -Force 'backups\20260101-1200\config\*' 'config'
# 恢复被禁用的 mod
Move-Item 'mods\_disabled\example.jar' 'mods\example.jar'
```

## 发布前保留上一版

- 每次发布把上一版产物留一份（例如 `dist/archive/<版本>/`），出问题能回退到可用的包。
- changelog 里写清“上一版是哪个文件、sha256 是多少”。
