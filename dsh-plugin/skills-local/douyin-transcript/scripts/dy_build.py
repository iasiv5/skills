"""把 ASR 结果 + 作品元信息组装成 Markdown 逐字稿。

用法：python dy_build.py <work_dir> [--out FILE]
读取 work_dir（后四项可缺省）：
  asr.json           dy asr 的逐段结果（时间戳基准）
  aweme_detail.json  作品元信息；本地媒体转写时没有
  corrections.json   [["原文片段", "校正为"], ...]，按段做字面替换，命中数写入文末
  uncertain.json     [{"time": 秒, "text": "采用文本", "alt": "另一模型读法", "note": "说明"}, ...]
  overrides.json     {"drop": [整段略去的原文], "nosep": [以这些原文开头的段与前段直接拼接],
                      "label": "识别引擎说明", "title": "无元信息时的标题"}
退出码：0 成功；1 有校正未命中（原文写错了，先修再重建）。
"""
import datetime
import json
import os
import re
import sys

_pos = [x for x in sys.argv[1:] if not x.startswith("--")]
WORK = _pos[0] if _pos else "."
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(WORK, "article.md")


def load(name, default):
    """读 work_dir 下的 JSON；文件不存在返回 default。"""
    try:
        with open(os.path.join(WORK, name), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


asr = load("asr.json", None)
if asr is None:
    sys.exit("缺 asr.json：先跑 dy asr")
segs = asr["segments"]
a = load("aweme_detail.json", None)
CORR = load("corrections.json", [])
UNCERTAIN = load("uncertain.json", [])
OV = load("overrides.json", {})
LABEL = OV.get("label") or "faster-whisper small（int8，CPU）· 术语经 SenseVoice 交叉核对"

CJK = "\u4e00-\u9fff"
HALF2FULL = {",": "，", "?": "？", "!": "！", ":": "：", ";": "；"}


def ts(t: float) -> str:
    m, s = divmod(max(t, 0.0), 60)
    return f"{int(m):02d}:{int(round(s)):02d}" if round(s) < 60 else f"{int(m) + 1:02d}:00"


def norm_punct(s: str) -> str:
    """半角标点紧邻中文时转全角。"""
    s = re.sub(r"([,?!;:])\s+(?=[一-鿿])", lambda m: HALF2FULL[m.group(1)], s)
    out = []
    for i, ch in enumerate(s):
        if ch in HALF2FULL:
            prev = s[i - 1] if i else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            if re.match(f"[{CJK}]", prev or "") or re.match(f"[{CJK}]", nxt or ""):
                out.append(HALF2FULL[ch])
                continue
        out.append(ch)
    s = "".join(out)
    if re.search(f"[{CJK}]", s):
        s = re.sub(r"([,?!;:])$", lambda m: HALF2FULL[m.group(1)], s.strip())  # 中文段尾的半角标点转全角
    s = re.sub(r"\s+([，。！？；：、）」』”’])", r"\1", s)  # 标点前不留空格
    s = re.sub(r"([，。！？；：、）」』“‘])\s+", r"\1", s)  # 全角标点后不留空格
    s = re.sub(r"([（「『“‘])\s+", r"\1", s)
    s = re.sub(rf"(?<=[{CJK}])\s+(?=[{CJK}])", "，", s)  # 中文字之间的停顿空格记为逗号（中英之间的空格是排版习惯，保留）
    return re.sub(r"\s+", " ", s).strip()


def pangu(s: str) -> str:
    """中文与英文/数字之间补一个空格。"""
    s = re.sub(rf"(?<=[{CJK}])(?=[A-Za-z0-9])", " ", s)
    s = re.sub(rf"(?<=[A-Za-z0-9%])(?=[{CJK}])", " ", s)
    return re.sub(r"\s+", " ", s)


# 1. 逐段清洗 + 字面校正（校正只匹配 ASR 原样文本，故先于排版处理）
# overrides.drop：整段略去的原文（识别出的孤立音节，详见存疑表）
# overrides.nosep：以这些原文开头的段与前段直接拼接（识别模型把短语从中间切开时用）
DROP = set(OV.get("drop") or [])
NOSEP_PREFIX = tuple(OV.get("nosep") or [])
applied = {i: 0 for i in range(len(CORR))}
cleaned = []
for s in segs:
    raw = s["text"].strip()
    nosep = any(raw.startswith(p) for p in NOSEP_PREFIX)
    if raw in DROP:
        if cleaned:
            cleaned[-1]["end"] = s["end"]  # 略去的音节不产生停顿
        continue
    t = norm_punct(s["text"])
    for i, (wrong, right) in enumerate(CORR):
        if wrong in t:
            applied[i] += t.count(wrong)
            t = t.replace(wrong, right)
    cleaned.append({"start": s["start"], "end": s["end"], "text": t, "nosep": nosep})

# 2. 分段：停顿 >= GAP 秒必断；段落够长后在句末标点处断（避免把短语从中间劈开）；超过 HARD 字强制断
GAP, SOFT, HARD = 1.0, 110, 230
paras, cur, cur_len = [], [], 0
for s in cleaned:
    text = s["text"]
    if not text:
        continue
    prev = cur[-1] if cur else None
    gap = (s["start"] - prev["end"]) if prev else 99
    at_sentence_end = bool(prev and re.search(r"[。！？…]$", prev["text"]))
    new = (not cur) or gap >= GAP or cur_len >= HARD or (cur_len >= SOFT and at_sentence_end and not s.get("nosep"))
    if new:
        cur, cur_len = [], 0
        paras.append(cur)
    cur.append({**s, "text": text})
    cur_len += len(text)
paras = [p for p in paras if p]


END_PUNCT = r"[。！？；：，、…”’」』）,.!?;:]"


def join_para(p):
    """相邻段拼接：前段无结尾标点时补分隔——以「吗/呢」结尾补问号，英文接英文补空格，其余补逗号。"""
    out = ""
    for seg in p:
        t = seg["text"]
        if out:
            if seg.get("nosep"):
                if re.search(r"[A-Za-z0-9]$", out) and re.match(r"^[A-Za-z0-9]", t):
                    out += " "
            elif re.search(END_PUNCT + r"$", out) or re.match(r"^[，。！？、…”）]", t):
                pass
            elif re.search(r"[吗呢]$", out):
                out += "？"
            elif re.search(r"[A-Za-z0-9]$", out) and re.match(r"^[A-Za-z0-9]", t):
                out += " "
            else:
                out += "，"
            if re.search(r"[,.!?;:]$", out) and re.match(r"^[A-Za-z0-9]", t):
                out += " "
        out += t
    return pangu(re.sub(r"([吗呢])$", r"\1？", out))  # 以「吗/呢」收尾的段落补问号


para_texts = [join_para(p) for p in paras]

# 3. 元信息（有作品数据用平台元数据；本地媒体转写只有标题）
full = "\n".join(para_texts)
nchars = len(re.sub(r"[^一-鿿A-Za-z0-9]", "", full))
L = []
if a:
    v = a["video"]
    st = a.get("stats") or {}
    au = a["authorInfo"]
    ct = datetime.datetime.fromtimestamp(a["createTime"]).strftime("%Y-%m-%d %H:%M")
    dur = ts(v["duration"] / 1000)
    mix = a.get("mixInfo") or {}
    ch = a.get("chapterInfo") or {}
    L.append(f"# {a['itemTitle']}")
    L.append("")
    L.append("> 抖音视频口播逐字稿（语音识别转写）")
    L.append("")
    L.append("| 项目 | 内容 |")
    L.append("| --- | --- |")
    L.append(f"| 作者 | {au.get('nickname')}（粉丝 {au.get('followerCount', 0):,}） |")
    L.append(f"| 发布时间 | {ct} |")
    L.append(f"| 时长 | {dur}（{v['duration'] / 1000:.1f} 秒） |")
    L.append(
        f"| 互动 | 点赞 {st.get('diggCount', 0):,} · 收藏 {st.get('collectCount', 0):,} · "
        f"评论 {st.get('commentCount', 0):,} · 分享 {st.get('shareCount', 0):,} |"
    )
    if mix.get("mixName"):
        L.append(f"| 合集 | {mix.get('mixName')}（第 {mix.get('currentEpisode')}/{mix.get('totalEpisode')} 集） |")
    L.append(f"| 作品 ID | {a['awemeId']} |")
    L.append(f"| 链接 | https://www.douyin.com/video/{a['awemeId']} |")
    L.append("")
    L.append("## 视频标题文案（作者发布原文）")
    L.append("")
    for ln in (a.get("desc") or "").splitlines():
        if ln.strip():
            L.append(ln.strip())
    L.append("")
else:
    ch = {}
    L.append(f"# {OV.get('title') or os.path.basename(os.path.abspath(WORK))}")
    L.append("")
    L.append(f"> 音频逐字稿（语音识别转写），时长 {ts(asr.get('duration') or segs[-1]['end'])}。")
    L.append("")
L.append("## 逐字稿（带时间戳）")
L.append("")
L.append(f"共 {len(para_texts)} 段，约 {nchars} 字。每段开头的时间为该段第一句话的起始时间。")
L.append("")
for p, t in zip(paras, para_texts):
    L.append(f"**[{ts(p[0]['start'])}]** {t}")
    L.append("")

L.append("## 纯文本全文")
L.append("")
L.append(full)
L.append("")

if ch.get("list"):
    L.append("## 附：平台 AI 章节（抖音自动生成）")
    L.append("")
    L.append(f"摘要：{ch.get('chapterAbstract', '')}")
    L.append("")
    L.append("| 时间 | 章节 | 说明 |")
    L.append("| --- | --- | --- |")
    for c in ch["list"]:
        L.append(f"| {ts(c.get('timestamp', 0) / 1000)} | {c.get('desc', '')} | {c.get('detail', '')} |")
    L.append("")

L.append("## 转写说明")
L.append("")
L.append(f"- 识别引擎：{LABEL}。自动生成后只对专有名词和口头语做了下述字面校正，其余保持识别原样。")
L.append("- 未做说话人区分；标点按停顿自动补全。")
hit = [(w, r, applied[i]) for i, (w, r) in enumerate(CORR) if applied[i]]
miss = [(w, r) for i, (w, r) in enumerate(CORR) if not applied[i]]
if hit:
    L.append("- 已应用的校正（原文 → 校正，命中处数）：")
    L.append("")
    L.append("| 原文 | 校正 | 处数 |")
    L.append("| --- | --- | --- |")
    for w, r, n in hit:
        L.append(f"| {w} | {r} | {n} |")
    L.append("")
if UNCERTAIN:
    L.append("- 存疑处（两个识别模型读法不一致，采用列为准，请对照视频核实）：")
    L.append("")
    L.append("| 时间 | 采用 | 另一读法 | 说明 |")
    L.append("| --- | --- | --- | --- |")
    for u in UNCERTAIN:
        L.append(f"| {ts(u['time'])} | {u['text']} | {u['alt']} | {u.get('note', '')} |")
    L.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(L))
print(f"wrote {OUT}: {len(para_texts)} paras, {nchars} chars, corrections hit={len(hit)} miss={len(miss)}")
for w, r in miss:
    print(f"  MISS: {w!r} -> {r!r}")
sys.exit(1 if miss else 0)
