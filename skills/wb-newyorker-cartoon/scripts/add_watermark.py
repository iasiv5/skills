# -*- coding: utf-8 -*-
"""给成图叠公众号水印（`iasi.AI`）。出图后调用，不依赖生图模型写字。

用法：python add_watermark.py <输入图> <输出图> [--text TEXT]
落在底部角落（默认右下，压画就换左下），自动避开线稿；落在深色区域时自动换浅色字。
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont, ImageStat

# 手写体，贴近钢笔漫画的署名笔触。其它字体试过会失真：Ink Free 把句点画成逗号，
# French Script 把 AI 连成怪符号，换字体前先放大逐字核一遍。
FONT_DIR = r"C:\Windows\Fonts"
FONT_FILE = "segoepr.ttf"   # Segoe Print，Windows 自带
STYLE = dict(font=FONT_FILE, size_ratio=0.026, color=(40, 40, 40), tracking=0.04)


def font_dir():
    """字体目录。默认 Windows 字体目录，别的系统用环境变量 WATERMARK_FONT_DIR 指过去。"""
    return os.environ.get("WATERMARK_FONT_DIR") or FONT_DIR


def load_font(size):
    """加载手写体。找不到就明确报错——Pillow 找不到字体时会静默退回默认字体，
    水印照样叠上但不是手写体，那种失败没人看得出来。"""
    path = os.path.join(font_dir(), FONT_FILE)
    if not os.path.isfile(path):
        raise SystemExit(
            "缺字体文件：%s\n"
            "这是水印用的手写体（Segoe Print，Windows 自带）。"
            "字体在别的目录时，设环境变量 WATERMARK_FONT_DIR 指向那个目录。" % path)
    return ImageFont.truetype(path, size)

LIGHT_ON_DARK = (235, 235, 235)
DARK_THRESHOLD = 110
SIDE_MARGIN = 0.03
# 水印底边离画面底边最近 10%：生图工具的「AI 生成」角标贴底边长，高约占画面 6%
BOTTOM_SAFE = 0.10
# 最远 24%：再往上就跑到画面主体上去了。水印是署名，只待在角落
CORNER_TOP = 0.24
INK_LEVEL = 140      # 亮度低于此算线稿/墨
INK_MAX = 0.01       # 落点线稿占比上限：有线穿过就算压画
UNEVEN_MAX = 45      # 落点亮度的标准差上限：半黑半白的花底，什么颜色的字都有一半看不见


def measure(draw, text, font, tracking):
    widths = [draw.textlength(ch, font=font) for ch in text]
    return sum(widths) + tracking * font.size * (len(text) - 1), widths


def bg_luminance(im, box):
    """水印落点的平均亮度（0–255）。落点是深色时字要翻成浅色，否则看不见。"""
    r, g, b = im.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
    return 0.299 * r + 0.587 * g + 0.114 * b


def spot_score(gray, box):
    """给一个候选落点打分，返回 (线稿占比, 亮度标准差)。

    两个指标各管一件事：线稿占比管「有没有线穿过」——柔和的晕染再不匀也几乎没有深墨，
    线稿穿过一定有；标准差管「底色匀不匀」——纯黑纯白都小，半黑半白的花底很大，那种位置
    深字浅字都有一半看不见。两个都达标才算干净。
    """
    region = gray.crop(box)
    hist = region.histogram()
    total = sum(hist)
    ink = sum(hist[:INK_LEVEL]) / total if total else 0.0
    return ink, ImageStat.Stat(region).stddev[0]


def scan_corner(gray, h, x0, x1, size, pad):
    """在一个底角从下往上扫，找干净的一档。找到了立刻返回；否则返回线稿最少的那档。

    PIL 坐标原点在左上，y 越大越靠下。y1 是水印底边：从最贴角的位置（BOTTOM_SAFE）起，
    压画了才往上挪一档（y 减小），最高到 CORNER_TOP。
    """
    step = max(2, size // 3)
    y_start = h - int(h * BOTTOM_SAFE)
    y_min = h - int(h * CORNER_TOP)
    best = None          # 全局最匀的一档，兜底用
    uniform = None       # 底色匀（没有半黑半白）但有线稿的档里最贴角的
    y1 = y_start
    while y1 >= y_min:
        y_text = y1 - size
        ink, sd = spot_score(gray, (x0 - pad, y_text - pad, x1 + pad, y1 + pad))
        if best is None or sd < best[2]:
            best = (y_text, ink, sd)
        if sd <= UNEVEN_MAX and uniform is None:
            uniform = (y_text, ink, sd)
        if ink <= INK_MAX and sd <= UNEVEN_MAX:
            return y_text, ink, sd, True
        y1 -= step
    # 没有完全干净的：底色匀的优先（纯黑、纯白，浅字深字都放得下），取其中最贴角的；否则取最匀的
    return (uniform or best) + (False,)


def find_spot(gray, w, h, total, size, pad):
    """右下角找干净的底，不干净就换左下角。两个角都不干净时取线稿少的那个。"""
    margin = int(SIDE_MARGIN * w)
    right = (w - margin - total, w - margin)
    left = (margin, margin + total)
    y_r, ink_r, sd_r, ok_r = scan_corner(gray, h, right[0], right[1], size, pad)
    if ok_r:
        return right[0], right[1], y_r, ink_r, sd_r, True, "right"
    y_l, ink_l, sd_l, ok_l = scan_corner(gray, h, left[0], left[1], size, pad)
    if ok_l:
        return left[0], left[1], y_l, ink_l, sd_l, True, "left"
    # 兜底按标准差排，不按线稿占比：纯黑底全是深色像素，线稿占比是 1.0，但它是匀的，
    # 浅字放上去清楚；花底线稿占比可能只有一半，却一半字都看不见。匀不匀才是能不能放字的标准。
    if sd_l < sd_r:
        return left[0], left[1], y_l, ink_l, sd_l, False, "left"
    return right[0], right[1], y_r, ink_r, sd_r, False, "right"


def add_watermark(src, dst, text="iasi.AI"):
    s = STYLE
    im = Image.open(src).convert("RGB")
    gray = im.convert("L")
    w, h = im.size
    size = max(12, int(round(s["size_ratio"] * h)))
    font = load_font(size)
    # 在透明层上画，再整体合成，边缘才有抗锯齿
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    total, widths = measure(draw, text, font, s["tracking"])
    # 空隙取字高的一半：细线（椅腿、桌沿）像素占比低，但穿过水印照样脏，得留出看得见的距离
    pad = max(6, size // 2)
    x0, x1, y_text, ink, uneven, clean, side = find_spot(gray, w, h, total, size, pad)
    y1 = y_text + size
    # 先量落点亮度，深底翻浅字
    color = s["color"]
    lum = bg_luminance(im, (int(x0), int(y_text), int(x1), int(y1)))
    if lum < DARK_THRESHOLD:
        color = LIGHT_ON_DARK
    x = x0
    for ch, cw in zip(text, widths):
        draw.text((x, y_text), ch, font=font, fill=color + (255,))
        x += cw + s["tracking"] * font.size
    out = Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    out.save(dst, optimize=True)
    return dict(size=out.size, font_px=size, side=side, y=round(y_text / h, 3), ink=round(ink, 4), uneven=round(uneven, 1),
                clean=clean, bg_lum=round(lum), box=(int(x0), int(y_text), int(x1), int(y1)))


if __name__ == "__main__":
    import json
    ap = argparse.ArgumentParser(
        description="给成图叠公众号水印 iasi.AI（手写体）。落在底角，自动避开线稿；深色区域自动换浅色字。",
        epilog="需要 Pillow 和 Segoe Print 字体（segoepr.ttf，Windows 自带）；字体在别的目录时设环境变量 WATERMARK_FONT_DIR。")
    ap.add_argument("src", help="输入图路径")
    ap.add_argument("dst", help="输出图路径")
    ap.add_argument("--text", default="iasi.AI", help="水印文字，默认 iasi.AI")
    a = ap.parse_args()
    info = add_watermark(a.src, a.dst, a.text)
    print(json.dumps(info, ensure_ascii=False))
