---
name: wb-data-story-xkcd
description: "将数据或观点画成 chart.xkcd 风格的手绘中文信息图表，遵循《用数据讲故事》极简原则（WorkBuddy 专用）。"
display_name: "用数据讲故事 · xkcd 手绘图表"
disable-model-invocation: true
---

# 用数据讲故事 · xkcd 手绘图表

## 步骤

1. **明确数据与结论**：确认画什么、对比什么、结论是什么；只有主题缺少数据或结论时先问清。将图表标题写成直接陈述结论的句子（declarative title）。
2. **出图前确认**：告知画面尺寸（默认 `1536x1024` 横向）与预计费用（ImageGen 单张约 5–10 积分），得到用户确认后再调用。
3. **填充提示词并生图**：将第一行 `[content]` 替换为内容概括，`[手绘字体 Chinese]` 原样保留，把具体数字、对比项与结论标题接在末尾 `content:` 后；其余文字逐字保留。调用内置 **ImageGen** 生成：
   - `size`：按确认尺寸，默认 `1536x1024`。
   - `prompt`：填好后的完整提示词。
   - 参考图：默认不传；用户提供参考图时依次传 `image1`、`image2`、`image3`。
4. **交付前核验**：图内数字与手绘中文最易出错，交付前逐字核对所有数字与中文是否正确可读，并确认配色克制、留白充足；数字或文字有误即重做。

## 提示词正文

````
Generate image for [content] in [手绘字体 Chinese]
Strictly follow the visualization principles in the book 'Storytelling with Data' by Cole Nussbaumer Knaflic: eliminate clutter, focus attention using preattentive attributes, use declarative titles, minimal color, lots of white space.
style: chart.xkcd sketch xkcd feeling
content:
````
