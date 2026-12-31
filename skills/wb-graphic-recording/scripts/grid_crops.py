# -*- coding: utf-8 -*-
"""场景块内切均匀网格（crop_blocks.py 自动切块被地面线连成一片时的兜底）。

用法：python grid_crops.py <成图> --out <目录> --box x0,y0,x1,y1 --rows R --cols C [--overlap 6] [--prefix 名]
  坐标是 crop_blocks.py 给出的预览框（1400 宽坐标系）。每格单独出图，宽 ≤1400、高 ≤1700、最大 4 倍。
"""
import os
import sys

from PIL import Image

MAX_W, MAX_H, MAX_SCALE = 1400, 1700, 4.0


def main(argv):
    if len(argv) < 4 or argv[2] != "--out":
        print(__doc__)
        return 2
    src_path, out_dir = argv[1], argv[3]
    rest = argv[4:]
    box, rows, cols, ov, prefix = None, 2, 3, 6.0, "g"
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--box":
            box = tuple(int(v) for v in rest[i + 1].split(",")); i += 2
        elif a == "--rows":
            rows = int(rest[i + 1]); i += 2
        elif a == "--cols":
            cols = int(rest[i + 1]); i += 2
        elif a == "--overlap":
            ov = float(rest[i + 1]); i += 2
        elif a == "--prefix":
            prefix = rest[i + 1]; i += 2
        else:
            print("未知参数: %s" % a); return 2
    if box is None:
        print(__doc__); return 2
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(os.path.dirname(os.path.abspath(src_path)), out_dir)

    src = Image.open(src_path).convert("RGB")
    w, h = src.size
    pw = 1400
    ph = int(h * pw / w)
    x0, y0, x1, y1 = box
    if x0 < 0 or y0 < 0 or x1 > pw or y1 > ph or x0 >= x1 or y0 >= y1:
        print("越界: %s 预览 %dx%d" % (box, pw, ph)); return 2
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    ex, ey = cw * ov / 100.0, ch * ov / 100.0
    os.makedirs(out_dir, exist_ok=True)
    for r in range(rows):
        for c in range(cols):
            gx0 = max(x0, int(x0 + c * cw - ex)); gy0 = max(y0, int(y0 + r * ch - ey))
            gx1 = min(x1, int(x0 + (c + 1) * cw + ex)); gy1 = min(y1, int(y0 + (r + 1) * ch + ey))
            real = (int(gx0 * w / pw), int(gy0 * h / ph), int(gx1 * w / pw), int(gy1 * h / ph))
            img = src.crop(real)
            scale = min(MAX_W / img.size[0], MAX_H / img.size[1], MAX_SCALE)
            img = img.resize((int(img.size[0] * scale), int(img.size[1] * scale)), Image.LANCZOS)
            name = "%s_r%dc%d_%d-%d-%d-%d" % (prefix, r + 1, c + 1, gx0, gy0, gx1, gy1)
            img.save(os.path.join(out_dir, name + ".png"))
            print("%s  预览框 (%d,%d,%d,%d)  出图 %dx%d  scale=%.2f" % (name, gx0, gy0, gx1, gy1, img.size[0], img.size[1], scale))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
