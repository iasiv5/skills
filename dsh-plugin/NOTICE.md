# NOTICE — 第三方归属与许可汇总

本包（`@iasiv5/dsh-skills`）自 **2.1.0** 起收录 **29** 个 agent skill（17 个上游第三方 + 12 个本地自研；20 个模型可自动触发 + 9 个仅斜杠调用）。收录遵循 as-is 原则（不裁剪上游文件）。范围说明：docx / xlsx 两个上游 skill 保留在仓、自 2026-12-08 起不进 DSH 包（ADR-0006，DSH 内置 office 系同域覆盖）；wb-\* 4 个 WorkBuddy 专用不进包（ADR-0005）；**1 个 skill 因上游许可缺失而被排除在收录之外**（见下节）。各收录 skill 目录内的原许可文件原样保留；本文件汇总归属与许可状态。核查方法与逐 skill 台账见维护者审计档案（2026-11）。

## Apache-2.0

- **docx** — anthropics/skills（`skills/docx`）。上游于 2026-11 将原 Anthropic 专有 LICENSE.txt 换为 Apache License 2.0（版权归属行保留上游模板占位 `Copyright [yyyy] [name of copyright owner]`），再分发限制解除；2026-11-08 起收入本包。**2026-12-08 起不进 DSH 包**（ADR-0006：DSH 内置 office-docx 同域覆盖；skill 仍收录在仓，供无 office 内置的宿主使用）。
- **pdf** — anthropics/skills（`skills/pdf`）。同上。
- **xlsx** — anthropics/skills（`skills/xlsx`）。同上；**2026-12-08 起不进 DSH 包**（ADR-0006：DSH 内置 office-xlsx 同域覆盖；skill 仍收录在仓）。
- **impeccable** — pbakaus/impeccable（`.dsh/skills/impeccable`，repo LICENSE，Apache-2.0，© Paul Bakaus）。收录上游为 DeepSeek Harness 编译的 `.dsh` 专用构建（SKILL.md 内嵌 DSH 工具名与 `/` 命令语法，子代理角色以 `reference/degraded/` 降级版随包）；2026-11-10 起收入本包。

## ⚠️ 未收录：上游未声明许可

- **remotion-best-practices** — remotion-dev/skills（`skills/remotion-best-practices`）。上游仓库与目录均未附内容许可文本，默认版权保留；经维护者裁决暂不收录，待上游明确后再议。上游 4.0.541 新增的 `remotion-license` 子技能只是 Remotion **软件**商业许可（remotion.pro）的查询指引，不构成对 skill 内容本身的许可授权，故排除维持。

## MIT 许可

- **architecture-diagram** — Cocoon-AI/architecture-diagram-generator（repo LICENSE，MIT）
- **answer-me-with-html** — QingYunA/answer-me-with-html（repo LICENSE，MIT）；内嵌 Bangers 字体受 SIL Open Font License 1.1 约束（`licenses/OFL-Bangers.txt`）
- **darwin-skill** — alchaincyf/darwin-skill（目录内 `LICENSE`，MIT，© 2026 alchaincyf (花叔)）
- **investment-research** — xbtlin/ai-berkshire（repo LICENSE，MIT，© 2026 xbtlin）。多源拼装收录（ADR-0006 时代 files 模式，update.sh sparse 克隆）：上游 `codex-skills/investment-research/SKILL.md` + 仓根 `tools/financial_rigor.py`、`tools/terminal_value.py`、`tools/report_audit.py`、`skills/financial-data.md` 拼为自包含目录；上游活跃迭代（2026-12 仍在提交），随 update.sh 增量更新；正文对上游仓内 `reports/` 的引用在上游仓内有效，孤立安装下为悬挂引用（carried as-is）。
- **note-slides** — gainubi/note-slides（目录内 `LICENSE`，MIT，© 2026 podcast-notes-slides contributors）
- **grilling / teach / writing-for-agents / grill-with-docs / domain-modeling / codebase-design / retro / improve-codebase-architecture** — mattpocock/skills（repo LICENSE，MIT；本地有适配改动，改动部分随本仓以同源许可精神分发）

## AGPL-3.0

- **guizang-ppt-skill** — op7418/guizang-ppt-skill（目录内 `LICENSE`，GNU AGPL-3.0）。逐字收录（未修改）；AGPL 许可证随目录完整分发。
- **guizang-social-card-skill** — op7418/guizang-social-card-skill（目录内 `LICENSE`，GNU AGPL-3.0）。同上。

## 本地自研（iasiv5 仓库维护，无上游归属义务）

wb-2d3d-mix-sketch、wb-data-story-xkcd、wb-engineering-slides、wb-graphic-recording、wb-newyorker-cartoon（五项 wb-* 为 WorkBuddy 专用，不随本 DSH 包分发，仅存仓库）、brainstorming、cleanup、code-review、douyin-transcript、eli5、grill-with-docs*、handoff、npm-name-claim、wechat-draft、x-article-archive、x-content-retrieve、x-video-download、writing-plans（*grill-with-docs 为 mattpocock 上游冻结同步，已列 MIT 节）

---

各 skill 的上游快照关系与同步方式见仓库 `.your-skill-collection.json` 与 `update.sh`。本包整体不构成上游项目的背书。
