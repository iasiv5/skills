---
status: accepted
---

# 多宿主通用原生插件布局：以 `skills/` 为唯一源目录，一仓直出全生态插件

对标 Google 官方 `google-gemini/gemini-skills` 与 `google-gemini/demolab` 的通用多宿主插件仓模式，决定将 `iasiv5/skills` 仓库根现有 33 个 skill 目录通过 `git mv` 统一迁入 `skills/<dir>/SKILL.md`，并在仓库根及各宿主约定目录放置 6 份静态清单（`plugin.json`、`.claude-plugin/`、`.codex-plugin/`、`.agents/plugins/`、`.cursor-plugin/`），使 `main` 分支原生即支持 Antigravity、Claude Code、Codex、Cursor 及 `npx skills` / Context7；`dsh-plugin/` 保留为 DeepSeek Harness（`@iasiv5/dsh-skills`）专用 npm **发版壳**，改扫 `../skills/`，不再维护独立的 `ag-plugin` 只读分发分支。

## Considered Options

- **方案 B（维持仓根平铺 + `dsh-plugin/` 内放 `plugin.json` + CI 推送 `ag-plugin` 只读分支）**：否——虽不破坏既有 `~/.claude/skills` 直接克隆，但长期逆着 Google / Anthropic / OpenAI / Cursor / Vercel `skills.sh` 已收敛的 `skills/<dir>/SKILL.md` 事实标准，无法用仓库默认分支直连 `agy plugin install`、Claude Code `/plugin`、Codex、Cursor 或 `npx skills`，且额外背负第二条产物分支与同步流水线维护成本。
- **方案 A2（将 `dsh-plugin/` 也合并进仓库根）**：否——仓库根会混入 `node_modules/`、`skills-manifest.json`、`test/` 与 `scripts/`，破坏纯插件仓洁净度，并大幅扰动既有 npm OIDC 发布链路（ADR-0002）。

## Consequences

- **单源多端**：`skills/` 为唯一编辑源；`dsh-plugin/package.json` 的 `version` 为唯一版本真源，由 `build.mjs` 先校验后自动同步至 6 份宿主清单，CI 与 Release 均以 `git diff --exit-code` 阻断版本漂移。
- **根 `plugin.json` 洁净**：严格遵守 Antigravity 10 键白名单（不引入未知顶层键），`logo` 直接复用 `dsh-plugin/icon.svg`，`suggestedPrompts` 全部指向 `modelInvocable: true` 的 skill。
- **上游同步与许可边界**：`update.sh` 拆分 `REPO_ROOT` 与 `SKILLS_DIR="$REPO_ROOT/skills"`，备份留在 `$REPO_ROOT/.backup/`（位于 `skills/` 之外）；仅许可允许再分发的 skill 进入 `skills/`，无许可上游留在 `.your-skill-collection.json` 的 `skip`。
- **存量机器一次性迁移**：既有直接把本仓 clone 到 `~/.claude/skills` 并以 Junction 挂给 WorkBuddy 的机器，须在推送 `main` 后执行一次性切换（将 Junction 指向 `<clone>/skills` 或改走原生插件）；`.gitignore` 同步覆盖 `skills/` 下的 WorkBuddy/本地状态文件以防污染工作树。
