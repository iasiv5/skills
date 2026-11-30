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

### 存量 `~/.claude/skills`（Claude Code / GitHub Copilot / WorkBuddy）迁移

若旧环境曾直接将本仓库克隆为 `~/.claude/skills`（供 Claude Code、GitHub Copilot 或通过 Junction 挂载给 WorkBuddy 共用），建议将仓库移为独立目录再软链/Junction 指向其 `skills/` 子目录（1 次 `git pull` 即可同步多端）：

```bash
# macOS / Linux
mv ~/.claude/skills ~/iasiv5-skills
git -C ~/iasiv5-skills pull --ff-only
# 如有未跟踪的本地配置（如 wechat-draft/config.json），同步迁入 skills/ 下对应目录
ln -s ~/iasiv5-skills/skills ~/.claude/skills
```

```powershell
# Windows PowerShell（+ CMD 创建 Junction）
Move-Item "$HOME\.claude\skills" "$HOME\iasiv5-skills"
git -C "$HOME\iasiv5-skills" pull --ff-only
# 如有未跟踪的本地配置或本地扩展技能，同步迁入 $HOME\iasiv5-skills\skills\
cmd /c mklink /J "%USERPROFILE%\.claude\skills" "%USERPROFILE%\iasiv5-skills\skills"
```

> 若后续某台机器将 Claude Code 改用上方的 `/plugin marketplace add iasiv5/skills` 原生插件，请移除 `~/.claude/skills` 软链以避免双份加载，并改将 `~/.copilot/skills` 指向 `~/iasiv5-skills/skills` 供 GitHub Copilot 使用。`.gitignore` 已忽略 `skills/` 下的本地配置与迁移状态文件。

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
