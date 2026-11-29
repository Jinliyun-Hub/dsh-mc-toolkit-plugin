# FTB 任务书格式

## 目录

```
config/ftbquests/quests/
  data.snbt              # 任务书全局数据（版本、设置）
  chapters/<章节>.snbt   # 章节：任务、奖励、连线
  chapter_groups.snbt    # 章节分组（可选）
  reward_tables/<表>.snbt
```

## 章节文件主干

```snbt
{
  id: "0123456789ABCDEF"
  group: ""
  order_index: 0
  filename: "chapter_1"
  title: "第一章"
  icon: "minecraft:grass_block"
  quests: [
    {
      id: "1A2B3C4D5E6F7890"
      title: "起步"
      tasks: [{ id: "0000000000000001", type: "item", item: "minecraft:oak_log", count: 8 }]
      rewards: [{ id: "0000000000000002", type: "item", item: "minecraft:stone_axe" }]
      dependencies: []
      x: 0.0d
      y: 0.0d
    }
  ]
}
```

## 字段要点

- `id` 是 16 位十六进制大写串；同一文件内不能重复。
- `dependencies: ["<quest id>"]` 是前置；不能引用不存在的 id，不能成环。
- `tasks[].item` / `tasks[].tag` 必须能在 `items.json` 或整合包内 jar 元数据里找到。
- `type` 常见值：`item`、`tag`、`advancement`、`stat`、`checkmark`、`dimension`、`kill`。
- `rewards[]` 支持 `item`、`xp`、`xp_levels`、`loot`、`choice`、`random`。
- 任务链断开通常表现为“任务出现在书里但永远不可完成”：检查前置引用与 `tasks` 是否为空。

## 校验项

| 检查 | 级别 | 说明 |
|---|---|---|
| id 重复 | 错误 | 同章节内重复直接坏档 |
| 前置引用不存在 | 错误 | 断链 |
| 前置成环 | 错误 | 无法推进 |
| 任务引用的 item/tag 找不到 | 警告 | 可能来自未安装的 mod |
| 奖励数量超预算 | 警告 | 默认单任务 ≤ 4 个奖励 |
| SNBT 解析失败 | 提示 | 标注「未完全解析」，退回正则检查 |

## 工具

```bash
python tools/quests.py check <任务书目录> [--items items.json] [--max-rewards 4] [--json]
```

能解析就做结构与引用校验；解析不了就退回结构/正则检查，并在报告里明确写「未完全解析」。
