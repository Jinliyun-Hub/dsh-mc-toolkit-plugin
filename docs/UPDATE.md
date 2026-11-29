# 更新与 registry 迁移

## 为什么本地 tgz 不能一键更新

DSH 插件页只有**从 registry 安装**的依赖才提供 Update。用 `.tgz` 或目录链接装的包没有版本源，只能移除后重装。

## 发布到 registry（一次性）

```bash
npm login
npm publish --access public          # 公共 npm
# 私有 registry（Verdaccio 等）：
npm publish --registry https://registry.example.com
```

- 发布前确认 `package.json`：`name`、`version`、`license`、`files`、`exports` 完整。
- 包名被占用时改 scoped 名（如 `@your-scope/dsh-mc-toolkit`），并同步改 `cordis.patch.yml` 里 `customSkillDirs` 的路径段：`node_modules` → `node_modules/@your-scope/dsh-mc-toolkit/skills/...`，否则预设找不到技能。

## 朋友一次性迁移

1. 插件页 **Remove** 旧的 `dsh-mc-toolkit`（本地 tgz 或目录链接）。
2. **Add plugin** → 安装 `dsh-mc-toolkit@<版本>`（registry 源）。
3. 之后新版本在插件页会显示 **Update**，点一下即可。

> 迁移那一次必须 remove + 从 registry 装；第一次装好之后才有 Update。

## 私有 registry 配置

```bash
npm config set @your-scope:registry https://registry.example.com
```

- 只对 scoped 包生效；公共包仍走公共 registry。
- 朋友需要能访问该地址，并且（如果需要）已登录。

## 常见问题

| 现象 | 原因 |
|---|---|
| 插件页没有 Update | 装的是 tgz/目录链接，不是 registry 源 |
| Update 后技能缺失 | scoped 包名改了但 `customSkillDirs` 没同步 |
| 安装失败 | 版本要求不满足（`engines.dsh`）或 registry 不可达 |
