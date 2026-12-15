# Gradle 构建：命令、镜像与判据

## 1. 镜像 init.gradle

放到 `%USERPROFILE%\.gradle\init.gradle`（全局）或工程根（需 `--init-script init.gradle`）。只改仓库解析，不改工程。

```groovy
// init.gradle —— 国内网络优先走阿里云，找不到再回落官方
def mirrors = [
    'https://maven.aliyun.com/repository/public',
    'https://maven.aliyun.com/repository/gradle-plugin',
    'https://maven.aliyun.com/repository/central',
]

allprojects {
    buildscript {
        repositories {
            mirrors.each { u -> maven { url u } }
            mavenLocal()
        }
    }
    repositories {
        mirrors.each { u -> maven { url u } }
        mavenLocal()
    }
}
```

Forge/NeoForge 自己的 `maven.minecraftforge.net` 不在阿里云镜像里，仍走官方；如果官方慢，至少依赖大头已经走镜像。

## 2. 后台构建 + 轮询

```powershell
$proj = 'F:\path\to\mod'
$env:JAVA_HOME = 'F:\anzhuangbao\jdk17'
$env:GRADLE_USER_HOME = "$proj\.gradle-home"
chcp 65001 | Out-Null
$log = "$proj\build.log"
if (Test-Path $log) { Remove-Item $log -Force }
$p = Start-Process -FilePath "$proj\gradlew.bat" -ArgumentList 'build','--console=plain','--stacktrace' `
     -WorkingDirectory $proj -RedirectStandardOutput $log -RedirectStandardError "$proj\build.err.log" `
     -PassThru -NoNewWindow
"pid=$($p.Id) log=$log"
```

轮询（每 30–60 秒一次，别更密）：

```powershell
$log = 'F:\path\to\mod\build.log'
$size = (Get-Item $log -ErrorAction SilentlyContinue).Length
Start-Sleep -Seconds 45
$new = (Get-Item $log -ErrorAction SilentlyContinue).Length
"$size -> $new"
Get-Content $log -Tail 5
```

判据：

| 观察 | 结论 |
|---|---|
| `build.log` 变长 / daemon 日志在写 | 在干活，继续等 |
| 连续 3 分钟两边都不动 | 怀疑卡住，看 daemon 日志找原因 |
| 出现 `BUILD SUCCESSFUL` | 收产物 |
| 出现 `BUILD FAILED` | 按报错处理，别重启 |

## 3. daemon 与 JVM 参数

`gradle.properties`：

```properties
org.gradle.jvmargs=-Xmx3G -Dfile.encoding=UTF-8
org.gradle.daemon=true
org.gradle.parallel=true
org.gradle.caching=true
```

启动时**不要**再传 `--no-daemon`；`-Xmx` 与 `org.gradle.jvmargs` 不一致会触发 single-use daemon（日志里会写 `single-use Daemon process will be forked`），每次构建都重新初始化。

## 4. 收产物

```powershell
$libs = Get-ChildItem "$proj\build\libs" -File -Filter *.jar |
        Where-Object { $_.Name -notmatch '-dev\.jar$|-sources\.jar$|-javadoc\.jar$' }
$libs | ForEach-Object {
    $sha = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
    "$($_.Name)  $($_.Length) bytes  sha256=$sha"
}
```

- Forge：`build` 里已含 `reobfJar`（`build.log` 里能看到 `Task :reobfJar`），`build/libs` 的成品可直接分发。
- Fabric/NeoForge：确认 `jar` 或 `remapJar` 任务的输出，别拿 `*-dev.jar`。
- 检查内容：`jar tf <jar>` 里要有主类、`META-INF/mods.toml` 或 `fabric.mod.json`、`pack.mcmeta`。

## 5. 冷启动耗时参照

| 阶段 | 耗时（首次） |
|---|---|
| 下载 Gradle 发行包 | 1–5 分钟（100 MB+） |
| 解析 Forge/NeoForge 依赖 | 3–15 分钟（视网络） |
| MCP 重映射（`JAR transformation`） | 1–5 分钟 |
| 编译 + reobf | 30–90 秒 |
| 热缓存再次构建 | 20–60 秒 |

## 6. 失败对照

| 报错 / 现象 | 处理 |
|---|---|
| `Could not resolve ...` | 网络/镜像问题；配 init.gradle 后重试，别改工程 |
| `OutOfMemoryError: Java heap space` | 调大 `org.gradle.jvmargs`（-Xmx4G），再 `gradlew --stop` 重来 |
| `Gradle build daemon has been stopped: stop command received` | 被人为 kill；用同一命令重跑，缓存还在 |
| `reobfJar` 失败 | 看 `build.log` 里第一个 error，通常是 mixin/依赖版本不匹配 |
| 日志花屏 | `chcp 65001` + `-Dfile.encoding=UTF-8`；工程路径改 ASCII 最稳 |
| 找不到 `gradlew.bat` | 用本机 `gradle`，或先生成 wrapper（需要本机 gradle） |