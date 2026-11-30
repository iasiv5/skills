# iasiv5/skills 多宿主通用原生插件布局（方案 A）实施计划

## 目标

对标 `google-gemini/gemini-skills` 与 `google-gemini/demolab`，将本仓库改造为以 `skills/<dir>/SKILL.md` 为唯一源目录的全生态原生插件仓：在仓库根与宿主约定目录落地 6 份静态插件/市场清单（Antigravity、Claude Code、Codex、Cursor，兼原生支持 `npx skills` / Context7），保留 `dsh-plugin/` 作为 `@iasiv5/dsh-skills` 的 DeepSeek Harness 专用 npm 发版壳，撤回方案 B 的 `ag-plugin` 分支同步，适配 `update.sh` 与 `.your-skill-collection.json`，并完成本机 Antigravity 去重与切换验收。

## 架构快照

```text
<repo-root>/                            # main 根即多宿主原生插件仓
├── skills/<skill-dir>/SKILL.md         # 33 个 skill 唯一编辑源（git mv 迁入）
├── plugin.json                         # Antigravity 原生清单（严格 10 键白名单，logo -> dsh-plugin/icon.svg）
├── .claude-plugin/
│   ├── plugin.json                     # Claude Code 原生插件清单
│   └── marketplace.json                # Claude Code 市场清单
├── .codex-plugin/plugin.json           # OpenAI Codex 原生插件清单（"skills": "./skills"）
├── .agents/plugins/marketplace.json    # OpenAI Codex 市场清单
├── .cursor-plugin/plugin.json          # Cursor 原生插件清单（"skills": "./skills"）
├── update.sh                           # REPO_ROOT 与 SKILLS_DIR=$REPO_ROOT/skills 分层，备份留仓根 .backup/
├── .your-skill-collection.json         # 20 上游 + 13 本地自研（补登 5 个 ag-wb-* 为 level 2）
├── dsh-plugin/                         # DSH 专用 npm 发版壳（@iasiv5/dsh-skills）
│   ├── icon.svg                        # 双端复用图标源
│   ├── package.json                    # 唯一 version 真源（当前 1.3.8），files 不含 plugin.json
│   ├── scripts/plugin-manifests.mjs    # 6 份多宿主清单纯校验与版本同步逻辑
│   ├── scripts/build.mjs               # 扫 ../skills/，先结构校验 6 份清单再同步版本，stage -> dsh-plugin/skills/
│   ├── scripts/version-gate.mjs        # 校验 tag == package.json == 全部 6 份宿主清单 + semver-by-manifest
│   └── test/plugin-manifests.test.mjs  # 多宿主清单校验与真文件不变量单测
└── .github/workflows/{ci,release}.yml  # 单分支守卫 6 份清单同步；保留重跑安全与正确 Release 附件路径
```

## 全局约束

1. **目录与历史**：仓库根全部 33 个 skill 目录须用 `git mv <dir> skills/<dir>` 迁入 `skills/`，保留 git 变更历史，不修改各 skill 内容。
2. **版本单源与无副作用校验**：`dsh-plugin/package.json` 的 `version`（当前 `"1.3.8"`）是唯一真源；`build.mjs` 必须先在内存通过全部 6 份宿主清单结构校验，再在非 `--check` 模式下同步写回版本号（非法清单零写盘副作用）；`ci.yml` 与 `release.yml` 均以 `git -C .. diff --exit-code` 阻断未提交的版本漂移。
3. **Antigravity 清单白名单**：仓根 `plugin.json` 仅允许 AG 官方 10 个顶层键（`name`, `displayName`, `version`, `description`, `logo`, `suggestedPrompts`, `author`, `homepage`, `repository`, `disabled`），禁止未知顶层键；`logo` 必须为存在的相对 POSIX 路径（`"dsh-plugin/icon.svg"`）；`suggestedPrompts` 为 3 条非空提示词，且全部指向 `modelInvocable: true` 的 skill（`writing-plans`、`architecture-diagram`、`code-review`）。
4. **禁跟踪守卫**：`main` 分支永远禁止跟踪 `node_modules/`、`dsh-plugin/skills/`、`dsh-plugin/skills-manifest.json`。
5. **许可与上游同步边界**：仅许可允许再分发的 skill 进入 `skills/`；`update.sh` 备份保留在 `$REPO_ROOT/.backup/`（位于 `skills/` 之外）。
6. **平台与环境约束**：
   - 本计划命令假定当前工作目录为仓库根（Windows PowerShell `pwsh`，Node `>=20`，npm `>=10`；Linux/macOS 执行者等价替换即可）。
   - 执行任何构建/测试前先确认 `Test-Path 'dsh-plugin/node_modules'`；执行 npm 命令前仅在外层未配置 `$env:npm_config_cache` 时回退至可写临时目录（`if (-not $env:npm_config_cache) { $env:npm_config_cache = Join-Path $env:TEMP "npm-cache-skills" }`），不强行覆写工作区已设缓存路径。
   - 遵循仓根 `.gitattributes`（`* text=auto eol=lf`），所有新增/修改的文本文件（含原本为 CRLF 的 `update.sh`）须归一化为 UTF-8 无 BOM + LF 行尾。
   - 公开仓库严禁写入本机用户名、本机绝对路径或内网镜像域名。
7. **存量保护与不推远端**：不修改 `$env:USERPROFILE\.claude\skills` 与 `$env:USERPROFILE\.workbuddy\skills`；未经用户明确同意不执行 `git push`。

## 输入工件与仓库现状基线（已核实）

- 设计决策：[docs/adr/0004-multi-harness-universal-plugin-layout.md](../adr/0004-multi-harness-universal-plugin-layout.md)
- 领域术语：[GLOSSARY.md](../../GLOSSARY.md)
- 仓库基线核实证据（2026-11-30 实测）：
  - `git rev-parse --short HEAD` → `5549ce5`（`chore: add .gitattributes to enforce LF line endings`）
  - 仓根含 `SKILL.md` 的目录共 **33** 个：`Geek-skills-keqian-method`, `Geek-skills-xuefeng-method`, `ag-wb-2d3d-mix-sketch`, `ag-wb-data-story-xkcd`, `ag-wb-engineering-slides`, `ag-wb-graphic-recording`, `ag-wb-newyorker-cartoon`, `answer-me-with-html`, `architecture-diagram`, `brainstorming`, `cleanup`, `code-review`, `codebase-design`, `darwin-skill`, `docx`, `domain-modeling`, `eli5`, `grill-with-docs`, `grilling`, `guizang-ppt-skill`, `guizang-social-card-skill`, `handoff`, `impeccable`, `improve-codebase-architecture`, `note-slides`, `npm-name-claim`, `pdf`, `retro`, `teach`, `wechat-draft`, `writing-for-agents`, `writing-plans`, `xlsx`。
  - 5 个 `ag-wb-*` 目录的 `SKILL.md` frontmatter 均已核实含 `disable-model-invocation: true`（对应 `.your-skill-collection.json` 的 `"level": 2`）。
  - 工作树当前带有上一轮方案 B 未提交改动：
    - 本计划**保留不动**的有效未提交改动：`dsh-plugin/scripts/version-gate-core.mjs`（`allowAlreadyPublished`）、`dsh-plugin/test/version-gate.test.mjs`（第 10 个单测）、`dsh-plugin/test/provider.test.mjs`（Windows 路径兼容）、`GLOSSARY.md`、`docs/adr/0004-multi-harness-universal-plugin-layout.md`。
    - 本计划在对应任务中显式替换或删除的过渡文件：`dsh-plugin/plugin.json`、`dsh-plugin/scripts/ag-manifest.mjs`、`dsh-plugin/test/ag-manifest.test.mjs`。
  - 当前 `update.sh` 整文件为 CRLF，Task 6 改完后须整文件转 LF。
  - 本机 `$env:USERPROFILE\.gemini\config\skills.json` 当前含 `{"entries":[{"path":"~/.claude/skills"}]}`；`$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills` 当前为方案 B tarball 副本（含 `lib/index.js`、`skills-manifest.json`，且 AG LS 返回 `logo` 以 `/iasiv5-skills/icon.svg` 结尾）。

## 文件结构与职责

- **Move (33 dirs)**: `<skill-dir>/` → `skills/<skill-dir>/`（唯一 skill 源目录）
- **Create**:
  - `plugin.json` — Antigravity 原生插件清单（严格 10 键）
  - `.claude-plugin/plugin.json` — Claude Code 原生插件清单
  - `.claude-plugin/marketplace.json` — Claude Code 市场清单
  - `.codex-plugin/plugin.json` — OpenAI Codex 原生插件清单
  - `.agents/plugins/marketplace.json` — OpenAI Codex 市场清单
  - `.cursor-plugin/plugin.json` — Cursor 原生插件清单
  - `dsh-plugin/scripts/plugin-manifests.mjs` — 6 份多宿主清单纯校验与版本同步模块（取代 `ag-manifest.mjs`）
  - `dsh-plugin/test/plugin-manifests.test.mjs` — 多宿主清单单测与真实 6 文件不变量校验（取代 `ag-manifest.test.mjs`）
- **Delete**（清理未提交的方案 B 过渡文件）:
  - `dsh-plugin/plugin.json`
  - `dsh-plugin/scripts/ag-manifest.mjs`
  - `dsh-plugin/test/ag-manifest.test.mjs`
- **Modify**:
  - `.gitignore` — 补充 `skills/` 路径下的 WorkBuddy 与本地运行态忽略规则
  - `dsh-plugin/package.json` — `keywords` 移除 `"antigravity"`/`"ag-plugin"`，`files` 移除 `plugin.json`，`test` 指向 `test/plugin-manifests.test.mjs`
  - `dsh-plugin/scripts/build.mjs` — 改扫 `../skills/`，集成 6 份多宿主清单先校验后版本同步，`packReport()` 禁止 `plugin.json` 与隐藏宿主插件目录进入 DSH tarball
  - `dsh-plugin/scripts/version-gate.mjs` — 校验全部 6 份多宿主清单与 `package.json` 版本一致
  - `.github/workflows/ci.yml` — 恢复全分支触发，Guard 校验 6 份清单无漂移与禁跟踪路径
  - `.github/workflows/release.yml` — 移除 `ag-plugin` 同步步骤与 tarball 内 AG manifest smoke，改为 6 份清单同步守卫 + DSH smoke（保留 `npm-state` 前置重跑安全与正确 Release 附件路径）
  - `update.sh` — 拆分 `REPO_ROOT` 与 `SKILLS_DIR="$REPO_ROOT/skills"`，备份留在 `$REPO_ROOT/.backup/`，并整文件归一化为 LF
  - `.your-skill-collection.json` — `local` 补登 5 个 `ag-wb-*` skill（均为 `level: 2`）
  - `README.md` — 补齐 DSH / AG / Claude Code / Codex / Cursor / `npx skills` / WorkBuddy 迁移说明
  - `dsh-plugin/README.md` — 聚焦 `@iasiv5/dsh-skills` 发版壳说明与多宿主导航
  - 本机环境（仓外）：`$env:USERPROFILE\.gemini\config\skills.json`（先备份再移除重复挂载）、`$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills`（先备份再按仓根新结构部署）

## 任务清单

### Task 1: 迁移 33 个 skill 目录至 `skills/`

- **目标**：将仓库根全部 33 个 skill 目录用 `git mv` 迁入 `skills/`，并更新 `.gitignore` 覆盖 `skills/` 下的 WorkBuddy 与本地状态文件。
- **涉及文件**：
  - Move: 33 个根级 skill 目录 → `skills/<dir>/`
  - Modify: `.gitignore`
- **接口契约**：
  - Consumes: 仓库当前根级 33 个含 `SKILL.md` 目录
  - Produces: 目录 `skills/<dir>/SKILL.md`（共 33 个）；`.gitignore` 中 `skills/` 下 WorkBuddy/本地运行态忽略规则
- **验证范围**：`skills/` 下恰好 33 个含 `SKILL.md` 的子目录，仓根 0 个含 `SKILL.md` 的目录，且逐路径 `git check-ignore -q` 验证全部 5 类路径均被忽略。

- [ ] **Step 1: 写当前状态检查（确认尚未迁移）**
  - Run（在仓库根目录执行）:
    ```powershell
    $rootCount = (Get-ChildItem -Directory | Where-Object { $_.Name -notlike '.*' -and (Test-Path (Join-Path $_.FullName 'SKILL.md')) }).Count
    $hasSkillsDir = Test-Path 'skills'
    Write-Host "rootSkills=$rootCount hasSkillsDir=$hasSkillsDir"
    ```
  - Expected: `rootSkills=33 hasSkillsDir=False`

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: 输出 `rootSkills=33 hasSkillsDir=False`（若非此状态则停下核对）

- [ ] **Step 3: 更新 `.gitignore` 并 `git mv` 迁移全部 33 个目录**
  - 将 `.gitignore`（当前全文 24 行）以 UTF-8 无 BOM + LF 替换为以下完整内容：
    ```gitignore
    .backup/
    __pycache__/
    *.pyc

    # Ignore all items with lark- prefix (including symlinks)
    /lark-*
    /lark-*/
    /skills/lark-*
    /skills/lark-*/

    # dsh-plugin build artifacts (staged skills snapshot + generated manifest)
    dsh-plugin/skills/
    dsh-plugin/skills-manifest.json

    # dependency trees (npm dev install)
    node_modules/

    # WorkBuddy 迁移状态文件：通过 ~/.workbuddy/skills junction 暴露，不属于技能库内容
    .disable_to_model_invocation_migration.json
    .model_invocation_to_override_migration.json
    /skills/.disable_to_model_invocation_migration.json
    /skills/.model_invocation_to_override_migration.json

    # WorkBuddy 市场安装的技能与本地凭证配置：留在技能库目录供本地使用，但不纳入 git 仓库
    /grill-me/
    /ima-skills/
    /skills/grill-me/
    /skills/ima-skills/
    /skills/wechat-draft/config.json
    ```
  - 再在仓库根执行迁移脚本（`git mv` 保留历史）：
    ```powershell
    $ErrorActionPreference = "Stop"
    New-Item -ItemType Directory -Force -Path skills | Out-Null
    $dirs = Get-ChildItem -Directory | Where-Object {
      $_.Name -notlike '.*' -and (Test-Path (Join-Path $_.FullName 'SKILL.md'))
    } | Sort-Object Name
    if ($dirs.Count -ne 33) { throw "Expected 33 skill dirs, got $($dirs.Count)" }
    foreach ($d in $dirs) {
      git mv $d.Name "skills/$($d.Name)"
      if ($LASTEXITCODE -ne 0) { throw "git mv failed for $($d.Name)" }
    }
    ```
  - Change: 全部 33 个 skill 目录迁至 `skills/<dir>/`，`.gitignore` 覆盖 `skills/` 下的 WorkBuddy 与本地状态文件。

- [ ] **Step 4: 运行并确认通过**
  - Run（`git check-ignore -q` 仅接受单个路径参数，必须逐路径循环检查）:
    ```powershell
    $ErrorActionPreference = "Stop"
    $rootCount = (Get-ChildItem -Directory | Where-Object { $_.Name -notlike '.*' -and (Test-Path (Join-Path $_.FullName 'SKILL.md')) }).Count
    $subCount = (Get-ChildItem skills -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') }).Count
    if ($rootCount -ne 0 -or $subCount -ne 33) { throw "Unexpected counts: rootSkills=$rootCount subSkills=$subCount" }
    $ignoredTargets = @(
      'skills/ima-skills/',
      'skills/grill-me/',
      'skills/lark-demo/',
      'skills/wechat-draft/config.json',
      'skills/.disable_to_model_invocation_migration.json',
      'skills/.model_invocation_to_override_migration.json'
    )
    foreach ($p in $ignoredTargets) {
      git check-ignore -q $p
      if ($LASTEXITCODE -ne 0) { throw "Expected path to be gitignored: $p (exit $LASTEXITCODE)" }
    }
    Write-Host "TASK1_OK rootSkills=$rootCount subSkills=$subCount ignoredChecked=$($ignoredTargets.Count)"
    ```
  - Expected: `TASK1_OK rootSkills=0 subSkills=33 ignoredChecked=6` 且退出码 0

---

### Task 2: 创建 6 份多宿主插件清单

- **目标**：在仓库根及 `.claude-plugin/`、`.codex-plugin/`、`.agents/plugins/`、`.cursor-plugin/` 落地 6 份静态清单，并清理方案 B 遗留的 `dsh-plugin/plugin.json`。
- **涉及文件**：
  - Create: `plugin.json`
  - Create: `.claude-plugin/plugin.json`
  - Create: `.claude-plugin/marketplace.json`
  - Create: `.codex-plugin/plugin.json`
  - Create: `.agents/plugins/marketplace.json`
  - Create: `.cursor-plugin/plugin.json`
  - Delete: `dsh-plugin/plugin.json`
- **接口契约**：
  - Consumes: Task 1 产出的 `skills/` 目录；既有 `dsh-plugin/icon.svg` 与 `dsh-plugin/package.json`（`version: "1.3.8"`）
  - Produces: 6 份 JSON 清单路径集合 `["plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json", ".agents/plugins/marketplace.json", ".cursor-plugin/plugin.json"]`
- **验证范围**：6 份清单全部存在、JSON 合法、版本均为 `1.3.8`、`dsh-plugin/plugin.json` 已删除。

- [ ] **Step 1: 写当前状态检查（确认仓根清单缺失且旧 `dsh-plugin/plugin.json` 仍在）**
  - Run:
    ```powershell
    $paths = @(
      'plugin.json',
      '.claude-plugin/plugin.json',
      '.claude-plugin/marketplace.json',
      '.codex-plugin/plugin.json',
      '.agents/plugins/marketplace.json',
      '.cursor-plugin/plugin.json'
    )
    $existing = ($paths | Where-Object { Test-Path $_ }).Count
    $oldExists = Test-Path 'dsh-plugin/plugin.json'
    Write-Host "newManifestsExisting=$existing oldDshPluginJson=$oldExists"
    ```
  - Expected: `newManifestsExisting=0 oldDshPluginJson=True`

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: 输出 `newManifestsExisting=0 oldDshPluginJson=True`

- [ ] **Step 3: 写入 6 份清单并删除 `dsh-plugin/plugin.json`**
  - 全部以 UTF-8 无 BOM + LF 写入：
  - `plugin.json`（严格 AG 10 键白名单，`logo` 指向 `dsh-plugin/icon.svg`）：
    ```json
    {
      "name": "iasiv5-skills",
      "displayName": "iasiv5 Skills (𝓲-Collection)",
      "version": "1.3.8",
      "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills for Antigravity, DeepSeek Harness, Claude Code, Codex, and Cursor.",
      "logo": "dsh-plugin/icon.svg",
      "suggestedPrompts": [
        "Use writing-plans to turn this requirement or design doc into a step-by-step implementation plan",
        "Use architecture-diagram to generate a visual architecture diagram for this project",
        "Use code-review to review the current changes and catch bugs or design issues"
      ],
      "author": {
        "name": "iasiv5",
        "url": "https://github.com/iasiv5"
      },
      "homepage": "https://github.com/iasiv5/skills",
      "repository": {
        "type": "git",
        "url": "https://github.com/iasiv5/skills.git"
      }
    }
    ```
  - `.claude-plugin/plugin.json`：
    ```json
    {
      "name": "iasiv5-skills",
      "version": "1.3.8",
      "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
      "author": {
        "name": "iasiv5"
      },
      "repository": "https://github.com/iasiv5/skills",
      "license": "SEE LICENSE IN dsh-plugin/NOTICE.md",
      "keywords": [
        "agent-skills",
        "skills",
        "claude-code",
        "antigravity",
        "codex",
        "cursor",
        "deepseek-harness"
      ]
    }
    ```
  - `.claude-plugin/marketplace.json`：
    ```json
    {
      "name": "iasiv5-skills",
      "owner": {
        "name": "iasiv5"
      },
      "metadata": {
        "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
        "version": "1.3.8"
      },
      "plugins": [
        {
          "name": "iasiv5-skills",
          "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
          "version": "1.3.8",
          "source": "./"
        }
      ]
    }
    ```
  - `.codex-plugin/plugin.json`：
    ```json
    {
      "name": "iasiv5-skills",
      "version": "1.3.8",
      "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
      "author": {
        "name": "iasiv5"
      },
      "skills": "./skills",
      "repository": "https://github.com/iasiv5/skills",
      "license": "SEE LICENSE IN dsh-plugin/NOTICE.md",
      "keywords": [
        "agent-skills",
        "skills",
        "codex",
        "antigravity",
        "claude-code",
        "cursor"
      ]
    }
    ```
  - `.agents/plugins/marketplace.json`：
    ```json
    {
      "name": "iasiv5-skills",
      "interface": {
        "displayName": "iasiv5 Skills (𝓲-Collection)"
      },
      "plugins": [
        {
          "name": "iasiv5-skills",
          "version": "1.3.8",
          "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
          "source": {
            "source": "local",
            "path": "./"
          },
          "policy": {
            "installation": "AVAILABLE",
            "authentication": "ON_INSTALL"
          },
          "category": "Developer Tools"
        }
      ]
    }
    ```
  - `.cursor-plugin/plugin.json`：
    ```json
    {
      "name": "iasiv5-skills",
      "version": "1.3.8",
      "description": "Curated Agent Skills collection (𝓲-Collection) from github.com/iasiv5/skills.",
      "author": {
        "name": "iasiv5"
      },
      "skills": "./skills",
      "repository": "https://github.com/iasiv5/skills",
      "license": "SEE LICENSE IN dsh-plugin/NOTICE.md",
      "keywords": [
        "agent-skills",
        "skills",
        "cursor",
        "antigravity",
        "claude-code",
        "codex"
      ]
    }
    ```
  - 删除旧过渡文件：
    ```powershell
    Remove-Item -Force 'dsh-plugin/plugin.json'
    ```
  - Change: 落地 6 份多宿主清单，移除 `dsh-plugin/plugin.json`。

- [ ] **Step 4: 运行并确认通过**
  - Run:
    ```powershell
    node -e "
      const fs = require('fs');
      const paths = [
        'plugin.json',
        '.claude-plugin/plugin.json',
        '.claude-plugin/marketplace.json',
        '.codex-plugin/plugin.json',
        '.agents/plugins/marketplace.json',
        '.cursor-plugin/plugin.json'
      ];
      for (const rel of paths) JSON.parse(fs.readFileSync(rel, 'utf8'));
      if (fs.existsSync('dsh-plugin/plugin.json')) throw new Error('dsh-plugin/plugin.json still exists');
      if (!fs.existsSync('dsh-plugin/icon.svg')) throw new Error('logo target missing');
      console.log('MANIFESTS_CREATED_OK=' + paths.length);
    "
    if ($LASTEXITCODE -ne 0) { throw "Task 2 verification failed" }
    ```
  - Expected: `MANIFESTS_CREATED_OK=6` 且退出码 0

---

### Task 3: 实现多宿主清单校验模块与单测

- **目标**：用 `dsh-plugin/scripts/plugin-manifests.mjs` 与 `dsh-plugin/test/plugin-manifests.test.mjs` 取代原 `ag-manifest.*`，覆盖全部 6 份宿主清单的结构校验、版本同步函数与真实仓库不变量单测，并更新 `dsh-plugin/package.json`。
- **涉及文件**：
  - Create: `dsh-plugin/scripts/plugin-manifests.mjs`
  - Test: `dsh-plugin/test/plugin-manifests.test.mjs`
  - Delete: `dsh-plugin/scripts/ag-manifest.mjs`, `dsh-plugin/test/ag-manifest.test.mjs`
  - Modify: `dsh-plugin/package.json`（`keywords`、`files` 与 `scripts.test`）
- **接口契约**：
  - Consumes: Task 2 产出的 6 份清单路径与结构
  - Produces: `dsh-plugin/scripts/plugin-manifests.mjs` 导出 `MANIFEST_PATHS`, `ALLOWED_AG_MANIFEST_KEYS`, `validateAgManifest`, `validateMultiHarnessManifests`, `applyVersionToManifest`, `readManifestVersions`
- **验证范围**：`npm test`（`provider.test.mjs` + `version-gate.test.mjs` + `plugin-manifests.test.mjs`）22/22 全绿。

- [ ] **Step 1: 先写失败单测 `dsh-plugin/test/plugin-manifests.test.mjs`**
  - 写入以下完整单测文件（LF）：
    ```javascript
    import assert from "node:assert/strict";
    import { existsSync, readFileSync } from "node:fs";
    import { dirname, join, resolve } from "node:path";
    import { test } from "node:test";
    import { fileURLToPath } from "node:url";
    import {
      MANIFEST_PATHS,
      applyVersionToManifest,
      readManifestVersions,
      validateAgManifest,
      validateMultiHarnessManifests
    } from "../scripts/plugin-manifests.mjs";

    const pluginRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
    const repoRoot = resolve(pluginRoot, "..");

    function validManifestSet(version = "1.3.8") {
      return {
        "plugin.json": {
          name: "iasiv5-skills",
          displayName: "iasiv5 Skills",
          version,
          description: "Universal skill bundle.",
          logo: "dsh-plugin/icon.svg",
          suggestedPrompts: ["Prompt 1", "Prompt 2", "Prompt 3"],
          author: { name: "iasiv5", url: "https://github.com/iasiv5" },
          homepage: "https://github.com/iasiv5/skills",
          repository: { type: "git", url: "https://github.com/iasiv5/skills.git" }
        },
        ".claude-plugin/plugin.json": {
          name: "iasiv5-skills",
          version,
          description: "Claude plugin.",
          author: { name: "iasiv5" },
          repository: "https://github.com/iasiv5/skills"
        },
        ".claude-plugin/marketplace.json": {
          name: "iasiv5-skills",
          owner: { name: "iasiv5" },
          metadata: { description: "Claude marketplace.", version },
          plugins: [{ name: "iasiv5-skills", description: "Claude plugin.", version, source: "./" }]
        },
        ".codex-plugin/plugin.json": {
          name: "iasiv5-skills",
          version,
          description: "Codex plugin.",
          author: { name: "iasiv5" },
          skills: "./skills",
          repository: "https://github.com/iasiv5/skills"
        },
        ".agents/plugins/marketplace.json": {
          name: "iasiv5-skills",
          interface: { displayName: "iasiv5 Skills" },
          plugins: [{ name: "iasiv5-skills", version, description: "Codex marketplace.", source: { source: "local", path: "./" } }]
        },
        ".cursor-plugin/plugin.json": {
          name: "iasiv5-skills",
          version,
          description: "Cursor plugin.",
          author: { name: "iasiv5" },
          skills: "./skills",
          repository: "https://github.com/iasiv5/skills"
        }
      };
    }

    const fakeHasFile = (rel) => rel === "dsh-plugin/icon.svg" || rel === "skills";

    test("valid 6-file multi-harness manifest set passes with zero errors", () => {
      assert.deepEqual(
        validateMultiHarnessManifests(validManifestSet("1.3.8"), { pkgVersion: "1.3.8", hasFile: fakeHasFile }),
        []
      );
    });

    test("root plugin.json rejects unknown top-level keys and invalid logo paths", () => {
      const bad = validManifestSet()["plugin.json"];
      bad.$schema = "https://example.com/schema.json";
      bad.logo = "https://example.com/icon.svg";
      const errs = validateAgManifest(bad, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
      assert.ok(errs.some((e) => /unsupported top-level key "\$schema"/.test(e)));
      assert.ok(errs.some((e) => /"logo" must be a plugin-relative POSIX path/.test(e)));
    });

    test("codex and cursor manifests must point skills to ./skills", () => {
      const set = validManifestSet();
      set[".codex-plugin/plugin.json"].skills = ".";
      set[".cursor-plugin/plugin.json"].skills = "wrong";
      const errs = validateMultiHarnessManifests(set, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
      assert.ok(errs.some((e) => /\.codex-plugin\/plugin\.json.*"skills"/.test(e)));
      assert.ok(errs.some((e) => /\.cursor-plugin\/plugin\.json.*"skills"/.test(e)));
    });

    test("version mismatch in any manifest (including marketplace nested version) fails", () => {
      const set = validManifestSet("1.3.8");
      set[".claude-plugin/marketplace.json"].metadata.version = "1.3.7";
      set[".agents/plugins/marketplace.json"].plugins[0].version = "1.3.6";
      const errs = validateMultiHarnessManifests(set, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
      assert.equal(errs.length, 2);
      assert.ok(errs.some((e) => /metadata\.version/.test(e)));
      assert.ok(errs.some((e) => /\.agents\/plugins\/marketplace\.json/.test(e)));
    });

    test("structural validation without pkgVersion ignores version mismatch but still catches bad keys", () => {
      const set = validManifestSet("1.3.7");
      assert.deepEqual(validateMultiHarnessManifests(set, { hasFile: fakeHasFile }), []);
      set["plugin.json"].extraKey = true;
      const errs = validateMultiHarnessManifests(set, { hasFile: fakeHasFile });
      assert.equal(errs.length, 1);
      assert.match(errs[0], /unsupported top-level key "extraKey"/);
    });

    test("applyVersionToManifest updates every version slot cleanly and reports changed flag", () => {
      const set = validManifestSet("1.3.8");
      for (const rel of MANIFEST_PATHS) {
        const same = applyVersionToManifest(rel, set[rel], "1.3.8");
        assert.equal(same.changed, false);
        const bumped = applyVersionToManifest(rel, set[rel], "1.4.0");
        assert.equal(bumped.changed, true);
        assert.deepEqual(
          readManifestVersions(rel, bumped.next),
          rel === ".claude-plugin/marketplace.json" ? ["1.4.0", "1.4.0"] : ["1.4.0"]
        );
      }
    });

    test("real repo 6 manifests and dsh-plugin/package.json satisfy all invariants", () => {
      const pkg = JSON.parse(readFileSync(join(pluginRoot, "package.json"), "utf8"));
      assert.ok(!pkg.files.includes("plugin.json"), 'DSH npm package files must not include "plugin.json"');
      assert.ok(!pkg.keywords.includes("ag-plugin"), 'DSH npm package keywords must not include "ag-plugin"');
      const manifestsByPath = {};
      for (const rel of MANIFEST_PATHS) {
        manifestsByPath[rel] = JSON.parse(readFileSync(join(repoRoot, rel), "utf8"));
      }
      const errs = validateMultiHarnessManifests(manifestsByPath, {
        pkgVersion: pkg.version,
        hasFile: (rel) => existsSync(join(repoRoot, rel))
      });
      assert.deepEqual(errs, []);
    });
    ```
  - Run: `node --test dsh-plugin/test/plugin-manifests.test.mjs`
  - Expected: 非零退出，`ERR_MODULE_NOT_FOUND`（找不到 `scripts/plugin-manifests.mjs`）。

- [ ] **Step 2: 运行并确认红灯**
  - Run: `node --test dsh-plugin/test/plugin-manifests.test.mjs`
  - Expected: 退出码 1，报错含 `ERR_MODULE_NOT_FOUND`。

- [ ] **Step 3: 创建 `dsh-plugin/scripts/plugin-manifests.mjs`、更新 `dsh-plugin/package.json` 并删除 `ag-manifest.*`**
  - 创建 `dsh-plugin/scripts/plugin-manifests.mjs`（LF）：
    ```javascript
    // plugin-manifests.mjs — pure multi-harness plugin manifest validation and version sync.
    // Covers all 6 repo-level manifests: Antigravity, Claude Code (plugin + marketplace),
    // OpenAI Codex (plugin + marketplace), and Cursor.

    export const MANIFEST_PATHS = [
      "plugin.json",
      ".claude-plugin/plugin.json",
      ".claude-plugin/marketplace.json",
      ".codex-plugin/plugin.json",
      ".agents/plugins/marketplace.json",
      ".cursor-plugin/plugin.json"
    ];

    export const ALLOWED_AG_MANIFEST_KEYS = new Set([
      "name",
      "displayName",
      "version",
      "description",
      "logo",
      "suggestedPrompts",
      "author",
      "homepage",
      "repository",
      "disabled"
    ]);

    const KEBAB_NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
    const LOGO_EXT_RE = /\.(?:svg|png|jpe?g|webp)$/i;
    const URI_SCHEME_RE = /^[a-z][a-z0-9+.-]*:/i;

    function isPlainObject(value) {
      return value !== null && typeof value === "object" && !Array.isArray(value);
    }

    export function validateAgManifest(manifest, { pkgVersion, hasFile } = {}) {
      const errors = [];
      if (!isPlainObject(manifest)) return ["plugin.json must be a JSON object"];

      for (const key of Object.keys(manifest)) {
        if (!ALLOWED_AG_MANIFEST_KEYS.has(key)) {
          errors.push(`plugin.json contains unsupported top-level key "${key}" (Antigravity silently drops unknown keys)`);
        }
      }
      if (typeof manifest.name !== "string" || !KEBAB_NAME_RE.test(manifest.name)) {
        errors.push(`plugin.json "name" must be a non-empty lowercase kebab-case string (got ${JSON.stringify(manifest.name)})`);
      }
      if (typeof manifest.description !== "string" || manifest.description.trim().length === 0) {
        errors.push('plugin.json "description" must be a non-empty string');
      }
      if (manifest.displayName !== undefined && (typeof manifest.displayName !== "string" || manifest.displayName.trim().length === 0)) {
        errors.push('plugin.json "displayName" must be a non-empty string when present');
      }
      if (manifest.version !== undefined && (typeof manifest.version !== "string" || manifest.version.trim().length === 0)) {
        errors.push('plugin.json "version" must be a non-empty string when present');
      }
      if (pkgVersion !== undefined && manifest.version !== pkgVersion) {
        errors.push(`plugin.json "version" (${JSON.stringify(manifest.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
      }
      if (manifest.logo !== undefined) {
        if (typeof manifest.logo !== "string" || manifest.logo.trim().length === 0) {
          errors.push('plugin.json "logo" must be a non-empty relative path string');
        } else {
          const logo = manifest.logo;
          if (URI_SCHEME_RE.test(logo) || logo.startsWith("/") || logo.includes("\\") || logo.split("/").includes("..")) {
            errors.push(`plugin.json "logo" must be a plugin-relative POSIX path without URL scheme or ".." (got ${JSON.stringify(logo)})`);
          } else if (!LOGO_EXT_RE.test(logo)) {
            errors.push(`plugin.json "logo" must end with .svg/.png/.jpg/.jpeg/.webp (got ${JSON.stringify(logo)})`);
          } else if (typeof hasFile === "function" && !hasFile(logo)) {
            errors.push(`plugin.json "logo" target does not exist: ${logo}`);
          }
        }
      }
      if (manifest.suggestedPrompts !== undefined) {
        if (!Array.isArray(manifest.suggestedPrompts) || manifest.suggestedPrompts.length === 0 || manifest.suggestedPrompts.length > 3) {
          errors.push('plugin.json "suggestedPrompts" must be an array of 1 to 3 non-empty strings');
        } else if (manifest.suggestedPrompts.some((p) => typeof p !== "string" || p.trim().length === 0)) {
          errors.push('plugin.json "suggestedPrompts" entries must all be non-empty strings');
        }
      }
      if (manifest.author !== undefined) {
        const okStr = typeof manifest.author === "string" && manifest.author.trim().length > 0;
        const okObj = isPlainObject(manifest.author) && typeof manifest.author.name === "string" && manifest.author.name.trim().length > 0 &&
          (manifest.author.url === undefined || (typeof manifest.author.url === "string" && manifest.author.url.startsWith("https://")));
        if (!okStr && !okObj) errors.push('plugin.json "author" must be a non-empty string or { name, url?: "https://..." }');
      }
      if (manifest.homepage !== undefined && (typeof manifest.homepage !== "string" || !manifest.homepage.startsWith("https://"))) {
        errors.push('plugin.json "homepage" must be an https:// URL');
      }
      if (manifest.repository !== undefined) {
        const okStr = typeof manifest.repository === "string" && manifest.repository.startsWith("https://");
        const okObj = isPlainObject(manifest.repository) && typeof manifest.repository.url === "string" && manifest.repository.url.startsWith("https://");
        if (!okStr && !okObj) errors.push('plugin.json "repository" must be an https:// URL or { type?, url: "https://..." }');
      }
      if (manifest.disabled !== undefined && typeof manifest.disabled !== "boolean") {
        errors.push('plugin.json "disabled" must be a boolean');
      }
      return errors;
    }

    export function readManifestVersions(relPath, manifest) {
      if (!isPlainObject(manifest)) return [];
      if (relPath === ".claude-plugin/marketplace.json") {
        return [manifest.metadata?.version, manifest.plugins?.[0]?.version];
      }
      if (relPath === ".agents/plugins/marketplace.json") {
        return [manifest.plugins?.[0]?.version];
      }
      return [manifest.version];
    }

    export function applyVersionToManifest(relPath, manifest, version) {
      const next = structuredClone(manifest);
      let changed = false;
      if (relPath === ".claude-plugin/marketplace.json") {
        if (next.metadata && next.metadata.version !== version) {
          next.metadata.version = version;
          changed = true;
        }
        if (Array.isArray(next.plugins) && next.plugins[0] && next.plugins[0].version !== version) {
          next.plugins[0].version = version;
          changed = true;
        }
      } else if (relPath === ".agents/plugins/marketplace.json") {
        if (Array.isArray(next.plugins) && next.plugins[0] && next.plugins[0].version !== version) {
          next.plugins[0].version = version;
          changed = true;
        }
      } else if (next.version !== version) {
        next.version = version;
        changed = true;
      }
      return { changed, next };
    }

    export function validateMultiHarnessManifests(manifestsByPath, { pkgVersion, hasFile } = {}) {
      const errors = [];
      for (const rel of MANIFEST_PATHS) {
        const manifest = manifestsByPath?.[rel];
        if (!isPlainObject(manifest)) {
          errors.push(`${rel}: missing or not a JSON object`);
          continue;
        }
        if (rel === "plugin.json") {
          errors.push(...validateAgManifest(manifest, { pkgVersion, hasFile }));
          continue;
        }
        if (typeof manifest.name !== "string" || !KEBAB_NAME_RE.test(manifest.name)) {
          errors.push(`${rel}: "name" must be a non-empty lowercase kebab-case string`);
        }
        if (rel === ".claude-plugin/marketplace.json") {
          if (!isPlainObject(manifest.owner) || typeof manifest.owner.name !== "string" || !manifest.owner.name.trim()) {
            errors.push(`${rel}: "owner.name" must be a non-empty string`);
          }
          if (!isPlainObject(manifest.metadata)) {
            errors.push(`${rel}: "metadata" must be an object`);
          } else if (pkgVersion !== undefined && manifest.metadata.version !== pkgVersion) {
            errors.push(`${rel}: "metadata.version" (${JSON.stringify(manifest.metadata.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
          }
          if (!Array.isArray(manifest.plugins) || manifest.plugins.length === 0 || !isPlainObject(manifest.plugins[0])) {
            errors.push(`${rel}: "plugins" must contain at least one plugin entry`);
          } else {
            const p = manifest.plugins[0];
            if (p.source !== "./") errors.push(`${rel}: "plugins[0].source" must be "./" (got ${JSON.stringify(p.source)})`);
            if (pkgVersion !== undefined && p.version !== pkgVersion) {
              errors.push(`${rel}: "plugins[0].version" (${JSON.stringify(p.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
            }
          }
          continue;
        }
        if (rel === ".agents/plugins/marketplace.json") {
          if (!Array.isArray(manifest.plugins) || manifest.plugins.length === 0 || !isPlainObject(manifest.plugins[0])) {
            errors.push(`${rel}: "plugins" must contain at least one plugin entry`);
          } else {
            const p = manifest.plugins[0];
            if (!isPlainObject(p.source) || p.source.path !== "./") {
              errors.push(`${rel}: "plugins[0].source.path" must be "./"`);
            }
            if (pkgVersion !== undefined && p.version !== pkgVersion) {
              errors.push(`${rel}: "plugins[0].version" (${JSON.stringify(p.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
            }
          }
          continue;
        }
        if (typeof manifest.description !== "string" || !manifest.description.trim()) {
          errors.push(`${rel}: "description" must be a non-empty string`);
        }
        if (pkgVersion !== undefined && manifest.version !== pkgVersion) {
          errors.push(`${rel}: "version" (${JSON.stringify(manifest.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
        }
        if ((rel === ".codex-plugin/plugin.json" || rel === ".cursor-plugin/plugin.json") && manifest.skills !== "./skills") {
          errors.push(`${rel}: "skills" must be "./skills" (got ${JSON.stringify(manifest.skills)})`);
        }
      }
      if (typeof hasFile === "function" && !hasFile("skills")) {
        errors.push('repo root "skills/" directory does not exist');
      }
      return errors;
    }
    ```
  - 修改 `dsh-plugin/package.json`（两处精确替换）：
    1. 原 L5-L13：
       - 原文：
         ```json
           "keywords": [
             "dsh",
             "dsh-plugin",
             "deepseek-harness",
             "antigravity",
             "ag-plugin",
             "skills",
             "agent-skills"
           ],
         ```
       - 替换为：
         ```json
           "keywords": [
             "dsh",
             "dsh-plugin",
             "deepseek-harness",
             "skills",
             "agent-skills"
           ],
         ```
    2. 原 L31-L48：
       - 原文：
         ```json
           "files": [
             "lib",
             "skills",
             "skills-manifest.json",
             "cordis.patch.yml",
             "icon.svg",
             "plugin.json",
             "locale",
             "NOTICE.md",
             "README.md"
           ],
           "engines": {
             "node": ">=20"
           },
           "scripts": {
             "build": "node scripts/build.mjs",
             "test": "node --test test/provider.test.mjs test/version-gate.test.mjs test/ag-manifest.test.mjs"
           },
         ```
       - 替换为：
         ```json
           "files": [
             "lib",
             "skills",
             "skills-manifest.json",
             "cordis.patch.yml",
             "icon.svg",
             "locale",
             "NOTICE.md",
             "README.md"
           ],
           "engines": {
             "node": ">=20"
           },
           "scripts": {
             "build": "node scripts/build.mjs",
             "test": "node --test test/provider.test.mjs test/version-gate.test.mjs test/plugin-manifests.test.mjs"
           },
         ```
  - 删除旧过渡文件：
    ```powershell
    Remove-Item -Force 'dsh-plugin/scripts/ag-manifest.mjs','dsh-plugin/test/ag-manifest.test.mjs'
    ```
  - Change: 落地 `plugin-manifests.mjs`、更新 `dsh-plugin/package.json`、移除 `ag-manifest.*`。

- [ ] **Step 4: 运行全部单元测试并确认通过**
  - Run:
    ```powershell
    $ErrorActionPreference = "Stop"
    if (-not (Test-Path 'dsh-plugin/node_modules')) { throw 'dsh-plugin/node_modules missing — run npm ci first' }
    Push-Location dsh-plugin
    npm test
    if ($LASTEXITCODE -ne 0) { throw "npm test failed (exit $LASTEXITCODE)" }
    Pop-Location
    ```
  - Expected: `ℹ tests 22`、`ℹ pass 22`、`ℹ fail 0`，退出码 0。

---

### Task 4: 改造构建脚本与发版门禁适配 `skills/` 源目录

- **目标**：改造 `dsh-plugin/scripts/build.mjs` 从 `../skills/` 扫描与 staging，集成 6 份多宿主清单先校验后自动同步，`packReport()` 禁止 `plugin.json` 及隐藏宿主插件目录进入 DSH tarball；同步改造 `dsh-plugin/scripts/version-gate.mjs` 校验全部 6 份清单版本。
- **涉及文件**：
  - Modify: `dsh-plugin/scripts/build.mjs`
  - Modify: `dsh-plugin/scripts/version-gate.mjs`
- **接口契约**：
  - Consumes: Task 1 产出的 `skills/`；Task 3 产出的 `dsh-plugin/scripts/plugin-manifests.mjs`（`MANIFEST_PATHS`, `validateMultiHarnessManifests`, `applyVersionToManifest`, `readManifestVersions`）
  - Produces: `npm run build` 与 `node scripts/build.mjs --check` 对 `../skills/` 与 6 份清单全绿；`version-gate.mjs` 语法与离线导入/无参负例校验通过
- **验证范围**：`npm run build`、`node scripts/build.mjs --check`、`npm test`、`node --check scripts/version-gate.mjs` 及无参负例运行全部达标。

- [ ] **Step 1: 写当前失败检查（确认旧 `build.mjs` 仍引用已删除的 `ag-manifest.mjs`）**
  - Run:
    ```powershell
    if (-not $env:npm_config_cache) { $env:npm_config_cache = Join-Path $env:TEMP "npm-cache-skills" }
    Push-Location dsh-plugin
    node scripts/build.mjs --check
    Write-Host "EXIT=$LASTEXITCODE"
    Pop-Location
    ```
  - Expected: 退出码 1（`ERR_MODULE_NOT_FOUND` 找不到 `./ag-manifest.mjs`）。

- [ ] **Step 2: 确认失败信号**
  - Run: 同 Step 1 命令
  - Expected: `EXIT=1`

- [ ] **Step 3: 精确修改 `dsh-plugin/scripts/build.mjs` 与 `dsh-plugin/scripts/version-gate.mjs`**
  - `dsh-plugin/scripts/build.mjs` 精确替换块：
    1. 顶部导入与常量（原 L12-L22）：
       - 原文：
         ```javascript
         import { parse as parseYaml } from "yaml";
         import { validateAgManifest } from "./ag-manifest.mjs";

         const scriptDir = dirname(fileURLToPath(import.meta.url));
         const pluginRoot = resolve(scriptDir, "..");
         const repoRoot = resolve(pluginRoot, "..");
         const stagedSkillsDir = join(pluginRoot, "skills");
         const manifestPath = join(pluginRoot, "skills-manifest.json");
         const pluginManifestPath = join(pluginRoot, "plugin.json");
         const packageJsonPath = join(pluginRoot, "package.json");
         const checkMode = process.argv.includes("--check");
         ```
       - 替换为：
         ```javascript
         import { parse as parseYaml } from "yaml";
         import {
           MANIFEST_PATHS,
           applyVersionToManifest,
           validateMultiHarnessManifests
         } from "./plugin-manifests.mjs";

         const scriptDir = dirname(fileURLToPath(import.meta.url));
         const pluginRoot = resolve(scriptDir, "..");
         const repoRoot = resolve(pluginRoot, "..");
         const sourceSkillsDir = join(repoRoot, "skills");
         const stagedSkillsDir = join(pluginRoot, "skills");
         const manifestPath = join(pluginRoot, "skills-manifest.json");
         const packageJsonPath = join(pluginRoot, "package.json");
         const checkMode = process.argv.includes("--check");
         ```
    2. `discoverSkillDirs()`（原 L49-L65）：
       - 原文：
         ```javascript
         async function discoverSkillDirs() {
           const entries = await readdir(repoRoot, { withFileTypes: true });
           const dirs = [];
           const excluded = [];
           for (const entry of entries) {
             if (entry.name.startsWith(".")) continue;
             if (!entry.isDirectory()) continue;
             if (!existsSync(join(repoRoot, entry.name, "SKILL.md"))) continue;
             if (PACKAGING_EXCLUDE.has(entry.name)) {
               excluded.push(entry.name);
               continue;
             }
             dirs.push(entry.name);
           }
           if (excluded.length > 0) console.log(`excluded from package (license policy): ${excluded.sort().join(", ")}`);
           return dirs.sort();
         }
         ```
       - 替换为：
         ```javascript
         async function discoverSkillDirs() {
           if (!existsSync(sourceSkillsDir)) return [];
           const entries = await readdir(sourceSkillsDir, { withFileTypes: true });
           const dirs = [];
           const excluded = [];
           for (const entry of entries) {
             if (entry.name.startsWith(".")) continue;
             if (!entry.isDirectory()) continue;
             if (!existsSync(join(sourceSkillsDir, entry.name, "SKILL.md"))) continue;
             if (PACKAGING_EXCLUDE.has(entry.name)) {
               excluded.push(entry.name);
               continue;
             }
             dirs.push(entry.name);
           }
           if (excluded.length > 0) console.log(`excluded from package (license policy): ${excluded.sort().join(", ")}`);
           return dirs.sort();
         }
         ```
    3. `checkReferences()`（原 L156-L158）：
       - 原文：
         ```javascript
             const target = resolve(dirPath, clean);
             const rel = relative(repoRoot, target).replaceAll("\\", "/");
             const escapesRepo = rel.startsWith("..");
         ```
       - 替换为：
         ```javascript
             const target = resolve(dirPath, clean);
             const rel = relative(sourceSkillsDir, target).replaceAll("\\", "/");
             const escapesRepo = rel.startsWith("..");
         ```
    4. `stageSkillDir()`（原 L188-L193）：
       - 原文：
         ```javascript
         async function stageSkillDir(dirName) {
           const source = join(repoRoot, dirName);
           const target = join(stagedSkillsDir, dirName);
           await rm(target, { recursive: true, force: true });
           await cp(source, target, { recursive: true });
         }
         ```
       - 替换为：
         ```javascript
         async function stageSkillDir(dirName) {
           const source = join(sourceSkillsDir, dirName);
           const target = join(stagedSkillsDir, dirName);
           await rm(target, { recursive: true, force: true });
           await cp(source, target, { recursive: true });
         }
         ```
    5. `verifyStagedSync()`（原 L228-L229）：
       - 原文：
         ```javascript
           const sourceMaps = new Map();
           for (const record of records) sourceMaps.set(record.dir, await hashTree(join(repoRoot, record.dir)));
         ```
       - 替换为：
         ```javascript
           const sourceMaps = new Map();
           for (const record of records) sourceMaps.set(record.dir, await hashTree(join(sourceSkillsDir, record.dir)));
         ```
    6. Gate 4、Gate 5 与 `main`（原 L257-L347）：
       - 原文：
         ```javascript
         // --- gate 4: Antigravity plugin.json sync + validation ------------------------

         async function syncAndValidateAgManifest() {
           let pkg;
           try {
             pkg = JSON.parse(await readFile(packageJsonPath, { encoding: "utf8" }));
           } catch (error) {
             fail(`cannot read package.json: ${error.message}`);
             return;
           }
           if (!existsSync(pluginManifestPath)) {
             fail("plugin.json missing (required for Antigravity native plugin support)");
             return;
           }
           let agManifest;
           try {
             agManifest = JSON.parse(await readFile(pluginManifestPath, { encoding: "utf8" }));
           } catch (error) {
             fail(`plugin.json parse error: ${error.message}`);
             return;
           }
           const structuralErrors = validateAgManifest(agManifest, {
             pkgFiles: pkg.files,
             hasFile: (rel) => existsSync(join(pluginRoot, rel))
           });
           if (structuralErrors.length > 0) {
             for (const message of structuralErrors) fail(message);
             return;
           }
           if (!checkMode && agManifest.version !== pkg.version) {
             const prev = agManifest.version;
             agManifest.version = pkg.version;
             const { writeFile } = await import("node:fs/promises");
             await writeFile(pluginManifestPath, JSON.stringify(agManifest, null, 2) + "\n", { encoding: "utf8" });
             console.log(`plugin.json version synced: ${prev ?? "<unset>"} -> ${pkg.version}`);
           }
           const versionErrors = validateAgManifest(agManifest, {
             pkgVersion: pkg.version,
             pkgFiles: pkg.files,
             hasFile: (rel) => existsSync(join(pluginRoot, rel))
           });
           for (const message of versionErrors) fail(message);
         }

         // --- gate 5: pack report ------------------------------------------------------

         function packReport() {
           const result = process.platform === "win32"
             ? spawnSync("npm pack --dry-run", { cwd: pluginRoot, encoding: "utf8", shell: true })
             : spawnSync("npm", ["pack", "--dry-run"], { cwd: pluginRoot, encoding: "utf8" });
           if (result.status !== 0) {
             fail(`npm pack --dry-run failed (exit ${result.status})`);
             if (result.stderr) process.stderr.write(result.stderr.split(/\r?\n/).filter((l) => !l.startsWith("npm notice")).join("\n"));
             return;
           }
           const notices = (result.stderr ?? "").split(/\r?\n/).filter((line) => line.startsWith("npm notice"));
           // Hard exclusion assertions (fail-closed): dev trees and test scaffolding must
           // never enter the tarball, regardless of the files whitelist.
           for (const line of notices) {
             if (/npm notice\s+(?:\S+\s+)?(node_modules\/|test\/|scripts\/|\.github\/)/.test(line)) {
               fail(`pack listing contains forbidden path: ${line.trim()}`);
             }
           }
           for (const requiredFile of ["plugin.json", "skills-manifest.json"]) {
             const escaped = requiredFile.replace(".", "\\.");
             if (!notices.some((line) => new RegExp(`\\s${escaped}\\s*$`).test(line))) {
               fail(`pack listing missing required file: ${requiredFile}`);
             }
           }
           const interesting = notices.filter((line) => /Tarball Details|package size|total files|filename/i.test(line));
           console.log(interesting.join("\n"));
         }

         // --- main --------------------------------------------------------------------

         const dirs = await discoverSkillDirs();
         if (dirs.length === 0) {
           console.error(`build: 0 skill directories discovered under ${repoRoot} — nothing to do`);
           process.exit(1);
         }

         const records = [];
         for (const dir of dirs) {
           const parsed = await parseFrontmatter(dir, join(repoRoot, dir));
           records.push({ dir, ...parsed });
         }

         checkUniqueNames(records);
         let warningCount = 0;
         for (const record of records) warningCount += checkReferences(record.dir, join(repoRoot, record.dir), record.body, dirs);
         await syncAndValidateAgManifest();
         ```
       - 替换为：
         ```javascript
         // --- gate 4: multi-harness manifests sync + validation -----------------------

         async function syncAndValidateMultiHarnessManifests() {
           let pkg;
           try {
             pkg = JSON.parse(await readFile(packageJsonPath, { encoding: "utf8" }));
           } catch (error) {
             fail(`cannot read package.json: ${error.message}`);
             return;
           }
           const manifestsByPath = {};
           let parseFailed = false;
           for (const rel of MANIFEST_PATHS) {
             const full = join(repoRoot, rel);
             if (!existsSync(full)) {
               fail(`${rel}: missing (required for multi-harness plugin layout)`);
               parseFailed = true;
               continue;
             }
             try {
               manifestsByPath[rel] = JSON.parse(await readFile(full, { encoding: "utf8" }));
             } catch (error) {
               fail(`${rel}: JSON parse error: ${error.message}`);
               parseFailed = true;
             }
           }
           if (parseFailed) return;

           const hasFile = (rel) => existsSync(join(repoRoot, rel));
           const structuralErrors = validateMultiHarnessManifests(manifestsByPath, { hasFile });
           if (structuralErrors.length > 0) {
             for (const message of structuralErrors) fail(message);
             return;
           }
           if (!checkMode) {
             const { writeFile } = await import("node:fs/promises");
             for (const rel of MANIFEST_PATHS) {
               const { changed, next } = applyVersionToManifest(rel, manifestsByPath[rel], pkg.version);
               if (changed) {
                 manifestsByPath[rel] = next;
                 await writeFile(join(repoRoot, rel), JSON.stringify(next, null, 2) + "\n", { encoding: "utf8" });
                 console.log(`${rel} version synced -> ${pkg.version}`);
               }
             }
           }
           const versionErrors = validateMultiHarnessManifests(manifestsByPath, {
             pkgVersion: pkg.version,
             hasFile
           });
           for (const message of versionErrors) fail(message);
         }

         // --- gate 5: pack report ------------------------------------------------------

         function packReport() {
           const result = process.platform === "win32"
             ? spawnSync("npm pack --dry-run", { cwd: pluginRoot, encoding: "utf8", shell: true })
             : spawnSync("npm", ["pack", "--dry-run"], { cwd: pluginRoot, encoding: "utf8" });
           if (result.status !== 0) {
             fail(`npm pack --dry-run failed (exit ${result.status})`);
             if (result.stderr) process.stderr.write(result.stderr.split(/\r?\n/).filter((l) => !l.startsWith("npm notice")).join("\n"));
             return;
           }
           const notices = (result.stderr ?? "").split(/\r?\n/).filter((line) => line.startsWith("npm notice"));
           // Hard exclusion assertions (fail-closed): dev trees, test scaffolding, and
           // non-DSH manifests must never enter the DSH npm tarball.
           for (const line of notices) {
             if (/npm notice\s+(?:\S+\s+)?(node_modules\/|test\/|scripts\/|\.github\/|\.claude-plugin\/|\.codex-plugin\/|\.cursor-plugin\/|\.agents\/|plugin\.json\s*$)/.test(line)) {
               fail(`pack listing contains forbidden path: ${line.trim()}`);
             }
           }
           if (!notices.some((line) => /\sskills-manifest\.json\s*$/.test(line))) {
             fail("pack listing missing required file: skills-manifest.json");
           }
           const interesting = notices.filter((line) => /Tarball Details|package size|total files|filename/i.test(line));
           console.log(interesting.join("\n"));
         }

         // --- main --------------------------------------------------------------------

         const dirs = await discoverSkillDirs();
         if (dirs.length === 0) {
           console.error(`build: 0 skill directories discovered under ${sourceSkillsDir} — nothing to do`);
           process.exit(1);
         }

         const records = [];
         for (const dir of dirs) {
           const parsed = await parseFrontmatter(dir, join(sourceSkillsDir, dir));
           records.push({ dir, ...parsed });
         }

         checkUniqueNames(records);
         let warningCount = 0;
         for (const record of records) warningCount += checkReferences(record.dir, join(sourceSkillsDir, record.dir), record.body, dirs);
         await syncAndValidateMultiHarnessManifests();
         ```
  - `dsh-plugin/scripts/version-gate.mjs` 精确替换块：
    1. 原 L14-L16：
       - 原文：
         ```javascript
         import { checkGate } from "./version-gate-core.mjs";

         const pluginRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
         ```
       - 替换为：
         ```javascript
         import { MANIFEST_PATHS, readManifestVersions } from "./plugin-manifests.mjs";
         import { checkGate } from "./version-gate-core.mjs";

         const pluginRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
         const repoRoot = resolve(pluginRoot, "..");
         ```
    2. 原 L64-L72：
       - 原文：
         ```javascript
         let agManifestVersion;
         try {
           agManifestVersion = JSON.parse(readFileSync(join(pluginRoot, "plugin.json"), "utf8")).version;
         } catch {
           die("plugin.json missing/unreadable");
         }
         if (agManifestVersion !== pkgVersion) {
           die(`plugin.json version (${agManifestVersion}) != package.json version (${pkgVersion}) — run npm run build first`);
         }
         ```
       - 替换为：
         ```javascript
         for (const rel of MANIFEST_PATHS) {
           let parsed;
           try {
             parsed = JSON.parse(readFileSync(join(repoRoot, rel), "utf8"));
           } catch {
             die(`${rel} missing/unreadable`);
           }
           const versions = readManifestVersions(rel, parsed);
           if (versions.length === 0 || versions.some((v) => v !== pkgVersion)) {
             die(`${rel} version (${JSON.stringify(versions)}) != package.json version (${pkgVersion}) — run npm run build first`);
           }
         }
         ```
  - Change: `build.mjs` 与 `version-gate.mjs` 全面切换至 `../skills/` 与 6 份清单单源同步门禁。

- [ ] **Step 4: 运行构建、`--check`、单测与 `version-gate.mjs` 离线校验**
  - Run:
    ```powershell
    $ErrorActionPreference = "Stop"
    if (-not (Test-Path 'dsh-plugin/node_modules')) { throw 'dsh-plugin/node_modules missing — run npm ci first' }
    if (-not $env:npm_config_cache) { $env:npm_config_cache = Join-Path $env:TEMP "npm-cache-skills" }
    New-Item -ItemType Directory -Force -Path $env:npm_config_cache | Out-Null
    Push-Location dsh-plugin
    npm run build; $b=$LASTEXITCODE
    node scripts/build.mjs --check; $c=$LASTEXITCODE
    npm test; $t=$LASTEXITCODE
    node --check scripts/version-gate.mjs; $vgSyntax=$LASTEXITCODE
    # 离线验证 version-gate.mjs 顶层 ESM 导入 plugin-manifests.mjs 正常解析且无参时按预期报 tag name missing
    $vgErr = (node scripts/version-gate.mjs 2>&1) | Out-String
    $vgExit = $LASTEXITCODE
    Pop-Location
    Write-Host "BUILD=$b CHECK=$c TEST=$t VG_SYNTAX=$vgSyntax VG_NOARG_EXIT=$vgExit"
    if ($b -ne 0 -or $c -ne 0 -or $t -ne 0 -or $vgSyntax -ne 0) { throw "Task 4 failed: BUILD=$b CHECK=$c TEST=$t VG_SYNTAX=$vgSyntax" }
    if ($vgExit -ne 1 -or $vgErr -notmatch 'tag name missing') { throw "version-gate.mjs offline probe failed (exit=$vgExit): $vgErr" }
    ```
  - Expected: `33 skills staged`、`check passed: gates green, staged copy in sync`、`ℹ pass 22`、`BUILD=0 CHECK=0 TEST=0 VG_SYNTAX=0 VG_NOARG_EXIT=1`。

---

### Task 5: 收口 CI 与 Release 工作流至单分支多清单守卫

- **目标**：更新 `.github/workflows/ci.yml` 与 `.github/workflows/release.yml`——撤回 `ag-plugin` 分支同步与 tarball 内 AG manifest smoke，将两处守卫升级为校验全部 6 份多宿主清单同步，保留重跑安全与正确 GitHub Release 附件路径。
- **涉及文件**：
  - Modify: `.github/workflows/ci.yml`
  - Modify: `.github/workflows/release.yml`
- **接口契约**：
  - Consumes: Task 2 产出的 6 份清单路径集合；Task 4 产出的 `build.mjs` 与 `version-gate.mjs`
  - Produces: 单分支 CI/Release 流水线契约（6 份清单同步守卫 + DSH tarball smoke + 幂等重跑安全）
- **验证范围**：YAML 可无错解析、静态断言确认无 `ag-plugin` 且 6 份清单路径全部受 `git -C .. diff --exit-code` 保护。

- [ ] **Step 1: 写当前状态检查（确认 `ci.yml`/`release.yml` 仍含旧 `ag-plugin`）**
  - Run:
    ```powershell
    $ciHasOld = Select-String -Path '.github/workflows/ci.yml' -Pattern 'ag-plugin' -Quiet
    $relHasOld = Select-String -Path '.github/workflows/release.yml' -Pattern 'ag-plugin' -Quiet
    Write-Host "ciHasAgPlugin=$ciHasOld relHasAgPlugin=$relHasOld"
    ```
  - Expected: `ciHasAgPlugin=True relHasAgPlugin=True`

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: `ciHasAgPlugin=True relHasAgPlugin=True`

- [ ] **Step 3: 更新 `.github/workflows/ci.yml` 与 `.github/workflows/release.yml`**
  - `.github/workflows/ci.yml` 完整替换内容（LF）：
    ```yaml
    name: CI

    on:
      push:
        branches: ["**"]
      pull_request:

    jobs:
      gates:
        runs-on: ubuntu-latest
        defaults:
          run:
            working-directory: dsh-plugin
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-node@v4
            with:
              node-version: 20
              cache: npm
              cache-dependency-path: dsh-plugin/package-lock.json
          - run: npm ci
          - name: Build (stage + manifest + gates)
            run: npm run build
          - name: Unit tests
            run: npm test
          - name: Guard — no forbidden tracked paths & multi-harness manifests in sync
            run: |
              if git -C .. ls-files | grep -qE '(^|/)node_modules/|^dsh-plugin/skills/|^dsh-plugin/skills-manifest\.json'; then
                echo "::error::forbidden tracked paths present:"
                git -C .. ls-files | grep -E '(^|/)node_modules/|^dsh-plugin/skills/|^dsh-plugin/skills-manifest\.json'
                exit 1
              fi
              if ! git -C .. diff --exit-code -- \
                plugin.json \
                .claude-plugin/plugin.json \
                .claude-plugin/marketplace.json \
                .codex-plugin/plugin.json \
                .agents/plugins/marketplace.json \
                .cursor-plugin/plugin.json; then
                echo "::error::multi-harness plugin manifests are out of sync with dsh-plugin/package.json — run npm run build and commit"
                exit 1
              fi
              echo "clean: no forbidden tracked paths; all 6 multi-harness manifests in sync"
          # 注：此处不放 --check——CI 内 staging 与比对是同一份检出，恒真。
          # 真正的同步保证 = release.yml 在 tag 检出上重新构建发布，永不信任本地缓存副本。
    ```
  - `.github/workflows/release.yml` 完整替换内容（LF）：
    ```yaml
    name: Release

    on:
      push:
        tags: ["v*"]

    permissions:
      contents: read

    jobs:
      release:
        runs-on: ubuntu-latest
        defaults:
          run:
            working-directory: dsh-plugin
        permissions:
          contents: write # create the GitHub Release after every gate passes
          id-token: write # npm trusted publishing (OIDC)
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-node@v4
            with:
              node-version: 20
              # No registry-url on purpose (dsh-skins precedent): setup-node would
              # inject a placeholder NODE_AUTH_TOKEN, which shadows the OIDC
              # exchange. The default registry is registry.npmjs.org already.
          - name: Install dependencies (lockfile-pinned)
            run: npm ci
          - name: Build (stage skills + manifest + gates)
            run: npm run build
          - name: Guard — multi-harness manifests committed in sync with package.json
            run: |
              if ! git -C .. diff --exit-code -- \
                plugin.json \
                .claude-plugin/plugin.json \
                .claude-plugin/marketplace.json \
                .codex-plugin/plugin.json \
                .agents/plugins/marketplace.json \
                .cursor-plugin/plugin.json; then
                echo "::error::multi-harness plugin manifests in tag ${GITHUB_REF_NAME} are out of sync with dsh-plugin/package.json — run npm run build, commit, and re-tag"
                exit 1
              fi
          - name: Unit tests
            run: npm test
          - name: Check whether the version is already on npm (rerun safety)
            id: npm-state
            run: |
              VERSION=$(node -p "require('./package.json').version")
              if npm view --registry https://registry.npmjs.org "@iasiv5/dsh-skills@${VERSION}" version >/dev/null 2>&1; then
                echo "published=true" >> "$GITHUB_OUTPUT"
              else
                echo "published=false" >> "$GITHUB_OUTPUT"
              fi
          - name: Verify tag ↔ package version identity + semver-by-manifest gate
            # After build: the gate reads skills-manifest.json, which the build stages.
            # On reruns where npm publish already succeeded, identity + manifest checks
            # still run while the strict-greater check is bypassed so GitHub Release
            # can recover cleanly.
            run: |
              if [ "${{ steps.npm-state.outputs.published }}" = "true" ]; then
                node scripts/version-gate.mjs "${GITHUB_REF_NAME}" --allow-already-published
              else
                node scripts/version-gate.mjs "${GITHUB_REF_NAME}"
              fi
          - name: Pack the install artifact
            run: mkdir -p ../.artifacts && npm pack --pack-destination ../.artifacts
          - name: Artifact load smoke (packed tarball, not the worktree)
            run: |
              set -eu
              cd ../.artifacts
              tar -xzf iasiv5-dsh-skills-*.tgz
              node --check package/lib/index.js
              node --input-type=module -e "
                import { existsSync, readFileSync } from 'node:fs';
                import { apply, name } from './package/lib/index.js';
                if (name !== 'iasi-skills') throw new Error('bad plugin name: ' + name);
                if (typeof apply !== 'function') throw new Error('apply() missing');
                const manifest = JSON.parse(readFileSync('./package/skills-manifest.json', 'utf8'));
                for (const s of manifest.skills) {
                  if (!existsSync('./package/skills/' + s.dir + '/SKILL.md')) {
                    throw new Error('missing staged SKILL.md for ' + s.dir);
                  }
                }
                console.log('artifact host load OK:', name, '(' + manifest.skills.length + ' skills)');
              "
          - name: Publish to npm via OIDC trusted publishing
            if: steps.npm-state.outputs.published != 'true'
            run: |
              # Node 20 bundles npm 10.x; trusted publishing requires npm >= 11.5.1.
              npm install -g npm@11 && echo "publish toolchain: npm $(npm -v) / node $(node -v)"
              set +e
              OUT=$(npm publish --provenance --access public 2>&1); rc=$?
              set -e
              printf '%s\n' "$OUT"
              # npm staged-publishing tolerance (dsh-skins precedent, 2026-10-01):
              # an accepted OIDC publish sits in the staging queue while `npm view`
              # still 404s — a rerun in that window dies with 409 "Cannot publish
              # over previously staged version". Staged means ACCEPTED: treat that
              # case as success.
              if [ "$rc" -ne 0 ] && printf '%s' "$OUT" | grep -q 'previously staged version'; then
                echo "::notice::version is staged at npm and finalizing asynchronously; nothing left to publish."
              elif [ "$rc" -ne 0 ]; then
                exit "$rc"
              fi
          - name: Create or update the GitHub Release
            # Idempotent on reruns: updates existing release/asset if present, or creates
            # it if a previous run failed after npm publish.
            uses: softprops/action-gh-release@v2
            with:
              files: .artifacts/iasiv5-dsh-skills-*.tgz
              fail_on_unmatched_files: true
              generate_release_notes: true
    ```
  - Change: 收口 CI 与 Release 工作流至单分支 6 清单守卫，移除 `ag-plugin` 分支同步。

- [ ] **Step 4: 解析 YAML 并核对工作流契约**
  - Run:
    ```powershell
    $ErrorActionPreference = "Stop"
    Push-Location dsh-plugin
    node --input-type=module -e "
      import { readFileSync } from 'node:fs';
      import { parse } from 'yaml';
      const ciRaw = readFileSync('../.github/workflows/ci.yml', 'utf8');
      const relRaw = readFileSync('../.github/workflows/release.yml', 'utf8');
      parse(ciRaw);
      const rel = parse(relRaw);
      if (/ag-plugin/.test(ciRaw) || /ag-plugin/.test(relRaw)) throw new Error('stale ag-plugin reference found');
      for (const p of ['plugin.json', '.claude-plugin/plugin.json', '.claude-plugin/marketplace.json', '.codex-plugin/plugin.json', '.agents/plugins/marketplace.json', '.cursor-plugin/plugin.json']) {
        if (!ciRaw.includes(p) || !relRaw.includes(p)) throw new Error('missing guard path: ' + p);
      }
      const ghStep = rel.jobs.release.steps.find((s) => s.uses?.startsWith('softprops/action-gh-release'));
      if (ghStep.with.files !== '.artifacts/iasiv5-dsh-skills-*.tgz' || ghStep.with.fail_on_unmatched_files !== true) {
        throw new Error('bad release asset config');
      }
      console.log('WORKFLOWS_CONTRACT_OK');
    "
    if ($LASTEXITCODE -ne 0) { throw "Workflow contract verification failed" }
    Pop-Location
    ```
  - Expected: `WORKFLOWS_CONTRACT_OK` 且退出码 0

---

### Task 6: 适配上游同步脚本 `update.sh` 与集合清单

- **目标**：改造 `update.sh` 将上游同步目标从仓根切换到 `skills/<name>`（备份留在 `$REPO_ROOT/.backup/`）并将整文件归一化为 LF；在 `.your-skill-collection.json` 的 `local` 中补登 5 个 `ag-wb-*` skill（均为 `"level": 2`）。
- **涉及文件**：
  - Modify: `update.sh`（L15-L16、L118-L120、L175-L196 + 全文 LF 归一化）
  - Modify: `.your-skill-collection.json`（`local` 节点 L28-L37）
- **接口契约**：
  - Consumes: Task 1 产出的 `skills/` 目录；Task 4 产出的 `dsh-plugin/scripts/build.mjs`
  - Produces: 指向 `skills/<name>` 且纯 LF 的 `update.sh`；与 `skills/` 下 33 个目录 1:1 对齐且 `level` 与 `disable-model-invocation` frontmatter 完全一致的 `.your-skill-collection.json`
- **验证范围**：`bash -n update.sh` 语法通过、`update.sh` 零 CRLF、`.your-skill-collection.json` 与 `skills/` 零差集且全部 33 个 skill 的 `level` 与 `SKILL.md` frontmatter 一致。

- [ ] **Step 1: 写当前状态检查（确认 `update.sh` 未分层且集合清单缺 5 个 `ag-wb-*`）**
  - Run:
    ```powershell
    node -e "
      const fs = require('fs');
      const path = require('path');
      const cfg = JSON.parse(fs.readFileSync('.your-skill-collection.json', 'utf8'));
      const actual = fs.readdirSync('skills', { withFileTypes: true })
        .filter(e => e.isDirectory() && fs.existsSync(path.join('skills', e.name, 'SKILL.md')))
        .map(e => e.name).sort();
      const declared = new Set([...Object.keys(cfg.skills || {}), ...Object.keys(cfg.local || {})]);
      const missing = actual.filter(d => !declared.has(d));
      const updateText = fs.readFileSync('update.sh', 'utf8');
      console.log('missingFromConfig=' + missing.length + ' hasRepoRootSplit=' + updateText.includes('REPO_ROOT='));
    "
    ```
  - Expected: `missingFromConfig=5 hasRepoRootSplit=false`

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: `missingFromConfig=5 hasRepoRootSplit=false`

- [ ] **Step 3: 修改 `update.sh`（含全文转 LF）与 `.your-skill-collection.json`**
  - 在 `update.sh` 中做 3 处精确替换：
    1. 顶部路径变量（原 L15-L16）：
       - 原文：
         ```bash
         SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
         PYTHON_DIR="$(command -v cygpath >/dev/null 2>&1 && cygpath -w "$SKILLS_DIR" || echo "$SKILLS_DIR")"
         ```
       - 替换为：
         ```bash
         REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
         SKILLS_DIR="$REPO_ROOT/skills"
         PYTHON_DIR="$(command -v cygpath >/dev/null 2>&1 && cygpath -w "$REPO_ROOT" || echo "$REPO_ROOT")"
         mkdir -p "$SKILLS_DIR"
         ```
    2. 备份目录（原 L118-L120）：
       - 原文：
         ```bash
           # 备份旧版本到 .backup/<name>/（Claude Code 不会扫描隐藏目录）
           BACKUP_DIR="$SKILLS_DIR/.backup"
           mkdir -p "$BACKUP_DIR"
         ```
       - 替换为：
         ```bash
           # 备份旧版本到仓根 .backup/<name>/（位于 skills/ 之外，绝不被任何宿主扫描）
           BACKUP_DIR="$REPO_ROOT/.backup"
           mkdir -p "$BACKUP_DIR"
         ```
    3. 末尾回滚提示、git 提示与 DSH 重建路径（原 L175-L196）：
       - 原文：
         ```bash
         log "完成！如需回滚某个 skill: rm -rf <skill> && cp -r .backup/<skill> <skill>"
         echo

         # 如果在 git 仓库中，显示变更提示
         if git -C "$SKILLS_DIR" rev-parse --git-dir >/dev/null 2>&1; then
           changed=$(git -C "$SKILLS_DIR" status --short | grep -v '^\?\? \.backup/' | grep -v '^\?\? 说明' || true)
           if [[ -n "$changed" ]]; then
             printf '\033[33m─────────────────────────────────────────\033[0m\n'
             printf '\033[33m  有变更尚未提交到 GitHub：\033[0m\n'
             printf '%s\n' "$changed" | sed 's/^/    /'
             printf '\033[33m─────────────────────────────────────────\033[0m\n'
             printf '  git -C "%s" add -A && git -C "%s" commit -m "update skills" && git -C "%s" push\n' \
               "$SKILLS_DIR" "$SKILLS_DIR" "$SKILLS_DIR"
           else
             printf '  已是最新，无需提交。\n'
           fi
         fi

         # ─── DSH 插件 staging 自动重建（维护者便利；非 DSH 安装路径，安装仍走 @iasiv5/dsh-skills 插件）───
         # 仅当 dsh-plugin 依赖已就绪（跑过 npm ci）才自动执行；未就绪则提示跳过，不阻塞本脚本主职。
         # 失败语义：内容更新已落盘，构建失败只是打包门禁拒绝——修复后单独重跑即可，内容不丢。
         DSH_PLUGIN_DIR="$SKILLS_DIR/dsh-plugin"
         ```
       - 替换为：
         ```bash
         log "完成！如需回滚某个 skill: rm -rf skills/<skill> && cp -r .backup/<skill> skills/<skill>"
         echo

         # 如果在 git 仓库中，显示变更提示
         if git -C "$REPO_ROOT" rev-parse --git-dir >/dev/null 2>&1; then
           changed=$(git -C "$REPO_ROOT" status --short | grep -v '^\?\? \.backup/' | grep -v '^\?\? 说明' || true)
           if [[ -n "$changed" ]]; then
             printf '\033[33m─────────────────────────────────────────\033[0m\n'
             printf '\033[33m  有变更尚未提交到 GitHub：\033[0m\n'
             printf '%s\n' "$changed" | sed 's/^/    /'
             printf '\033[33m─────────────────────────────────────────\033[0m\n'
             printf '  git -C "%s" add -A && git -C "%s" commit -m "update skills" && git -C "%s" push\n' \
               "$REPO_ROOT" "$REPO_ROOT" "$REPO_ROOT"
           else
             printf '  已是最新，无需提交。\n'
           fi
         fi

         # ─── DSH 插件 staging 自动重建（维护者便利；非 DSH 安装路径，安装仍走 @iasiv5/dsh-skills 插件）───
         # 仅当 dsh-plugin 依赖已就绪（跑过 npm ci）才自动执行；未就绪则提示跳过，不阻塞本脚本主职。
         # 失败语义：内容更新已落盘，构建失败只是打包门禁拒绝——修复后单独重跑即可，内容不丢。
         DSH_PLUGIN_DIR="$REPO_ROOT/dsh-plugin"
         ```
  - 替换完成后将 `update.sh` 整文件归一化为 UTF-8 无 BOM + LF：
    ```powershell
    $updatePath = (Resolve-Path 'update.sh').Path
    $raw = [System.IO.File]::ReadAllText($updatePath)
    [System.IO.File]::WriteAllText($updatePath, $raw.Replace("`r`n", "`n"), [System.Text.UTF8Encoding]::new($false))
    ```
  - 在 `.your-skill-collection.json` 的 `local` 节点（原 L28-L37）补登 5 个 `ag-wb-*` skill（均为 `"level": 2`）并以 LF 写回：
    - 原文：
      ```json
        "local": {
          "brainstorming":  { "level": 2 },
          "writing-plans":  { "level": 1 },
          "cleanup":        { "level": 2 },
          "handoff":        { "level": 2 },
          "code-review":    { "level": 1 },
          "wechat-draft":   { "level": 2 },
          "npm-name-claim": { "level": 1 },
          "eli5":           { "level": 2 }
        },
      ```
    - 替换为：
      ```json
        "local": {
          "ag-wb-2d3d-mix-sketch":     { "level": 2 },
          "ag-wb-data-story-xkcd":     { "level": 2 },
          "ag-wb-engineering-slides":  { "level": 2 },
          "ag-wb-graphic-recording":   { "level": 2 },
          "ag-wb-newyorker-cartoon":   { "level": 2 },
          "brainstorming":             { "level": 2 },
          "writing-plans":             { "level": 1 },
          "cleanup":                   { "level": 2 },
          "handoff":                   { "level": 2 },
          "code-review":               { "level": 1 },
          "wechat-draft":              { "level": 2 },
          "npm-name-claim":            { "level": 1 },
          "eli5":                      { "level": 2 }
        },
      ```
  - Change: `update.sh` 拆分 `REPO_ROOT` 与 `SKILLS_DIR` 并整文件转 LF，`.your-skill-collection.json` 补全 33 个 skill 登记。

- [ ] **Step 4: 运行语法、LF 行尾与 33 个 skill `level` 一致性验证**
  - Run:
    ```powershell
    $ErrorActionPreference = "Stop"
    if (([System.IO.File]::ReadAllText((Resolve-Path 'update.sh').Path)).Contains("`r`n")) {
      throw "update.sh still contains CRLF"
    }
    $bashExe = @(
      "C:\Program Files\Git\bin\bash.exe",
      "C:\Program Files\Git\usr\bin\bash.exe",
      (Join-Path (Split-Path (Split-Path (Get-Command git).Source)) "bin\bash.exe")
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $bashExe) { throw "Git Bash not found for bash -n check" }
    & $bashExe -n "update.sh"
    if ($LASTEXITCODE -ne 0) { throw "bash -n update.sh failed (exit $LASTEXITCODE)" }
    Push-Location dsh-plugin
    node --input-type=module -e "
      import { existsSync, readdirSync, readFileSync } from 'node:fs';
      import { join } from 'node:path';
      import { parse } from 'yaml';
      const cfg = JSON.parse(readFileSync('../.your-skill-collection.json', 'utf8'));
      const actual = readdirSync('../skills', { withFileTypes: true })
        .filter((e) => e.isDirectory() && existsSync(join('../skills', e.name, 'SKILL.md')))
        .map((e) => e.name).sort();
      const entries = { ...(cfg.skills || {}), ...(cfg.local || {}) };
      const declared = Object.keys(entries);
      const extra = actual.filter((d) => !(d in entries));
      const missing = declared.filter((d) => !actual.includes(d));
      if (extra.length || missing.length) throw new Error('mismatch extra=' + extra + ' missing=' + missing);
      for (const dir of actual) {
        const raw = readFileSync(join('../skills', dir, 'SKILL.md'), 'utf8');
        const m = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u.exec(raw);
        if (!m) throw new Error(dir + ': missing frontmatter');
        const meta = parse(m[1]);
        const expectedLevel = meta['disable-model-invocation'] === true ? 2 : 1;
        if (entries[dir].level !== expectedLevel) {
          throw new Error(dir + ': level=' + entries[dir].level + ' != frontmatter expected ' + expectedLevel);
        }
      }
      console.log('UPDATE_CONFIG_OK upstream=' + Object.keys(cfg.skills || {}).length + ' local=' + Object.keys(cfg.local || {}).length + ' total=' + actual.length);
    "
    if ($LASTEXITCODE -ne 0) { throw "update config verification failed" }
    Pop-Location
    ```
  - Expected: `bash -n` 退出码 0，`update.sh` 零 CRLF，输出 `UPDATE_CONFIG_OK upstream=20 local=13 total=33`。

---

### Task 7: 更新多宿主安装与迁移文档

- **目标**：更新 `README.md` 与 `dsh-plugin/README.md`，移除过时的 `ag-plugin` 分支说明，按 `gemini-skills`/`demolab` 风格补齐 Antigravity、DSH、Claude Code、Codex、Cursor、`npx skills` 与存量 WorkBuddy/`~/.claude/skills` 迁移命令。
- **涉及文件**：
  - Modify: `README.md`
  - Modify: `dsh-plugin/README.md`
- **接口契约**：
  - Consumes: Task 1–Task 6 落地后的仓根结构与 6 份清单路径
  - Produces: 与新架构 100% 一致的公开文档（无 `ag-plugin` 残留、无本机敏感信息）
- **验证范围**：两份 README 零 `ag-plugin` 残留、零敏感值。

- [ ] **Step 1: 写当前状态检查（确认两份 README 仍含 `ag-plugin`）**
  - Run:
    ```powershell
    $hits = Select-String -Path 'README.md','dsh-plugin/README.md' -Pattern 'ag-plugin'
    Write-Host ("staleAgPluginDocHits=" + ($hits | Measure-Object).Count)
    ```
  - Expected: `staleAgPluginDocHits` >= 4

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: 命中数 >= 4

- [ ] **Step 3: 重写 `README.md` 与 `dsh-plugin/README.md`**
  - `README.md` 写入完整内容（UTF-8 无 BOM + LF）：
    ```markdown
    # iasiv5/skills

    𝓲-Collection：iasiv5 的 Agent Skills 合集。以 `skills/<name>/SKILL.md` 为唯一源目录，一仓原生兼容 **Antigravity、DeepSeek Harness（DSH）、Claude Code、OpenAI Codex、Cursor** 与 `npx skills` / Context7。

    ## 安装

    ### DeepSeek Harness（DSH）

    推荐以 DSH 插件方式安装（免拷贝、随版本更新）：

    ```bash
    dsh plugin --profile web add @iasiv5/dsh-skills
    ```

    桌面端在 Plugins 页按名安装 `@iasiv5/dsh-skills`；dsh-m 市场收录后亦可从市场一键安装。安装后重启宿主、**新开会话**生效。详见 [`dsh-plugin/README.md`](./dsh-plugin/README.md)。

    > 插件 skill 的优先级低于 workspace 内 `.dsh/skills/`、`.agents/skills/` 的同名副本——若之前用传统脚本安装过，请清理副本后再用插件版。

    ### Antigravity（AG）

    仓库根直接包含原生 `plugin.json` 与 `skills/`，克隆至全局插件目录即可自动发现（下一轮对话生效，无需重启）：

    ```bash
    # macOS / Linux
    git clone https://github.com/iasiv5/skills.git ~/.gemini/config/plugins/iasiv5-skills
    # 升级
    git -C ~/.gemini/config/plugins/iasiv5-skills pull --ff-only
    ```

    ```powershell
    # Windows PowerShell
    git clone https://github.com/iasiv5/skills.git "$HOME\.gemini\config\plugins\iasiv5-skills"
    # 升级
    git -C "$HOME\.gemini\config\plugins\iasiv5-skills" pull --ff-only
    ```

    如已安装独立 `agy` CLI，亦可直接安装：

    ```bash
    agy plugin install https://github.com/iasiv5/skills
    ```

    ### Claude Code

    ```text
    /plugin marketplace add iasiv5/skills
    /plugin install iasiv5-skills@iasiv5-skills
    ```

    ### OpenAI Codex

    ```bash
    codex plugin marketplace add https://github.com/iasiv5/skills
    codex plugin add iasiv5-skills@iasiv5-skills
    ```

    ### Cursor

    ```text
    /add-plugin iasiv5/skills
    ```

    ### Vercel `skills` CLI / Context7

    ```bash
    npx skills add iasiv5/skills --list
    npx ctx7 skills install /iasiv5/skills
    ```

    ### 存量 `~/.claude/skills` / WorkBuddy 用户迁移

    若旧环境曾直接将本仓库克隆为 `~/.claude/skills`（并通过 Junction 挂载给 `~/.workbuddy/skills`）：

    1. 保留现有未跟踪本地文件（如 `wechat-draft/config.json`、`ima-skills/`），将仓库独立克隆到工作目录（如 `~/skills-repo`）并切至最新 `main`。
    2. 将 `~/.workbuddy/skills`（或本地技能目录）改指 `<clone>/skills`，并把个人配置文件迁入对应子目录（`.gitignore` 已忽略 `skills/ima-skills/`、`skills/wechat-draft/config.json` 与 WorkBuddy 迁移状态文件）。
    3. Claude Code 建议直接改用上方的 `/plugin marketplace add iasiv5/skills` 原生插件。

    ## 上游同步（维护者）

    `./update.sh` 按 `.your-skill-collection.json` 从上游 GitHub 拉取并覆盖更新 `skills/<name>/`（旧版备份至仓根 `.backup/<name>/`，不进入 `skills/`）；末尾会在 `dsh-plugin/node_modules` 就绪时自动运行 `npm run build` 校验全量门禁并同步 6 份宿主清单。

    - `local` 列表（本地自研源头）与 `skip` 列表（跳过或无再分发许可）不参与上游覆盖；仅许可合规的 skill 进入 `skills/`。

    ## 目录约定

    - `skills/<dir>/SKILL.md`：唯一 skill 源目录（YAML frontmatter：`name`/`description`/可选 `whenToUse`/`disable-model-invocation`/`user-invocable`）。
    - `plugin.json`、`.claude-plugin/`、`.codex-plugin/`、`.agents/plugins/`、`.cursor-plugin/`：6 份多宿主插件/市场清单，版本号以 `dsh-plugin/package.json` 为唯一真源由 `npm run build` 自动同步。
    - `dsh-plugin/`：DSH 专用 npm 发版壳（`@iasiv5/dsh-skills`）。
    - `Geek-skills-*` 目录名仅是收藏来源标记，实际 skill 名以 frontmatter `name` 为准（如 `keqian-method`）。
    - `docs/`（ADR/计划/handoff）为仓库自身文档，不属于任何 skill。
    - 许可归属见 [`dsh-plugin/NOTICE.md`](./dsh-plugin/NOTICE.md)；术语与设计决策见 [GLOSSARY.md](./GLOSSARY.md)、`docs/adr/`。
    ```
  - `dsh-plugin/README.md` 写入完整内容（UTF-8 无 BOM + LF）：
    ```markdown
    # @iasiv5/dsh-skills
    [![CI](https://img.shields.io/github/actions/workflow/status/iasiv5/skills/ci.yml?branch=main&label=CI)](https://github.com/iasiv5/skills/actions/workflows/ci.yml) [![npm](https://img.shields.io/npm/v/@iasiv5/dsh-skills?label=npm)](https://www.npmjs.com/package/@iasiv5/dsh-skills) [![License](https://img.shields.io/github/license/iasiv5/skills?label=License)](../LICENSE) ![DSH](https://img.shields.io/badge/DSH-0.2.2--rc.5%20verified-2563eb)

    DeepSeek Harness 插件：把 [iasiv5/skills](https://github.com/iasiv5/skills) 仓库 `skills/` 下的 skill 合集以 **bundled skill** 方式注册进 DSH 宿主 skill 注册表——安装插件即用，**不再需要**把 skill 拷贝进 `.agents/skills/` 或 `.dsh/skills/`。

    > 如需在 **Antigravity、Claude Code、OpenAI Codex、Cursor** 中使用同一套 skill，仓库根目录本身已是原生多宿主插件仓，安装方式见[仓库根 README](../README.md)。

    ## 安装

    ```bash
    dsh plugin --profile web add @iasiv5/dsh-skills
    ```

    或 DSH 桌面/网页端 Plugins 页按名安装（dsh-m 市场收录后可直接从市场装）。安装后**重启宿主并新开会话**生效。

    ## 使用

    - skill 经宿主 skill 注册表统一暴露：模型按情境自动触发（`modelInvocable`），或 `/` 斜杠手动调用（`userInvocable`）。
    - 部分 skill 带 `disable-model-invocation: true`（仅斜杠可调），与目录安装行为一致。
    - workspace 内 `.dsh/skills/`、`.agents/skills/` 的同名副本优先级**高于**本插件（rank 100–500 vs bundled 600）——要用插件版，请清理本地同名副本。

    ## 内容与许可

    - skill 清单：见仓库 `skills/` 与根 README；本包按 as-is 收录（不裁剪上游文件）。
    - 许可归属：见 [NOTICE.md](./NOTICE.md)。docx/pdf/xlsx 上游（anthropics/skills）已转 Apache-2.0 随包分发；impeccable（pbakaus/impeccable，Apache-2.0）自 v1.2.0 收录。

    ## 更新

    仓库内容变更后由维护者发新版；`dshm upgrade`（或插件页更新）+ 重启 + 新会话生效。本地副本不会自动跟随本包更新。
    ```
  - Change: 更新 `README.md` 与 `dsh-plugin/README.md` 为方案 A 全生态文档。

- [ ] **Step 4: 验证无过时文案**
  - Run:
    ```powershell
    $stale = Select-String -Path 'README.md','dsh-plugin/README.md' -Pattern 'ag-plugin'
    $count = ($stale | Measure-Object).Count
    Write-Host "stale=$count"
    if ($count -ne 0) { throw "Found $count stale ag-plugin references in README" }
    ```
  - Expected: `stale=0` 且退出码 0

---

### Task 8: 切换并验证本机 Antigravity 插件挂载

- **目标**：先备份现有配置与插件目录，再清理本机 `$env:USERPROFILE\.gemini\config\skills.json` 中重复指向 `~/.claude/skills` 的条目，并将 `$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills` 更新为按方案 A 仓根结构部署的副本（不动 `~/.claude/skills` 与 `~/.workbuddy/skills`），最后通过 AG Language Server 实测验证新路径生效（可抓出未执行与缓存未刷新）。
- **涉及文件**：
  - Modify（仓外本机配置）: `$env:USERPROFILE\.gemini\config\skills.json`
  - Replace（仓外本机插件目录）: `$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills`
- **接口契约**：
  - Consumes: Task 1 产出的 `skills/`；Task 2 产出的仓根 `plugin.json`；既有 `dsh-plugin/icon.svg`
  - Produces: 本机干净单份挂载的 Antigravity 原生插件 `iasiv5-skills`（33 skills，`logo` 解析为 `dsh-plugin/icon.svg`，无旧 tarball 残留，无 `skills.json` 重复挂载）
- **验证范围**：`skills.json` `entries.Count == 0`；旧 tarball 产物 `lib/index.js` 与 `skills-manifest.json` 均不存在；AG Language Server `GetAllPlugins` 返回的 `logo` 后缀为 `dsh-plugin/icon.svg` 且 `skillsCount == 33`。

- [ ] **Step 1: 写当前状态检查（确认 `skills.json` 仍含重复挂载且插件目录仍是旧 tarball 布局）**
  - Run:
    ```powershell
    $sj = Get-Content "$env:USERPROFILE\.gemini\config\skills.json" -Raw
    $hasOldLib = Test-Path "$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills\lib\index.js"
    Write-Host ("hasDupSkillsJson=" + ($sj -match '\.claude/skills') + " hasOldTarballLib=" + $hasOldLib)
    ```
  - Expected: `hasDupSkillsJson=True hasOldTarballLib=True`

- [ ] **Step 2: 确认当前状态符合前置条件**
  - Run: 同 Step 1 命令
  - Expected: `hasDupSkillsJson=True hasOldTarballLib=True`

- [ ] **Step 3: 先备份原配置/插件，再清理 `skills.json` 并原子切换 `~/.gemini/config/plugins/iasiv5-skills`**
  - Run（在仓库根目录执行）:
    ```powershell
    $ErrorActionPreference = "Stop"
    $skillsJsonPath = Join-Path $env:USERPROFILE ".gemini\config\skills.json"
    $agTarget = Join-Path $env:USERPROFILE ".gemini\config\plugins\iasiv5-skills"
    $backupDir = Join-Path $env:TEMP ("ag-skills-backup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
    $stageDir = Join-Path $env:TEMP ("ag-skills-stage-" + (Get-Date -Format "yyyyMMdd-HHmmss"))

    # 1. 备份原配置与原插件目录
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
    if (Test-Path $skillsJsonPath) { Copy-Item -Force $skillsJsonPath (Join-Path $backupDir "skills.json") }
    if (Test-Path $agTarget) { Copy-Item -Recurse -Force $agTarget (Join-Path $backupDir "iasiv5-skills") }
    Write-Host "BACKUP_SAVED=$backupDir"

    # 2. 先在临时目录备齐新结构，验证齐全后再替换目标目录
    New-Item -ItemType Directory -Force -Path $stageDir, (Join-Path $stageDir "dsh-plugin") | Out-Null
    Copy-Item -Force "plugin.json" $stageDir
    Copy-Item -Force "README.md" $stageDir
    Copy-Item -Force "LICENSE" $stageDir
    Copy-Item -Force "dsh-plugin\icon.svg" (Join-Path $stageDir "dsh-plugin\icon.svg")
    Copy-Item -Recurse -Force "skills" (Join-Path $stageDir "skills")

    # 3. 写入清理后的 skills.json 并替换插件目录
    [System.IO.File]::WriteAllText($skillsJsonPath, "{`n  `"entries`": []`n}`n", [System.Text.UTF8Encoding]::new($false))
    if (Test-Path $agTarget) { Remove-Item -Recurse -Force $agTarget }
    Move-Item -Force $stageDir $agTarget
    ```
  - Change: 备份后消除 `skills.json` 重复挂载，本机插件切换为方案 A 仓根原生布局（待推送 `origin/main` 后可替换为 `git clone`）。

- [ ] **Step 4: 通过磁盘差异与 AG Language Server 可观测探针严格验证（任一项不符即 `throw`）**
  - Run:
    ```powershell
    $ErrorActionPreference = "Stop"
    $skillsJsonPath = Join-Path $env:USERPROFILE ".gemini\config\skills.json"
    $agTarget = Join-Path $env:USERPROFILE ".gemini\config\plugins\iasiv5-skills"

    # 1. 校验 skills.json 已清空且无重复挂载
    $sjRaw = Get-Content $skillsJsonPath -Raw
    $sjObj = $sjRaw | ConvertFrom-Json
    if ($sjRaw -match '\.claude/skills' -or ($sjObj.entries | Measure-Object).Count -ne 0) {
      throw "skills.json still contains entries"
    }

    # 2. 校验旧方案 B tarball 残留已清除且新结构文件存在
    $hasOldLib = Test-Path (Join-Path $agTarget "lib\index.js")
    $hasOldManifest = Test-Path (Join-Path $agTarget "skills-manifest.json")
    $hasNewLogo = Test-Path (Join-Path $agTarget "dsh-plugin\icon.svg")
    if ($hasOldLib -or $hasOldManifest -or -not $hasNewLogo) {
      throw "Layout mismatch: hasOldLib=$hasOldLib hasOldManifest=$hasOldManifest hasNewLogo=$hasNewLogo"
    }

    # 3. 轮询 AG LS GetAllPlugins（最多 3 次，间隔 1s），校验 logo 后缀已刷新为 dsh-plugin/icon.svg
    $addr = if ($env:ANTIGRAVITY_LS_ADDRESS) { $env:ANTIGRAVITY_LS_ADDRESS } else { "localhost:5387" }
    $projected = $null
    for ($attempt = 1; $attempt -le 3; $attempt++) {
      Start-Sleep -Seconds 1
      $resp = Invoke-RestMethod -Uri "http://$addr/exa.language_server_pb.LanguageServerService/GetAllPlugins" -Method Post -Headers @{ "Content-Type"="application/json"; "x-codeium-csrf-token"=$env:ANTIGRAVITY_CSRF_TOKEN } -Body '{}'
      $p = $resp.plugins | Where-Object { $_.name -eq "iasiv5-skills" }
      if ($p) {
        $logoSuffix = ($p.logo -replace '\\', '/' -replace '^.*/iasiv5-skills/', '')
        $projected = [PSCustomObject]@{
          name = $p.name
          dir = ($p.path -split '[\\/]')[-1]
          disabled = [bool]$p.disabled
          isGlobal = [bool]$p.isGlobal
          skillsCount = ($p.skills | Measure-Object).Count
          logoSuffix = $logoSuffix
          skillsJsonEntries = ($sjObj.entries | Measure-Object).Count
          hasOldLib = $hasOldLib
        }
        if ($logoSuffix -eq "dsh-plugin/icon.svg" -and $projected.skillsCount -eq 33) { break }
      }
    }
    if (-not $projected) { throw "AG LS did not discover iasiv5-skills" }
    $projected | ConvertTo-Json
    if ($projected.dir -ne "iasiv5-skills" -or $projected.disabled -or -not $projected.isGlobal -or $projected.skillsCount -ne 33 -or $projected.logoSuffix -ne "dsh-plugin/icon.svg") {
      throw "AG LS live probe failed: $($projected | ConvertTo-Json -Compress)"
    }
    ```
  - Expected: 输出精简 JSON（不含本机路径/用户名）且 `name="iasiv5-skills"`, `dir="iasiv5-skills"`, `disabled=false`, `isGlobal=true`, `skillsCount=33`, `logoSuffix="dsh-plugin/icon.svg"`, `skillsJsonEntries=0`, `hasOldLib=false`，退出码 0。

---

## 风险与回退方案

1. **脏工作树既有改动保护（严禁 `git reset --hard HEAD`）**：
   - 当前相对 `HEAD`（`5549ce5`）已有 5 份需保留的有效未提交改动：`dsh-plugin/scripts/version-gate-core.mjs`、`dsh-plugin/test/version-gate.test.mjs`、`dsh-plugin/test/provider.test.mjs`、`GLOSSARY.md`、`docs/adr/0004-multi-harness-universal-plugin-layout.md`。
   - 中途失败需要回退时，**禁止执行 `git reset --hard HEAD`**，须按任务精准逆向还原。
2. **Task 1 目录迁移回退**：
   - 若迁移中途需回退：`foreach ($d in Get-ChildItem skills -Directory) { git mv "skills/$($d.Name)" $d.Name }; Remove-Item skills`。
3. **Task 2–Task 7 局部回退**：
   - 删除 6 份新增清单目录/文件（`plugin.json`、`.claude-plugin/`、`.codex-plugin/`、`.agents/`、`.cursor-plugin/`）与 `dsh-plugin/scripts/plugin-manifests.mjs`、`dsh-plugin/test/plugin-manifests.test.mjs`；对单文件用 `git checkout HEAD -- <file>` 恢复指定路径（绝不波及上述 5 份保留改动）。
4. **Task 8 本机 AG 配置回退**：
   - 用 Task 8 Step 3 打印的 `$backupDir` 还原：
     ```powershell
     Copy-Item -Force "$backupDir\skills.json" "$env:USERPROFILE\.gemini\config\skills.json"
     Remove-Item -Recurse -Force "$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills"
     Copy-Item -Recurse -Force "$backupDir\iasiv5-skills" "$env:USERPROFILE\.gemini\config\plugins\iasiv5-skills"
     ```
5. **存量环境隔离**：全流程不触碰 `$env:USERPROFILE\.claude\skills` 与 `$env:USERPROFILE\.workbuddy\skills`，WorkBuddy 与既有 `wechat-draft/config.json`、`ima-skills/` 全程零风险。

## 执行纪律

- 开始实现前，先批判性复查整份计划；若发现缺项、矛盾、命名不一致或验证命令无效，先修计划。
- 按 Task 1 → Task 8 顺序执行，不要无声跳步、合并步或改变任务目标。
- 每完成一个任务，立即运行该任务 Step 4 的验证命令并确认预期输出。
- 遇到阻塞、重复失败或仓库现实与计划不符，立即停下说明，不要猜测。
- 当前工作区位于 `main` 分支，未经用户明确同意不执行 `git push`。
- 全部任务完成后，运行下方最终验证并输出修改摘要。

## 最终验证

在仓库根的 Windows PowerShell 中依次执行：

```powershell
$ErrorActionPreference = "Stop"
if (-not (Test-Path 'dsh-plugin/node_modules')) { throw 'dsh-plugin/node_modules missing — run npm ci first' }
if (-not $env:npm_config_cache) { $env:npm_config_cache = Join-Path $env:TEMP "npm-cache-skills" }
New-Item -ItemType Directory -Force -Path $env:npm_config_cache | Out-Null

# 1. DSH 构建、--check、全量单测、version-gate.mjs 语法检查
Push-Location dsh-plugin
npm run build
if ($LASTEXITCODE -ne 0) { throw "build failed (exit $LASTEXITCODE)" }
node scripts/build.mjs --check
if ($LASTEXITCODE -ne 0) { throw "check failed (exit $LASTEXITCODE)" }
npm test
if ($LASTEXITCODE -ne 0) { throw "test failed (exit $LASTEXITCODE)" }
node --check scripts/version-gate.mjs
if ($LASTEXITCODE -ne 0) { throw "version-gate syntax check failed" }

# 2. 实包 tarball DSH smoke（且确认不含 plugin.json）
$tmpPack = Join-Path $env:TEMP "skills-plan-a-verify"
if (Test-Path $tmpPack) { Remove-Item -Recurse -Force $tmpPack }
New-Item -ItemType Directory -Force -Path $tmpPack | Out-Null
npm pack --pack-destination $tmpPack | Out-Null
if ($LASTEXITCODE -ne 0) { throw "npm pack failed (exit $LASTEXITCODE)" }
$tgz = Get-ChildItem $tmpPack -Filter "iasiv5-dsh-skills-*.tgz" | Select-Object -First 1
if (-not $tgz) { throw "packed tarball not found" }
tar -xzf $tgz.FullName -C $tmpPack
if ($LASTEXITCODE -ne 0) { throw "tar extract failed (exit $LASTEXITCODE)" }
Push-Location $tmpPack
node --check package/lib/index.js
if ($LASTEXITCODE -ne 0) { throw "tarball lib/index.js syntax check failed" }
node --input-type=module -e "
  import { existsSync } from 'node:fs';
  import { apply, name } from './package/lib/index.js';
  if (name !== 'iasi-skills') throw new Error('bad name');
  if (existsSync('./package/plugin.json')) throw new Error('DSH tarball must not ship plugin.json');
  const providers = [];
  apply({ skills: { registerProvider: (fn) => providers.push(fn()) } });
  const list = await providers[0].list();
  if (list.length !== 33) throw new Error('expected 33 skills, got ' + list.length);
  console.log('FINAL_DSH_SMOKE_OK skills=' + list.length);
"
if ($LASTEXITCODE -ne 0) { throw "tarball smoke failed (exit $LASTEXITCODE)" }
Pop-Location
Remove-Item -Recurse -Force $tmpPack
Pop-Location

# 3. 禁跟踪守卫、LF 行尾与敏感信息核查（任一非零即 fail-fast）
$forbidden = git ls-files | Select-String -Pattern '(^|/)node_modules/|^dsh-plugin/skills/|^dsh-plugin/skills-manifest\.json'
$forbiddenCount = ($forbidden | Measure-Object).Count
$scanFiles = @(
  ".gitignore", ".github/workflows/ci.yml", ".github/workflows/release.yml",
  "plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
  ".codex-plugin/plugin.json", ".agents/plugins/marketplace.json", ".cursor-plugin/plugin.json",
  "README.md", "GLOSSARY.md", "update.sh", ".your-skill-collection.json",
  "docs/adr/0004-multi-harness-universal-plugin-layout.md",
  "docs/plans/2026-11-30-multi-harness-universal-plugin-implementation-plan.md",
  "dsh-plugin/README.md", "dsh-plugin/package.json",
  "dsh-plugin/scripts/plugin-manifests.mjs", "dsh-plugin/scripts/build.mjs",
  "dsh-plugin/scripts/version-gate.mjs", "dsh-plugin/test/plugin-manifests.test.mjs"
)
$crlfFiles = @($scanFiles | Where-Object { ([System.IO.File]::ReadAllText((Join-Path (Get-Location) $_))).Contains("`r`n") })
$userPattern = [regex]::Escape($env:USERNAME)
$sensPattern = "(?i)$userPattern|mirrors\.tencentyun\.com|[A-Za-z]:\\Users\\"
$sensHits = Select-String -Path $scanFiles -Pattern $sensPattern
$sensCount = ($sensHits | Measure-Object).Count
Write-Host "FORBIDDEN_TRACKED=$forbiddenCount CRLF_FILES=$($crlfFiles.Count) SENSITIVE_HITS=$sensCount"
if ($forbiddenCount -ne 0) { throw "Forbidden tracked paths found: $forbiddenCount" }
if ($crlfFiles.Count -ne 0) { throw ("CRLF files found: " + ($crlfFiles -join ", ")) }
if ($sensCount -ne 0) { throw "Sensitive hits found: $sensCount" }
git status -sb
```

预期结果：
- `npm run build` 退出码 0（`33 skills staged`）、`build.mjs --check` 退出码 0、`npm test` **22/22 PASS**、`version-gate.mjs` 语法通过
- `FINAL_DSH_SMOKE_OK skills=33`
- `FORBIDDEN_TRACKED=0 CRLF_FILES=0 SENSITIVE_HITS=0`
- 本机 AG `GetAllPlugins` 确认 `iasiv5-skills` 加载 33 skills 且 `logoSuffix="dsh-plugin/icon.svg"`、`skills.json` `entries=0`、`$env:USERPROFILE\.claude\skills` 与 `$env:USERPROFILE\.workbuddy\skills` 均未被改动

## 审阅 Checkpoint

等待用户审阅确认本计划后再进入执行阶段。
