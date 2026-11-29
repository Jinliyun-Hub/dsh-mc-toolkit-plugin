# 启动器实例与版本 JSON

## PCL2

```
<实例>/
  .minecraft/            # 或实例根就是 .minecraft
    versions/<名字>/<名字>.json
    versions/<名字>/<名字>.jar
    mods/  config/  options.txt  resourcepacks/  saves/
  PCL/config.json        # 启动器自身配置：Java、内存、版本隔离
```

- `<名字>.json` 是标准 Minecraft 版本 JSON：`id`、`inheritsFrom`、`clientVersion`、`libraries[]`、`mainClass`。
- 识别加载器看 `libraries`，不要看文件夹名。

## HMCL

- 目录结构与 PCL 接近，版本 JSON 同名同结构。
- HMCL 的实例元数据另存 `hmclversion.cfg`/`instance.cfg`，缺版本 JSON 时可用作线索，但**不作为主依据**。

## Prism Launcher

```
instances/<名字>/
  instance.cfg           # 显示名、内存
  mmc-pack.json          # components: net.minecraft / net.minecraftforge / net.neoforged / net.fabricmc.fabric-loader
  .minecraft/mods/ ...
```

- `mmc-pack.json` 的 `components[].uid` 与 `version` 直接给出加载器与构建号。

## 版本 JSON 里的加载器信号

| libraries / uid | 加载器 | 版本段 |
|---|---|---|
| `net.minecraftforge:forge:1.20.1-47.2.0` | forge | `47.2.0`（取最后一段） |
| `net.neoforged:neoforge:21.1.9` | neoforge | `21.1.9` |
| `net.fabricmc:fabric-loader:0.15.11` | fabric | `0.15.11` |
| `org.quiltmc:quilt-loader:0.23.1` | quilt | `0.23.1` |
| `net.minecraft:client:1.20.1` | — | MC 版本线索 |

## 双端同步

- 客户端 `mods/` 与服务端 `mods/` 不是镜像：客户端专属（小地图、光影、视角）不进服务端。
- 同步只同步“两端都要”的 mod、`config/`（按 side 分开的子目录除外）与 `datapacks/`。
- 同步前先两侧各跑一次 `modpack.py scan`，用 modId 集合比对，而不是比文件名。

## 常见坑

- 实例里有多个 `versions/*`，正在用哪个以启动器设置或 `target.json` 为准。
- `id` 常被改成中文或带后缀，不要当 MC 版本用。
- 版本隔离关掉时，`.minecraft/mods` 会混入其它实例的 mod。
