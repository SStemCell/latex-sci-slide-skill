# -*- coding: utf-8 -*-
"""生成右上角圆形徽标（中性标记，无任何单位信息）。

    python scripts/make_badge.py                      # 写到 template/pic/mark_navy.png
    python scripts/make_badge.py --out pic/my.png --brand 3434B4

徽标构图：深蓝圆底 + 浅蓝双环 + 白色"递增三柱"图形。
想换成自己的单位标记，直接替换 pic/mark_navy.png 即可（圆形、透明底、边长 ≥ 600px）。
"""
import argparse
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _hex(c, alpha=255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _shade(hex_color, factor):
    """factor < 1 变暗，> 1 变亮。"""
    c = hex_color.lstrip("#")
    rgb = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = [max(0, min(255, int(v * factor))) for v in rgb]
    return "%02X%02X%02X" % tuple(rgb)


def make(size=900, brand="3434B4", ring=None):
    ss = 4                              # 超采样，避免椭圆边缘发毛
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S // 2

    deep = _shade(brand, 0.62)          # 圆底：主题色压暗
    ring = ring or _shade(brand, 1.55)  # 环：主题色提亮

    # 圆底
    r = int(S * 0.5) - 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=_hex(deep))

    # 外环 / 内环
    for rr, w in ((0.472, 0.011), (0.408, 0.006)):
        rad = S * rr
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad],
                  outline=_hex(ring, 235), width=max(1, int(S * w)))

    # 白色图形：三根递增的柱 + 一条基线（"结果在往上走"）
    unit = S / 900.0
    bar_w, gap = int(46 * unit), int(34 * unit)
    heights = [int(118 * unit), int(188 * unit), int(258 * unit)]
    base_y = int(556 * unit)
    total = bar_w * 3 + gap * 2
    x = cx - total // 2
    for h in heights:
        d.rounded_rectangle([x, base_y - h, x + bar_w, base_y],
                            radius=int(12 * unit), fill=(255, 255, 255, 255))
        x += bar_w + gap
    d.rounded_rectangle([cx - total // 2 - int(14 * unit), base_y + int(16 * unit),
                         cx + total // 2 + int(14 * unit), base_y + int(16 * unit) + int(13 * unit)],
                        radius=int(6 * unit), fill=(255, 255, 255, 255))

    return img.resize((size, size), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description="生成圆形徽标 PNG")
    ap.add_argument("--out", default=os.path.join(ROOT, "template", "pic", "mark_navy.png"))
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--brand", default="3434B4", help="主题色，十六进制，不带 #")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    make(a.size, a.brand).save(a.out)
    print("已生成：%s（%dpx）" % (a.out, a.size))


if __name__ == "__main__":
    main()
