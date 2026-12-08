# iasiv5/skills

𝓲-Collection：iasi 个人使用的 Agent Skills 合集。以 `skills/<name>/SKILL.md` 为唯一源目录，一仓原生适配 **Antigravity、DeepSeek Harness（DSH）、Claude Code、OpenAI Codex、Cursor**，并兼容 `npx skills` 与 Context7。

## 安装

### DeepSeek Harness（DSH）

推荐通过 DSH 插件安装（免拷贝、随版本更新）：

```bash
dsh plugin --profile web add @iasiv5/dsh-skills
```

桌面端可在 Plugins 页按包名 `@iasiv5/dsh-skills` 安装（也可在 dsh-m 插件市场中一键安装）。安装后重启宿主并**新开会话**生效，详见 [`dsh-plugin/README.md`](./dsh-plugin/README.md)。

> 插件 skill 的优先级低于 workspace 内的 `.dsh/skills/`、`.agents/skills/` 同名副本；若此前通过传统脚本安装过，请先清理旧副本。

### Antigravity（AG）

仓库根目录已包含原生 `plugin.json` 与 `skills/`，克隆至全局插件目录即可自动发现（下一轮对话生效，无需重启）：

```bash
# macOS / Linux
git clone https://github.com/iasiv5/skills.git ~/.gemini/config/plugins/iasiv5-skills
# 更新
git -C ~/.gemini/config/plugins/iasiv5-skills pull --ff-only
```

```powershell
# Windows PowerShell
git clone https://github.com/iasiv5/skills.git "$HOME\.gemini\config\plugins\iasiv5-skills"
# 更新
git -C "$HOME\.gemini\config\plugins\iasiv5-skills" pull --ff-only
```

如已安装独立 `agy` CLI，亦可直接安装：

```bash
agy plugin install https://github.com/iasiv5/skills
```

> - **关于更新**：Antigravity 不会自动拉取远端变更，更新时执行上述 `git pull --ff-only` 即可（也可配合 cron / Windows 任务计划程序定时同步）。
> - **Windows 注意**：Antigravity 插件扫描会跳过 Junction / 符号链接，`~/.gemini/config/plugins/iasiv5-skills` 必须为实目录；若本机同时使用 Claude Code、GitHub Copilot 或 WorkBuddy，建议直接以此目录作为唯一克隆源，其余宿主软链/Junction 指向其 `skills/` 子目录（见下文）。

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

### 多宿主共用与存量 `~/.claude/skills` 迁移

若旧环境曾直接将本仓库克隆为 `~/.claude/skills`（供 Claude Code、GitHub Copilot 或通过 Junction 挂载给 WorkBuddy 共用），建议将**唯一实目录**迁至 Antigravity 全局插件目录 `~/.gemini/config/plugins/iasiv5-skills`，再把其他宿主目录软链/Junction 指向其 `skills/` 子目录——**1 份克隆、1 次 `git pull` 即可同步 Antigravity / Claude Code / GitHub Copilot / WorkBuddy 四端**（因 Antigravity 在 Windows 上会跳过 Junction，实目录需落在 AG 插件目录下；若该机不使用 Antigravity，将下方 `CLONE` 改为 `~/iasiv5-skills` 即可）：

```bash
# macOS / Linux（不使用 AG 可将 CLONE 改为 "$HOME/iasiv5-skills"）
CLONE="$HOME/.gemini/config/plugins/iasiv5-skills"
mkdir -p "$(dirname "$CLONE")"
mv ~/.claude/skills "$CLONE"
git -C "$CLONE" pull --ff-only
# 如有未跟踪的本地配置（如 wechat-draft/config.json），同步迁入 "$CLONE/skills/" 下对应目录
ln -s "$CLONE/skills" ~/.claude/skills
```

```powershell
# Windows PowerShell（不使用 AG 可将 $CLONE 改为 "$HOME\iasiv5-skills"）
$CLONE = "$HOME\.gemini\config\plugins\iasiv5-skills"
New-Item -ItemType Directory -Force (Split-Path $CLONE) | Out-Null
Move-Item "$HOME\.claude\skills" $CLONE
git -C $CLONE pull --ff-only
# 如有未跟踪的本地配置或本地扩展技能，同步迁入 "$CLONE\skills\"
cmd /c mklink /J "$HOME\.claude\skills" "$CLONE\skills"
# 若本机同时使用 WorkBuddy，可先用 cmd /c rmdir 移除旧 Junction 后直连：
# cmd /c mklink /J "$HOME\.workbuddy\skills" "$CLONE\skills"
```

> 若后续某台机器将 Claude Code 改用上方的 `/plugin marketplace add iasiv5/skills` 原生插件，请移除 `~/.claude/skills` 软链以避免双份加载，并改将 `~/.copilot/skills` 指向 `<clone>/skills` 供 GitHub Copilot 使用。`.gitignore` 已忽略 `skills/` 下的本地配置与迁移状态文件。

## 上游同步（维护者）

- `./update.sh` 按 `.your-skill-collection.json` 从上游 GitHub 拉取并覆盖 `skills/<name>/`，旧版备份至仓根 `.backup/<name>/`（不进入 `skills/`）；若 `dsh-plugin/node_modules` 已就绪，末尾会自动运行 `npm run build` 校验门禁并同步 6 份宿主清单。
- `local`（本地自研源头）与 `skip`（跳过或无再分发许可）列表不参与上游覆盖；仅许可合规的 skill 进入 `skills/`。

## 目录约定

- `skills/<dir>/SKILL.md`：唯一 skill 源目录（YAML frontmatter 含 `name`、`description` 及可选 `whenToUse`、`disable-model-invocation`、`user-invocable`）。
- `dsh-plugin/skills-local/`：**DSH 独占**自研 skill 的第二源目录（ADR-0006）——与 `skills/` 一同 staged 进 npm 包，但对物理扫描 `skills/` 的其他宿主不可见；原始目录不进 tarball，只有 staged 副本可发。
- `plugin.json`、`.claude-plugin/`、`.codex-plugin/`、`.agents/plugins/`、`.cursor-plugin/`：6 份多宿主插件/市场清单，版本号以 `dsh-plugin/package.json` 为唯一真源，由 `npm run build` 自动同步。
- `dsh-plugin/`：DSH 专用 npm 发版壳（`@iasiv5/dsh-skills`），发版序列与门禁判据见 [`docs/releasing.md`](./docs/releasing.md)。
- `Geek-skills-*`：目录名仅保留收藏来源标记，实际 skill 名称以 frontmatter `name` 为准（如 `keqian-method`）。
- `docs/`：仓库自身设计文档（ADR、实施计划等），不属于 skill。
- 许可归属见 [`dsh-plugin/NOTICE.md`](./dsh-plugin/NOTICE.md)；术语与设计决策见 [GLOSSARY.md](./GLOSSARY.md) 与 `docs/adr/`。
