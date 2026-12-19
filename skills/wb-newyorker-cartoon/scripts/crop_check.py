# -*- coding: utf-8 -*-
"""出图核验的三件事：量四角暖差、缩整图、裁切放大有字的地方。纯 PIL。

用法：
  python crop_check.py <成图> --out <输出目录> [--preview 宽] [--crop 名:x0,y0,x1,y1 ...]

  --crop 的坐标是 0–1 的画面比例。在 preview.png 上量出像素坐标后，换算方式：
      比例 x = 像素 x ÷ preview 的宽      比例 y = 像素 y ÷ preview 的高
  preview 的宽高会在输出里打印。两轴除的基数不同，别除成原图的宽高。
  一条命令可以带多个 --crop，每块单独出一个 png。

输出：
  <输出目录>/preview.png            整图缩略图，宽默认 1400，ViewImage 能直接看
  <输出目录>/crop-<名>.png          裁切放大，宽 ≤ 1400 且高 ≤ 1700，两个上限同时卡

四角暖差：取四角 40x40 像素的空白块算 R−B 的均值。线是 10，超过就是牛皮纸色。
只作参考，纸感结论以目视为准——画面角落有线稿时这个数会失真。
"""
import argparse
import os

from PIL import Image

CORNER = 40            # 四角取样块的边长（像素）
PREVIEW_W = 1400       # 整图缩略图宽度
CROP_MAX_W = 1400      # 裁切图宽上限
CROP_MAX_H = 1700      # 裁切图高上限，和宽上限取较小的缩放比


def corner_warmth(im):
    """四角暖差（R−B）。返回 [(角名, (R, G, B), R−B), ...]。"""
    w, h = im.size
    boxes = [
        ("TL", (0, 0, CORNER, CORNER)),
        ("TR", (w - CORNER, 0, w, CORNER)),
        ("BL", (0, h - CORNER, CORNER, h)),
        ("BR", (w - CORNER, h - CORNER, w, h)),
    ]
    out = []
    for name, box in boxes:
        # 缩到 1x1 取均值，和 add_watermark.py 的 bg_luminance 同一写法，不依赖逐像素接口
        r, g, b = im.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
        out.append((name, (r, g, b), r - b))
    return out


def make_preview(im, dst, width):
    w, h = im.size
    s = width / float(w)
    im.resize((width, int(h * s)), Image.LANCZOS).save(dst)
    return int(h * s)


def make_crop(im, dst, box):
    """按比例裁切并放大。宽、高两个上限同时卡，窄长条不会被压掉。"""
    w, h = im.size
    x0, y0, x1, y1 = box
    c = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    s = min(CROP_MAX_W / float(c.size[0]), CROP_MAX_H / float(c.size[1]), 3.0)
    c = c.resize((int(c.size[0] * s), int(c.size[1] * s)), Image.LANCZOS)
    c.save(dst)
    return c.size, s


def parse_crop(spec):
    name, nums = spec.split(":")
    vals = [float(v) for v in nums.split(",")]
    if len(vals) != 4:
        raise argparse.ArgumentTypeError("--crop 要 4 个数：x0,y0,x1,y1，收到 %r" % spec)
    x0, y0, x1, y1 = vals
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise argparse.ArgumentTypeError("--crop 坐标要在 0–1 内且 x0<x1、y0<y1，收到 %r" % spec)
    return name, (x0, y0, x1, y1)


def main():
    ap = argparse.ArgumentParser(
        description="出图核验：四角暖差、整图缩略、裁切放大。",
        epilog="需要 Pillow。坐标是 0–1 画面比例。")
    ap.add_argument("src", help="成图路径")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--preview", type=int, default=PREVIEW_W, help="整图缩略图宽度，默认 1400")
    ap.add_argument("--crop", type=parse_crop, action="append", default=[],
                    metavar="名:x0,y0,x1,y1", help="裁切区域（0–1 比例），可多次")
    a = ap.parse_args()

    im = Image.open(a.src).convert("RGB")
    w, h = im.size
    os.makedirs(a.out, exist_ok=True)

    print("%s  %dx%d  ratio %.3f" % (os.path.basename(a.src), w, h, w / float(h)))
    for name, rgb, warm in corner_warmth(im):
        print("  %s  RGB(%.0f,%.0f,%.0f)  R-B=%.1f%s" % (
            name, rgb[0], rgb[1], rgb[2], warm, "  >10" if warm > 10 else ""))

    pv = os.path.join(a.out, "preview.png")
    ph = make_preview(im, pv, a.preview)
    print("  preview  %s  %dx%d" % (pv, a.preview, ph))

    for name, box in a.crop:
        dst = os.path.join(a.out, "crop-%s.png" % name)
        size, s = make_crop(im, dst, box)
        print("  crop %-12s %s  %dx%d  scale=%.2f" % (name, dst, size[0], size[1], s))


if __name__ == "__main__":
    main()
