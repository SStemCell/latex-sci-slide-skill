# -*- coding: utf-8 -*-
"""deck.json -> .tex -> .pdf (+ 每页 PNG + 每块实测高度)

“所见即所得”的关键在这一条：
    **排版用的块高度，必须等于这次真正排出来的高度。**
内容一改，高度就变；如果还用上次的高度去摆位置，块就会互相压。
所以这里给每个块记一个 `_lay_h`（本次排版用了多高），编完拿实测值比对，
不一致就带着新高度再编一遍（只会多编一次，稳定后不再触发）。
"""
import hashlib
import json
import os
import shutil
import subprocess
import time

from . import config as C
from . import logo as logo_mod
from .tex import serialize

ROOT = C.ROOT
TEMPLATE = os.path.join(ROOT, "template")
_COPY = ("mark_navy.png",)

# 总页数直接写进计数器（原因见 references/pitfalls.md 第 4、15 条）
_GUARD = (r"\makeatletter\@ifundefined{c@totalframenumber}"
          r"{\newcounter{totalframenumber}}{}\makeatother")

# 记录「我们写出去的 deck.tex」的指纹，用来识别用户手改（见 tex_state）
STAMP = ".texsrc.json"
# 记录「这次编译对应的 deck.json 指纹」，供 pdf_info 判断 PDF 是否过期
PDFSTAMP = ".pdfsrc.json"


def make_tex(deck, fits=None, project_dir=None):
    """deck -> 最终要编译的 .tex 文本。

    build() 与工作台共用同一条路径，保证「源码里看到第几行」与真正编译的文件逐行一致。
    project_dir 给了才会把徽标按形状/尺寸预合成到 out/.logo/；没给就沿用原始文件。
    """
    if fits is None:
        fits = deck.get("meta", {}).get("fits", {})
    logo = logo_mod.render(project_dir, deck) if project_dir else logo_mod.info(deck)
    tex, warns = serialize(deck, fits, logo=logo)
    if logo and logo.get("warn"):
        warns.append(logo["warn"])
    tex = tex.replace(r"\begin{document}",
                      "\\begin{document}\n" + _GUARD + "\n" +
                      r"\setcounter{totalframenumber}{%d}" % len(deck.get("pages", [])), 1)
    return tex, warns


def stamp_tex(project_dir):
    """写盘后立刻记指纹。之后若 deck.tex 的哈希与记录不符，说明被人手改过。"""
    p = os.path.join(project_dir, "out", "deck.tex")
    if not os.path.exists(p):
        return
    with open(p, "rb") as f:
        sha = hashlib.sha1(f.read()).hexdigest()
    with open(os.path.join(project_dir, "out", STAMP), "w", encoding="utf-8") as f:
        json.dump({"sha": sha}, f)


def pdf_hash(deck):
    """只对「会影响 PDF」的部分取指纹。

    讲稿、内容提示词、outline_intro、fits 都不进 PDF，改它们不该让 PDF 变成"已过期"。
    """
    slim = {
        "meta": {k: (deck.get("meta") or {}).get(k)
                 for k in ("title", "subtitle", "author", "institute", "date")},
        "pages": [{"kind": p.get("kind"), "title": p.get("title"),
                   "blocks": [{k: v for k, v in b.items() if not str(k).startswith("_")}
                              for b in p.get("blocks", [])]}
                  for p in deck.get("pages", [])],
    }
    raw = json.dumps(slim, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _stamp_pdf(project_dir):
    """记下这次编译对应的内容指纹：内容没变，PDF 就不算过期。"""
    try:
        deck = load(project_dir)
        with open(os.path.join(project_dir, "out", PDFSTAMP), "w", encoding="utf-8") as f:
            json.dump({"sha": pdf_hash(deck)}, f)
    except Exception:
        pass


def pdf_stale(project_dir):
    """PDF 是否落后于 deck.json：优先比内容指纹，没有指纹再退回比修改时间。"""
    pdf = os.path.join(project_dir, "out", "deck.pdf")
    src = os.path.join(project_dir, "deck.json")
    if not (os.path.exists(pdf) and os.path.exists(src)):
        return False
    stamp = os.path.join(project_dir, "out", PDFSTAMP)
    if os.path.exists(stamp):
        try:
            with open(stamp, encoding="utf-8") as f:
                old = json.load(f).get("sha") or ""
            return bool(old) and old != pdf_hash(load(project_dir))
        except Exception:
            pass
    return os.path.getmtime(src) > os.path.getmtime(pdf)


def pdf_locked(project_dir):
    """out/deck.pdf 是否被别的程序占着（PDF 阅读器、预览面板都会锁住它）。

    Windows 上被占用时 xelatex 只会吐出 `fwrite: Invalid argument` 然后死掉，
    日志里没有任何 LaTeX 错误，极难定位——所以编译前先探一下。
    """
    p = os.path.join(project_dir, "out", "deck.pdf")
    if not os.path.exists(p):
        return False
    try:
        with open(p, "r+b"):
            return False
    except OSError:
        return True


def tex_state(project_dir):
    """返回 {"exists", "edited", "sha"}；edited=True 表示 deck.tex 已被外部改动。"""
    p = os.path.join(project_dir, "out", "deck.tex")
    if not os.path.exists(p):
        return {"exists": False, "edited": False, "sha": ""}
    with open(p, "rb") as f:
        cur = hashlib.sha1(f.read()).hexdigest()
    rec = ""
    s = os.path.join(project_dir, "out", STAMP)
    if os.path.exists(s):
        try:
            with open(s, encoding="utf-8") as f:
                rec = json.load(f).get("sha") or ""
        except Exception:
            rec = ""
    return {"exists": True, "edited": bool(rec) and cur != rec, "sha": cur}


def init_project(project_dir, deck=None):
    """建工程：拷 scislide.sty / pic，写 deck.json。"""
    project_dir = os.path.abspath(project_dir)
    os.makedirs(os.path.join(project_dir, "figures"), exist_ok=True)
    os.makedirs(os.path.join(project_dir, "out"), exist_ok=True)
    shutil.copy(os.path.join(TEMPLATE, "scislide.sty"), os.path.join(project_dir, "scislide.sty"))
    pic_src = os.path.join(TEMPLATE, "pic")
    pic_dst = os.path.join(project_dir, "pic")
    os.makedirs(pic_dst, exist_ok=True)
    for f in _COPY:
        src = os.path.join(pic_src, f)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(pic_dst, f))
    if deck is not None:
        with open(os.path.join(project_dir, "deck.json"), "w", encoding="utf-8") as fp:
            json.dump(deck, fp, ensure_ascii=False, indent=2)
    return project_dir


def load(project_dir):
    with open(os.path.join(project_dir, "deck.json"), encoding="utf-8") as f:
        return json.load(f)


def save(project_dir, deck):
    clean = json.loads(json.dumps(deck))          # 深拷贝，避免污染调用方
    for page in clean.get("pages", []):
        page.pop("_no", None)
        for b in page.get("blocks", []):
            b.pop("_lay_h", None)
    with open(os.path.join(project_dir, "deck.json"), "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=2)


def _run_xelatex(project_dir):
    return subprocess.run(
        ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
         "-output-directory=out", "out/deck.tex"],
        cwd=project_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _parse_fits(stdout):
    fits = {}
    for line in (stdout or "").splitlines():
        if line.startswith("BOXFIT|"):
            try:
                _, pno, bid, val = line.split("|", 3)
                fits["%s:%s" % (pno, bid)] = round(float(val.replace("pt", "").strip()) * 25.4 / 72.27, 2)
            except ValueError:
                pass
    return fits


def build(project_dir, dpi=140, do_pdf=True, persist=True, _retry=True):
    project_dir = os.path.abspath(project_dir)
    out = os.path.join(project_dir, "out")
    os.makedirs(out, exist_ok=True)

    deck = load(project_dir)
    fits = deck.get("meta", {}).get("fits", {})
    tex, warns = make_tex(deck, fits, project_dir)

    # 本次排版用了多高（页号:块号 -> mm）
    lay = {}
    for i, page in enumerate(deck.get("pages", []), 1):
        for b in page.get("blocks", []):
            if b.get("_lay_h") is not None:
                lay["%d:%s" % (i, b.get("id"))] = b["_lay_h"]

    tex_path = os.path.join(out, "deck.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex)
    stamp_tex(project_dir)
    if persist:
        save(project_dir, deck)

    res = {"tex": tex_path, "pdf": None, "pages": [], "seconds": 0,
           "fits": fits, "warnings": warns, "log": ""}
    if not do_pdf:
        return res

    if pdf_locked(project_dir):
        res["error"] = "out/deck.pdf 正被别的程序占用（PDF 阅读器 / 预览面板），先关掉再编译"
        res["log"] = ("out/deck.pdf 无法写入：它被另一个进程锁住了。\n"
                      "Windows 上这时 xelatex 只会报 `fwrite: Invalid argument`，"
                      "看起来像 LaTeX 崩了，其实是文件没关。")
        return res

    t0 = time.time()
    proc = _run_xelatex(project_dir)
    res["seconds"] = round(time.time() - t0, 2)

    pdf_path = os.path.join(out, "deck.pdf")
    if proc.returncode != 0 or not os.path.exists(pdf_path):
        res["error"] = "xelatex failed"
        res["log"] = (proc.stdout or "")[-4000:]
        return res

    res["pdf"] = pdf_path
    new_fits = _parse_fits(proc.stdout) or fits
    res["fits"] = new_fits

    drift = [k for k, v in lay.items() if k in new_fits and abs(new_fits[k] - v) > 0.35]
    if drift and _retry:
        d2 = load(project_dir)
        d2.setdefault("meta", {})["fits"] = new_fits
        save(project_dir, d2)
        r2 = build(project_dir, dpi=dpi, do_pdf=True, persist=persist, _retry=False)
        r2["warnings"] = warns + r2.get("warnings", []) + \
            ["内容高度有变化，已按实测高度重排一次（%d 个块）" % len(drift)]
        return r2

    if persist:
        _stamp_pdf(project_dir)

    if new_fits and persist:
        d3 = load(project_dir)
        d3.setdefault("meta", {})["fits"] = new_fits
        save(project_dir, d3)

    try:
        import pymupdf
        doc = pymupdf.open(pdf_path)
        for i, page in enumerate(doc):
            p = os.path.join(out, "page-%d.png" % (i + 1))
            page.get_pixmap(dpi=dpi).save(p)
            res["pages"].append(p)
        res["page_count"] = len(doc)
    except Exception as e:  # pragma: no cover
        res["log"] += "\n[png] %s" % e

    return res


def check(deck):
    """交付前体检：越界 / 重叠 / 压标题栏。"""
    warns = []
    t = C.theme()
    W, H = t["canvas"]["width_mm"], t["canvas"]["height_mm"]
    fits = deck.get("meta", {}).get("fits", {})
    for i, page in enumerate(deck.get("pages", []), 1):
        blocks = [b for b in page.get("blocks", []) if b.get("type") != "rect"]
        for b in blocks:
            x, y = float(b.get("x") or 0), float(b.get("y") or 0)
            w = float(b.get("w") or 0)
            h = float(fits.get("%d:%s" % (i, b.get("id"))) or b.get("h") or 0)
            if x < 0 or y < 0 or x + w > W + 0.2 or y + h > H + 0.2:
                warns.append("p%d %s 越界: x=%.1f y=%.1f w=%.1f h=%.1f" % (i, b.get("id"), x, y, w, h))
            if y < t["layout"]["body_top"] - 0.5:
                warns.append("p%d %s 压到标题栏: y=%.1f < %.1f" % (i, b.get("id"), y, t["layout"]["body_top"]))
        for a in range(len(blocks)):
            for c in range(a + 1, len(blocks)):
                A, B = blocks[a], blocks[c]
                ha = float(fits.get("%d:%s" % (i, A.get("id"))) or A.get("h") or 0)
                hb = float(fits.get("%d:%s" % (i, B.get("id"))) or B.get("h") or 0)
                ox = min(A.get("x", 0) + A.get("w", 0), B.get("x", 0) + B.get("w", 0)) - max(A.get("x", 0), B.get("x", 0))
                oy = min(A.get("y", 0) + ha, B.get("y", 0) + hb) - max(A.get("y", 0), B.get("y", 0))
                if ox > 0.8 and oy > 0.8:
                    warns.append("p%d %s 与 %s 重叠 (%.1f×%.1f mm)" % (i, A.get("id"), B.get("id"), ox, oy))
    return warns
