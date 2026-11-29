# 合并详细流程

## 0. 前提校验

- MC 版本一致；加载器与构建号一致（构建号不同先决定基线）。
- 用户明确要求合并，且知道合并结果是一个新包，不是原地改某个包。

## 1. 扫描与并集

```bash
python tools/modpack.py scan <包A> --out work-scan/a.csv
python tools/modpack.py scan <包B> --out work-scan/b.csv
python tools/modpack.py diff <包A> <包B> --out work-scan/diff.md
```

按 modId 取并集；同 modId 多版本进决策表，不静默选。

## 2. 决策表

| modId | A 版本 | B 版本 | 采用 | 理由 | 来源 |
|---|---|---|---|---|---|
| example | 1.2.0 | 1.3.1 | B | 构建号更高且依赖满足 | B |

- 只在一侧出现的 mod：默认保留，标注“仅 A / 仅 B”。
- 依赖闭包：缺强制前置时先看另一侧是否已有，再在线解析。
- side：客户端专属写进“仅客户端”列，不进服务端包。

## 3. 冲突处理

| 范围 | 处理 |
|---|---|
| `config/` | 同名文件比对关键键；取一侧或手工合并 |
| `defaultconfigs/` | 同上，注意区分“默认值”和“用户改过” |
| `kubejs/` | 脚本可能互相覆盖，按 modId/脚本名逐文件比 |
| `datapacks/` | 同名数据包保留高版本，注意 `pack_format` |
| `resourcepacks/` | 只保留一套主材质，其余标记可选 |
| FTB 任务 | 任务书合并风险最高，建议只保留一套 |
| FancyMenu | 主菜单布局冲突时保留一套并记录 |

## 4. 落地

1. 新建目标目录，先备份（见 `backup-rollback.md`）。
2. 复制采用的文件；被替换的旧文件移到 `_disabled/` 或时间戳目录。
3. 生成合并报告 `work-scan/merge-<时间>.md`：来源、决策表、冲突处理、待办。

## 5. 验收

1. `mc-crash-forensics` 四层测试全部通过。
2. `modpack.py scan` 无重复 modId、无缺失强制前置。
3. `mc-pack-distribute` 出包，记录 sha256 与 changelog。
