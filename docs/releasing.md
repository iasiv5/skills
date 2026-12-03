# 发版 runbook（dsh-plugin / @iasiv5/dsh-skills）

发版单一入口：`dsh-plugin/scripts/release.sh vX.Y.Z`。本文是发版操作的单源参考；上游同步与目录约定见 [README](../README.md)。

## 0. 三条硬纪律

1. **版本段由 skills-manifest.json diff 决定**（semver-by-manifest，与 CI `release.yml` 及 `release.sh` 内的 version-gate 同一判据）：新增 skill → **minor**；移除/改名 → **major**；仅内容更新 → patch。bump 前本地预检：

   ```bash
   cd dsh-plugin
   export npm_config_cache="$HOME/workspace/.dsh-research/npm-cache-dshskills"  # gate/build/test 内部 npm 调用需要可写缓存
   node scripts/version-gate.mjs v<X.Y.Z>   # 预期输出 "semver satisfies manifest diff"
   ```

   （gate 已下沉进 `release.sh` 链：版本段选错会在 push 前被拦下，但 bump 前预跑仍能把版本号定对再动文件。）

2. **npm 调用一律前指可写缓存**（`npm_config_cache`，示例见上）——gate 的 `npm view`、build、test 内部的 npm 调用都会碰缓存，只读默认缓存会 EROFS/EACCES。

3. **公开仓 push 前固定动作**：`grep -F -c mirrors.tencentyun.com package-lock.json` 必须 0（VPC 构建会把私有镜像域名写进 lockfile，外部用户 `npm ci` 直接装不上）。

## 1. 发版序列

```bash
cd dsh-plugin
npm version <X.Y.Z> --no-git-tag-version   # package.json + package-lock.json 同步；plugin.json 等 6 份宿主清单由 build 以 package.json 为唯一真源同步
npm run build && npm test                  # 判据：staged 数 = skills/ 目录数 − 排除政策集合（见下方"打包范围"），测试全绿
git add -A && git commit -m "chore(release): dsh-skills <X.Y.Z>——<变更摘要>"
./scripts/release.sh v<X.Y.Z>              # 版本三处一致 → 干净树 → build+test → version-gate → 快进预检 → push main → tag → push tag
```

**打包范围**：`wb-*` 五件（WorkBuddy 专用）与许可排除项不进 npm tarball，但留在仓库 `skills/`。`staged 数 < skills/ 目录数` 是政策，不是同步缺口。

## 2. 发布监视（workflow 绿 ≠ 已上架）

tag 推送触发 `.github/workflows/release.yml`——**workflow 文件名是 release.yml，不是 publish.yml**。workflow success 只代表 npm 受理入暂存队列；scoped 包 staged 17–59 分钟属正常。上架判据三键：

```bash
curl -s "https://registry.npmjs.org/@iasiv5%2Fdsh-skills/<X.Y.Z>"        # per-version 文档 200
curl -s "https://registry.npmjs.org/@iasiv5%2Fdsh-skills" | jq .dist-tags # latest 推进
```

只盯单一端点会被 CDN 假 200/假 404 误报转正；维护者本地的两阶段监视脚本（私有 know-how 工具集 `release-monitor.sh`）第 5 参必填 `release.yml`。

## 3. 失败重发姿势

- **version-gate 拒发**（如新增 skill 误走 patch）：修正版本号重新 bump → commit → **删除废弃 tag**（`git push origin :refs/tags/v<旧>` + `git tag -d v<旧>`）→ 用新 tag 重跑 release.sh。
- **workflow success 后的窗口期**：npm 已受理时重推同 tag 会撞 `Cannot publish over previously staged version`（409）——先轮询三键等转正，勿急重推；确认失败需重发时 `git tag -f` + `git push -f` 让 tag 指向新 commit 自动重新触发 publish，勿再手动 dispatch（双通道并发 409）。
