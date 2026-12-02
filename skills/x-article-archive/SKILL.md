---
name: x-article-archive
description: 把 X/Twitter 文章、推文长文或网页文章存成原汁原味的离线档案——正文逐字照录、配图与元数据全部本地化、Markdown + 单文件 HTML 快照 + 原始 JSON 三层存档。用户给出文章链接要求保存、存档、离线阅读，或要把快照拿到手机查看、传阅时使用。
---

# X / Web Article Archive

你做网页内容的原汁原味离线存档。目标：正文逐字、配图齐全、元数据可信、单文件可携。读这份存档的人应该在任何年后、离线状态下，仍获得与线上几乎一致的阅读体验。

## 最高优先级

1. **逐字照录**。正文不改写、不摘要、不翻译；仅允许把原文自带的章节标题提升为 Markdown 标题，字句零改动。
2. **完整性声明**。抓不到的内容在存档中如实标注缺口（位置 + 原因 + 补齐方法）；日后补抓成功必须回写闭合缺口标注，不留过时的「未捕获」字样。
3. **图片本地化**。存档中的图一律是已下载的本地文件。
4. **单文件可携**。交付给手机、传阅、长期归档场景的 HTML 必须把图片 base64 内嵌进单文件。

## 工作流

### 1. 确认输入

- 目标 URL（`x.com/<user>/status/<id>` 或普通网页 URL）。
- 保存形态偏好：默认三层全做（Markdown + HTML 快照 + 原始 JSON）。
- 交付场景：本机阅读即可，还是要发手机/传阅（决定是否走第 6 步内嵌）。

### 2. 抓正文与文中配图（一步完成）

用 r.jina.ai 渲染代理：免费无 key、执行 JS、能过 X 登录墙，markdown 输出自带全部内嵌图 URL。纪律是**落盘再过滤**：先写进 /tmp 文件，本地 grep 取所需，摘要类抓取通道只配拿正文初稿：

```bash
curl -s --max-time 90 "https://r.jina.ai/<URL>" -o /tmp/article-jina.md
# 提取文中配图 URL（保出现顺序、去重）
grep -oE 'https://pbs\.twimg\.com/media/[^) "]+\.(jpg|png|webp)[^) "]*' /tmp/article-jina.md | awk '!seen[$0]++'
# 提图在正文中的位置：按行号看前后文
grep -n 'pbs.twimg.com/media' /tmp/article-jina.md
```

X 长文（X Articles）要用 **status 分享页 URL** 交给代理；`/i/article/<id>` 直链有登录墙。分享推文本身就是长文的卡片，正文会随页面渲染出来。

### 3. 官方元数据（X 专属）

syndication API 的 `tweet-result` 端点给出标题、封面、作者、互动数与 article 实体，无需登录。token 是公开算法 `((Number(id)/1e15)*2**27).toString(36)`：

```bash
token=$(python3 -c "
n = int(float(int('$ID')) / 1e15 * 2**27)
d = '0123456789abcdefghijklmnopqrstuvwxyz'
s = ''
while n: s = d[n % 36] + s; n //= 36
print(s or '0')")
curl -s "https://cdn.syndication.twimg.com/tweet-result?id=${ID}&token=${token}&lang=en" -o raw-tweet-result.json
```

这份 JSON 原样入档——它是最原汁原味的一层（article 实体含 `title`、`cover_media`、`preview_text`、`rest_id`）。普通网页跳过本步，元数据从页面 header 提取。

### 4. 下载图片

`pbs.twimg.com` 是公开 CDN，无需登录，`?name=large` 取高清原图；按文中出现顺序命名 `fig-1.jpg` 起步，封面命名 `cover.jpg`，作者头像放共享 `assets/avatars/`。下载后用 `file` 核验是有效 JPEG/PNG 而非错误页。

### 5. 组装三层存档

每篇文章一个目录：

| 文件 | 职责 |
|---|---|
| `article.md` | 精读主档：元数据表（官方标题/作者/时间/互动数/Article ID）+ 正文逐字 + 文中插图（`![...](images/fig-N.jpg)`）+ 配图清单（每张源 URL + 嵌入位置） |
| `snapshot.html` | 阅读快照：仿原文排版的阅读版，本地图片，互链各篇，含打印样式 |
| `raw-tweet-result.json` | 官方 API 原始响应，永不加工 |
| `images/` | cover + fig-N |

多篇相关文章共置一个根目录，`README.md` 做总索引：关系说明、阅读顺序建议、完整性声明汇总、抓取通道复现记录。

### 6. 单文件内嵌（发手机/传阅时）

把 snapshot.html 里所有本地图片引用替换为 base64 data URI，做成零外链的真单文件（约每篇 3MB）：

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

- 每个档案的图片引用计数 = 下载图片数；引用路径逐一存在。
- 无残留占位框/「未捕获」字样（已被补抓闭合的必须清干净）。
- 修改多个文件用锚点唯一性断言的批量脚本（每处替换 `count==1`），失败即停，不做静默部分修改。

## 陷阱清单

- Wayback Machine 对新文章无快照且 API 易 429；urlscan.io 对刚发布的 URL 无扫描记录——别在这两处耗轮次。
- Firecrawl 类云抓取的 markdown 提取**不吐文中内嵌图 URL**（图是懒加载），只适合拿正文初稿。
- 摘要类页面读取工具对「只要图片 URL」类提问无法聚焦，会回吐全文——一律 curl 落盘 + grep。
- `pbs.twimg.com/media/<id>` 不带 `?name=` 时给的是小图；`name=large` 才是高清档。
- 手机端网页预览沙箱不解析相对路径：单文件交付必须 base64 内嵌（第 6 步）。
