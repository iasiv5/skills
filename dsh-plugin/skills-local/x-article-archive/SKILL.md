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
