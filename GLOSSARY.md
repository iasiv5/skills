# Glossary

本仓库（workspace `skills`）的领域模型与术语。决策记录见 `docs/adr/`。

> 单插件阶段，根级 GLOSSARY.md 即可。若 marketplace 长出多个插件、各自有独立决策，改用 `GLOSSARY-MAP.md` 指向各插件子 context。

## 设计轨道 (design track)

上游把"模糊想法"收敛成 writing-plans 可消费输入的方式。本仓两条，**互为对等入口**：

- `brainstorming` —— 澄清式：一次一个问题、方案比较、产出 spec 设计文档。本地适配，可改。
- `grill-with-docs` —— 对抗式：严苛访谈（grilling）+ domain-modeling，产出 ADR 与 glossary。上游冻结同步。

## 单向 pull handoff

下游 skill 靠**识别上游产物**来承接上游，而非依赖上游推送 payload。用于上游冻结、不可本地加出口指针的场景。对照：brainstorming → writing-plans 是协同（有现成 payload）；grill-with-docs → writing-plans 是单向 pull（靠 writing-plans 自己识别 ADR / GLOSSARY）。

## reviewer gate

任务边界判定标准：只有当 reviewer 可以**单独拒绝**某个任务、同时接受相邻任务时，该任务作为独立单元才成立。setup / 配置 / 脚手架 / 文档更新通常并入需要它们的交付任务。

## test-mapped failure mode

skill "反例段"的挑选标准：用已知失败案例（`test-prompts.json`）作为入选依据，每条写成"信号 → 动作"。区别于"补正面规则的漏"——它的价值是前台化最常翻车点供诊断。

## 中模型校准 (mid-model calibration)

按 mid-tier 模型（非 Opus 级）校准 skill 的默认基准：保留**压缩锚词**（高密度、结尾重新 prime）、删**散文式复述**（低密度、膨胀注意力）、强化 completion criteria 与 leading word。中模型跨长文档携带弱、情境 → 规则检索不可靠，因此要的是压缩而非重复。

## 检索难度轴 (retrieval-difficulty axis)

salvage 一条 skill 规则时的判据：按"中模型在情境里能否检索到它"分两类。**微妙情境守卫**（如 silent drift、跨轮矛盾）——情境需先被识别再检索，中模型易漏，须 co-locate 到触发点 PHASE + leading-word 锚，并以测试用例验证；测不过则前台化为"信号 → 动作"。**泛化结构规则**（如多子系统拆分、可视化降级）——情境里易检索，直接 defer 到正面规则 single source 即可，重复才是病。本轴调和 `test-mapped failure mode`（保留信号）与 `中模型校准`（压缩非重复）的张力：要不要前台化重复一条规则，由检索难度决定。

## 源目录与打包副本 (skills/ vs staged dsh-plugin/skills/)

仓库根下的 `skills/` 子目录是跨宿主 skill 内容的**唯一编辑源**（被 Antigravity、Claude Code、Codex、Cursor、`npx skills` 直接消费）；`dsh-plugin/skills/` 只是 DSH 发版构建时从源目录临时同步出的副本（gitignore，不入库）。_Avoid_：根 `skills/`（指仓库本身）、在 `dsh-plugin/skills/` 里直接改内容、手工维护第二份 skill 集合。

## DSH 独占源目录 (skills-local/)

`dsh-plugin/skills-local/` 存放**仅 DSH 需要**的自研 skill 源目录（ADR-0006，2026-12-08）：与 `skills/` 一起被 build 双源发现、staged 进 npm 包，但对物理扫描 `skills/` 的其他宿主（AG / Claude Code / Codex / Cursor / WorkBuddy）不可见；原始目录被 `PACK_FORBIDDEN_NOTICE_RE` 禁止进 tarball（只有 staged 副本可发）。归属判定两个问题：有没有上游（有 → `skills/`）、要不要跨宿主（要 → `skills/`）。_Avoid_：把上游同步的 skill 放进来（会被 update.sh 覆盖逻辑遗漏）、在 skills-local 里放其他宿主也需要的 skill。

## 多宿主插件清单 (multi-harness plugin manifests)

位于仓库根及各宿主隐藏目录的 6 份静态插件/市场声明文件（`plugin.json`、`.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json`、`.codex-plugin/plugin.json`、`.agents/plugins/marketplace.json`、`.cursor-plugin/plugin.json`），共同指向同一 `skills/` 源目录，版本号均以 `dsh-plugin/package.json` 为唯一真源自动对齐。_Avoid_：只读分发分支、各宿主独立维护版本号。

## 发版壳 (publish shell)

特指 `dsh-plugin/` 子目录——承载 `@iasiv5/dsh-skills` 的 npm 打包配置、DSH 运行时入口（`lib/index.js`、`cordis.patch.yml`）、构建与版本门禁脚本，以及锁文件与临时 staging 产物，使仓库根目录保持纯多宿主插件的洁净形态。_Avoid_：把 npm 依赖或 `skills-manifest.json` 放到仓库根。

## 内置 skill (bundled skill)

随 npm 插件包发布、由插件 provider 在 host 启动时注册的 skill 实例。DSH 中优先级最低（rank 600），workspace 级与用户级同名副本会**遮蔽**它——装机机器必须清理 `~/.agents/skills/` 里的旧副本。_Avoid_：插件副本、插件目录安装。

## 宿主专用 skill (host-specific skill)

依赖特定宿主独有能力的 skill，仅由目标宿主直接消费。它仍保存在统一**源目录**中、以独立命名空间与通用 skill 区分，但不纳入跨宿主分发的**内置 skill**包。_Avoid_：双环境 skill、跨端图像 skill。

## provider 名

插件在 host skill 注册表中的提供方标识（registry 里的 `provider` 字段），本仓取 npm 包名 `@iasiv5/dsh-skills`。

## as-is 打包

收录即原样分发：不裁剪第三方 skill 的任何仓内文件；许可义务靠保留原 LICENSE + 根级 NOTICE 汇总履行，而不是靠删内容履行。_Avoid_：裁剪、瘦身打包。

## 存档 (archive)

单篇内容留下来：产出以那篇内容为单位的成品。两档——轻量档只要 Markdown 文本，完整档为离线档案全家（正文 Markdown、阅读快照 HTML、单文件内嵌 HTML、原始 JSON、本地图片）。_Avoid_：单词「保存」「抓取」作触发词（含义漂移，无法区分档位；复合短语如「保存完整文章」属路由提示，不在此列）；把多篇汇总叫存档。

## 汇总 (retrieve)

多篇内容看观点：拿一批推文的数据（文本、作者、互动数、引用链）综合出一个结论，或按固定循环持续追踪。边界是**多篇**，不是「读取」这个动作——读取是存档也要经过的管线阶段，不是用户诉求。_Avoid_：把单篇转写叫汇总。

## 下载 (download)

媒体文件落地：把视频/音频保存成本地文件，经选档与完整性验证。与存档的分界是产出物——要「档案/文本」走存档，要「可播放的文件」走下载。
