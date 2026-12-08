---
name: douyin-transcript
description: 抖音链接或本地音视频 → 逐字稿 Markdown（抓音频、本地识别、双模型交叉核对、术语校正、归档）。触发：用户发来抖音链接或分享口令要文案、逐字稿；要把本地视频、录音转成文字。
---

# douyin-transcript

把一段口播变成可引用的逐字稿：`scripts/dy` 负责取材与识别，第 2 步的**裁决**由你完成——机器只报差异，定稿靠证据。

## 步骤

### 0. 自检

`scripts/dy doctor`——输出「全绿」才继续；出现红项先 `scripts/dy setup`，再重跑 doctor。

### 1. 取材

- 抖音链接或分享口令：`scripts/dy all "<链接>"`。
- 本地音视频：`scripts/dy grab --media <文件> --work <目录>`，再依次 `dy asr`、`dy xcheck`、`dy build`（都带 `--work <目录>`）。

完成判据：命令以 `work=<目录>` 收尾，目录里有 `article.md`（草稿）和 `xcheck.json`。转写耗时约为音频时长的六成，按宿主的后台任务规矩起跑。抓取失败时读 [recipe.md](references/recipe.md#取数路线)。

### 2. 裁决

读完 `dy xcheck` 报告，**每一段**按下表落到工作目录里的一个文件：

| 判断 | 去处 | 写法 |
| --- | --- | --- |
| 能确证的词：有作品元数据佐证、两模型一致、无歧义的通用词 | `corrections.json` | `[["识别原文片段", "校正为"], ...]` |
| 两模型各执一词，或只能靠发音推断 | `uncertain.json` | `[{"time": 秒, "text": "采用", "alt": "另一读法", "note": "依据"}, ...]` |
| 整段是孤立音节，或短语被从中间切开 | `overrides.json` | `{"drop": ["整段原文", ...], "nosep": ["段首原文", ...]}` |

证据的分量从高到低：作品元数据（标题、简介、平台 AI 章节）→ 两模型一致 → 发音与上下文推断。`corrections.json` 的原文照抄识别输出（`asr.json` 里的 `text`）。

完成判据：报告里的每一段都在上表某一处有交代；`dy build --work <目录>` 退出码为 0（有校正没命中时会列出 MISS 并返回 1）。

### 3. 定稿

通读 `article.md`。完成判据：存疑表里的每一条都能在正文里找到对应位置。向用户交付时说清三件事——文件在哪、校正了多少处、还有几处存疑（机器识别，未经人工逐句校对）。

### 4. 归档

`dy archive --work <目录>` 把成品和原始数据放进 `x-archive/douyin-<作品ID>/`；目标已存在时先问用户，再加 `--force`。

## 报告怎么读

`dy xcheck` 按停顿把音频切成语句段，逐段对比 whisper 与 SenseVoice：

- `latin`：英文、型号、缩写两边不一致——最常见的错误来源，重点看。
- `lowprob`：whisper 对某个中文词把握不足。
- `missing`：一边识别出了字、另一边没有。SenseVoice 会漏掉语速快的短句，whisper 会丢整句，两边都可能是对的那一方。

中文同音字的分歧不在报告里，定稿时靠通读发现。
