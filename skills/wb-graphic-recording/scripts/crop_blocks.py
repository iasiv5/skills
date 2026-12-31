# -*- coding: utf-8 -*-
"""wb-graphic-recording 核验切块：按墨迹投影找出真实框，再按框裁切放大。

坐标是程序算的，不目测。先跑这个拿到每块的真实框，再用 --crop 填框裁。

用法：
  python crop_blocks.py <成图> --out <目录> [--gap-x 40] [--gap-y 6]
      缩整图到宽 1400 存 preview.png；按行投影找带、带内按列投影切块、块内收紧行；
      每块单独出一个 png（宽 ≤1400、高 ≤1700、最大 4 倍），文件名带预览框 x0-y0-x1-y1。
  python crop_blocks.py <成图> --out <目录> --crop 名:x0,y0,x1,y1 [...]
      按给定预览像素框裁（框从上一步的文件名或 --bands 输出里拿）。越界退出 2。
  python crop_blocks.py <成图> --out <目录> --bands X0,Y0,X1,Y1 [...]
      只打印某个区域内的行带（找标题和副题的分界、文字块的两行），不出图。

墨迹阈值：RGB 最小值 < 200 的像素算内容。装饰笔画会把行缝填满时，用 --bands 看每带的范围再手动分。
"""
import os
import sys

from PIL import Image

PREV_W = 1400
MAX_W, MAX_H, MAX_SCALE = 1400, 1700, 4.0
PAD = 10
INK = 200


def runs(flags, off, gap):
    """布尔序列切段，段间空隙 < gap 的合并。返回 [(start, end)]，end 不含，坐标已加 off。"""
    out, start, blank = [], None, 0
    for i, f in enumerate(flags):
        if f:
            if start is None:
                start = off + i
            blank = 0
        elif start is not None:
            blank += 1
            if blank >= gap:
                out.append((start, off + i - blank + 1))
                start, blank = None, 0
    if start is not None:
        out.append((start, off + len(flags)))
    return out


def load_ink(prev):
    w, h = prev.size
    px = prev.load()
    return [[1 if min(px[x, y]) < INK else 0 for x in range(w)] for y in range(h)]


def find_blocks(ink, gap_x, gap_y):
    h, w = len(ink), len(ink[0])
    blocks = []
    for y0, y1 in runs([any(r) for r in ink], 0, gap_y):
        cols = [any(ink[y][x] for y in range(y0, y1)) for x in range(w)]
        for x0, x1 in runs(cols, 0, gap_x):
            sub = [any(ink[y][x] for x in range(x0, x1)) for y in range(y0, y1)]
            for s in runs(sub, y0, gap_y):
                if (x1 - x0) >= 6 and (s[1] - s[0]) >= 6:
                    blocks.append((x0, s[0], x1, s[1]))
    return blocks


def save_crop(src, prev, out_dir, name, box):
    pw, ph = prev.size
    w, h = src.size
    x0, y0 = max(0, box[0] - PAD), max(0, box[1] - PAD)
    x1, y1 = min(pw, box[2] + PAD), min(ph, box[3] + PAD)
    real = (int(x0 * w / pw), int(y0 * h / ph), int(x1 * w / pw), int(y1 * h / ph))
    c = src.crop(real)
    scale = min(MAX_W / c.size[0], MAX_H / c.size[1], MAX_SCALE)
    c = c.resize((int(c.size[0] * scale), int(c.size[1] * scale)), Image.LANCZOS)
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, name + ".png")
    c.save(dst)
    print("%s  预览框 %s  出图 %dx%d  scale=%.2f" % (dst, box, c.size[0], c.size[1], scale))


def main(argv):
    if len(argv) < 4 or argv[2] != "--out":
        print(__doc__)
        return 2
    src_path, out_dir = argv[1], argv[3]
    rest = argv[4:]
    gap_x, gap_y = 40, 6
    crops, bands = [], []
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--gap-x":
            gap_x = int(rest[i + 1]); i += 2
        elif a == "--gap-y":
            gap_y = int(rest[i + 1]); i += 2
        elif a in ("--crop", "--bands"):
            i += 1
            while i < len(rest) and not rest[i].startswith("--"):
                (crops if a == "--crop" else bands).append(rest[i]); i += 1
        else:
            print("未知参数: %s" % a); return 2
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(os.path.dirname(os.path.abspath(src_path)), out_dir)

    src = Image.open(src_path).convert("RGB")
    os.makedirs(out_dir, exist_ok=True)
    prev_path = os.path.join(out_dir, "preview.png")
    if os.path.exists(prev_path):
        prev = Image.open(prev_path).convert("RGB")
    else:
        w, h = src.size
        prev = src.resize((PREV_W, int(h * PREV_W / w)), Image.LANCZOS)
        prev.save(prev_path)
    print("preview %dx%d  源 %dx%d" % (prev.size[0], prev.size[1], src.size[0], src.size[1]))
    ink = load_ink(prev)

    if bands:
        pw, ph = prev.size
        for spec in bands:
            x0, y0, x1, y1 = (int(v) for v in spec.split(","))
            if x0 < 0 or y0 < 0 or x1 > pw or y1 > ph or x0 >= x1 or y0 >= y1:
                print("越界: %s 预览 %dx%d" % (spec, pw, ph)); return 2
            rows = [any(ink[y][x] for x in range(x0, x1)) for y in range(y0, y1)]
            print("区域 %s 行带 (gap_y=%d):" % (spec, gap_y), runs(rows, y0, gap_y))
        return 0

    if crops:
        pw, ph = prev.size
        rc = 0
        for spec in crops:
            name, nums = spec.split(":")
            box = tuple(int(v) for v in nums.split(","))
            if box[0] < 0 or box[1] < 0 or box[2] > pw or box[3] > ph or box[0] >= box[2] or box[1] >= box[3]:
                print("越界: %s 预览 %dx%d" % (spec, pw, ph)); rc = 2; continue
            save_crop(src, prev, out_dir, name, box)
        return rc

    # 默认：自动切块
    bl = find_blocks(ink, gap_x, gap_y)
    for i, b in enumerate(bl, 1):
        save_crop(src, prev, out_dir, "blk%02d_%d-%d-%d-%d" % (i, b[0], b[1], b[2], b[3]), b)
    print("共 %d 块 (gap_x=%d gap_y=%d)" % (len(bl), gap_x, gap_y))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
