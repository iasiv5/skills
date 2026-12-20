---
name: wb-newyorker-cartoon
description: "将文章或观点构思成两套隐喻场景，并生成《纽约客》风格的朱红点缀钢笔社论漫画（WorkBuddy 专用）。"
display_name: "纽约客漫画 · CartoonSynth"
disable-model-invocation: true
---

# 纽约客漫画 · CartoonSynth

## 步骤

1. **提炼核心**：读懂用户给的文章或观点，提炼最核心的矛盾或洞察，记为 `Summary`。整个讽刺点只落在这一条上。

2. **构思两套场景**：基于 `Summary` 各构思一个带视觉隐喻的幽默场景，是《纽约客》式的讽刺，不是字面图解。每套包含 1–2 个人物、关键隐喻道具与荒诞行为。给关键道具定一个要印在道具上的词（3–8 个字母，全大写）：它是笑点的一部分，也给了模型一个确定的词去写。

3. **确认方案与费用**：把两套方案的「场景描述 + 道具上的词 + 设计意图」用中文发给用户，按张数告知预计费用（ImageGen 每张约 5–10 积分，生成 2 张共约 10–20 积分；用户只选 1 套则按 1 张计）。等用户确认后再出图。

4. **译写并生图**：将用户确认的场景描述译为英文，填入「提示词模板」一节的 `[Scene Description containing visual metaphors]`，调用内置 **ImageGen**：
   - `resolution`：`2K`。
   - `aspect_ratio`：`3:2`。出图 2496×1664。
   - `quality`：固定 `high`。与默认档扣分相同，画面密度更稳、线条更干净。
   - `prompt`：填好后的完整英文提示词。
   - 道具上的词写成 `with the word MEETING printed on its clock face` 这种形式，把印在哪个物件的哪个面上说清楚。
   - 公众号水印 `iasi.AI` 留到出图后用脚本叠，`prompt` 里只有场景和模板。
   - 参考图：默认不传；用户提供参考图时依次传 `image1`、`image2`、`image3`，传之前先抹掉参考图自己的水印（把水印那块填成纸底色，尺寸不动），模型会把参考图里的水印原样画进画面。
   - 接口报 `IMAGE_SIZE_UNSUPPORTED`：尺寸写法变了。先调 `list_models`（不扣积分）看当前支持的 `resolution` 和 `aspect_ratio`，按它给的写，别猜。

5. **核验与交付**：2K 图超出 **ViewImage** 的上限，直接看会被压掉。用 `scripts/crop_check.py`，一条命令出三种图：四角暖差的数值、缩好的整图 `preview.png`、按坐标裁切放大的局部。流程是先 `python scripts/crop_check.py <成图> --out <输出目录>` 看 `preview.png` 和暖差，在上面量出有字的地方的像素坐标，再带 `--crop-px 名:x0,y0,x1,y1` 重跑一遍把局部裁出来，逐字读道具上的词和任何有字的地方。`--crop-px` 收的就是 `preview.png` 上的像素，量的和填的是同一套数，推荐用它；坐标从 `preview.png` 上量出来，框比字大一圈。也可以用 `--crop 名:x0,y0,x1,y1` 给 0–1 的画面比例，x 除预览宽、y 除预览高，两轴基数不同。五项全过才算合格：
   - **画风**：线条松弛有钢笔速写感，朱红 `#E34234` 只落在少数几处。
   - **留白**：画面大部分是空的，讽刺点一眼成立。
   - **道具词**：指定的词印在指定的道具上，拼写正确。
   - **文字**：图里的字只有那个指定的词；同一个词重复出现（比如图章底面和盖出来的印各一个），拼写对就算过。
   - **纸感**：四角暖差（R−B）不超过 10，是米白纸；超过就是牛皮纸色，太脏。

   这个模型下五项一次全过的不多，同一场景出两三张挑一张是常态，重抽时把积分一起报给用户。核验通过后运行 `scripts/add_watermark.py <成图> <输出图>`，把 `iasi.AI` 以手写体叠在底角，脚本会自动避开线稿。再用 `crop_check.py` 把水印那一角裁出来看一眼，字清楚、没压线稿才算叠好。最后用 **present_files** 呈现输出图，并**主动告知**：图右下角若另有「AI 生成」角标，那是生图平台默认行为，去不掉。

## 重跑

核验不过就重跑。重跑动的是场景描述；模板默认不改，缘由见下面「关于模板」。

- **画风、留白、讽刺点不对** → 改场景描述，把不要的环境细节去掉，只留主体、道具和那个荒诞行为。
- **道具词没印、印到别的物件上、被画成对话气泡** → 改写法，写成「印在哪个物件的哪个面上」，道具和面都说具体。
- **图里多出模型自己加的字**（招牌、纸上的一行字、气泡） → 模型嫌空自己补的，随机出现，原样重抽就换一批。
- **纸感太重**（暖差超过 10） → 先回头看**成图**里有没有环境：成排的椅子、墙面、地面、舞台、门头、**桌子**、**地面线**。场景描述里没写、模型自己画出来的也算——它和上面那条的字不一样，不是随机的，重抽还长同一个。有的话，纸色多半是它们带的；去掉环境，只留主体和道具，改场景再抽——描述里没写却长出来的，就补一句点名压掉，比如 `no floor line and no ground shadow`。场景已经很干净还黄，才是随机，原样重抽。（家具带黄见下面「关于模板」，桌子也算。）
- **要动模板** → 先出图对照：同一场景改前、改后各至少 3 张，逐张核完再下结论。结论成立才落盘，并在「关于模板」里记一行。

## 提示词模板

````
[Scene Description containing visual metaphors], editorial cartoon in the style of The New Yorker, pen and ink illustration, ink wash shading, loose hand-drawn lines, minimalist composition, large negative space, selective color vermillion red #E34234, wit and irony
````

## 关于模板

模板默认不改。它是别处带来的成熟写法，和混元没有严重不匹配：画风、留白、朱红点缀都能出来，出好图的差别主要在场景描述怎么写。

试过又撤回的一处：末尾加 `on clean white paper, no yellowed or aged paper texture`。改前改后各 3 张对照，纸感没有变白，模型自加的东西反而变多（红框肖像、打字机、`BUDGET` 字样）。已撤回，磁盘是原版。

坐实的一处：**家具会让纸发黄，写 `bare empty background` 压不住。** 同一场景（机器人递木手、人举图章）4 张对照：带桌子椅子的 3 张暖差 8–9 / 21–25 / 22–25，去掉家具改成 `featureless white void with no furniture and no floor line` 的 1 张暖差 0。前 3 张里提示词已经写了 `bare empty background`，照样黄；第一张暖差合格是碰巧，不算反例。结论：桌子、椅子这类家具和墙面、地面一样要提前去掉，别指望靠背景描述补救。这组的结论句同时带了 `no floor line`，家具和地面线各占多少分不开；场景里没家具、只补 `no floor line and no ground shadow` 就回白的另有 1 张（暖差 15–17 → 0），地面线单独能带黄，家具单独那一半还没验。

## 依赖

水印靠 `scripts/add_watermark.py`，核验靠 `scripts/crop_check.py`，两个脚本和 `SKILL.md` 在同一个目录里，分发 skill 时整个目录一起带上。运行它们需要：

- **Pillow**（`pip install Pillow`）。
- **Segoe Print 字体**（`segoepr.ttf`，Windows 自带，在 `C:\Windows\Fonts`），只有水印脚本要。字体在别的目录时，设环境变量 `WATERMARK_FONT_DIR` 指向那个目录。

到了新环境先自检一次：`python scripts/add_watermark.py --help` 能打出说明，说明 Pillow 已装好；缺字体时脚本会直接报错并指出缺哪个文件，不会悄悄换一个字体叠上去。

## 还没验的

- 传参考图（抹掉水印后）出的 3 张纸感都合格，比不传稳，但只有 3 张，够不够坐实没定。
- 参考图会把「红怎么用」带进画面：红色散到绳子、茶杯、闹钟好几个物件上。怎么压住没试。
- 室内场景出米黄、去掉环境回纯白：家具这一支已坐实（见「关于模板」），墙面地面那一支仍只有 3 张；场景没写地面、模型自己画了地面阴影线的那一支只有 1 张（补一句 `no floor line and no ground shadow` 后暖差 0）。都待更多样本。
