---
name: wb-newyorker-cartoon
description: "将文章或观点构思成两套隐喻场景，并生成《纽约客》风格的朱红点缀钢笔社论漫画（WorkBuddy 专用）。"
display_name: "纽约客漫画 · CartoonSynth"
disable-model-invocation: true
---

# 纽约客漫画 · CartoonSynth

## 步骤

1. **深度阅读与提炼核心**：读懂用户给的文章或观点，提炼最核心的矛盾或洞察，记为 `Summary`。
2. **隐喻构思与出图前确认**：基于 `Summary` 构思两个带视觉隐喻的幽默社论漫画场景——每个场景包含 1–2 个人物、关键隐喻道具与荒诞行为，形成《纽约客》式的讽刺而非字面图解。先将两套方案的「场景描述 + 设计意图」以中文发给用户，同时按张数告知预计费用（ImageGen 每张约 5–10 积分，生成 2 张共约 10–20 积分；若用户只选 1 套则按 1 张计），等用户确认方案与费用后再出图。
3. **译写英文提示词并生图**：将用户确认的每套中文场景描述译为英文，分别填入下方 `## 提示词模板` 的 `[Scene Description containing visual metaphors]`，调用内置 **ImageGen** 生成：
   - `size`：`1536x1024`（3:2）。
   - `footnote`：固定传 `"iasi.AI"`（用户公众号水印，靠工具叠在角落；不要写进 `prompt` 正文以防画面重复出现）。
   - `prompt`：填好后的完整英文提示词。
   - 参考图：默认不传；用户提供参考图时依次传 `image1`、`image2`、`image3`。
4. **交付前核验**：检查四项——线条松弛有钢笔速写感、朱红 `#E34234` 仅作局部点缀、留白充足且讽刺点成立、角落水印 `iasi.AI` 清晰无重影。不满足则调整场景描述重做。

## 提示词模板

````
[Scene Description containing visual metaphors], editorial cartoon in the style of The New Yorker, pen and ink illustration, ink wash shading, loose hand-drawn lines, minimalist composition, large negative space, selective color vermillion red #E34234, wit and irony
````
