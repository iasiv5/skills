# X 内容技能族入藏实施计划

## 目标

把三个 Hermes 原生技能改编入 `iasiv5/skills`，终态三个技能按**用户意图**切分：**单篇留住**（`x-article-archive` 修订，含轻量/完整两档）、**多篇观点**（`x-content-retrieve` 新建）、**下载媒体**（`x-video-download` 新建）。三者互不引用、各自自包含；修正已实测过期的知识；术语表登记边界词。本计划**只做到工作树就绪 + 门禁全绿**，不 commit、不发版。

## 架构快照

- 切分依据：单篇/多篇，不是读取/转写/存档的管线阶段。archive 两档**纪律统一**（都逐字照录），只差产出重量：轻量档 = Markdown 文本；完整档 = article.md + snapshot.html + archive.html（单文件内嵌）+ raw JSON + images/。
- 通道分工（2026-12-04 实测）：**fxtwitter** = 全文 + media + views/likes/retweets/replies；**syndication** = 元数据 + article 的 rest_id/cover；**jina** = 网页正文初稿（同日两次实测配图提取结果不一致：一次 0 图、一次可得主图——配图不可依赖 jina，承重走 fxtwitter media）。
- 三技能零交叉引用（Q11′ 决策）：各自只写自己用的通道片段，接受少量重复，换独立可删。

## 全局约束

- 技能源目录唯一编辑点：`skills/<name>/SKILL.md`；不在 `dsh-plugin/skills/` 直接改。
- 公开仓红线：零机器专属路径（`/home/ubuntu`、`~` 写法统一为 `~/` 或泛化）、零私人元数据（具体作者清单、轮次数、北京时间）、零 Hermes 表述（小舒子 / Hermes / MEDIA: 标签 / kanban）。
- 易腐事实（API 字段、端点行为）旁必须标 **「2026-12-04 实测」** 验证日期。
- description 为 model-invoked 指针：leading word 前置、每个分支一个触发词、禁用模糊词「保存」「抓取」作为主触发。
- 不改 `dsh-plugin/` 下的构建脚本与政策文件。

## 输入工件

- 设计来源：本会话 grill-with-docs 共识 Q1–Q21（无独立设计文档）。
- 原件：`~/.hermes/skills/.archive/x-content-retrieval/`、`~/.hermes/skills/media/x-post-capture/`、`~/.hermes/skills/media/social-video-download/`。
- 修订目标：`skills/x-article-archive/SKILL.md`（HEAD 版 5,548 字节）。

## 文件结构与职责

- Modify: `skills/x-article-archive/SKILL.md`（整体重写为两档结构；锚点：`## 最高优先级`、`### 2. 抓正文与文中配图`、`## 陷阱清单`）
- Create: `skills/x-content-retrieve/SKILL.md`（多篇观点：ID 发现 → syndication/fxtwitter 批量 → 综合；含搜索收割教训一句话）
- Create: `skills/x-content-retrieve/references/syndication-api-response.md`（字段手册，源自 Hermes 原件并修字段）
- Create: `skills/x-content-retrieve/scripts/fetch-tweets.js`（源自 Hermes 原件并修字段）
- Create: `skills/x-video-download/SKILL.md`（只留 X 段；源自 social-video-download 原件）
- Modify: `GLOSSARY.md`（末尾追加 `## 存档` / `## 汇总` / `## 下载` 三词条）
- Modify: `dsh-plugin/NOTICE.md`（自研技能清单行追加 `x-content-retrieve`、`x-video-download`）
- Modify: `.your-skill-collection.json`（`local` 段追加两条 level 1）
- 守卫归属（2026-12-04 核实）：staged 技能 description 非空的全量守卫在 `dsh-plugin/scripts/build.mjs:101`（`packaging-policy.test.mjs:79` 的断言只覆盖 wb-*）——三技能自然满足，无需改测试。

## 任务清单

### Task 1: archive 重写为两档结构

- 目标：`x-article-archive` 覆盖「单篇留住」，轻量档/完整档共用逐字纪律；配图通道从 jina 换为 fxtwitter media；吸收 x-post-capture 的 draft-js 转写纪律。
- 涉及文件：`skills/x-article-archive/SKILL.md`
- 接口契约：
  - Consumes：Hermes 原件 `~/.hermes/skills/media/x-post-capture/SKILL.md`（draft-js 要点、`[图片]` 占位纪律、长文内嵌图免登录不可得铁律）；今日实测事实（fxtwitter `article.content.blocks` + `entityMap` 为 list；jina 配图提取两次实测不一致、不可依赖）
  - Produces：章节 `## 两档`（轻量档触发词、完整档触发词）、`## 通道`（fxtwitter / syndication / jina 分工表，各带验证日期）、`## 轻量档工作流`、`## 完整档工作流`、`## 陷阱`；后续 Task 6 的残留扫描以其为对象
- 验证范围：文件结构、触发词、红线词扫描

- [ ] Step 1: 写失败检查（红线词 + 结构断言脚本）
- Run:
  ```bash
  cd ~/workspace/skills && F=skills/x-article-archive/SKILL.md && grep -cE '^## 两档|^## 通道|^## 轻量档工作流|^## 完整档工作流' $F || true; grep -nE 'hermes|小舒子|MEDIA:|/home/ubuntu|kanban' $F; echo "redline_exit=$?"
  ```
- Expected: 第一节计数输出 `0`（四节均不存在）；红线词若有命中则后续必须清零（无命中时 `redline_exit=1`）
- [ ] Step 2: 重写 SKILL.md
- Change: 完整替换为以下内容——
  ```markdown
  ---
  name: x-article-archive
  description: >-
    把一篇 X/Twitter 文章、长文或网页留下来。两档：轻量档——把长文全文转成 Markdown、
    提取推文文案；完整档——存档、离线阅读、发手机传阅、长期归档，产出逐字照录的正文 Markdown、
    阅读快照 HTML、内嵌图片的单文件 HTML 与原始 JSON。「保存完整文章」走完整档。
    触发词：转成 Markdown、提取文案、存档、离线、发手机、长期归档、单文件 HTML。
  ---

  # X / Web Article Archive

  一篇内容留住它。两档，纪律相同（正文逐字照录，不改写不摘要），只差产出重量。

  ## 两档

  | 你要的 | 档 | 产出 |
  |---|---|---|
  | 只要文字：转成 Markdown、提取文案、把全文给我 | 轻量档 | 一个 `.md` 文件 |
  | 留住全貌：存档、离线阅读、发手机传阅、长期归档、保存完整文章、单文件 HTML | 完整档 | `article.md` + `snapshot.html` + **archive.html**（单文件内嵌）+ `raw JSON` + `images/` |

  说「转成 Markdown」给轻量档，说「存档」「保存完整文章」给完整档——措辞直接决定档位。
  要下载视频文件 → 用 x-video-download；要看多个作者的观点汇总 → 用 x-content-retrieve。

  ## 通道

  | 通道 | 拿什么 | 实测 |
  |---|---|---|
  | fxtwitter `api.fxtwitter.com/<user>/status/<id>` | 推文全文、长文 `article.content.blocks`、`media`（配图 URL）、views/likes/retweets/replies | 2026-12-04：200，长文返回 144 blocks，`entityMap` 为 list |
  | syndication `cdn.syndication.twimg.com/tweet-result?id=<id>&token=0` | 推文元数据、长文的 `rest_id` / `title` / `cover_media`（只有预览，无全文） | 2026-12-04：200；计数字段为 `favorite_count` / `conversation_count` |
  | r.jina.ai `<URL>` | 网页正文初稿（markdown） | 2026-12-04 两次实测结果不一致（一次 0 图 URL、一次可得主图）：**配图提取不可依赖——配图承重走 fxtwitter media，jina 只当正文初稿** |

  X 长文（Article）的规范 URL 用 `article.rest_id`：`https://x.com/<user>/article/<rest_id>`；`rest_id` 不能直接喂 syndication（返回空），要取**包裹它的那条推文**。

  ## 轻量档工作流

  ### 1. 取全文

  ```bash
  curl -sL 'https://api.fxtwitter.com/<user>/status/<id>' -o post.json
  ```

  普通推文读 `tweet.text`（`is_note_tweet` 为真时 `text` 已是长文全文，不截断——2026-12-04 实测）。长文读 `tweet.article.content`（draft-js：`blocks` + `entityMap`）。推文 URL 从分享链接取 `<user>/status/<id>`；长文 `/i/article/<id>` 直链需换成其分享推文的 status URL。

  ### 2. draft-js → Markdown

  - `entityMap` 可能是 **list**（每项自带 `key`）而不是 dict——先归一化成 `{key: entity}` 再查，直接下标会崩。
  - 链接两层来源：`block.entityRanges` + entityMap 的 `data.url`（按 offset 从后往前替换）；`block.data.urls`（含 `text`/`url`）作兜底。
  - 类型映射：`header-one/two/three` → `##/###/####`；`unordered/ordered-list-item` → 列表项；`blockquote` → `>`；`atomic` → 图片占位；`code-block` 用围栏包住。
  - 图片位置写「[图片]」占位，不静默丢图；完成后告知哪些位置是图、可用完整档补齐。

  ### 3. 核验

  输出的 Markdown 与 `post.json` 的 blocks 数一一对应（每个非 atomic block 至少映射到一行）；文首写来源 URL。

  ## 完整档工作流

  ### 1. 确认输入

  目标 URL；交付场景（本机阅读 / 发手机传阅 / 长期归档）——第 6 步单文件内嵌为完整档标准产出，三场景通用。

  ### 2. 抓正文与配图

  ```bash
  curl -sL "https://api.fxtwitter.com/<user>/status/<id>" -o post.json
  python3 -c "import json;[print(m.get('url')) for m in (json.load(open('post.json'))['tweet'].get('media') or {}).get('all') or []]" > img-urls.txt
  curl -s --max-time 90 "https://r.jina.ai/<URL>" -o /tmp/article-jina.md   # 正文初稿，可选
  ```

  普通网页（非 X）用 jina 拿正文，配图从页面 markdown 里 grep；图是懒加载时 jina 也拿不到，按「[图片]」占位并标注缺口。

  ### 3. 官方元数据（X 专属）

  ```bash
  curl -s -A 'Mozilla/5.0' "https://cdn.syndication.twimg.com/tweet-result?id=${ID}&token=0&lang=en" -o raw-tweet-result.json
  ```

  这份 JSON 原样入档（`article` 实体含 `title`、`cover_media`、`preview_text`、`rest_id`）。普通网页跳过本步。

  ### 4. 下载图片

  `pbs.twimg.com` 是公开 CDN，`?name=large` 取高清原图；按文中出现顺序命名 `fig-1.jpg`，封面 `cover.jpg`，头像放 `assets/avatars/`。下载后用 `file` 核验是有效 JPEG/PNG。

  ### 5. 组装档案产物

  | 文件 | 职责 |
  |---|---|
  | `article.md` | 元数据表 + 正文逐字 + 插图引用 + 配图清单（源 URL + 嵌入位置） |
  | `snapshot.html` | 仿原文排版的阅读版，本地图片，互链各篇，含打印样式 |
  | `archive.html` | 单文件交付版：snapshot.html 图片 base64 内嵌（第 6 步产物），发手机/传阅/长期归档通用 |
  | `raw-tweet-result.json` | 官方 API 原始响应，永不加工 |
  | `images/` | cover + fig-N |

  多篇共置一个根目录，`README.md` 做总索引：关系说明、阅读顺序、完整性声明、抓取通道复现记录。

  ### 6. 单文件内嵌（完整档标准产出）

  对 snapshot.html 做图片 base64 内嵌，产出零外链的真单文件 `archive.html`（约每篇 3MB）——发手机、传阅、长期归档三场景通用（手机预览沙箱不解析相对路径）：

  ```python
  import base64, pathlib, re
  html = pathlib.Path(p); raw = html.read_text(encoding="utf-8")
  def sub(m):
      img = (html.parent / m.group(1)).resolve()
      return 'src="data:image/jpeg;base64,' + base64.b64encode(img.read_bytes()).decode() + '"'
  out = re.sub(r'src="((?:\.\./|images/)[^"]+\.(?:jpg|png))"', sub, raw)
  ```

  替换数量要有断言（每篇 = 封面 + 头像 + 内嵌图数），防静默漏嵌。

  ### 7. 核验

  - 图片引用计数 = 下载图片数；引用路径逐一存在。
  - 无残留「未捕获」字样（补抓闭合后必须清干净）。
  - 批量替换脚本每处 `count==1` 断言，失败即停。

  ## 陷阱

  - 长文内嵌图：fxtwitter `media` 对普通推文有效；长文 `article` 内嵌图在 `media_entities` 里（2026-12-04 实测），若为空则任何免登录通道都拿不到——直接向用户要登录 cookie 或原图，不逐个试镜像。
  - Wayback Machine 对新文章无快照且易 429；urlscan.io 对刚发布的 URL 无记录。
  - `pbs.twimg.com/media/<id>` 不带 `?name=` 给小图；`name=large` 才是高清。
  - 手机端预览沙箱不解析相对路径：发手机必须 base64 内嵌。
  - 字面美元金额在 Markdown 里写 `\$`，否则 `$...$` 被当公式。
  ```
- [ ] Step 3: 跑结构 + 红线检查
- Run: 同 Step 1
- Expected: 第一节计数输出 `4`；红线词无匹配输出且 `redline_exit=1`
- [ ] Step 4: 实测通道命令可跑
- Run:
  ```bash
  TMPJ=$(mktemp) && trap 'rm -f "$TMPJ"' EXIT && curl -sL 'https://api.fxtwitter.com/GeekCatX/status/2049009407951090085' -o "$TMPJ" && python3 -c "import json,sys;t=json.load(open(sys.argv[1]))['tweet'];print(len(t.get('text') or ''), len((t.get('media') or {}).get('all') or []))" "$TMPJ" && rm -f "$TMPJ"
  ```
- Expected: 输出两个数字（text 长度 >0；media 数 ≥1），证明通道节与步骤 2 命令与今日现实一致，且无临时文件残留

### Task 2: 新建 x-content-retrieve 技能正文

- 目标：多篇观点汇总技能，自包含，不引用 archive；修过期字段。
- 涉及文件：`skills/x-content-retrieve/SKILL.md`
- 接口契约：
  - Consumes：Hermes 原件 `~/.hermes/skills/.archive/x-content-retrieval/SKILL.md`（syndication 字段、note_tweet、quoted_tweet、发现 ID、搜索收割教训、Tier 3 兜底）；实测事实（`conversation_count` 取代 `retweet_count`/`reply_count`；fxtwitter 四项互动数）
  - Produces：技能名 `x-content-retrieve`，供 Task 4（NOTICE）、Task 5（库存）按名引用；description 触发面「汇总/总结/监控/批量」
- 验证范围：触发词覆盖碰撞测试中补回的说法；红线词扫描

- [ ] Step 1: 写失败检查
- Run: `test -f ~/workspace/skills/skills/x-content-retrieve/SKILL.md && echo EXISTS || echo MISSING`
- Expected: `MISSING`
- [ ] Step 2: 写 SKILL.md
- Change: 新建，内容——
  ```markdown
  ---
  name: x-content-retrieve
  description: >-
    看一群 X/Twitter 作者的观点：汇总多位博主对某话题的看法、总结推文或线程、
    拉取互动数据（点赞/转发/浏览/回复）、批量读取推文、监控话题持续追踪。
    触发词：汇总观点、总结推文、监控话题、track topic X、summarize these posts、
    fetch this tweet。单篇要留下全文或档案 → 用 x-article-archive。
  ---

  # X Content Retrieve

  多篇 → 一个结论。拿一批推文的数据（文本、作者、互动数、引用链），综合出观点；监控任务按固定循环追加。

  单篇留住（转 Markdown 或完整档案）→ 用 x-article-archive。

  ## 通道（2026-12-04 实测）

  | 通道 | 拿什么 | 用法 |
  |---|---|---|
  | syndication `cdn.syndication.twimg.com/tweet-result?id=<id>&token=0&lang=<zh\|en>` | 文本、作者、`favorite_count` / `conversation_count`、`quoted_tweet`、`article` 预览 | 批量首选：无 key、无激进限流；`token=0` 即可 |
  | fxtwitter `api.fxtwitter.com/<user>/status/<id>` | 同上 + `views` / `retweets` / `replies` / `bookmarks` 四项齐 | 需要完整互动数时；需知 user 名（syndication 响应里有 `user.screen_name`） |

  字段要点：
  - `text` 对长推文截断，全文在 `note_tweet.text`——永远读 `note_tweet.text || text`。
  - `quoted_tweet` 与推文同构，一次请求拿到被引用推文的作者、文本、id、互动数——**追链而不是再搜**。
  - 长文 `.article` 只有 `title` / `preview_text` / `rest_id`；规范 URL 用 `article.rest_id`，但它不能直接喂 syndication，要取包裹它的推文。

  响应注解与边界情况见 [references/syndication-api-response.md](references/syndication-api-response.md)。

  ## 发现推文 ID

  1. 用户直接给 URL / ID：正则提取 `<status|article>/<digits>`。
  2. 一次搜索收割：`html.duckduckgo.com/html/?q=<query>+site:x.com`。**首次成功即意外之财，立刻提取全部 ID**——DDG 结果链接编码在 `uddg=` 参数里，用 Python `urllib.parse.unquote()` 解析，裸 grep 常零命中。密集请求常回 `202` 挑战页（2026-12-04 仍如此）；间隔 3–8s 变换 UA 约半数可通。宿主有原生搜索工具时优先用它。
  3. 引用链回溯：带 `quoted_tweet` 的推文免费给出被引用者全文 + ID。
  4. 全部被封时的兜底：HN Algolia API（`hn.algolia.com/api/v1/search`）、一线工程博客——若用户真实目标是「理解话题」，交付综合的一手长文胜过编造推文证据。

  ## 批量抓取

  ```bash
  node scripts/fetch-tweets.js <id1> <id2> ...      # 或 stdin 每行一个 ID
  ```

  输出每推文一记录：handle、name、url、date、favorites、replies、text、引用推文、article 标题。失效 ID 输出 `### FAIL`，不当成功计。

  ## 监控循环（持续追踪）

  harvest → 与已见 ID 清单去重（热门话题头部推文会连续数周霸榜）→ 批量抓取 → 分析 → 追加到报告（轮次号递增）。已见 ID 清单与报告是任务状态，放任务目录。

  ## 陷阱

  - 已删 / 受保护推文返回空或非 JSON，妥善处理，不当成功。
  - 线程不自动展开：一个 ID 一条推文，读全线程要逐个 status ID。
  - 搜索「挂了」是限流而非永久——先试一次再下结论，只是别依赖快速重复。
  - fxtwitter 需知 user 名；只有裸 ID 时先走 syndication 取 `user.screen_name`。
  ```
- [ ] Step 3: 触发词覆盖检查
- Run:
  ```bash
  cd ~/workspace/skills && F=skills/x-content-retrieve/SKILL.md && for w in 汇总 总结推文 监控 批量 "fetch this tweet"; do grep -q "$w" $F && echo "✓ $w" || echo "✗ $w"; done
  ```
- Expected: 五行全 `✓`

### Task 3: retrieve 的 reference 与脚本（修字段）

- 目标：迁入字段手册与批量脚本，修掉已不存在的 `retweet_count` / `reply_count`，用今日样例验证。
- 涉及文件：`skills/x-content-retrieve/references/syndication-api-response.md`、`skills/x-content-retrieve/scripts/fetch-tweets.js`
- 接口契约：
  - Consumes：Hermes 原件 `.archive/x-content-retrieval/references/syndication-api-response.md` 与 `scripts/fetch-tweets.js`
  - Produces：`fetch-tweets.js` 输出字段 `replies=`（源自 `conversation_count`），供 Task 2 正文「批量抓取」节的字段描述对齐
- 验证范围：红线词；脚本用实测样例跑通

- [ ] Step 1: 迁入并修 reference
- Change: 复制 Hermes 原件 `syndication-api-response.md` → 新路径并转为 LF 行尾（清除 `\r`）；文件内三处改动：①L16–17 的 `"retweet_count": 0, "reply_count": 0` 替换为 `"conversation_count": 39,   // replies；retweet_count / reply_count 字段已不存在（2026-12-04 实测）`；②L25 的「sometimes nested under `legacy.*`」句改为「2026-12-04 响应中已不含 `legacy` 字段，读顶层字段即可」；③L88 的「Verified working example (2026-06)」标题改为 `(2026-12-04 复验：favorite_count=1616, conversation_count=39)`，正文点赞数同步
- [ ] Step 2: 迁入并修脚本
- Change: 复制 Hermes 原件 `fetch-tweets.js` → 新路径并转为 LF 行尾（清除 `\r`）；四处改动：①L10–11 头注释里的 `retweets` 同步改为 `replies(conversation_count)`；②L31 `var rt = p.retweet_count || (p.legacy && p.legacy.retweet_count) || 0;` 替换为 `var rp = p.conversation_count || (p.legacy && p.legacy.conversation_count) || 0;`；③L38 的 `'fav=' + fav + ' rt=' + rt` 替换为 `'fav=' + fav + ' replies=' + rp`；④L40 `lines.push('TEXT: ' + txt(p.text));` 替换为 `lines.push('TEXT: ' + txt((p.note_tweet && p.note_tweet.text) || p.text));`（与 Task 2 正文「永远读 `note_tweet.text || text`」对齐）
- [ ] Step 3: 脚本实测与行尾检查
- Run:
  ```bash
  cd ~/workspace/skills/skills/x-content-retrieve && node scripts/fetch-tweets.js 2049009407951090085 | head -2 && file references/syndication-api-response.md scripts/fetch-tweets.js
  ```
- Expected: 前两行含 `fav=`（数字）与 `replies=`（数字），不含 `rt=`（2026-12-04 快照值为 `fav=1616` / `replies=39`，数值随时间漂移，不判失败）；`file` 输出均不含 `CRLF`
- [ ] Step 4: 红线扫描
- Run: `grep -rnE 'hermes|小舒子|MEDIA:|/home/ubuntu|主人' ~/workspace/skills/skills/x-content-retrieve/; echo "redline_exit=$?"`
- Expected: 无匹配输出且 `redline_exit=1`

### Task 4: 新建 x-video-download

- 目标：只保留 X 视频下载段；抖音段与宿主专属表述剥离。
- 涉及文件：`skills/x-video-download/SKILL.md`
- 接口契约：
  - Consumes：Hermes 原件 `~/.hermes/skills/media/social-video-download/SKILL.md`（磁盘预检、`-F` 选档、`http-*` vs `hls-*`、音频轨偏好、长视频后台解码）；`.archive/x-content-retrieval/references/x-video-download.md`（PEP 668 独立二进制、`≈FILESIZE` 虚高、media ID ≠ 推文 ID）
  - Produces：技能名 `x-video-download`，供 Task 5、Task 6 引用
- 验证范围：零抖音、零「宿主的…」表述、红线词

- [ ] Step 1: 写失败检查
- Run: `test -f ~/workspace/skills/skills/x-video-download/SKILL.md && echo EXISTS || echo MISSING`
- Expected: `MISSING`
- [ ] Step 2: 写 SKILL.md
- Change: 新建，内容——
  ```markdown
  ---
  name: x-video-download
  description: >-
    下载 X/Twitter 推文的视频或音频到本地：yt-dlp 选档、验证、长视频后台下载。
    触发词：下载推文视频、下载这个视频、yt-dlp、download video。要留下正文或档案 →
    用 x-article-archive。
  ---

  # X Video Download

  要留下档案/文本 → 用 x-article-archive。

  本文格式 ID（`http-*` / `hls-*` / `hls-audio-128000-Audio`）、PEP 668、X CDN 与 guest token 行为均为 **2026-12-04 实测**；yt-dlp 与 X 会变，跑 `-F` 以当日输出为准。

  ## 流程

  1. **磁盘预检先于一切**：`df -h "$HOME"` + `yt-dlp -F <url>` 列出全部格式与预估体积再定档位。X 长视频的 1080p 档可达十几 GB。
  2. **yt-dlp 就位**（pip 被 PEP 668 挡，用独立二进制）：
     `curl -sL -o ~/tmp/yt-dlp https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp && chmod +x ~/tmp/yt-dlp`；自更新 `~/tmp/yt-dlp -U`。
  3. **格式选择**：`http-*` 是整档 https 下载（音视频合一，优先选最高的）；`hls-*` 是 m3u8 分段（仅视频，需并 `hls-audio-*` 合并）：
     `yt-dlp --no-playlist -f 'hls-<最高可用画质>+hls-audio-128000-Audio' --merge-output-format mp4 -o '<作者>-<推文ID>.mp4' <url>`
  4. **后台下载**：跨境到 X CDN 的多 GB 下载耗时 20 分钟以上，前台必超时——用宿主的后台任务通道（如 `run_in_background` / `nohup`）。下载目录 `~/tmp/<主题>/`。
  5. **验证**：`ffprobe` 查时长/分辨率/音轨码率（应与所选格式一致）；全片 `ffmpeg -v error -f null -` 解码校验按需，>1h 的只能后台跑。
  6. 清理同目录旧残留（`.part`、旧日期的孤立 mp4）。

  ## 偏好约定

  音频轨必须完整/原始质量：压缩或降档时永远选最高音频流（X 上即 `hls-audio-128000-Audio`），视频可降画质但音频不动。

  ## 陷阱

  - `-F` 的 `≈FILESIZE` 是码率标签不是实际体积——标 1.76GiB 的档实下可能只有 281MB，别因体积拒下。
  - 内部 media ID 可能与推文 ID 不同：用 yt-dlp 解析后打印的 resolved ID 命名/对账。
  - X 的 guest token 偶发限流，`-F` 或下载报 429/403 时重试一次，仍败再报，不换野路子源。
  - 下载目录里此前会话的半成品（无扩展名或 `.part`）勿当本次成果，验证后清掉。
  ```
- [ ] Step 3: 检查
- Run:
  ```bash
  cd ~/workspace/skills && F=skills/x-video-download/SKILL.md && grep -cE '抖音|douyin|宿主的浏览器|宿主的文件投递|hermes|小舒子|MEDIA:' $F; grep -c 'x-article-archive' $F
  ```
- Expected: 第一个计数 `0`；第二个计数 `≥1`（边界指针在）

### Task 5: 登记三处（术语表 / NOTICE / 库存）

- 目标：GLOSSARY 三词条；NOTICE 自研清单行追加两名；库存 local 段追加两条。
- 涉及文件：`GLOSSARY.md`（末尾追加）、`dsh-plugin/NOTICE.md`（L33 自研技能清单行）、`.your-skill-collection.json`（`local` 段，L42 `x-article-archive` 行之后）
- 接口契约：
  - Consumes：Task 2 / Task 4 的技能名
  - Produces：零漂移守卫（Task 6）依赖库存条目与 `skills/` 目录一一对应
- 验证范围：三文件 diff 仅含预期行

- [ ] Step 1: GLOSSARY 追加
- Change: 在 `## as-is 打包` 条目之后追加——
  ```markdown

  ## 存档 (archive)

  单篇内容留下来：产出以那篇内容为单位的成品。两档——轻量档只要 Markdown 文本，完整档为离线档案全家（正文 Markdown、阅读快照 HTML、单文件内嵌 HTML、原始 JSON、本地图片）。_Avoid_：单词「保存」「抓取」作触发词（含义漂移，无法区分档位；复合短语如「保存完整文章」属路由提示，不在此列）；把多篇汇总叫存档。

  ## 汇总 (retrieve)

  多篇内容看观点：拿一批推文的数据（文本、作者、互动数、引用链）综合出一个结论，或按固定循环持续追踪。边界是**多篇**，不是「读取」这个动作——读取是存档也要经过的管线阶段，不是用户诉求。_Avoid_：把单篇转写叫汇总。

  ## 下载 (download)

  媒体文件落地：把视频/音频保存成本地文件，经选档与完整性验证。与存档的分界是产出物——要「档案/文本」走存档，要「可播放的文件」走下载。
  ```
- [ ] Step 2: NOTICE 追加
- Change: 两处同步更新——①L3 总数与分类计数由「**34 个** agent skill（20 个上游第三方 + 14 个本地自研；20 个模型可自动触发 + 14 个仅斜杠调用）」改为「**36 个** agent skill（20 个上游第三方 + 16 个本地自研；22 个模型可自动触发 + 14 个仅斜杠调用）」；②L33 清单里 `x-article-archive、writing-plans` 改为 `x-article-archive、x-content-retrieve、x-video-download、writing-plans`
- [ ] Step 3: 库存追加
- Change: `local` 段 `"x-article-archive":         { "level": 1 }` 行之后追加 `"x-content-retrieve":        { "level": 1 },` 与 `"x-video-download":          { "level": 1 }`（对齐既有缩进风格，前一行末尾补逗号）
- [ ] Step 4: 核对
- Run: `cd ~/workspace/skills && git diff --stat GLOSSARY.md dsh-plugin/NOTICE.md .your-skill-collection.json && grep -c '^## ' GLOSSARY.md`
- Expected: stat 三文件；GLOSSARY 二级标题数 = **16**（2026-12-04 干净态实测基数 13 + 新增 3）

### Task 6: 全局红线扫描 + 门禁

- 目标：三技能公开仓脱敏终审；build/test 全绿。
- 涉及文件：只读检查
- 接口契约：
  - Consumes：Task 1–5 全部产物
  - Produces：工作树就绪态，供主人审 diff
- 验证范围：红线词、description 非空、staged 计数、测试计数

- [ ] Step 1: 红线扫描
- Run:
  ```bash
  cd ~/workspace/skills && grep -rniE 'hermes|小舒子|MEDIA:|/home/ubuntu|Administrator|主人|kanban|curator' skills/x-article-archive skills/x-content-retrieve skills/x-video-download; echo "redline_exit=$?"
  ```
- Expected: 无匹配输出且 `redline_exit=1`
- [ ] Step 2: 私人元数据扫描
- Run: `grep -rniE 'feishu|lark|飞书|iasi|Beijing|UTC\+8|北京时间|核心作者' ~/workspace/skills/skills/x-content-retrieve/; echo "redline_exit=$?"`
- Expected: 无匹配输出且 `redline_exit=1`
- [ ] Step 3: build
- Run:
  ```bash
  cd ~/workspace/skills/dsh-plugin && export npm_config_cache=~/workspace/.dsh-research/npm-cache && set -o pipefail && npm run build 2>&1 | grep -E 'staged|excluded'
  ```
- Expected: `31 skills staged`（2026-12-04 干净态 HEAD 实测基线 29 + x-content-retrieve + x-video-download；archive 既有不计）；excluded 行仅 wb-* 五项
- [ ] Step 4: test
- Run: `cd ~/workspace/skills/dsh-plugin && set -o pipefail && npm test 2>&1 | grep -E '^ℹ (tests|pass|fail)'`
- Expected: `tests 27 / pass 27 / fail 0`
- [ ] Step 5: 工作树清单
- Run: `git -C ~/workspace/skills status --short`
- Expected: 恰好 7 行：`M GLOSSARY.md`、`M dsh-plugin/NOTICE.md`、`M .your-skill-collection.json`、`M skills/x-article-archive/SKILL.md`、`?? skills/x-content-retrieve/`、`?? skills/x-video-download/`、`?? docs/plans/2026-12-04-x-content-skills-intake-implementation-plan.md`（计划文件自身未追踪，2026-12-04 实测在场；其 commit 归属由主人发版时定——先例 docs/plans/ 历史计划已入库）

## 执行纪律

- 开始实现前先批判性复查整份计划；发现缺项、矛盾、命名不一致或验证命令无效，先修计划。
- 按任务顺序执行（Task 3 依赖 Task 2 的目录，Task 5 依赖 Task 2/4 的技能名，Task 6 依赖全部）；不无声跳步、不合并步。
- 每任务完成即跑其验证；失败即停。
- Task 4 Step 2 的 SKILL.md 内容块里出现「宿主的后台任务通道」之类表述是**允许**的（已泛化、非 Hermes 专属）；红线扫描以 Task 6 Step 1 列出的词为准。
- 遇阻、重复失败或计划与仓库现实不符，立即停下说明，不猜。
- **不 commit、不 push、不发版**；本计划终点是工作树就绪，发版时机由主人另定。
- 所有 `cd` 仅作用于单条命令；写文件的 python heredoc 不在本计划使用（全部走 write/edit 工具）。

## 最终验证

- Run（Linux/bash，与仓库惯例一致）:
  ```bash
  cd ~/workspace/skills && grep -rniE 'hermes|小舒子|MEDIA:|/home/ubuntu|Administrator|主人|kanban|curator' skills/x-article-archive skills/x-content-retrieve skills/x-video-download; echo "redline_exit=$?"
  cd dsh-plugin && export npm_config_cache=~/workspace/.dsh-research/npm-cache && set -o pipefail && npm run build 2>&1 | grep -E 'staged|excluded' && npm test 2>&1 | grep -E '^ℹ (tests|pass|fail)'
  git -C ~/workspace/skills status --short
  ```
- Expected: 红线扫描无命中（`redline_exit=1`）；`31 skills staged`；`tests 27 / pass 27 / fail 0`；工作树恰好 7 行（含计划文件自身，同 Task 6 Step 5 清单）
- 附加人工验收：三技能 description 互不含对方的触发词（archive 无「汇总/监控」，retrieve 无「存档/转成 Markdown」，download 无「存档/提取文案」）

## 审阅 Checkpoint

- 计划正文到此结束。审阅通过前不进入实现。
- 默认执行方：普通编码 agent 或人工执行者，在 `~/workspace/skills` 工作树内按 Task 1→6 顺序执行。
