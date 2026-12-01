---
status: accepted
---

# 图像生成类技能收口为 WorkBuddy 专用（`wb-*` 命名空间）

将原先双环境定位的 5 个图像生成技能（`ag-wb-*`）更名为 `wb-*` 并彻底剥离 Antigravity 分支，收口为 WorkBuddy 专用技能。2026-12-01 在 Antigravity 上实测表明，AG 内置 `image-generator` 虽出图质量高，但受 5 小时滚动配额（个位数张数）、并发即 429 与子代理自动重绘消耗所限，无法支撑多页幻灯片与高频出图；相比之下 WorkBuddy 内置 ImageGen 按积分计费、吞吐稳定，更契合这组技能的实际使用场景。

## Considered Options

- **维持 `ag-wb-*` 双环境（AG 内置 `image-generator` 或自配 Gemini API Key）**：否——AG 内置配额扛不住成套幻灯片与日常出图，而不愿为这组个人图像技能长期维护独立 API Key 与双套执行分支。
- **命名为 `workbuddy-*`**：否——WorkBuddy 官方内置技能已使用该前缀（如 `workbuddy-pptx`），共用命名空间会混淆归属并带来未来撞名风险；短前缀 `wb-*` 与旧名一脉相承且不冲突。
- **移出 `skills/` 单独建仓**：否——破坏 ADR-0004 的单源多端布局，会让 WorkBuddy 通过 Junction 消费同一克隆的链路分裂为两套维护流程。

## Consequences

- **跨宿主零上下文税**：5 个 `wb-*` 保持 `disable-model-invocation: true`，继续留在 `skills/` 中，对 Antigravity、Claude Code、Codex、Cursor 零 context load。
- **DSH 打包守卫切换前缀**：`dsh-plugin/scripts/packaging-policy.mjs` 的 `HOST_EXCLUDE`、`PACK_FORBIDDEN_NOTICE_RE`（`skills/wb-`）与双向漂移守卫测试同步切至 `wb-*`；DSH 包内 28 个通用技能无实质变化，不因更名单独发 npm 版本。
- **存量机器切换注意**：拉取更新后 WorkBuddy 中的斜杠命令由 `/ag-wb-*` 变为 `/wb-*`；若旧 `skills/ag-wb-*` 目录内存有本地未跟踪文件，拉取后可能留下空壳目录需手工清理（另：早期 ADR-0004 迁入 `skills/` 时克隆根若残留空目录 `ag-wb-*/references/`，亦需一并清理）。
