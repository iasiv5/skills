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
