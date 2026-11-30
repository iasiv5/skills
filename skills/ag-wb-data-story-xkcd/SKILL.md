---
name: ag-wb-data-story-xkcd
description: "把数据或观点画成 chart.xkcd 风格的手绘草图：去掉杂乱、少用颜色、大量留白、标题直接给出结论，图内文字用手绘中文。当用户要做数据图、对比图、概念图表，并想要 xkcd 那种手绘感时使用。触发词：xkcd 图表、手绘数据图、用数据讲故事、Storytelling with Data。"
display_name: "用数据讲故事 · xkcd 手绘图表"
disable-model-invocation: true
---

# 用数据讲故事 · xkcd 手绘图表（AG / WB 通用）

> AG（Antigravity）与 WorkBuddy 双环境通用技能：提示词主体相同，执行层按运行环境分成两个互斥分支。

## 何时使用

用户有数据或一个明确的观点，想要一张手绘风格的图表。只有主题、没有数据和结论时，先问清要画什么。

## 使用步骤

1. 明确要表达的数据或观点。只有主题时先问清：画什么、对比什么、结论是什么。
2. 填占位符：第一行的 `[content]` 换成要表达的内容；`[手绘字体 Chinese]` 表示图内文字用手绘中文字体，保持原样不要改。
3. 末尾的 `content:` 也要填：把具体内容（数字、对比项、结论）接在 `content:` 后面，不要只填第一行。
4. 标题写成直接陈述结论的句子，不要写成中性描述（来自原文的 declarative titles）。
5. 调用图像生成（见执行层）。
6. 出图后检查：图里的数字和文字是否正确可读；颜色是否克制；留白是否足够。文字错了就重做。

## 提示词正文

````
Generate image for [content] in [手绘字体 Chinese]
Strictly follow the visualization principles in the book 'Storytelling with Data' by Cole Nussbaumer Knaflic: eliminate clutter, focus attention using preattentive attributes, use declarative titles, minimal color, lots of white space.
style: chart.xkcd sketch xkcd feeling
content:
````

## 执行层（按运行环境二选一，两个分支互斥）

**先判断环境，再选分支：**
- 在 **WorkBuddy** 里（能调用内置 ImageGen 工具）→ 只用**分支一**。
- 在 **Antigravity** 里（或其它能接 Nano Banana 的环境，调不到 ImageGen）→ 只用**分支二**。
- 判断不了就先问用户在哪个环境里运行。不要混用两个分支，不要把分支二的参数塞给 ImageGen。

### 分支一：WorkBuddy（内置 ImageGen）

用内置的 **ImageGen** 工具生成：

- `size`：原提示词没有规定比例。拿不准就先问用户；用户没要求时用 `1536x1024`（横向）。
- `prompt`：按上面的步骤填好提示词后的完整提示词。
- **还原度**：出图模型与提示词原作者的模型不同，以实测还原度为准。
- **费用**：ImageGen 每张约消耗 5–10 积分，调用前先告知用户并得到确认。
- `references/` 目录为空，默认不使用参考图；用户自己提供参考图时按工具规则传 `image1`（多张时依次用 `image1`、`image2`、`image3`）。

### 分支二：Antigravity（Nano Banana）

- 画面比例：原提示词没有规定。按发布位置选，拿不准就先问用户。
下面两条路径**都没有在 AG 里实测过**：

- 路径 A：若你的 AG 环境自带可调用的 Nano Banana 图像生成能力，直接用它，把上面的提示词原样传入。
- 路径 B：用 Google AI Studio 的 API key 调 Gemini API，模型 ID 用 `gemini-3-pro-image-preview`。
  密钥放在环境变量里，不要写进本文件，也不要贴进对话。
- 前提：账号地区需在 Antigravity 的支持名单内，否则用不了。

## 使用备注

- 提示词引用了《Storytelling with Data》一书的可视化原则，属于方法论引用，照录。
- 图里的数字和中文最容易出错，交付前逐个核对。
