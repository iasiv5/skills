---
name: x-article-archive
description: >-
  把一篇 X/Twitter 文章、长文、推文或网页留下来。统一产出单个自包含 HTML 文件
  （正文逐字照录，图片全部 base64 内嵌，零相对路径依赖），平铺落盘到 x-archive/，
  命名为 YYYYMMDD-《标题》作者（@handle）.html。
  触发词：存档、保存文章、保存完整文章、离线阅读、发手机、长期归档、单文件 HTML、提取文案、转成 HTML。
---

# X / Web Article Archive

一篇内容留住它。纪律固定：**正文逐字照录，不改写不摘要**；产出统一为**单个内嵌全部资源的自包含 HTML 文件**（零外链图片、零相对路径依赖，本机阅读 / 发手机传阅 / 长期归档通用）。

> 仅当用户明确要求「只要纯文本 / 只要 Markdown」时，才额外输出 `.md`；默认一律只落盘单个 HTML 文件。
> 要下载视频文件 → 用 `x-video-download`；要看多个作者的观点汇总 → 用 `x-content-retrieve`。

## 落盘与命名规范

- **目录**：平铺存放在 `x-archive/` 下，**不建子目录**。
- **文件名**：`<YYYYMMDD>-《<标题>》<作者>（@<handle>）.html`（后缀 `.html` / `.HTML` 均可）。
  - 日期取档案建立日期（`YYYYMMDD`）。
  - 标题中含 `/` 等文件系统非法字符时，替换为全角字符（如 `24/7` → `24／7`）。
  - 示例：`20261208-《给 AI 配了 5 个员工，4 个闲得蛋疼：换到 Orca，我只留 2 个》水哥说话（@Ytsfred_Builds）.html`。
- **只留成品**：抓取用的 JSON、下载的图片、中间 HTML 全部放临时目录（或在生成最终单文件后立即删除），`x-archive/` 中**只保留这一个最终 HTML 文件**。

## 通道

| 通道 | 拿什么 | 实测 |
|---|---|---|
| fxtwitter `api.fxtwitter.com/<user>/status/<id>` | 推文全文、长文 `article.content.blocks`、`media` / `media_entities`（配图 URL）、views/likes/retweets/replies | 2026-12-04：200，长文返回 144 blocks，`entityMap` 为 list |
| syndication `cdn.syndication.twimg.com/tweet-result?id=<id>&token=0` | 推文元数据、长文的 `rest_id` / `title` / `cover_media`（只有预览，无全文） | 2026-12-04：200；计数字段为 `favorite_count` / `conversation_count` |
| r.jina.ai `<URL>` | 普通网页正文初稿（markdown） | 2026-12-04 两次实测结果不一致：**配图提取不可依赖——X 配图承重走 fxtwitter，jina 只当普通网页正文初稿** |

X 长文（Article）的规范 URL 用 `article.rest_id`：`https://x.com/<user>/article/<rest_id>`；`rest_id` 不能直接喂 syndication（返回空），要取**包裹它的那条推文**。

## 工作流

### 1. 抓正文与元数据（放入临时目录）

在临时工作目录（如 `~/workspace/.dsh-research/tmp-x-archive-<slug>/`）中抓取：

```bash
curl -sL "https://api.fxtwitter.com/<user>/status/<id>" -o post.json
curl -s -A 'Mozilla/5.0' "https://cdn.syndication.twimg.com/tweet-result?id=${ID}&token=0&lang=en" -o raw-tweet-result.json
```

- 普通推文读 `tweet.text`（`is_note_tweet` 为真时 `text` 已是长文全文，不截断）。
- X 长文读 `tweet.article.content`（draft-js：`blocks` + `entityMap`）。长文 `/i/article/<id>` 直链需换成其分享推文的 status URL。
- 普通网页（非 X）用 `curl -s --max-time 90 "https://r.jina.ai/<URL>"` 取正文初稿，配图从 markdown 里提取；懒加载图拿不到时按 `[图片]` 占位并注明缺口。

### 2. draft-js 解析要点（X 长文）

- `entityMap` 可能是 **list**（每项自带 `key`）而不是 dict——先归一化成 `{key: entity}` 再查，直接下标会崩。
- 链接两层来源：`block.entityRanges` + `entityMap` 的 `data.url`（按 offset 从后往前替换）；`block.data.urls`（含 `text`/`url`）作兜底。
- 类型映射：`header-one/two/three` → `<h2>/<h3>/<h4>`；`unordered/ordered-list-item` → `<ul>/<ol>`；`blockquote` → `<blockquote>`；`atomic` → 图片 / 嵌入推文 / 分隔线 / 代码块；`code-block` → `<pre><code>`。

### 3. 下载配图（到临时目录）

- X 配图在普通推文的 `tweet.media.all` 或长文的 `tweet.article.media_entities`（封面在 `cover_media`）。
- `pbs.twimg.com` 是公开 CDN，`?name=large`（或 `?name=orig`）取高清原图；下载后用 `file` 核验是有效 JPEG/PNG/WebP。

### 4. 生成自包含单文件 HTML

- 排版：干净可读、含打印样式、暗色/亮色自适应；文首写清标题、作者（含 `@handle`）、发布时间、来源链接与抓取时点；**不要**放指向本地 `article.md` 等外部文件的死链。
- 内嵌全部图片为 `data:image/<mime>;base64,...`（封面 + 头像 + 正文配图，按实际文件类型写 `image/jpeg` / `image/png` / `image/webp`）：

```python
import base64, mimetypes, pathlib, re

html = pathlib.Path(p)
raw = html.read_text(encoding="utf-8")

def sub(m):
    img = (html.parent / m.group(1)).resolve()
    mime = mimetypes.guess_type(img.name)[0] or "image/jpeg"
    return f'src="data:{mime};base64,' + base64.b64encode(img.read_bytes()).decode() + '"'

out, count = re.subn(r'src="((?:\.\./|images/|avatars/)[^"]+\.(?:jpg|jpeg|png|webp))"', sub, raw)
assert count == EXPECTED_IMG_COUNT, f"expected {EXPECTED_IMG_COUNT}, got {count}"
```

- 将最终文件写入 `x-archive/<YYYYMMDD>-《<标题>》<作者>（@<handle>）.html`。

### 5. 核验与清理

- 确认正文 block 完整映射，无截断、无残留「未捕获」字样（若有无法抓取的懒加载/登录态媒体，在文首或对应处明确说明）。
- 确认最终 HTML 中**零相对路径资源引用**（`src`/`href` 除 `data:`、`#`、`http(s)://` 外为 0），且 `data:image/` 数量等于下载图片数。
- 删除临时抓取目录，确保 `x-archive/` 下只新增了这一个自包含 HTML 文件。

## 陷阱

- 长文内嵌图：fxtwitter `media` 对普通推文有效；长文 `article` 内嵌图在 `media_entities` 里（2026-12-04 实测），若为空则任何免登录通道都拿不到——直接向用户要登录 cookie 或原图，不逐个试镜像。
- Wayback Machine 对新文章无快照且易 429；urlscan.io 对刚发布的 URL 无记录。
- `pbs.twimg.com/media/<id>` 不带 `?name=` 给小图；`name=large` 才是高清。
- 手机端预览沙箱不解析相对路径：必须全部 base64 内嵌。
- 文件名里的 `/`（如 `24/7`）会被当成路径分隔符，务必替换为全角 `／`。
