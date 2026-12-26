#!/usr/bin/env python3
"""微信公众号文章排版工具

将 Markdown 文件转为微信公众号兼容的内联样式 HTML。
微信编辑器不支持 <style> 标签、CSS class 和 JS，
所以所有样式必须用 style="..." 内联写在每个标签上。

用法:
    python3 format.py --input article.md --theme wenyan-classic [--output /path]
    python3 format.py --input article.md --format plain  # 纯 HTML 输出（无微信兼容处理）
"""

import argparse
import html as html_lib
import json
import re
import shutil
import sys
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import markdown

# ── 脚注占位符（UUID 防冲突）──────────────────────────────────────────
_FN_PREFIX = f"__FN_{uuid.uuid4().hex[:8]}_"
FOOTNOTE_PLACEHOLDERS = {
    "footnote_sup": f"{_FN_PREFIX}SUP__",
    "footnote_section": f"{_FN_PREFIX}SECTION__",
    "footnote_title": f"{_FN_PREFIX}TITLE__",
    "footnote_item": f"{_FN_PREFIX}ITEM__",
}

# ── Callout 类型颜色映射（语义色，不依赖主题，满足 WCAG AA 对比度）──────
CALLOUT_TYPE_COLORS = {
    "tip":       {"border": "#0f766e", "bg": "#f0fdfa", "label": "TIP"},
    "note":      {"border": "#1d4ed8", "bg": "#eff6ff", "label": "NOTE"},
    "important": {"border": "#6d28d9", "bg": "#f5f3ff", "label": "IMPORTANT"},
    "warning":   {"border": "#b45309", "bg": "#fffbeb", "label": "WARNING"},
    "caution":   {"border": "#b91c1c", "bg": "#fef2f2", "label": "CAUTION"},
    "callout":   None,  # 默认用主题色，不覆盖
}

# Gallery 主题分组（精选 12 套：7 套文颜全套 + 5 套打磨精选）
GALLERY_GROUPS = [
    ("文颜精选", [
        "wenyan-classic", "wenyan-lapis", "wenyan-pie", "wenyan-orangeheart",
        "wenyan-phycat", "wenyan-maize", "wenyan-purple",
    ]),
    ("深度长文", ["ink", "newspaper", "magazine"]),
    ("科技工程", ["github", "midnight"]),
]

# 默认推荐（契合 iasi.AI 气质：纯文字流 + 技术长文）
IASI_RECOMMENDED = [
    "wenyan-classic", "wenyan-lapis", "wenyan-pie",
    "ink", "newspaper", "magazine", "github",
]

# Gallery 核心主题列表（按分组展开，不存在的会跳过）
GALLERY_THEMES = [tid for _, tids in GALLERY_GROUPS for tid in tids]

# Gallery 示例文章（写死，不用用户文章）
GALLERY_DEMO_MARKDOWN = """\
## 主要功能

在数字化时代，**内容创作**变得越来越重要。一款好的排版工具，能让你的文章在众多内容中**脱颖而出**。

> 好的排版不只是视觉享受，更是对读者的尊重。

### 核心亮点

- 完整的 Markdown 语法支持
- 精美的主题样式
- 一键复制到微信发布

1. 撰写你的内容
2. 选择喜欢的风格
3. 一键复制粘贴

---

### 代码示例

`inline code` 也是支持的。

```python
def hello():
    print("Hello, World!")
```

| 功能 | 状态 |
|------|------|
| 实时预览 | 已支持 |
| 主题选择 | 已支持 |

> [!tip] 小技巧
> 选择适合你文章风格的主题，效果更佳。
"""

# ── 路径 ────────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
SKILL_DIR = SCRIPT_DIR.parent
THEMES_DIR = SKILL_DIR / "themes"
TEMPLATE_DIR = SKILL_DIR / "templates"

try:
    with open(SKILL_DIR / "config.json", encoding="utf-8") as f:
        CONFIG = json.load(f)
    OUTPUT_DIR = Path(CONFIG["output_dir"]) if CONFIG.get("output_dir") else SKILL_DIR / "output"
    DEFAULT_THEME = CONFIG.get("settings", {}).get("default_theme") or "wenyan-classic"
    if not (THEMES_DIR / f"{DEFAULT_THEME}.json").exists():
        DEFAULT_THEME = "wenyan-classic"
    AUTO_OPEN = CONFIG["settings"]["auto_open_browser"]
except FileNotFoundError:
    print("错误: 配置文件不存在\n"
          f"修复: cp {SKILL_DIR / 'config.example.json'} {SKILL_DIR / 'config.json'}\n"
          "然后根据需要编辑 output_dir 等字段。")
    sys.exit(1)
except json.JSONDecodeError as e:
    print(f"错误: config.json 格式有误 — {e}\n"
          "修复: 请检查 JSON 语法（引号、逗号、括号是否匹配）。")
    sys.exit(1)
except (KeyError, TypeError) as e:
    print(f"错误: config.json 缺少必要字段 — {e}\n"
          f"参考: cp {SKILL_DIR / 'config.example.json'} {SKILL_DIR / 'config.json'}\n"
          "必要字段: output_dir, settings.default_theme, settings.auto_open_browser")
    sys.exit(1)


# ── 主题加载 ────────────────────────────────────────────────────────────
def load_theme(theme_name: str) -> dict:
    """加载主题。支持三种格式：
    1. 传统主题名: 'wenyan-classic' → themes/wenyan-classic.json
    2. 矩阵组合名: 'accent-ocean' → layouts/accent.json + palettes/ocean.json 合并
    3. 如果都找不到，报错
    """
    # 1. 先尝试传统主题
    theme_path = THEMES_DIR / f"{theme_name}.json"
    if theme_path.exists():
        with open(theme_path, encoding="utf-8") as f:
            return json.load(f)

    # 2. 尝试矩阵组合
    if "-" in theme_name:
        layout_name, palette_name = theme_name.split("-", 1)
        layout_path = THEMES_DIR / "layouts" / f"{layout_name}.json"
        palette_path = THEMES_DIR / "palettes" / f"{palette_name}.json"
        if layout_path.exists() and palette_path.exists():
            return merge_layout_palette(layout_path, palette_path)

    # 3. 报错
    available = [p.stem for p in THEMES_DIR.glob("*.json")]
    # 加上矩阵组合
    layouts = [p.stem for p in (THEMES_DIR / "layouts").glob("*.json")] if (THEMES_DIR / "layouts").exists() else []
    palettes = [p.stem for p in (THEMES_DIR / "palettes").glob("*.json")] if (THEMES_DIR / "palettes").exists() else []
    if layouts and palettes:
        available.append(f"矩阵组合: {','.join(layouts)} × {','.join(palettes)}")
    print(f"错误: 主题 '{theme_name}' 不存在。\n可用: {', '.join(available)}")
    sys.exit(1)


def merge_layout_palette(layout_path: Path, palette_path: Path) -> dict:
    """合并布局模板和色板，替换占位符"""
    with open(layout_path, encoding="utf-8") as f:
        layout = json.load(f)
    with open(palette_path, encoding="utf-8") as f:
        palette = json.load(f)

    # 构建替换映射
    replacements = {
        "{{accent}}": palette["accent"],
        "{{accent_light}}": palette["accent_light"],
        "{{primary}}": palette["primary"],
        "{{background}}": palette["background"],
        "{{blockquote_bg}}": palette["blockquote_bg"],
        "{{code_bg}}": palette["code_bg"],
        "{{hr_color}}": palette["hr_color"],
        "{{footnote_bg}}": palette["footnote_bg"],
        "{{table_border}}": palette["table_border"],
        "{{dark_accent}}": palette["dark_accent"],
    }

    # 计算派生色
    accent_hex = palette["accent"]
    accent_light_hex = palette["accent_light"]
    # 10% 透明度
    replacements["{{accent_10}}"] = f"rgba({int(accent_hex[1:3],16)},{int(accent_hex[3:5],16)},{int(accent_hex[5:7],16)},0.1)"
    # 30% 透明度
    replacements["{{accent_light_30}}"] = f"rgba({int(accent_light_hex[1:3],16)},{int(accent_light_hex[3:5],16)},{int(accent_light_hex[5:7],16)},0.3)"

    # 把整个 layout JSON 转成字符串，做全局替换，再转回
    layout_str = json.dumps(layout, ensure_ascii=False)
    for placeholder, value in replacements.items():
        layout_str = layout_str.replace(placeholder, value)

    result = json.loads(layout_str)
    result["name"] = f"{layout['name']} · {palette['name']}"
    result["description"] = f"{layout['name']}布局 + {palette['name']}配色"

    # 补充 colors 字段（某些地方可能读取）
    result["colors"] = {
        "primary": palette["primary"],
        "accent": palette["accent"],
        "background": palette["background"],
        "blockquote_bg": palette["blockquote_bg"],
        "code_bg": palette["code_bg"],
        "hr_color": palette["hr_color"],
        "footnote_bg": palette["footnote_bg"],
    }

    return result


# ── 工具函数 ────────────────────────────────────────────────────────────
def count_words(text: str) -> int:
    """统计中文文章字数（中文字符 + 英文单词）"""
    clean = re.sub(r"[#*`\[\]()!>|{}_~\-]", "", text)
    clean = re.sub(r"\n+", "\n", clean)
    chinese = len(re.findall(r"[\u4e00-\u9fff]", clean))
    english = len(re.findall(r"[a-zA-Z]+", clean))
    return chinese + english


def extract_title(content: str, filepath: Path) -> str:
    """从内容或文件名提取标题"""
    # 从 frontmatter 提取
    fm = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if fm:
        for line in fm.group(1).split("\n"):
            if line.startswith("title:"):
                return line.split(":", 1)[1].strip().strip('"').strip("'")
    # 从 H1 提取
    h1 = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    if h1:
        return h1.group(1).strip()
    # 从文件名提取
    name = filepath.stem
    name = re.sub(r"^\d{4}-\d{2}-\d{2}-?", "", name)
    name = re.sub(r"-(公众号|小红书|微博)$", "", name)
    return name or filepath.stem


def strip_frontmatter(content: str) -> str:
    """去掉 YAML frontmatter"""
    return re.sub(r"^---\n.*?\n---\n*", "", content, flags=re.DOTALL)


def fix_cjk_spacing(text: str) -> str:
    """中英文/中数字之间自动加空格（跳过代码块、行内代码、URL、链接）"""
    lines = text.split("\n")
    result = []
    in_code_block = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            result.append(line)
            continue
        if in_code_block:
            result.append(line)
            continue

        # 保护不应修改的片段
        protected = []
        def _protect(m):
            protected.append(m.group(0))
            return f"\x00P{len(protected)-1}\x00"

        line = re.sub(r"`[^`]+`", _protect, line)            # 行内代码
        line = re.sub(r"https?://\S+", _protect, line)       # URL
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", _protect, line)  # 图片
        line = re.sub(r"\[[^\]]*\]\([^)]*\)", _protect, line)   # 链接

        cjk = r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]"
        latin = r"[a-zA-Z0-9]"
        line = re.sub(f"({cjk})({latin})", r"\1 \2", line)
        line = re.sub(f"({latin})({cjk})", r"\1 \2", line)

        for i, p in enumerate(protected):
            line = line.replace(f"\x00P{i}\x00", p)
        result.append(line)

    return "\n".join(result)


def fix_cjk_bold_punctuation(text: str) -> str:
    """把中文标点移到加粗/斜体标记外面

    **文字，** → **文字**，
    *文字。*  → *文字*。
    """
    cjk_punct = r"[，。！？、；：""''（）【】《》…—]"
    # **text+标点** → **text**+标点
    text = re.sub(rf"\*\*([^*]+?)({cjk_punct}+)\*\*", r"**\1**\2", text)
    # *text+标点* → *text*+标点（不匹配 **）
    text = re.sub(rf"(?<!\*)\*(?!\*)([^*]+?)({cjk_punct}+)\*(?!\*)", r"*\1*\2", text)
    return text


def copy_markdown_images(text: str, input_dir: Path, output_dir: Path) -> str:
    """处理标准 Markdown 图片 ![alt](path)，把本地相对路径图片复制到输出目录"""
    images_dir = output_dir / "images"

    def replace_md_img(match):
        alt = match.group(1)
        src = match.group(2).strip()
        # 跳过外链（http/https）
        if src.startswith(("http://", "https://")):
            return match.group(0)
        # 解析相对路径，基于输入文件所在目录
        img_path = (input_dir / src).resolve()
        if img_path.exists():
            images_dir.mkdir(parents=True, exist_ok=True)
            dest = images_dir / img_path.name
            if not dest.exists():
                shutil.copy2(img_path, dest)
            # 统一改为 images/filename 路径
            return f'![{alt}](images/{img_path.name})'
        return match.group(0)

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace_md_img, text)


def _is_same_url_text(text: str, href: str) -> bool:
    """判断链接锚文本是否与目标 URL 等价（忽略首尾空白、尾部斜杠及协议前缀差异）"""
    plain_text = html_lib.unescape(re.sub(r"<[^>]+>", "", text)).strip()
    plain_href = html_lib.unescape(href).strip()
    if not plain_text:
        return True
    t_norm = plain_text.rstrip("/")
    h_norm = plain_href.rstrip("/")
    if t_norm == h_norm:
        return True
    t_no_scheme = re.sub(r"^https?://", "", t_norm, flags=re.I)
    h_no_scheme = re.sub(r"^https?://", "", h_norm, flags=re.I)
    return t_no_scheme == h_no_scheme


def extract_links_as_footnotes(html: str) -> tuple[str, str]:
    """提取外部链接转为脚注格式

    返回: (处理后的 HTML, 脚注 HTML)
    """
    footnotes = []
    counter = [0]
    ph_sup = FOOTNOTE_PLACEHOLDERS["footnote_sup"]
    ph_section = FOOTNOTE_PLACEHOLDERS["footnote_section"]
    ph_title = FOOTNOTE_PLACEHOLDERS["footnote_title"]
    ph_item = FOOTNOTE_PLACEHOLDERS["footnote_item"]

    def replace_link(match):
        full = match.group(0)
        href = match.group(1)
        text = match.group(2)

        # 跳过锚点链接和非 http 链接
        if not href.startswith("http"):
            return full

        counter[0] += 1
        idx = counter[0]
        footnotes.append((idx, text, href))
        # 正文中加上标注
        return f'{text}<sup style="{ph_sup}">[{idx}]</sup>'

    processed = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', replace_link, html)

    if not footnotes:
        return processed, ""

    # 生成脚注区（裸 URL 链接不重复打印两遍）
    fn_html = f'<section style="{ph_section}">\n'
    fn_html += f'<p style="{ph_title}">参考链接</p>\n'
    for idx, text, href in footnotes:
        if _is_same_url_text(text, href):
            fn_html += f'<p style="{ph_item}">[{idx}] {href}</p>\n'
        else:
            fn_html += f'<p style="{ph_item}">[{idx}] {text}: {href}</p>\n'
    fn_html += "</section>"

    return processed, fn_html


def process_callouts(text: str) -> str:
    """处理 callout 语法: > [!callout] 内容"""
    lines = text.split("\n")
    result = []
    i = 0
    while i < len(lines):
        # 检查是否是 callout 开始
        callout_match = re.match(r"^>\s*\[!([\w]+)\]\s*(.*)", lines[i])
        if callout_match:
            callout_type = callout_match.group(1)
            title = callout_match.group(2).strip()
            content_lines = []
            i += 1
            # 收集 callout 内容行
            while i < len(lines) and lines[i].startswith(">"):
                content_lines.append(lines[i][1:].strip())
                i += 1
            content = "\n".join(content_lines)
            # 用特殊标记包裹
            if title:
                result.append(f'<div class="callout" data-type="{callout_type}">')
                result.append(f'<p class="callout-title">{title}</p>')
            else:
                result.append(f'<div class="callout" data-type="{callout_type}">')
            result.append(f'<p class="callout-content">{content}</p>')
            result.append("</div>")
        else:
            result.append(lines[i])
            i += 1
    return "\n".join(result)


def process_manual_footnotes(text: str) -> str:
    """处理手写脚注 [^N] 语法

    1. 找出所有 [^N]: 内容 定义行，收集并删除
    2. 把正文中的 [^N] 替换为上标
    3. 在文末追加脚注区 HTML
    """
    ph_sup = FOOTNOTE_PLACEHOLDERS["footnote_sup"]
    ph_section = FOOTNOTE_PLACEHOLDERS["footnote_section"]
    ph_title = FOOTNOTE_PLACEHOLDERS["footnote_title"]
    ph_item = FOOTNOTE_PLACEHOLDERS["footnote_item"]

    # 1. 提取并删除脚注定义行
    footnote_defs = {}
    def collect_def(match):
        idx = match.group(1)
        content = match.group(2).strip()
        footnote_defs[idx] = content
        return ""  # 删除该行

    text = re.sub(r"^\[\^(\d+)\]:\s*(.+)$", collect_def, text, flags=re.MULTILINE)

    if not footnote_defs:
        return text

    # 清理可能残留的空行
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 2. 替换正文中的 [^N] 为上标
    def replace_ref(match):
        idx = match.group(1)
        return f'<sup class="manual-footnote" style="{ph_sup}">[{idx}]</sup>'

    text = re.sub(r"\[\^(\d+)\]", replace_ref, text)

    # 3. 生成脚注区 HTML
    fn_html = f'\n<section style="{ph_section}">\n'
    fn_html += f'<p style="{ph_title}">注释</p>\n'
    for idx in sorted(footnote_defs.keys(), key=int):
        fn_html += f'<p style="{ph_item}">[{idx}] {footnote_defs[idx]}</p>\n'
    fn_html += "</section>\n"

    text = text.rstrip() + "\n" + fn_html

    return text


def process_fenced_containers(text: str) -> str:
    """处理 :::type[title] ... ::: 围栏容器语法（支持嵌套）

    支持的容器：
    - :::dialogue[标题] — 对话气泡
    - :::gallery[标题]  — 横向滚动图片画廊
    - :::longimage[标题] — 长图滚动展示
    - :::stat — 关键数字展示
    - :::timeline[标题] — 时间线
    - :::steps[标题] — 步骤流程
    - :::compare[A vs B] — 对比卡片
    - :::quote[人名] — 人物引言
    """
    container_re = re.compile(
        r"^:::(dialogue|gallery|longimage|stat|timeline|steps|compare|quote)"
        r"(?:\[([^\]]*)\])?\s*$"
    )

    lines = text.split("\n")
    result = []
    i = 0
    while i < len(lines):
        container_match = container_re.match(lines[i])
        if container_match:
            container_type = container_match.group(1)
            container_title = (container_match.group(2) or "").strip()
            content_lines = []
            i += 1
            # 收集容器内容直到遇到匹配的 :::（支持嵌套计数）
            depth = 1
            while i < len(lines) and depth > 0:
                if container_re.match(lines[i]):
                    depth += 1
                    content_lines.append(lines[i])
                elif lines[i].strip() == ":::":
                    depth -= 1
                    if depth > 0:
                        content_lines.append(lines[i])
                else:
                    content_lines.append(lines[i])
                i += 1

            # 递归处理内部容器
            inner_text = "\n".join(content_lines)
            inner_text = process_fenced_containers(inner_text)
            inner_lines = inner_text.split("\n")

            if container_type == "dialogue":
                result.append(_build_dialogue_html(container_title, inner_lines))
            elif container_type == "gallery":
                # 先转 markdown 再包裹
                inner_html = md_to_html(inner_text)
                result.append(
                    f'<section data-container="gallery">'
                    f'<p data-container="gallery-title">{container_title}</p>'
                    f'<section data-container="gallery-scroll">'
                    f'{inner_html}'
                    f'</section></section>'
                )
            elif container_type == "longimage":
                inner_html = md_to_html(inner_text)
                result.append(
                    f'<section data-container="longimage">'
                    f'<p data-container="longimage-title">{container_title}</p>'
                    f'<section data-container="longimage-scroll">'
                    f'{inner_html}'
                    f'</section></section>'
                )
            elif container_type == "stat":
                result.append(_build_stat_html(inner_lines))
            elif container_type == "timeline":
                result.append(_build_timeline_html(container_title, inner_lines))
            elif container_type == "steps":
                result.append(_build_steps_html(container_title, inner_lines))
            elif container_type == "compare":
                result.append(_build_compare_html(container_title, inner_lines))
            elif container_type == "quote":
                result.append(_build_quote_html(container_title, inner_lines))
        else:
            result.append(lines[i])
            i += 1
    return "\n".join(result)


def _build_stat_html(lines: list[str]) -> str:
    """构建关键数字容器 HTML"""
    non_empty = [l.strip() for l in lines if l.strip()]
    number = non_empty[0] if len(non_empty) > 0 else ""
    label = non_empty[1] if len(non_empty) > 1 else ""
    return (
        f'<section data-container="stat">'
        f'<p data-container="stat-number">{number}</p>'
        f'<p data-container="stat-label">{label}</p>'
        f'</section>'
    )


def _build_timeline_html(title: str, lines: list[str]) -> str:
    """构建时间线容器 HTML"""
    html = '<section data-container="timeline">'
    if title:
        html += f'<p data-container="timeline-title">{title}</p>'
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # 匹配 时间: 内容 或 时间：内容
        m = re.match(r"^(.+?)\s*[：:]\s*(.+)$", line)
        if m:
            time_text = m.group(1).strip()
            content = m.group(2).strip()
            html += (
                f'<section data-container="timeline-item">'
                f'<span data-container="timeline-time">{time_text}</span>'
                f'<span data-container="timeline-dot">\u25cf</span>'
                f'<span data-container="timeline-content">{content}</span>'
                f'</section>'
            )
    html += '</section>'
    return html


def _build_steps_html(title: str, lines: list[str]) -> str:
    """构建步骤流程容器 HTML"""
    html = '<section data-container="steps">'
    if title:
        html += f'<p data-container="steps-title">{title}</p>'
    step_num = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        step_num += 1
        html += (
            f'<section data-container="steps-item">'
            f'<span data-container="steps-number">{step_num}</span>'
            f'<span data-container="steps-content">{line}</span>'
            f'</section>'
        )
    html += '</section>'
    return html


def _build_compare_html(title: str, lines: list[str]) -> str:
    """构建对比卡片容器 HTML

    标题格式: A vs B，提取 A 和 B 作为两列表头
    每行格式: 左内容 | 右内容
    """
    # 从标题中提取两列名
    left_name = ""
    right_name = ""
    if " vs " in title:
        parts = title.split(" vs ", 1)
        left_name = parts[0].strip()
        right_name = parts[1].strip()
    elif " VS " in title:
        parts = title.split(" VS ", 1)
        left_name = parts[0].strip()
        right_name = parts[1].strip()

    html = '<section data-container="compare">'
    # 表头
    if left_name or right_name:
        html += (
            f'<section data-container="compare-header">'
            f'<span data-container="compare-header-left">{left_name}</span>'
            f'<span data-container="compare-header-right">{right_name}</span>'
            f'</section>'
        )
    # 内容行
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            parts = line.split("|", 1)
            left = parts[0].strip()
            right = parts[1].strip()
        else:
            left = line
            right = ""
        html += (
            f'<section data-container="compare-row">'
            f'<span data-container="compare-left">{left}</span>'
            f'<span data-container="compare-right">{right}</span>'
            f'</section>'
        )
    html += '</section>'
    return html


def _build_quote_html(author: str, lines: list[str]) -> str:
    """构建人物引言容器 HTML"""
    # 用 <br> 连接多行内容
    content_html = "<br>".join(l.strip() for l in lines if l.strip())
    return (
        f'<section data-container="quote-card">'
        f'<p data-container="quote-mark">\u275d</p>'
        f'<p data-container="quote-text">{content_html}</p>'
        f'<p data-container="quote-author">\u2014 {author}</p>'
        f'</section>'
    )


def _build_dialogue_html(title: str, lines: list[str]) -> str:
    """将对话行解析为结构化 HTML

    每行格式: 说话人: 内容 或 说话人：内容（中英文冒号都支持）
    """
    bubbles = []
    speakers_seen = []  # 记录出现顺序，用于左右判断

    for line in lines:
        line = line.strip()
        if not line:
            continue
        # 匹配 说话人: 内容 或 说话人：内容
        m = re.match(r"^(.+?)\s*[：:]\s*(.+)$", line)
        if m:
            speaker = m.group(1).strip()
            text = m.group(2).strip()
            if speaker not in speakers_seen:
                speakers_seen.append(speaker)
            # 根据说话人在列表中的索引决定左右（偶数索引=左，奇数索引=右）
            side = "left" if speakers_seen.index(speaker) % 2 == 0 else "right"
            bubbles.append(
                f'<section data-container="dialogue-bubble" data-side="{side}">'
                f'<p data-container="dialogue-speaker">{speaker}</p>'
                f'<p data-container="dialogue-text">{text}</p>'
                f'</section>'
            )

    return (
        f'<section data-container="dialogue">'
        f'<p data-container="dialogue-title">{title}</p>'
        f'{"".join(bubbles)}'
        f'</section>'
    )


def md_to_html(content: str) -> str:
    """Markdown 转 HTML"""
    html = markdown.markdown(
        content,
        extensions=["tables", "fenced_code", "nl2br"],
    )
    return html


# ── 核心：内联样式注入 ──────────────────────────────────────────────────
def build_style_string(props: dict) -> str:
    """把主题 JSON 的属性字典转成 CSS style 字符串

    JSON key 下划线 → CSS 连字符: font_size → font-size
    """
    parts = []
    for key, val in props.items():
        css_key = key.replace("_", "-")
        parts.append(f"{css_key}:{val}")
    return ";".join(parts)


def _auto_dark_mode(theme: dict) -> dict:
    """自动补全深色模式配置

    对于主题 dark_mode 中未声明的常见标签，根据其亮色样式自动生成深色模式颜色。
    """
    dark_mode = dict(theme.get("dark_mode", {}))
    styles = theme.get("styles", {})

    # 需要自动补全的标签及其深色模式默认色
    auto_tags = {
        "p":              {"color": "#c8c8c8"},
        "strong":         {"color": "#e0a060"},  # 保持强调感
        "em":             {"color": "#a0a0a0"},
        "h3":             {"color": "#d0d0d0"},
        "h4":             {"color": "#c8c8c8"},
        "h5":             {"color": "#b0b0b0"},
        "h6":             {"color": "#999999"},
        "td":             {"color": "#c0c0c0", "bgcolor": "#1e1e1e"},
        "list_item_text": {"color": "#c8c8c8"},
        "footnote_item":  {"color": "#888888"},
        "footnote_title": {"color": "#888888"},
        "callout_content": {"color": "#c0c0c0"},
    }

    for tag, defaults in auto_tags.items():
        if tag in dark_mode:
            continue  # 主题已显式声明，不覆盖
        if tag not in styles:
            continue  # 主题不使用此标签
        # 检查亮色模式的颜色，只在有明确浅色系颜色时才添加深色覆盖
        tag_styles = styles[tag]
        has_color = any(k in tag_styles for k in ("color", "background", "background_color"))
        if has_color:
            dark_mode[tag] = defaults

    return dark_mode


def inject_dark_mode_attrs(html: str, dark_mode: dict, style_map: dict) -> str:
    """为微信深色模式添加 data-darkmode-* 属性

    通过匹配元素的 style 字符串来定位目标元素，
    然后添加对应的深色模式颜色覆盖。
    """
    for tag_key, dark_cfg in dark_mode.items():
        if tag_key not in style_map:
            continue
        style_str = style_map[tag_key]
        if not style_str:
            continue
        attrs = []
        if "bgcolor" in dark_cfg:
            attrs.append(f'data-darkmode-bgcolor="{dark_cfg["bgcolor"]}"')
        if "color" in dark_cfg:
            attrs.append(f'data-darkmode-color="{dark_cfg["color"]}"')
        if not attrs:
            continue
        dark_attr_str = " ".join(attrs)
        html = html.replace(
            f'style="{style_str}"',
            f'style="{style_str}" {dark_attr_str}',
        )
    return html


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """将 #RRGGBB 或 #RGB 转为 (r, g, b) 元组"""
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return (51, 51, 51)
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return (51, 51, 51)


def _is_dark_color(color_str: str) -> bool:
    """判断十六进制颜色是否为深色背景（基于相对亮度）"""
    if not color_str or not color_str.strip().startswith("#"):
        return False
    r, g, b = _hex_to_rgb(color_str)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return luminance < 0.45


_SYNTAX_KEYWORDS = (
    "function|const|let|var|return|if|else|for|while|import|from|export|class|def|"
    "print|async|await|try|catch|throw|new|this|true|false|null|None|True|False|"
    "elif|except|finally|with|as|in|not|and|or|is|lambda|yield|pass|break|continue|"
    "do|switch|case|default|typeof|instanceof|void|struct|enum|impl|trait|pub|fn|"
    "mut|self|Self|type|interface|extends|implements|abstract|static|raise|del|"
    "global|nonlocal|assert"
)

_SYNTAX_BUILTINS = (
    "int|str|float|bool|list|dict|set|tuple|len|range|enumerate|zip|map|filter|"
    "sorted|String|Number|Boolean|Array|Object|Promise|console|document|window|"
    "Math|JSON|Date"
)

_SYNTAX_TOKEN_RE = re.compile(
    r"(?P<tag><[^>]+>)"
    r"|(?P<comment>(?<!:)//[^<\n]*|#[^{<\n][^<\n]*)"
    r"|(?P<string>f?&quot;(?:[^&]|&(?!quot;))*?&quot;|f?&#x27;(?:[^&]|&(?!#x27;))*?&#x27;|`[^`<]*?`)"
    r"|(?P<decorator>@[a-zA-Z_]\w*)"
    r"|(?P<keyword>\b(?:" + _SYNTAX_KEYWORDS + r")\b)"
    r"|(?P<builtin>\b(?:" + _SYNTAX_BUILTINS + r")\b)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
)


def _basic_syntax_highlight(code_html: str, is_dark: bool = True) -> str:
    """单遍词法高亮：不破坏 HTML 标签与属性，自动适配深/浅代码块背景"""
    palette = (
        {
            "comment": "#7f848e",
            "string": "#98c379",
            "decorator": "#e5c07b",
            "keyword": "#c678dd",
            "builtin": "#56b6c2",
            "number": "#d19a66",
        }
        if is_dark
        else {
            "comment": "#6a737d",
            "string": "#0a6e31",
            "decorator": "#b45309",
            "keyword": "#b91c1c",
            "builtin": "#6f42c1",
            "number": "#005cc5",
        }
    )

    def _replace(match: re.Match) -> str:
        kind = match.lastgroup
        text = match.group(0)
        if kind == "tag":
            return text
        color = palette.get(kind)
        if not color:
            return text
        return f'<span style="color:{color}">{text}</span>'

    return _SYNTAX_TOKEN_RE.sub(_replace, code_html)


def _inject_container_styles(html: str, theme: dict) -> str:
    """为围栏容器注入内联样式（自适应主题深浅背景与色板，满足 WCAG AA 对比度）"""
    colors = theme.get("colors", {})
    accent_hex = colors.get("accent", "#07C160")
    bg_hex = colors.get("background", "#ffffff")
    primary_hex = colors.get("primary", "#22252a")
    is_dark = _is_dark_color(bg_hex)
    r, g, b = _hex_to_rgb(accent_hex)

    surface_bg = "#1c202c" if is_dark else "#f7f8fa"
    card_bg = "#181b25" if is_dark else "#ffffff"
    border_col = "rgba(255,255,255,0.12)" if is_dark else "rgba(0,0,0,0.08)"
    muted_text = "#9ca3b4" if is_dark else "#5c636e"
    body_text = primary_hex if primary_hex else ("#d8dde8" if is_dark else "#262930")
    right_bubble_bg = f"rgba({r},{g},{b},{0.18 if is_dark else 0.08})"

    # ── dialogue 容器 ──
    dialogue_container = f"margin:22px 0;padding:16px;background:{surface_bg};border-radius:10px;border:1px solid {border_col}"
    dialogue_title = f"text-align:center;font-size:13px;color:{muted_text};margin:0 0 12px 0;letter-spacing:0.04em"
    dialogue_speaker = f"font-size:12px;color:{muted_text};margin:0 0 4px 0"
    dialogue_text = f"font-size:15px;color:{body_text};line-height:1.7;margin:0"
    left_bubble = f"max-width:82%;background:{card_bg};border:1px solid {border_col};border-radius:2px 10px 10px 10px;padding:10px 14px;margin:8px 18% 8px 0"
    right_bubble = f"max-width:82%;background:{right_bubble_bg};border-radius:10px 2px 10px 10px;padding:10px 14px;margin:8px 0 8px 18%"

    html = html.replace(
        '<section data-container="dialogue">',
        f'<section data-container="dialogue" style="{dialogue_container}">'
    )
    html = html.replace(
        '<p data-container="dialogue-title">',
        f'<p data-container="dialogue-title" style="{dialogue_title}">'
    )
    html = re.sub(
        r'<section data-container="dialogue-bubble" data-side="left">',
        f'<section data-container="dialogue-bubble" data-side="left" style="{left_bubble}">',
        html,
    )
    html = re.sub(
        r'<section data-container="dialogue-bubble" data-side="right">',
        f'<section data-container="dialogue-bubble" data-side="right" style="{right_bubble}">',
        html,
    )
    html = html.replace(
        '<p data-container="dialogue-speaker">',
        f'<p data-container="dialogue-speaker" style="{dialogue_speaker}">'
    )
    html = html.replace(
        '<p data-container="dialogue-text">',
        f'<p data-container="dialogue-text" style="{dialogue_text}">'
    )

    # ── gallery 容器 ──
    gallery_container = "margin:20px 0"
    gallery_title = "text-align:center;font-size:14px;color:#999;margin-bottom:12px"
    gallery_scroll = "display:flex;overflow-x:auto;gap:8px;padding:4px 0;-webkit-overflow-scrolling:touch"
    gallery_img = "height:200px;width:auto;border-radius:8px;flex-shrink:0"

    html = html.replace(
        '<section data-container="gallery">',
        f'<section data-container="gallery" style="{gallery_container}">'
    )
    html = html.replace(
        '<p data-container="gallery-title">',
        f'<p data-container="gallery-title" style="{gallery_title}">'
    )
    html = html.replace(
        '<section data-container="gallery-scroll">',
        f'<section data-container="gallery-scroll" style="{gallery_scroll}">'
    )
    # gallery 内部图片需要特殊样式（覆盖默认 img 样式）
    html = re.sub(
        r'(<section data-container="gallery-scroll"[^>]*>)(.*?)(</section>)',
        lambda m: m.group(1) + re.sub(
            r'<img ',
            f'<img style="{gallery_img}" ',
            m.group(2)
        ) + m.group(3),
        html,
        flags=re.DOTALL,
    )

    # ── longimage 容器 ──
    longimage_container = "margin:20px 0"
    longimage_title = "text-align:center;font-size:14px;color:#999;margin-bottom:12px"
    longimage_scroll = "max-height:400px;overflow-y:auto;border-radius:8px;border:1px solid #eee"
    longimage_img = "width:100%;display:block"

    html = html.replace(
        '<section data-container="longimage">',
        f'<section data-container="longimage" style="{longimage_container}">'
    )
    html = html.replace(
        '<p data-container="longimage-title">',
        f'<p data-container="longimage-title" style="{longimage_title}">'
    )
    html = html.replace(
        '<section data-container="longimage-scroll">',
        f'<section data-container="longimage-scroll" style="{longimage_scroll}">'
    )
    # longimage 内部图片样式
    html = re.sub(
        r'(<section data-container="longimage-scroll"[^>]*>)(.*?)(</section>)',
        lambda m: m.group(1) + re.sub(
            r'<img ',
            f'<img style="{longimage_img}" ',
            m.group(2)
        ) + m.group(3),
        html,
        flags=re.DOTALL,
    )

    # ── stat 容器（关键数字）──
    accent_05 = f"rgba({r},{g},{b},{0.12 if is_dark else 0.05})"
    stat_border = f"rgba({r},{g},{b},{0.28 if is_dark else 0.16})"
    stat_container = f"text-align:center;padding:24px 18px;margin:24px 0;background:{accent_05};border:1px solid {stat_border};border-radius:10px"
    stat_number = f"font-size:40px;font-weight:700;color:{accent_hex};line-height:1.2;margin:0 0 6px 0;letter-spacing:-0.02em"
    stat_label = f"font-size:14px;color:{muted_text};margin:0;line-height:1.5"

    html = html.replace(
        '<section data-container="stat">',
        f'<section data-container="stat" style="{stat_container}">'
    )
    html = html.replace(
        '<p data-container="stat-number">',
        f'<p data-container="stat-number" style="{stat_number}">'
    )
    html = html.replace(
        '<p data-container="stat-label">',
        f'<p data-container="stat-label" style="{stat_label}">'
    )

    # ── timeline 容器（时间线）──
    accent_25 = f"rgba({r},{g},{b},0.28)"
    timeline_container = f"margin:22px 0;padding:16px 14px;background:{surface_bg};border:1px solid {border_col};border-radius:10px"
    timeline_title = f"text-align:left;font-size:13px;font-weight:600;color:{muted_text};margin:0 0 14px 0;letter-spacing:0.04em"
    timeline_item = "display:flex;margin-bottom:10px"
    timeline_time = f"min-width:76px;font-size:13px;font-weight:700;color:{accent_hex};text-align:right;padding-right:14px;padding-top:2px"
    timeline_dot = f"color:{accent_hex};font-size:10px;flex-shrink:0;margin-top:5px;line-height:1"
    timeline_content = f"font-size:15px;color:{body_text};line-height:1.7;padding-bottom:12px;border-left:2px solid {accent_25};padding-left:12px;margin-left:6px"

    html = html.replace(
        '<section data-container="timeline">',
        f'<section data-container="timeline" style="{timeline_container}">'
    )
    html = html.replace(
        '<p data-container="timeline-title">',
        f'<p data-container="timeline-title" style="{timeline_title}">'
    )
    html = html.replace(
        '<section data-container="timeline-item">',
        f'<section data-container="timeline-item" style="{timeline_item}">'
    )
    html = html.replace(
        '<span data-container="timeline-time">',
        f'<span data-container="timeline-time" style="{timeline_time}">'
    )
    html = html.replace(
        '<span data-container="timeline-dot">',
        f'<span data-container="timeline-dot" style="{timeline_dot}">'
    )
    html = html.replace(
        '<span data-container="timeline-content">',
        f'<span data-container="timeline-content" style="{timeline_content}">'
    )

    # ── steps 容器（步骤流程）──
    steps_container = f"margin:24px 0;padding:18px 18px 10px;background:{surface_bg};border:1px solid {border_col};border-radius:10px"
    steps_title = f"text-align:left;font-size:14px;font-weight:700;color:{body_text};margin:0 0 14px 0;letter-spacing:0.02em"
    steps_item = "display:flex;align-items:flex-start;margin-bottom:12px"
    steps_number = f"display:inline-flex;width:24px;height:24px;border-radius:50%;background:{accent_hex};color:#ffffff;font-size:12px;font-weight:700;align-items:center;justify-content:center;flex-shrink:0;margin-right:12px;margin-top:2px;line-height:1"
    steps_content = f"font-size:15px;color:{body_text};line-height:1.7;padding-top:1px"

    html = html.replace(
        '<section data-container="steps">',
        f'<section data-container="steps" style="{steps_container}">'
    )
    html = html.replace(
        '<p data-container="steps-title">',
        f'<p data-container="steps-title" style="{steps_title}">'
    )
    html = html.replace(
        '<section data-container="steps-item">',
        f'<section data-container="steps-item" style="{steps_item}">'
    )
    html = html.replace(
        '<span data-container="steps-number">',
        f'<span data-container="steps-number" style="{steps_number}">'
    )
    html = html.replace(
        '<span data-container="steps-content">',
        f'<span data-container="steps-content" style="{steps_content}">'
    )

    # ── compare 容器（对比卡片）──
    compare_container = f"margin:22px 0;padding:14px 16px;background:{surface_bg};border:1px solid {border_col};border-radius:10px"
    compare_header = "display:flex;margin-bottom:6px"
    compare_header_cell = f"flex:1;text-align:center;font-size:14px;font-weight:700;color:{accent_hex};padding:6px 8px"
    compare_row = f"display:flex;border-top:1px solid {border_col};padding:8px 0"
    compare_left = f"flex:1;text-align:center;font-size:14px;color:{muted_text};padding:4px 8px;line-height:1.6"
    compare_right = f"flex:1;text-align:center;font-size:14px;color:{body_text};padding:4px 8px;font-weight:600;line-height:1.6"

    html = html.replace(
        '<section data-container="compare">',
        f'<section data-container="compare" style="{compare_container}">'
    )
    html = html.replace(
        '<section data-container="compare-header">',
        f'<section data-container="compare-header" style="{compare_header}">'
    )
    html = html.replace(
        '<span data-container="compare-header-left">',
        f'<span data-container="compare-header-left" style="{compare_header_cell}">'
    )
    html = html.replace(
        '<span data-container="compare-header-right">',
        f'<span data-container="compare-header-right" style="{compare_header_cell}">'
    )
    html = html.replace(
        '<section data-container="compare-row">',
        f'<section data-container="compare-row" style="{compare_row}">'
    )
    html = html.replace(
        '<span data-container="compare-left">',
        f'<span data-container="compare-left" style="{compare_left}">'
    )
    html = html.replace(
        '<span data-container="compare-right">',
        f'<span data-container="compare-right" style="{compare_right}">'
    )

    # ── quote-card 容器（人物引言：方正编辑竖线，不做圆角+单侧粗条）──
    accent_04 = f"rgba({r},{g},{b},{0.10 if is_dark else 0.04})"
    accent_22 = f"rgba({r},{g},{b},0.28)"
    quote_container = f"margin:24px 0;padding:18px 20px;background:{accent_04};border-left:3px solid {accent_hex}"
    quote_mark = f"font-size:28px;color:{accent_22};margin:0;line-height:1"
    quote_text = f"font-size:16px;color:{body_text};line-height:1.8;margin:6px 0 12px"
    quote_author = f"font-size:13px;color:{muted_text};text-align:right;margin:0"

    html = html.replace(
        '<section data-container="quote-card">',
        f'<section data-container="quote-card" style="{quote_container}">'
    )
    html = html.replace(
        '<p data-container="quote-mark">',
        f'<p data-container="quote-mark" style="{quote_mark}">'
    )
    html = html.replace(
        '<p data-container="quote-text">',
        f'<p data-container="quote-text" style="{quote_text}">'
    )
    html = html.replace(
        '<p data-container="quote-author">',
        f'<p data-container="quote-author" style="{quote_author}">'
    )

    return html


def inject_inline_styles(html: str, theme: dict, skip_wrapper: bool = False) -> str:
    """为每个 HTML 标签注入内联 style 属性"""
    styles = theme["styles"]

    # 构建各标签的 style 字符串
    style_map = {}
    for tag_key, props in styles.items():
        style_map[tag_key] = build_style_string(props)

    # === 1. 处理列表（微信特殊处理：ul/ol → section 模拟，支持嵌套）===
    html = convert_lists_to_sections(html, style_map)

    # === 2. 处理 callout 块 ===
    html = convert_callouts(html, style_map)

    # === 3. 处理 blockquote 内部的 p 标签 ===
    def style_blockquote(match):
        bq_content = match.group(1)
        # blockquote 内部的 p 标签用 blockquote_p 样式
        if "blockquote_p" in style_map:
            bq_content = re.sub(
                r"<p>",
                f'<p style="{style_map["blockquote_p"]}">',
                bq_content,
            )
        bq_style = style_map.get("blockquote", "")
        return f'<blockquote style="{bq_style}">{bq_content}</blockquote>'

    html = re.sub(r"<blockquote>(.*?)</blockquote>", style_blockquote, html, flags=re.DOTALL)

    # === 4. 处理 pre > code（必须在单独的 code 之前）===
    code_bg_ref = styles.get("pre", {}).get("background") or styles.get("code_block", {}).get("background", "#282c34")
    code_is_dark = _is_dark_color(code_bg_ref)
    header_mode = theme.get("code_header_style", "mac")

    def style_pre(match):
        pre_content = match.group(1)
        pre_style = style_map.get("pre", "")
        pre_code_style = style_map.get("pre_code", "")
        code_block_style = style_map.get("code_block", "")
        code_header_style = style_map.get("code_header", "")
        # 提取语言标签
        lang_match = re.search(r'class="language-([\w+-]+)"', pre_content)
        lang_name = lang_match.group(1).upper() if lang_match else ""
        # 保护空格：公众号编辑器会压缩连续空格，用 &nbsp; 替换
        def protect_spaces(text):
            parts = re.split(r'(<[^>]+>)', text)
            for i, part in enumerate(parts):
                if not part.startswith('<'):
                    part = part.replace(' ', '&nbsp;')
                parts[i] = part
            return ''.join(parts)
        # 语法高亮：仅对有语言标记的代码块启用（单遍词法高亮，不破坏标签）
        if lang_match:
            pre_content = _basic_syntax_highlight(pre_content, is_dark=code_is_dark)
        pre_content = protect_spaces(pre_content)
        # 公众号编辑器会吃掉 pre 里的 \n，必须转成 <br> 才能保留换行
        pre_content = pre_content.replace("\n", "<br>")
        # 替换内部 code 标签
        pre_content = re.sub(
            r"<code[^>]*>",
            f'<code style="{pre_code_style}">',
            pre_content,
        )
        # 顶部工具栏（支持 mac / minimal / none）
        lang_color = "#8b949e" if code_is_dark else "#656d76"
        lang_badge = (
            f'<span style="margin-left:auto;font-size:11px;font-weight:600;letter-spacing:0.06em;color:{lang_color};font-family:\'SF Mono\',Consolas,monospace">{lang_name}</span>'
            if lang_name else ""
        )
        if header_mode == "none":
            header_html = ""
        elif header_mode == "minimal":
            header_html = (
                f'<section style="{code_header_style}">'
                f'<span style="font-size:11px;font-weight:600;letter-spacing:0.06em;color:{lang_color};font-family:\'SF Mono\',Consolas,monospace">{lang_name or "CODE"}</span>'
                f'</section>'
            )
        else:
            dot_base = "display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px"
            header_html = (
                f'<section style="{code_header_style}">'
                f'<span style="{dot_base};background:#FF5F56"></span>'
                f'<span style="{dot_base};background:#FFBD2E"></span>'
                f'<span style="{dot_base};background:#27C93F"></span>'
                f'{lang_badge}'
                f'</section>'
            )
        return (
            f'<section style="{code_block_style}">'
            f'{header_html}'
            f'<pre style="{pre_style}">{pre_content}</pre>'
            f'</section>'
        )

    html = re.sub(r"<pre>(.*?)</pre>", style_pre, html, flags=re.DOTALL)

    # === 5. 普通标签注入样式 ===
    simple_tags = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "strong", "em", "a", "img", "hr", "code", "table", "th", "td"]
    for tag in simple_tags:
        if tag not in style_map:
            continue
        s = style_map[tag]
        if tag == "hr":
            html = re.sub(r"<hr\s*/?>", f'<hr style="{s}">', html)
        elif tag == "img":
            # 响应式图片：为非容器内的图片添加 width:100% 确保适配
            img_style = s
            if "width" not in img_style:
                img_style += ";width:100%"
            html = re.sub(r'<img(?!\s+style) ', f'<img style="{img_style}" ', html)
            # 已有 style 的图片（容器内）不覆盖
        elif tag == "code":
            # 只处理不在 pre 内的 code（pre 内的已经处理过了）
            html = re.sub(r'<code(?!\s+style)>', f'<code style="{s}">', html)
        elif tag == "h2" and "h2_inner" in style_map:
            # 支持文颜暖橙等带内层标签 span 的 H2 样式
            inner_s = style_map["h2_inner"]
            html = re.sub(
                r"<h2(?:\s+(?!style)[^>]*)?>(.*?)</h2>",
                rf'<h2 style="{s}"><span style="{inner_s}">\1</span></h2>',
                html,
                flags=re.DOTALL,
            )
        else:
            html = re.sub(rf"<{tag}(?!\s+style)>", f'<{tag} style="{s}">', html)
            html = re.sub(rf"<{tag}(\s+(?!style)[^>]*)>", f'<{tag} style="{s}"\\1>', html)

    # === 5.1 删除线样式 ===
    del_color = "#8b949e" if _is_dark_color(theme.get("colors", {}).get("background", "#ffffff")) else "#6e7781"
    html = re.sub(r'<del>', f'<del style="text-decoration:line-through;color:{del_color}">', html)

    # === 5.2 标题内的 strong/em 继承标题颜色，不要用强调色 ===
    for htag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
        def fix_heading_strong(match):
            heading_html = match.group(0)
            heading_html = re.sub(
                r'<strong style="([^"]*?)color:[^;]+([^"]*?)">',
                r'<strong style="\1color:inherit\2">',
                heading_html
            )
            heading_html = re.sub(
                r'<em style="([^"]*?)color:[^;]+([^"]*?)">',
                r'<em style="\1color:inherit\2">',
                heading_html
            )
            return heading_html
        html = re.sub(rf'<{htag}\s[^>]*>.*?</{htag}>', fix_heading_strong, html, flags=re.DOTALL)

    # === 5.3 表格斑马纹（适配深色与浅色主题）===
    theme_is_dark = _is_dark_color(theme.get("colors", {}).get("background", "#ffffff"))
    zebra_bg = styles.get("tr_even", {}).get("background") or ("rgba(255,255,255,0.03)" if theme_is_dark else "#f8f9fa")

    def add_zebra_stripes(match):
        table_html = match.group(0)
        rows = re.findall(r'<tr>(.*?)</tr>', table_html, re.DOTALL)
        result = table_html
        for i, row_content in enumerate(rows):
            old = f'<tr>{row_content}</tr>'
            if i == 0:
                continue  # 表头行跳过（th 已有样式）
            bg = f'background:{zebra_bg};' if i % 2 == 0 else ''
            new = f'<tr style="{bg}">{row_content}</tr>' if bg else old
            result = result.replace(old, new, 1)
        return result
    html = re.sub(r'<table[^>]*>.*?</table>', add_zebra_stripes, html, flags=re.DOTALL)

    # === 5.5 处理围栏容器内联样式 ===
    html = _inject_container_styles(html, theme)

    # === 6. 处理脚注占位符样式（使用 UUID 安全占位符）===
    for key, placeholder in FOOTNOTE_PLACEHOLDERS.items():
        if key in style_map:
            html = html.replace(placeholder, style_map[key])

    # === 7. 处理图片包裹容器 ===
    if "img_wrapper" in style_map:
        html = re.sub(
            r'<section data-role="img-wrapper">',
            f'<section data-role="img-wrapper" style="{style_map["img_wrapper"]}">',
            html,
        )

    # === 8. 处理 wrapper（整体背景色，用于 dark/retro 等主题）===
    if "wrapper" in style_map and not skip_wrapper:
        html = f'<section style="{style_map["wrapper"]}">{html}</section>'

    # === 9. 注入微信深色模式属性（自动补全缺失标签）===
    dark_mode = _auto_dark_mode(theme)
    if dark_mode:
        html = inject_dark_mode_attrs(html, dark_mode, style_map)

    return html


def convert_lists_to_sections(html: str, style_map: dict, depth: int = 0) -> str:
    """把 ul/ol 列表转为 section 模拟（微信兼容），支持嵌套"""
    wrapper_style = style_map.get("list_wrapper", "")
    row_style = style_map.get("list_item_row", "")
    bullet_style = style_map.get("list_item_bullet", "")
    text_style = style_map.get("list_item_text", "")
    ol_bullet_style = style_map.get("ol_item_bullet", bullet_style)

    # 嵌套缩进
    indent = f"padding-left:{16 * depth}px;" if depth > 0 else ""

    def process_list_item(item_html: str, bullet: str, bullet_s: str) -> str:
        """处理单个 li，可能包含嵌套的 ul/ol"""
        # 检查是否有嵌套列表
        nested_ul = re.search(r'<ul>(.*?)</ul>', item_html, re.DOTALL)
        nested_ol = re.search(r'<ol>(.*?)</ol>', item_html, re.DOTALL)

        # 提取主文本（去掉嵌套列表和 p 标签）
        main_text = item_html
        if nested_ul:
            main_text = item_html[:nested_ul.start()]
        elif nested_ol:
            main_text = item_html[:nested_ol.start()]
        main_text = re.sub(r"</?p>", "", main_text).strip()

        # 当前项
        row_s = f"{row_style};{indent}" if (row_style and indent) else f"{row_style}{indent}"
        result = (
            f'<section style="{row_s}">'
            f'<span style="{bullet_s}">{bullet}</span>'
            f'<span style="{text_style}">{main_text}</span>'
            f"</section>"
        )

        # 递归处理嵌套列表
        if nested_ul:
            nested_html = f'<ul>{nested_ul.group(1)}</ul>'
            result += convert_lists_to_sections(nested_html, style_map, depth + 1)
        elif nested_ol:
            nested_html = f'<ol>{nested_ol.group(1)}</ol>'
            result += convert_lists_to_sections(nested_html, style_map, depth + 1)

        return result

    def replace_ul(match):
        items = re.findall(r"<li>(.*?)</li>", match.group(0), re.DOTALL)
        rows = []
        for item in items:
            rows.append(process_list_item(item, "•", bullet_style))
        wrap = f"{wrapper_style};{indent}" if (wrapper_style and indent) else f"{wrapper_style}{indent}"
        return f'<section style="{wrap}">{"".join(rows)}</section>'

    def replace_ol(match):
        items = re.findall(r"<li>(.*?)</li>", match.group(0), re.DOTALL)
        rows = []
        for idx, item in enumerate(items, 1):
            rows.append(process_list_item(item, str(idx), ol_bullet_style))
        wrap = f"{wrapper_style};{indent}" if (wrapper_style and indent) else f"{wrapper_style}{indent}"
        return f'<section style="{wrap}">{"".join(rows)}</section>'

    html = re.sub(r"<ul>.*?</ul>", replace_ul, html, flags=re.DOTALL)
    html = re.sub(r"<ol>.*?</ol>", replace_ol, html, flags=re.DOTALL)
    return html


def convert_callouts(html: str, style_map: dict) -> str:
    """转换 callout 块为带样式的 HTML（支持多类型颜色）"""
    callout_style = style_map.get("callout", "")
    title_style = style_map.get("callout_title", "")
    content_style = style_map.get("callout_content", "")

    def replace_callout(match):
        inner = match.group(1)
        data_type = match.group(0)
        # 提取 data-type
        type_match = re.search(r'data-type="(\w+)"', data_type)
        callout_type = type_match.group(1) if type_match else "callout"

        # 判断是否有类型专属颜色
        type_colors = CALLOUT_TYPE_COLORS.get(callout_type)

        # 构建 callout 容器样式（可能覆盖边框和背景色）
        final_callout_style = callout_style
        if type_colors is not None:
            # 覆盖 border-left 颜色和 background 颜色
            final_callout_style = re.sub(
                r'border-left:[^;]+', f'border-left:4px solid {type_colors["border"]}',
                final_callout_style
            )
            # 如果原样式有 background，替换；否则追加
            if 'background' in final_callout_style:
                final_callout_style = re.sub(
                    r'background[^;]*:[^;]+', f'background:{type_colors["bg"]}',
                    final_callout_style
                )
            else:
                final_callout_style += f';background:{type_colors["bg"]}'

        # 提取标题和内容
        title_match_inner = re.search(r'<p class="callout-title">(.*?)</p>', inner)
        content_match = re.search(r'<p class="callout-content">(.*?)</p>', inner, re.DOTALL)

        result = f'<section style="{final_callout_style}">'
        if title_match_inner and title_match_inner.group(1):
            title_text = title_match_inner.group(1)
            # 类型专属标签前缀 + 标题颜色跟随 callout 类型（无 emoji 图标）
            final_title_style = title_style
            if type_colors is not None:
                badge = (
                    f'<span style="display:inline-block;font-size:11px;font-weight:700;'
                    f'letter-spacing:0.06em;padding:1px 6px;border-radius:3px;'
                    f'background:{type_colors["border"]};color:#ffffff;margin-right:8px;'
                    f'vertical-align:middle">{type_colors["label"]}</span>'
                )
                title_text = f'{badge}{title_text}'
                final_title_style = re.sub(r'color:[^;]+', f'color:{type_colors["border"]}', final_title_style)
            result += f'<p style="{final_title_style}">{title_text}</p>'
        if content_match:
            result += f'<p style="{content_style}">{content_match.group(1)}</p>'
        result += "</section>"
        return result

    return re.sub(r'<div class="callout"[^>]*>(.*?)</div>', replace_callout, html, flags=re.DOTALL)


# ── 预览 HTML 生成 ──────────────────────────────────────────────────────
def generate_preview(article_html: str, footnote_html: str, theme: dict,
                     title: str, word_count: int, output_path: Path):
    """生成浏览器预览 HTML 文件"""
    template_path = TEMPLATE_DIR / "preview.html"
    template = template_path.read_text(encoding="utf-8")

    # 合并文章和脚注
    full_html = article_html
    if footnote_html:
        full_html += "\n" + footnote_html

    preview_html = (
        template
        .replace("{{TITLE}}", title)
        .replace("{{THEME_NAME}}", theme.get("name", ""))
        .replace("{{WORD_COUNT}}", f"{word_count:,}")
        .replace("{{ARTICLE_HTML}}", full_html)
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(preview_html, encoding="utf-8")
    return output_path


def convert_image_captions(html: str) -> str:
    """将图片后紧跟的斜体段落转为图说样式（满足 WCAG AA 对比度）"""
    caption_style = "text-align:center;font-size:13px;color:#5c636e;margin-top:-6px;margin-bottom:18px;font-style:normal;line-height:1.5"
    # 匹配 img wrapper (</section>) 后面紧跟的 <p><em>xxx</em></p>
    html = re.sub(
        r'(</section>\s*)<p[^>]*><em>(.*?)</em></p>',
        rf'\1<p style="{caption_style}">\2</p>',
        html
    )
    # 同时匹配 </p>（CDN/外链图片）后面的斜体图说
    html = re.sub(
        r'(</p>\s*)<p[^>]*><em>(.*?)</em></p>',
        rf'\1<p style="{caption_style}">\2</p>',
        html
    )
    return html


def truncate_html_preview(html: str, max_p_tags: int = 12) -> str:
    """截取 HTML 前 N 个 </p> 之前的内容作为预览"""
    count = 0
    pos = 0
    while count < max_p_tags:
        idx = html.find("</p>", pos)
        if idx == -1:
            break
        pos = idx + len("</p>")
        count += 1
    if pos > 0:
        return html[:pos]
    return html[:2000]


def _render_single_theme(tid, theme_data, gallery_html, gallery_footnote):
    """渲染单个主题（用于并行 gallery，脚注置于 wrapper 内部保证深色/浅底主题统一）"""
    combined = gallery_html + ("\n" + gallery_footnote if gallery_footnote else "")
    rendered = inject_inline_styles(combined, theme_data)
    rendered = convert_image_captions(rendered)
    return tid, rendered


def generate_gallery(rendered_map: dict, theme_map: dict,
                     theme_ids: list, title: str, word_count: int,
                     output_dir: Path, recommended: list = None):
    """生成主题画廊页面（分类筛选 + 实时预览 + 一键复制）"""
    if not recommended:
        recommended = IASI_RECOMMENDED
    template_path = TEMPLATE_DIR / "gallery.html"
    template = template_path.read_text(encoding="utf-8")

    default_theme = next((t for t in recommended if t in theme_ids), theme_ids[0] if theme_ids else "")

    # 生成 THEME_BUTTONS（带分组标签与 data-group 属性，供分类筛选使用）
    buttons_html = ""
    for group_name, group_ids in GALLERY_GROUPS:
        group_tids = [t for t in group_ids if t in theme_ids]
        if not group_tids:
            continue
        buttons_html += f'<div class="theme-group" data-group="{group_name}"><div class="group-header"><span class="group-label">{group_name}</span><span class="group-count">{len(group_tids)}</span></div><div class="theme-group-buttons">'
        for tid in group_tids:
            theme = theme_map[tid]
            accent = theme.get("colors", {}).get("accent", "#333")
            bg = theme.get("colors", {}).get("background", "#ffffff")
            active = " active" if tid == default_theme else ""
            is_rec = tid in recommended
            is_recommended = " recommended" if is_rec else ""
            name = theme.get("name", tid)
            desc = theme.get("description", "").replace('"', "&quot;")
            rec_label = '<span class="rec-badge">荐</span>' if is_rec else ""
            buttons_html += (
                f'<button class="theme-btn{active}{is_recommended}" data-theme="{tid}" '
                f'data-group="{group_name}" data-recommended="{"1" if is_rec else "0"}" '
                f'data-desc="{desc}" title="{desc}" '
                f"onclick=\"switchTheme('{tid}')\">"
                f'<span class="theme-swatch" style="background:{bg};border-color:{accent}"><span class="theme-dot" style="background:{accent}"></span></span>'
                f'<span class="theme-label">{name}</span>{rec_label}</button>'
            )
        buttons_html += '</div></div>\n'

    # 生成 THEME_PREVIEWS
    previews_html = ""
    for tid in theme_ids:
        display = "block" if tid == default_theme else "none"
        previews_html += (
            f'<div class="theme-preview" data-theme="{tid}" '
            f'style="display:{display}">{rendered_map[tid]}</div>\n'
        )

    gallery_html = (
        template
        .replace("{{TITLE}}", title)
        .replace("{{WORD_COUNT}}", f"{word_count:,}")
        .replace("{{THEME_COUNT}}", str(len(theme_ids)))
        .replace("{{THEME_BUTTONS}}", buttons_html)
        .replace("{{THEME_PREVIEWS}}", previews_html)
        .replace("{{DEFAULT_THEME}}", default_theme)
    )

    output_path = output_dir / "gallery.html"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(gallery_html, encoding="utf-8")
    return output_path


def format_for_output(content: str, input_path: Path, theme: dict,
                      output_dir: Path,
                      output_format: str = "wechat") -> dict:
    """统一格式化入口，支持多种输出格式

    Args:
        output_format: "wechat" (默认，全套微信兼容处理)
                      "html" (标准 HTML，保留 class，不内联样式)
                      "plain" (纯文本 + 基本 HTML 结构)

    Returns:
        dict with keys: html, footnote_html, title, word_count
    """
    title = extract_title(content, input_path)
    word_count = count_words(content)

    # 通用预处理
    content = strip_frontmatter(content)
    content = fix_cjk_spacing(content)
    content = fix_cjk_bold_punctuation(content)
    content = process_callouts(content)
    content = process_manual_footnotes(content)
    content = process_fenced_containers(content)
    content = re.sub(r'~~(.+?)~~', r'<del>\1</del>', content)

    output_dir.mkdir(parents=True, exist_ok=True)
    content = copy_markdown_images(content, input_path.parent, output_dir)

    html = md_to_html(content)

    if output_format == "plain":
        # 纯 HTML，不做脚注转换和样式注入
        return {
            "html": html,
            "footnote_html": "",
            "title": title,
            "word_count": word_count,
        }

    # 外链 → 脚注
    html, footnote_html = extract_links_as_footnotes(html)

    if output_format == "html":
        # 标准 HTML，脚注转换但不内联样式
        return {
            "html": html,
            "footnote_html": footnote_html,
            "title": title,
            "word_count": word_count,
        }

    # wechat: 全套微信兼容处理
    html = inject_inline_styles(html, theme)
    if footnote_html:
        footnote_html = inject_inline_styles(footnote_html, theme, skip_wrapper=True)
    html = convert_image_captions(html)
    if footnote_html:
        footnote_html = convert_image_captions(footnote_html)

    return {
        "html": html,
        "footnote_html": footnote_html,
        "title": title,
        "word_count": word_count,
    }


# ── 主流程 ──────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="微信公众号文章排版工具")
    parser.add_argument("--input", "-i", required=True, help="输入 Markdown 文件路径")
    parser.add_argument("--theme", "-t", default=DEFAULT_THEME, help=f"主题名称（默认: {DEFAULT_THEME}）")
    parser.add_argument("--output", "-o", default=str(OUTPUT_DIR), help="输出目录")
    parser.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--gallery", action="store_true", help="主题画廊模式：预览多个主题供选择")
    parser.add_argument("--recommend", nargs="*", default=[], help="推荐的主题ID列表（gallery中高亮显示）")
    parser.add_argument("--format", choices=["wechat", "html", "plain"], default="wechat",
                        help="输出格式: wechat(默认), html(标准HTML), plain(纯HTML)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_base = Path(args.output)
    theme_name = args.theme

    # 每篇文章一个子目录: 公众号排版/2026-02-26-文章名/
    file_stem = re.sub(r"-(公众号|小红书|微博)$", "", input_path.stem)
    output_dir = output_base / file_stem

    # 验证输入文件
    if not input_path.exists():
        print(f"错误: 文件不存在 - {input_path}")
        sys.exit(1)

    # 加载主题
    theme = load_theme(theme_name)

    print(f"主题: {theme['name']} ({theme_name})")
    print(f"输入: {input_path}")

    # 读取文章
    content = input_path.read_text(encoding="utf-8")
    title = extract_title(content, input_path)
    word_count = count_words(content)
    print(f"标题: {title}")
    print(f"字数: {word_count:,}")

    # 非微信格式：简单输出
    if args.format != "wechat":
        result = format_for_output(content, input_path, theme, output_dir, args.format)
        out_path = output_dir / f"article.{args.format}.html"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_html = result["html"]
        if result["footnote_html"]:
            out_html += "\n" + result["footnote_html"]
        out_path.write_text(out_html, encoding="utf-8")
        print(f"\n输出: {out_path}")
        return

    # 预处理（复用 format_for_output，消除重复逻辑）
    result = format_for_output(content, input_path, theme, output_dir, "html")
    html = result["html"]
    footnote_html = result["footnote_html"]

    # ── Gallery 模式：并行渲染多主题 ──
    if args.gallery:
        gallery_html = html
        gallery_footnote = footnote_html

        theme_map = {}
        for tid in GALLERY_THEMES:
            tp = THEMES_DIR / f"{tid}.json"
            if tp.exists():
                with open(tp, encoding="utf-8") as f:
                    theme_map[tid] = json.load(f)

        gallery_theme_ids = [tid for tid in GALLERY_THEMES if tid in theme_map]

        if not gallery_theme_ids:
            print("错误: 没有找到任何可用的画廊主题")
            sys.exit(1)

        print(f"\n画廊模式: 并行渲染 {len(gallery_theme_ids)} 个主题...")
        rendered_map = {}

        # 并行渲染（线程池）
        with ThreadPoolExecutor(max_workers=min(8, len(gallery_theme_ids))) as executor:
            futures = {
                executor.submit(
                    _render_single_theme, tid, theme_map[tid],
                    gallery_html, gallery_footnote
                ): tid
                for tid in gallery_theme_ids
            }
            for future in as_completed(futures):
                tid, rendered = future.result()
                rendered_map[tid] = rendered
                print(f"  ✓ {theme_map[tid].get('name', tid)} ({tid})")

        gallery_path = generate_gallery(
            rendered_map, theme_map, gallery_theme_ids,
            title, word_count, output_dir,
            recommended=args.recommend
        )

        gallery_path = gallery_path.resolve()
        gallery_url = gallery_path.as_uri()
        print(f"\n画廊页面: {gallery_path}")
        print(f"手动打开: {gallery_url}")

        if AUTO_OPEN and not args.no_open:
            opened = webbrowser.open(gallery_url)
            if opened:
                print("已尝试在浏览器中打开画廊")
            else:
                print("未能自动打开浏览器，请手动打开上面的文件路径或 file URL")

        print("\n完成! 当前浏览器会记住你上次选过的主题。")
        print("点击「复制内容到剪贴板 去公众号粘贴」即可复制 HTML。")
        return

    # ── 单主题模式（正文与脚注一并置于 wrapper 内，确保深色/浅底背景连贯）──
    combined_raw = html + ("\n" + footnote_html if footnote_html else "")
    full_article = inject_inline_styles(combined_raw, theme)
    full_article = convert_image_captions(full_article)

    # 保存纯文章 HTML
    article_path = output_dir / "article.html"
    article_path.write_text(full_article, encoding="utf-8")

    # 保存预览 HTML
    preview_path = output_dir / "preview.html"
    generate_preview(full_article, "", theme, title, word_count, preview_path)
    preview_path = preview_path.resolve()
    preview_url = preview_path.as_uri()
    print(f"\n排版成品: {preview_path}")
    print(f"手动打开: {preview_url}")

    if AUTO_OPEN and not args.no_open:
        opened = webbrowser.open(preview_url)
        if opened:
            print("已尝试在浏览器中打开预览")
        else:
            print("未能自动打开浏览器，请手动打开上面的文件路径或 file URL")

    print("\n完成! 在浏览器中点击「复制到微信」按钮，然后粘贴到公众号后台即可。")


if __name__ == "__main__":
    main()
