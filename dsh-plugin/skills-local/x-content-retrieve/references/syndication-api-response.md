# Syndication API — Annotated Response Shapes

Endpoint: `GET https://cdn.syndication.twimg.com/tweet-result?id=<STATUS_ID>&token=0&lang=zh`
No auth. Fetch via `curl`. Returns one JSON object per tweet.

## 1. Regular tweet (top-level fields that matter)

```jsonc
{
  "__typename": "Tweet",
  "id_str": "2049009407951090085",
  "text": "上周发的这个提示词，有个哥们直接拿它小红书起号了... https://t.co/SbqX5uedVm",
  "lang": "zh",
  "created_at": "2026-04-28T06:14:46.000Z",      // ISO 8601, UTC
  "favorite_count": 1616,                          // likes
  "conversation_count": 39,   // replies；retweet_count / reply_count 字段已不存在（2026-12-04 实测）
  "user": { "screen_name": "GeekCatX", "name": "知识猫图解", ... },
  "entities": { ... },                             // expanded urls, hashtags, media
  "edit_control": { ... },
  "isEdited": false
}
```
Notes:
- 2026-12-04 响应中已不含 `legacy` 字段，读顶层字段即可。
- `text` keeps `t.co` short links; resolve via `entities.urls[].expanded_url` if you need the real destination.
- **Long tweets (>280 chars):** `text` is TRUNCATED. The full text lives in `note_tweet.text` when `note_tweet` is present. Shape: `{"id":"NoteTweetResults:...","text":"<full untruncated text>"}`. Always read `note_tweet.text || text`. If `note_tweet` is absent, `text` is already complete. Observed on many Chinese-language 小红书/AI tweets where authors write multi-paragraph posts.

## 2. Quote-tweet — `.quoted_tweet` is a full tweet object

```jsonc
{
  "user": { "screen_name": "iamtonyzhu", "name": "Tony出海" },
  "text": "这篇长文写得不错，\n\n不要光收藏，立即行动",
  "favorite_count": 5,
  "quoted_tweet": {
    "user": { "screen_name": "yanliudreamer", "name": "Dreamer妍妍" },
    "text": "https://t.co/qOjWHAo03w",
    "favorite_count": 1145,                        // the QUOTED tweet's engagement
    "id_str": "2063422060123320432",
    "article": { ... }                             // present here because the quote is an Article
  }
}
```
Key: `quoted_tweet` has the SAME shape as a tweet, so you get the referenced post's author,
text, id, AND engagement in a single request. Use this to follow quote-tweet chains without
extra calls — but note the quoted tweet's OWN `id_str` is the tweet that wraps the article,
while the article has a separate `rest_id` (see below).

## 3. X Article — `.article` object

```jsonc
{
  "user": { "screen_name": "yanliudreamer", "name": "Dreamer妍妍" },
  "text": "https://t.co/qOjWHAo03w",               // tweet body often just a link
  "favorite_count": 1145,
  "article": {
    "title": "小红书起号(上)：从0-20万粉，有关流量，账号定位，涨粉，选题",
    "preview_text": "Hello X的朋友们...被问到最多的问题，是【xhs到底如何起号】",
    "rest_id": "2063359322403622912",              // <-- the ARTICLE's id (different from tweet id_str)
    "cover_media": { "media_info": { "original_img_url": "https://pbs.twimg.com/..." } },
    "id": "QXJ0aWNsZUVudGl0eToyMDY..."            // internal graphql id, ignore
  }
}
```
- Canonical article URL uses `article.rest_id`, NOT the tweet's `id_str`:
  `https://x.com/<screen_name>/article/<article.rest_id>`
- `preview_text` is a short excerpt; the full article body is NOT in the syndication response
  (you'd need the web page). Title + preview is usually enough for a digest entry.
- **CRITICAL: `article.rest_id` CANNOT be fetched directly via the syndication API.**
  `curl "...?id=<article.rest_id>"` returns empty/non-JSON. To get article metadata (title,
  preview_text, rest_id), you must fetch the WRAPPING TWEET — the tweet whose `.article` field
  contains the article. That tweet's `id_str` ≠ the `article.rest_id`. In a chain chase, when
  you encounter a `quoted_tweet` with an embedded `.article`, use the `quoted_tweet.id_str`
  (the tweet that publishes the article) to fetch — NOT `article.rest_id`. The article data
  (title, preview_text, rest_id) is embedded in that tweet's `.article` field.

## Edge cases

| Situation | Response |
|---|---|
| Deleted / removed tweet | empty body or non-JSON → `JSON.parse` throws; treat as FAIL |
| Protected (private) account | typically empty/non-JSON |
| Non-existent ID | empty/non-JSON |
| Valid but no engagement data | counts default to 0 (defensive `|| 0`) |
| Rate limiting | rare in practice; if it happens, the body is still JSON with an error shape — check `code` |

## Verified working example (2026-12-04 复验：favorite_count=1616, conversation_count=39)

Fetching `id=2049009407951090085` returns `@GeekCatX` (知识猫图解), text about a 小红书 AI 图文
提示词 that got someone to 1k followers in <2 days, `favorite_count=1616`, `conversation_count=39`. The endpoint has been
stable across many IDs fetched in a single session with no auth and no throttling — unlike the
official v2 API or web-search engines.
