#!/usr/bin/env python3
"""Regression tests for wechat-draft/scripts/format.py (pure Python stdlib unittest)."""

from __future__ import annotations

import builtins
import importlib.util
import json
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
THEMES_DIR = SKILL_DIR / "themes"
FORMAT_PY = SCRIPTS_DIR / "format.py"


def _make_stdlib_markdown_fallback() -> types.ModuleType:
    """Minimal stdlib Markdown -> HTML fallback when python-markdown is absent."""
    mod = types.ModuleType("markdown")

    def _inline(text: str) -> str:
        text = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>',
            text,
        )
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
        return text

    def _markdown(content: str, extensions: list[str] | None = None) -> str:
        lines = content.splitlines()
        out: list[str] = []
        in_code = False
        code_lines: list[str] = []
        in_ul = False

        def close_ul() -> None:
            nonlocal in_ul
            if in_ul:
                out.append("</ul>")
                in_ul = False

        for line in lines:
            if line.startswith("```"):
                close_ul()
                if not in_code:
                    in_code = True
                    code_lines = []
                else:
                    in_code = False
                    out.append("<pre><code>" + "\n".join(code_lines) + "</code></pre>")
                continue
            if in_code:
                code_lines.append(line)
                continue
            stripped = line.strip()
            if not stripped:
                close_ul()
                continue
            if stripped.startswith("- "):
                if not in_ul:
                    out.append("<ul>")
                    in_ul = True
                out.append(f"<li>{_inline(stripped[2:].strip())}</li>")
                continue
            close_ul()
            if stripped.startswith("### "):
                out.append(f"<h3>{_inline(stripped[4:].strip())}</h3>")
            elif stripped.startswith("## "):
                out.append(f"<h2>{_inline(stripped[3:].strip())}</h2>")
            elif stripped.startswith("# "):
                out.append(f"<h1>{_inline(stripped[2:].strip())}</h1>")
            elif stripped.startswith("> "):
                out.append(f"<blockquote><p>{_inline(stripped[2:].strip())}</p></blockquote>")
            else:
                out.append(f"<p>{_inline(stripped)}</p>")

        close_ul()
        return "\n".join(out)

    mod.markdown = _markdown  # type: ignore[attr-defined]
    return mod


def _load_format_module() -> types.ModuleType:
    """Import scripts/format.py without mutating config.json on disk."""
    if "markdown" not in sys.modules:
        try:
            import markdown  # noqa: F401
        except ModuleNotFoundError:
            sys.modules["markdown"] = _make_stdlib_markdown_fallback()

    real_open = builtins.open

    def _open_with_config_fallback(file, *args, **kwargs):
        if isinstance(file, (str, Path)):
            p = Path(file)
            if p.name == "config.json" and not p.exists():
                example = p.with_name("config.example.json")
                if example.exists():
                    return real_open(example, *args, **kwargs)
        return real_open(file, *args, **kwargs)

    spec = importlib.util.spec_from_file_location("wechat_draft_format", FORMAT_PY)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    with mock.patch("builtins.open", side_effect=_open_with_config_fallback):
        spec.loader.exec_module(module)
    return module


fmt = _load_format_module()

SAMPLE_MARKDOWN = """\
# 测试文章标题

这是一段包含**加粗重点**和`inline_code`的正文，附带裸链接 [https://arxiv.org/html/2612.38354v1](https://arxiv.org/html/2612.38354v1)。

## 小节标题

再附带一个正常锚文本链接：[ArXiv 论文主页](https://arxiv.org/abs/2612.38354)。

> 一段引用文字，用来检查 blockquote 样式注入。

- 第一条要点
- 第二条要点

```python
def ping():
    return "pong"
```
"""


class FormatRegressionTests(unittest.TestCase):
    def test_bare_and_equivalent_url_footnotes_deduplicated(self) -> None:
        raw_html = (
            '<p>论文地址：<a href="https://arxiv.org/html/2612.38354v1">'
            'https://arxiv.org/html/2612.38354v1</a></p>'
            '<p>等价写法：<a href="https://arxiv.org/html/2612.38354v1">'
            'arxiv.org/html/2612.38354v1/</a></p>'
        )
        processed, fn_html = fmt.extract_links_as_footnotes(raw_html)
        self.assertIn("[1]</sup>", processed)
        self.assertIn("[2]</sup>", processed)
        self.assertIn("[1] https://arxiv.org/html/2612.38354v1</p>", fn_html)
        self.assertIn("[2] https://arxiv.org/html/2612.38354v1</p>", fn_html)
        self.assertNotIn(
            "https://arxiv.org/html/2612.38354v1: https://arxiv.org/html/2612.38354v1",
            fn_html,
        )
        self.assertNotIn(
            "arxiv.org/html/2612.38354v1/: https://arxiv.org/html/2612.38354v1",
            fn_html,
        )

    def test_normal_anchor_text_link_keeps_label_and_url(self) -> None:
        raw_html = (
            '<p>详见 <a href="https://arxiv.org/html/2612.38354v1">ArXiv 论文原文</a>'
            ' 以及 <a href="https://example.com/docs">官方文档</a>。</p>'
        )
        processed, fn_html = fmt.extract_links_as_footnotes(raw_html)
        self.assertIn("ArXiv 论文原文<sup", processed)
        self.assertIn("[1] ArXiv 论文原文: https://arxiv.org/html/2612.38354v1</p>", fn_html)
        self.assertIn("[2] 官方文档: https://example.com/docs</p>", fn_html)

    def test_default_theme_is_wenyan_classic(self) -> None:
        self.assertEqual(fmt.DEFAULT_THEME, "wenyan-classic")
        example_cfg = json.loads((SKILL_DIR / "config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(example_cfg["settings"]["default_theme"], "wenyan-classic")

    def test_all_12_themes_render_valid_wechat_inline_html(self) -> None:
        theme_files = sorted(THEMES_DIR.glob("*.json"))
        self.assertEqual(
            len(theme_files),
            12,
            f"Expected 12 themes in {THEMES_DIR}, found {len(theme_files)}",
        )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            article_path = tmp_path / "sample.md"
            article_path.write_text(SAMPLE_MARKDOWN, encoding="utf-8")

            for theme_file in theme_files:
                theme_id = theme_file.stem
                with self.subTest(theme=theme_id):
                    theme = fmt.load_theme(theme_id)
                    out_dir = tmp_path / f"out-{theme_id}"
                    res = fmt.format_for_output(
                        SAMPLE_MARKDOWN,
                        article_path,
                        theme,
                        out_dir,
                        output_format="wechat",
                    )
                    article_html = res["html"]
                    footnote_html = res["footnote_html"]
                    self.assertTrue(article_html.strip())
                    self.assertIn('style="', article_html)
                    self.assertNotIn("<style", article_html.lower())
                    self.assertIn("[1] https://arxiv.org/html/2612.38354v1", footnote_html)
                    self.assertNotIn(
                        "https://arxiv.org/html/2612.38354v1: https://arxiv.org/html/2612.38354v1",
                        footnote_html,
                    )
                    self.assertIn(
                        "[2] ArXiv 论文主页: https://arxiv.org/abs/2612.38354",
                        footnote_html,
                    )


if __name__ == "__main__":
    unittest.main()
