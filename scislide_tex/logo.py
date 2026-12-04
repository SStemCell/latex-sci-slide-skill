# -*- coding: utf-8 -*-
"""徽标合成：把任意图片按配置裁成圆形 / 方形 / 圆角，输出到 <项目>/out/.logo/。

为什么预合成而不是在 LaTeX 里 clip：
  · 不引入 tikz，任何 xelatex 环境都能编；
  · 画布（/api/logo）与 PDF 用同一张 PNG，看到的就是印出来的；
  · 换形状、换尺寸、换图片都只改参数，不动 tex。

配置来源（后者覆盖前者）：
  1. config/theme.json 的 "logo"（全局默认）
  2. deck.json 的 meta.logo（单个 deck 的覆盖，工作台改的就是这里）
"""
import hashlib
import os

from . import config as C

# 12.5mm 对应 900px（与模板素材同一分辨率）；上限防止超大图把编译拖慢
PX_PER_MM = 72
MAX_PX = 1800
CACHE_DIR = os.path.join("out", ".logo")


def cfg(deck=None):
    """合并 theme 默认值与 deck 级覆盖。"""
    base = dict(C.theme().get("logo") or {})
    over = ((deck or {}).get("meta") or {}).get("logo") or {}
    if isinstance(over, dict):
        base.update({k: v for k, v in over.items() if v is not None})
    # 兼容旧字段名
    if base.get("size_mm") is None:
        base["size_mm"] = base.get("diameter_mm") or 12.5
    base.setdefault("shape", "circle")
    base.setdefault("right_mm", 5.0)
    base.setdefault("top_mm", 1.5)
    base.setdefault("pad", 0)
    base.setdefault("bg", "")
    base.setdefault("ring", "")
    base.setdefault("show", True)
    return {k: v for k, v in base.items() if not str(k).startswith("_")}


def _resolve(project_dir, rel):
    """相对路径先按项目目录找，再退回技能模板目录（未 init 的工程也能编）。"""
    if not rel:
        return None
    p = str(rel).replace("\\", "/")
    if os.path.isabs(p):
        return p if os.path.isfile(p) else None
    for base in (project_dir, C.ROOT):
        cand = os.path.join(base, p)
        if os.path.isfile(cand):
            return cand
    return None


def _load(src):
    """读入源图。PDF 用 pymupdf 渲第一页（矢量源也能当徽标）。"""
    if src.lower().endswith(".pdf"):
        import pymupdf
        doc = pymupdf.open(src)
        try:
            pix = doc[0].get_pixmap(dpi=300)
            from io import BytesIO
            from PIL import Image
            return Image.open(BytesIO(pix.tobytes("png"))).convert("RGBA")
        finally:
            doc.close()
    from PIL import Image
    return Image.open(src).convert("RGBA")


def _hex(c, alpha=255):
    c = str(c).lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _shape_mask(size, shape, radius):
    """白色 = 保留，透明 = 裁掉。"""
    from PIL import Image, ImageDraw
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    if shape == "circle":
        d.ellipse([0, 0, size - 1, size - 1], fill=255)
    elif shape == "rounded":
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    else:                                   # square / none
        d.rectangle([0, 0, size - 1, size - 1], fill=255)
    return m


def compose(src_img, px, shape="circle", bg="", ring="", pad=0):
    """把源图放进 px×px 的画布：先铺底形，再等比 contain，最后按形状裁切。"""
    from PIL import Image, ImageDraw

    ss = 2                                   # 超采样
    N = max(64, int(px)) * ss
    canvas = Image.new("RGBA", (N, N), (0, 0, 0, 0))

    radius = int(N * 0.18) if shape == "rounded" else 0
    mask = _shape_mask(N, shape, radius)

    if bg:
        fill = Image.new("RGBA", (N, N), _hex(bg))
        fill.putalpha(mask)
        canvas = Image.alpha_composite(canvas, fill)

    # 等比缩放到内框
    inner = max(8, int(N * (1 - 2 * float(pad))))
    w, h = src_img.size
    scale = min(inner / float(w), inner / float(h))
    tw, th = max(1, int(w * scale)), max(1, int(h * scale))
    img = src_img.resize((tw, th), Image.LANCZOS)
    canvas.alpha_composite(img, ((N - tw) // 2, (N - th) // 2))

    # 形状裁切
    if shape in ("circle", "rounded", "square"):
        canvas.putalpha(mask)

    # 描边（可选）
    if ring:
        d = ImageDraw.Draw(canvas)
        lw = max(2, int(N * 0.014))
        box = [lw // 2, lw // 2, N - 1 - lw // 2, N - 1 - lw // 2]
        if shape == "circle":
            d.ellipse(box, outline=_hex(ring, 235), width=lw)
        elif shape == "rounded":
            d.rounded_rectangle(box, radius=radius, outline=_hex(ring, 235), width=lw)
        else:
            d.rectangle(box, outline=_hex(ring, 235), width=lw)

    return canvas.resize((int(px), int(px)), Image.LANCZOS)


def _prune(cache_dir, keep):
    """只留当前这一张，避免反复换图把 out/.logo 撑大。"""
    try:
        for f in os.listdir(cache_dir):
            if f != keep and f.startswith("logo-") and f.endswith(".png"):
                os.remove(os.path.join(cache_dir, f))
    except OSError:
        pass


def render(project_dir, deck=None):
    """返回 {"rel", "abs", "size_mm", "right_mm", "top_mm"}；不显示则返回 None。

    结果按（源图字节 + 形状 + 底色 + 描边 + 留白 + 像素）缓存，内容不变不重算。
    """
    c = cfg(deck)
    if not c.get("show", True):
        return None
    src = _resolve(project_dir, c.get("file"))
    if not src:
        return {"warn": "找不到徽标文件：%s（已跳过）" % c.get("file")}

    size_mm = float(c["size_mm"])
    # 小尺寸也按 900px 出图：放大到 20mm 仍清晰，且尺寸微调不会反复重算缓存
    px = min(MAX_PX, max(900, int(round(size_mm * PX_PER_MM))))

    with open(src, "rb") as f:
        head = f.read()
    key = hashlib.sha1(head + ("|%s|%s|%s|%s|%d" % (
        c["shape"], c.get("bg") or "", c.get("ring") or "",
        c.get("pad") or 0, px)).encode("utf-8")).hexdigest()[:16]
    name = "logo-%s.png" % key

    cache_dir = os.path.join(project_dir, CACHE_DIR)
    out = os.path.join(cache_dir, name)
    if not os.path.exists(out):
        os.makedirs(cache_dir, exist_ok=True)
        compose(_load(src), px, c["shape"], c.get("bg") or "", c.get("ring") or "",
                c.get("pad") or 0).save(out)
    _prune(cache_dir, name)

    return {"rel": CACHE_DIR.replace(os.sep, "/") + "/" + name, "abs": out,
            "size_mm": size_mm,
            "right_mm": float(c.get("right_mm", 5.0)),
            "top_mm": float(c.get("top_mm", 1.5))}


def info(deck=None, project_dir=None):
    """给不合成图的场景（例如只出 tex 预览）用的轻量信息。"""
    if project_dir:
        return render(project_dir, deck)
    c = cfg(deck)
    if not c.get("show", True):
        return None
    return {"rel": str(c.get("file") or "").replace("\\", "/"),
            "size_mm": float(c["size_mm"]),
            "right_mm": float(c.get("right_mm", 5.0)),
            "top_mm": float(c.get("top_mm", 1.5))}
