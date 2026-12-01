# Mod Jar 补丁命令与模板

## 1. 备份与哈希

```powershell
$src = 'F:\path\to\mods\example.jar'
$work = 'F:\DSH工作区\work-scan\example-patch-20261201-1200'
New-Item -ItemType Directory -Path $work, "$work\original", "$work\src", "$work\classes", "$work\out", "$work\dist" -Force
Copy-Item -LiteralPath $src -Destination "$work\original\example.jar"
Get-FileHash -Algorithm SHA256 -LiteralPath "$work\original\example.jar"
```

## 2. 看 jar 内容

```powershell
jar tf "$work\original\example.jar" > "$work\jar-list.txt"
Select-String -Path "$work\jar-list.txt" -Pattern 'mods\.toml|fabric\.mod\.json|mixins|\.class$'
```

## 3. 反编译

只反编译目标 class。工具可用 CFR 或 Vineflower：

```powershell
java -jar "<cfr.jar>" "$work\original\example.jar" --outputdir "$work\src" --analyseas jar
```

没有反编译器就停下来问用户，不自动下载。

## 4. classpath

从 PCL 实例收集，不要手写猜测：

```powershell
$instance = 'F:\anzhuangbao\pcl\.minecraft\versions\肥鱼修仙'
$libs = Get-ChildItem "$instance\libraries" -Recurse -Filter '*.jar' | ForEach-Object FullName
$cp = ($libs + "$instance\肥鱼修仙.jar") -join ';'
```

如果目标是服务端类，再加上对应 Forge/NeoForge 的 server/universal jar。

## 5. 编译

```powershell
javac -encoding UTF-8 -cp $cp -d "$work\classes" "$work\src\com\example\Target.java"
```

编译失败先看缺失类属于哪个库，不要把整个实例 jar 全塞进 classpath。

## 6. 回填 class

```powershell
# 解包原 jar
7z x "$work\original\example.jar" -o"$work\out" -y

# 覆盖目标 class
Copy-Item -Force "$work\classes\com\example\Target.class" "$work\out\com\example\Target.class"

# 重打包
Push-Location "$work\out"
jar --create --file "$work\dist\example-patch-1.0.0.jar" .
Pop-Location
```

不要把 `src/`、`PATCH.md`、临时目录打进 jar。

## 7. Mixin 注意

- 复用已有 `*.mixins.json` 和 refmap 最稳。
- 新增 mixin 要同步更新配置，并确保加载器会扫描。
- Forge 1.20.1 没有 refmap 时，优先直接改 class，不要硬加 mixin。
- 注入点消失是常见失败原因，先 `javap` 确认目标方法签名。

## 8. 验证

```powershell
jar tf "$work\dist\example-patch-1.0.0.jar" | Select-String 'Target.class|mixins.json'
Get-FileHash -Algorithm SHA256 -LiteralPath "$work\dist\example-patch-1.0.0.jar"
```

放进 PCL 实例前备份原 jar：

```powershell
Copy-Item -Force "$instance\mods\example.jar" "$work\original\example.jar"
Copy-Item -Force "$work\dist\example-patch-1.0.0.jar" "$instance\mods\example.jar"
```

启动后看：

```text
logs/latest.log
crash-reports/
```

失败就还原原 jar。

## 9. PATCH.md 模板

```markdown
# Example Mod Patch

- 原 jar：example.jar
- 原 sha256：...
- patched jar：example-patch-1.0.0.jar
- patched sha256：...
- modId / 版本：example / 1.0.0
- MC / 加载器：1.20.1 / Forge 47.4.28

## 改动

- `com/example/Target.class`：修复 ...
- `assets/example/lang/zh_cn.json`：补充 ...

## 原因

...

## 测试

- 环境：Windows + PCL + Java 17
- 结果：启动到主菜单 / 进入世界 / 服务端启动
- 日志：`logs/latest.log` 无新异常

## 回滚

用 `original/example.jar` 覆盖 `mods/example.jar`。
```
