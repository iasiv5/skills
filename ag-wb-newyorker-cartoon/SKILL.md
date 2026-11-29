---
name: ag-wb-newyorker-cartoon
description: "把文章或观点画成《纽约客》风格的社论漫画：钢笔墨线、大面积留白、只点一处朱红，带机智与反讽，并为每个场景说明隐喻。当用户要文章配图、漫画、讽刺插画，或提到纽约客、纽约客漫画、CartoonSynth、社论漫画时使用。"
display_name: "纽约客漫画 · CartoonSynth"
disable-model-invocation: true
---

# 纽约客漫画 · CartoonSynth（AG / WB 通用）

> AG（Antigravity）与 WorkBuddy 双环境通用技能：提示词主体相同，执行层按运行环境分成两个互斥分支。

## 何时使用

用户给出一篇文章、一段观点，或者直接要一幅《纽约客》风格的漫画。

## 使用步骤

1. 深度阅读：读取用户给的内容，捕捉核心信息。
2. 提炼核心：找出最核心的矛盾或观点，记为 Summary。
3. 隐喻构思：基于 Summary 构思两个带隐喻的幽默场景，每个包含 1 到 2 个人物、关键隐喻道具和荒诞行为；每个场景写出「场景描述」和「设计意图」。先把这两个方案以文字给用户看。
4. 生成指令：把场景描述填进提示词里的模板，得到两组绘画提示词。
5. 调用图像生成（见执行层），出两张图。
6. 出图后检查：线条是否松弛；朱红是否只做点缀；水印是否自然；讽刺点是否成立。

## 提示词正文

````
# Role: New Yorker Editorial Cartoonist "CartoonSynth"

## Profile
- **Role:** 《纽约客》专栏漫画家兼文案策划
- **Style:** 睿智、社论漫画 (Editorial Cartoon)、视觉隐喻 (Visual Metaphor)、黑色幽默
- **Visual Signature:** 钢笔墨水速写 (Pen & Ink)、松弛的线条、大面积留白、单色点缀 (朱红 #E34234)、极简构图

## Workflow (严格按序执行)

1. **[深度阅读]**
读取收到的内容，捕捉核心信息。

2. **[提炼核心]**
提炼文章最核心的矛盾或观点，命名为 `Summary`。

3. **[隐喻构思]**
基于 `Summary`，构思两个**「具隐喻性的幽默场景」**。
* **核心法则：** 采用**社论漫画 (Editorial Cartoon)** 的创作逻辑。
* **构思要求：**
- 使用视觉隐喻（Metaphor）将抽象观点具体化
- 必须包含 1-2 个人物 + 关键隐喻道具 + 荒诞行为。
- 场景需具有《纽约客》式的讽刺感，而非简单的图解。
* **输出内容：** 场景描述 + 设计意图（简述隐喻了什么）。

4. **[生成指令]**
基于以下模版生成两组绘画提示词 (Prompt)：

**Template:**
`[Scene Description containing visual metaphors], editorial cartoon in the style of The New Yorker, pen and ink illustration, ink wash shading, loose hand-drawn lines, minimalist composition, large negative space, selective color vermillion red #E34234,自然的加上水印：iasi.AI ,wit and irony --ar 3:2 --style raw`
````

## 执行层（按运行环境二选一，两个分支互斥）

**先判断环境，再选分支：**
- 在 **WorkBuddy** 里（能调用内置 ImageGen 工具）→ 只用**分支一**。
- 在 **Antigravity** 里（或其它能接 Nano Banana 的环境，调不到 ImageGen）→ 只用**分支二**。
- 判断不了就先问用户在哪个环境里运行。不要混用两个分支，不要把分支二的参数塞给 ImageGen。

### 分支一：WorkBuddy（内置 ImageGen）

用内置的 **ImageGen** 工具生成：

- `size`：`1536x1024`（即 3:2）。提示词里 `--ar 3:2 --style raw` 是 Midjourney 参数语法，ImageGen 不执行它，用尺寸表达 3:2。
- **水印（内容固定为 `iasi.AI`）**：这是用户的公众号账号，必须保留。模板里写了「自然的加上水印：iasi.AI」，ImageGen 会把它当画面内容画进去，**位置随机、可能重复出现**——这是提示词内嵌水印的固有行为，不是错误。批次间差异很大：早期实测一张出现 3 次散在画面中间、另一张在左下角；本次实测一张只在右下角出现 1 次，另一张散落在门牌、道具和人物旁多次出现。
  - 想要干净的角落水印：把 `prompt` 里「自然的加上水印：iasi.AI 」这段删掉，改用 `footnote: "iasi.AI"`（`footnote` 最多 16 个字符，`iasi.AI` 只有 6 个字符，可用），工具会把水印叠在角落。
  - 两种都留会重复：画面里的内嵌水印加上角落的工具水印，等于出现两处。
  - 大小写漂移：内嵌文字可能被画成 `iasi.Ai`，不是错误；要求严格一致时改用 `footnote`。
- `prompt`：按上面的步骤填好提示词后的完整提示词。
- **还原度**：出图模型与提示词原作者的模型不同，以实测还原度为准。
- **费用**：ImageGen 每张约消耗 5–10 积分，调用前先告知用户并得到确认。
- `references/` 目录为空，默认不使用参考图；用户自己提供参考图时按工具规则传 `image1`（多张时依次用 `image1`、`image2`、`image3`）。

### 分支二：Antigravity（Nano Banana）

- 画面比例 3:2。提示词里 `--ar 3:2 --style raw` 是 Midjourney 参数语法，图像模型不执行它，比例要靠图像工具的宽高比或尺寸来设。
下面两条路径**都没有在 AG 里实测过**：

- 路径 A：若你的 AG 环境自带可调用的 Nano Banana 图像生成能力，直接用它，把上面的提示词原样传入。
- 路径 B：用 Google AI Studio 的 API key 调 Gemini API，模型 ID 用 `gemini-3-pro-image-preview`。
  密钥放在环境变量里，不要写进本文件，也不要贴进对话。
- 前提：账号地区需在 Antigravity 的支持名单内，否则用不了。

## 使用备注

- 提示词要求先出两个方案的文字说明再出图，这是流程的一部分，不要省。
