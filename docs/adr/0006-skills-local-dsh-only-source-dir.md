---
status: accepted
---

# DSH 独占自研源目录（`skills-local/`）与 docx/xlsx 移出 DSH 包

2026-12-08 level one 目录优化拍板的打包政策轮：两项互为镜像的「仓 ↔ DSH 包」范围调整，沿用 ADR-0005 的「单仓多宿主、按宿主裁剪打包」框架。

## 背景（DSH 会话目录三事实）

1. 模型会话目录只注入 modelInvocable skill 的 `name`+`description`；描述超过 500 字符被截为前 497 + `...`（`dsh-tool-skill` 的 `DEFAULT_CATALOG_DESCRIPTION_MAX_LENGTH=500`）。
2. 五宿主（AG / Claude Code / Codex / Cursor / WorkBuddy）全部**物理扫描 `skills/` 目录**（六份宿主清单只同步版本号，不含 skill 列表）——清单级排除不可行。
3. DSH 官方内置 office 技能族（`office-docx` / `office-xlsx`）与 anthropic `docx` / `xlsx` 同域双份注入、互相抢触发，且两者描述均被句中截断（docx 丢 335 字符、xlsx 丢 450 字符）。

## 决策一：X 三件套（x-article-archive / x-content-retrieve / x-video-download）改为 DSH 独占

### Considered Options

- **宿主清单里排除**：否——五宿主清单全部指向物理 `skills/`（`"skills": "./skills"` 或 `source: "./"`），build 只同步版本号，排除无从落地。
- **放弃改造，五宿主继续可见**：否——无 yt-dlp/DSH 工具链的 runtime 被误触发是纯死重。
- **物理迁移至发版壳专属源目录 `dsh-plugin/skills-local/`**：选——`git mv` 保历史；build 双源发现（`skills/` + `skills-local/`），staged 产物与 manifest 复用现有逻辑；DSH 端字节级不变，其他宿主 pull 后自动消失。

### Consequences

- 「自研 skill 住哪」多一条规则：**跨宿主在 `skills/`，DSH 独占在 `skills-local/`**（两个问题定归属：有没有上游、要不要跨宿主）。
- 原始源目录不进 tarball：`package.json` `files` 白名单不含它，且 `PACK_FORBIDDEN_NOTICE_RE` 增补 `skills-local/` 前缀兜底（只有 staged 副本 `skills/<name>` 可发）。
- `.your-skill-collection.json` `local` 段删 3 条目；该 JSON 的零漂移守卫只扫 `skills/`，不受 skills-local 影响。
- `checkReferences` 门禁改为按 skill 所属源根（skills/ 或 skills-local/）解析相对引用，镜像 staged 布局。

## 决策二：docx / xlsx 移出 DSH 包（`HOST_EXCLUDE_NON_WB`）

### Considered Options

- **本地精简描述到 ≤500 字符**：否——as-is 纪律（ADR-0003），上游覆盖会打回本地改动。
- **调大 `catalogDescriptionMaxLength`**：否——增大每会话常驻成本，方向相反。
- **加入 `HOST_EXCLUDE`（新增非 wb 通道 `HOST_EXCLUDE_NON_WB`）**：选——DSH 端由官方 office 系兜底；仓里保留，无 office 内置的宿主（AG / Claude Code / Codex / Cursor）照常使用。pdf 无官方对应物，继续打包。

### Consequences

- `HOST_EXCLUDE` 从「纯 wb-\* 命名空间」扩展为「wb-\* ∪ `HOST_EXCLUDE_NON_WB`（docx, xlsx）」；漂移守卫测试同步改：非 wb 条目必须在 JSON `skills` 段且 level 1（wb-\* 仍在 `local` 段 level 2）。
- docx / xlsx 的 frontmatter 保持上游原样（不加 display_name / disable-model-invocation 约束）。
- 上游若将来缩短描述或 DSH 官方 office 能力变化，可重议。

## 关联

- ADR-0003（as-is 纪律）、ADR-0004（单仓多宿主布局）、ADR-0005（wb-\* 打包排除）。
- 实施方案：`01_docs/skills-catalog-optimization-plan-20261208.md`（私有仓）。
