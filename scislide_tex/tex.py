# -*- coding: utf-8 -*-
r"""deck.json -> beamer(scislide) + textpos 的 .tex

坐标系：毫米，原点 = 页面左上角。
实测标定（见 template/calib/c.tex）：`textblock*` 在 beamer 里以页面左上角为原点，
(0,0)、(20,10) 落点误差为 0，所以 deck.json 的 x/y/w/h 可以直接写进 LaTeX。

排版规则（字号阶梯 / 一页一论点 / 重点词红色加粗 / 附注小字 / 三线表 / 图注编号）
与 references/ 下的说明一一对应；行内公式不渲图，直接是 $...$。
"""
import os
import re

from . import config as C

# ---------------------------------------------------------------- 文本标记

_BOLD_RED = re.compile(r"\*\*(.+?)\*\*", re.S)


def _blocks(s):
    """把 **重点** 换成 LaTeX 红色加粗。其余内容原样保留（内容本身就是 LaTeX）。"""
    def rep(m):
        return r"\textbf{\textcolor[HTML]{%s}{%s}}" % (C.color("accent"), m.group(1))
    return _BOLD_RED.sub(rep, s)


def _newlines(s):
    s = s.replace("\r\n", "\n")
    parts = [p.strip() for p in re.split(r"\n\s*\n", s.strip())]
    return r"\par ".join(_blocks(p).replace("\n", r"\par ") for p in parts if p)


def _parbox(content, width, size, lead, align="left", color=None, italic=False, bold=False):
    a = {"left": r"\raggedright", "center": r"\centering", "right": r"\raggedleft"}.get(align, r"\raggedright")
    style = (r"\bfseries" if bold else "") + (r"\itshape" if italic else "")
    col = r"\color[HTML]{%s}" % C.color(color) if color else ""
    return (r"\parbox[t]{%smm}{%s%s\fontsize{%s}{%s}\selectfont%s %s}" %
            (C.n(width), a, col, C.n(size), C.n(lead), style, content))


# ---------------------------------------------------------------- 块 -> 内容

def block_content(b, warns):
    """返回 (parbox 宽度, 内部 LaTeX)。"""
    t = b.get("type", "text")
    w = float(b.get("w") or (C.theme()["canvas"]["width_mm"] - 2 * C.theme()["layout"]["margin_x"]))

    if t in ("text", "note"):
        role = "note" if t == "note" else "body"
        s = C.size(role, b.get("size"))
        lead = s * C.theme()["line"].get(role, 1.4)
        body = _newlines(b.get("text") or b.get("latex") or "")
        color = b.get("color") or ("ink_soft" if t == "note" else "ink")
        # 附注不再用斜体：楷体本身没有真斜体（靠伪斜），且会把 fm/MeV 这类单位也拉斜，
        # 正体 + 深灰已经足够区分层级，也符合 APS「单位用正体」。
        return w, _parbox(body, w, s, lead, b.get("align", "left"), color,
                          italic=bool(b.get("italic")), bold=bool(b.get("bold")))

    if t == "formula":
        s = C.size("formula", b.get("size"))
        lead = s * 1.9
        tex = (b.get("tex") or b.get("latex") or "").strip()
        body = r"$\displaystyle %s$" % tex
        return w, _parbox(body, w, s, lead, b.get("align", "center"), "ink")

    if t == "table":
        s = C.size("table", b.get("size"))
        lead = s * C.theme()["line"]["table"]
        rows = b.get("rows") or []
        head = int(b.get("header_rows", 1))
        spec = b.get("colspec") or _auto_colspec(b)
        lines = []
        for i, row in enumerate(rows):
            cells = [(r"\textbf{%s}" % _blocks(str(c))) if i < head else _blocks(str(c)) for c in row]
            lines.append(" & ".join(cells) + r" \\")
            if head and i == head - 1 and len(rows) > head:
                lines.append(r"\midrule")
        bt = C.theme()["table"]
        tab = "\n".join([
            r"\setlength{\arrayrulewidth}{%.2fpt}" % bt["rule_top_pt"],
            r"\begin{tabular}{%s}" % spec,
            r"\toprule",
            "\n".join(lines),
            r"\bottomrule",
            r"\end{tabular}",
        ])
        inner = (r"\renewcommand{\arraystretch}{%.2f}%s" % (bt["arraystretch"], tab))
        caption = b.get("caption")
        if caption:
            n = _fig_counter(b, "table")
            inner = (r"\begin{minipage}{\linewidth}\centering %s\\[1.2mm]"
                     r"{\fontsize{%s}{%s}\selectfont\color[HTML]{%s}表 %d\quad %s}\end{minipage}" %
                     (inner, C.n(s * 0.82), C.n(s * 0.82 * 1.2), C.color("ink_soft"), n, _blocks(caption)))
        return w, _parbox(inner, w, s, lead, b.get("align", "center"), "ink")

    if t == "image":
        path = (b.get("path") or "").replace("\\", "/")
        h = b.get("h")
        opt = "width=%smm" % C.n(w)
        if h and b.get("keep_aspect", True):
            opt = "width=%smm,height=%smm,keepaspectratio" % (C.n(w), C.n(h))
        elif h:
            opt = "width=%smm,height=%smm" % (C.n(w), C.n(h))
        img = r"\includegraphics[%s]{%s}" % (opt, path)
        cap = b.get("caption")
        if cap:
            n = _fig_counter(b, "figure")
            img = (r"\begin{minipage}{\linewidth}\centering %s\\[1.2mm]"
                   r"{\fontsize{%s}{%s}\selectfont\color[HTML]{%s}图 %d\quad %s}\end{minipage}" %
                   (img, C.n(C.size("note")), C.n(C.size("note") * 1.25),
                    C.color("ink_soft"), n, _blocks(cap)))
        return w, img

    warns.append("未知块类型 %r（按 text 处理）" % t)
    return w, _parbox(_newlines(b.get("text") or ""), w, C.size("body"), C.size("body") * 1.42)


def _auto_colspec(b):
    rows = b.get("rows") or []
    if not rows:
        return "l"
    ncol = max(len(r) for r in rows)
    return "l" + "c" * (ncol - 1)


def _fig_counter(b, kind):
    return int(b.get("_num") or 0)


# ---------------------------------------------------------------- 版面流

_EST_CHARS_PER_MM = 0.42   # 11.5pt 楷体，约 2.4mm/字


def estimate_height(b):
    """没编译过时的粗估（只用于首次自动排版；编译后一律用实测值）。"""
    w = float(b.get("w") or 140)
    t = b.get("type", "text")
    s = C.size("body", b.get("size"))
    if t == "image":
        return float(b.get("h") or 30)
    if t == "table":
        rows = len(b.get("rows") or [])
        return max(6.0, rows * s * 0.45 + 4)
    text = b.get("text") or b.get("tex") or b.get("latex") or ""
    plain = re.sub(r"\$[^$]*\$", "x", text)
    cpl = max(6.0, w / (s * 0.353))          # 每行字符数
    lines = sum(max(1, int(len(p) / cpl) + 1) for p in plain.split("\n"))
    return max(4.0, lines * s * C.theme()["line"]["body"] * 0.353 + 1.2)


def flow(page, fits, cfg=None):
    """给缺坐标的块补位置：先按行装箱（同一行的窄块并排），放不下才换行。

    已经写了 x/y 的块原样保留 —— 人手拖过的位置优先于自动排版。
    """
    cfg = cfg or C.theme()["layout"]
    cw = C.theme()["canvas"]["width_mm"]
    left = cfg["margin_x"]
    full = cw - 2 * cfg["margin_x"]
    gap_x = cfg.get("column_gap", 4.0)
    y = cfg["body_top"]
    cur_x = left
    row_h = 0.0
    for b in page.get("blocks", []):
        w = float(b.get("w") or full)
        key = "%d:%s" % (page.get("_no", 0), b.get("id"))
        h = float(fits.get(key) or b.get("h") or estimate_height(b))
        b.setdefault("w", w)
        b.setdefault("h", round(h, 1))
        b["_lay_h"] = round(h, 2)
        if b.get("x") is None and b.get("y") is None:
            b["auto"] = True
        if not b.get("auto") and b.get("x") is not None and b.get("y") is not None:
            row_h = max(row_h, h)
            continue
        if cur_x + w > left + full + 0.1:          # 这一行放不下 -> 换行
            y += row_h + cfg["body_gap"]
            cur_x = left
            row_h = 0.0
        b["x"] = round(cur_x, 1)
        b["y"] = round(y, 1)
        cur_x += w + gap_x
        row_h = max(row_h, h)
        if w >= full - 0.5:                        # 整行块，后面必须换行
            y += row_h + cfg["body_gap"]
            cur_x = left
            row_h = 0.0
    return page


# ---------------------------------------------------------------- LaTeX 输出

def _font_chain(names, tmpl):
    """把候选字体名折成嵌套 \\IfFontExistsTF：取第一个装了的，最后一项无条件使用。

    这样同一份源码在 Windows（KaiTi / Times New Roman）、macOS（Kaiti SC）、
    Linux（Noto Serif CJK SC / TeX Gyre Termes）上都能编出来，不必改模板。
    """
    names = [n for n in (names or []) if n]
    if not names:
        return ""
    out = tmpl % names[-1]
    for name in reversed(names[:-1]):
        out = r"\IfFontExistsTF{%s}{%s}{%s}" % (name, tmpl % name, out)
    return out


def _preamble(deck):
    t = C.theme()
    meta = deck.get("meta", {})
    title = meta.get("title", "")
    sub = meta.get("subtitle", "")
    author = meta.get("author", "")
    inst = meta.get("institute", "")
    date = meta.get("date", "")
    fonts = t.get("fonts", {})
    mscale = C.n(t.get("math", {}).get("scale", 0.94), 2)
    latin_font = _font_chain(fonts.get("latin"), r"\setmainfont{%s}")
    math_font = _font_chain(fonts.get("math"), r"\setmathfont{%s}[Scale=" + mscale + "]")
    cjk_font = _font_chain(fonts.get("cjk"), r"\setCJKmainfont[AutoFakeBold=2.2]{%s}")
    return r"""\documentclass[aspectratio=169]{beamer}
\usepackage{ctex,hyperref}
\usepackage{amsmath,amssymb,graphicx,booktabs,array,calc,calligra}
\usepackage{fontspec}
\usepackage{unicode-math}
%% 字体：候选链来自 config/theme.json 的 fonts，缺哪个就自动退到下一项
%(latin_font)s
%% 数学按 APS/PRL 用 Times 族。Scale 略小于 1：同一 pt 下 Times 数学的
%% x-height 比楷体汉字显眼，1:1 会让行内公式"跳出来"。
%(math_font)s
%(cjk_font)s
%% 汉字与公式/拉丁之间的自动间距，默认 0.25em 偏松
\xeCJKsetup{CJKecglue={\hskip %(ecglue)sem plus 0.06em minus 0.04em}}
%% ---- APS 记法约定（见 references/math-style.md）----
\newcommand{\vect}[1]{\boldsymbol{#1}}        %% 三矢量：粗斜体，不用箭头
\newcommand{\Tr}{\operatorname{Tr}}           %% 多字母函数名一律正体
\newcommand{\dd}{\mathrm{d}}                  %% 微分 d 正体
\newcommand{\ee}{\mathrm{e}}                  %% 自然指数底正体
\newcommand{\ii}{\mathrm{i}}                  %% 虚数单位正体
\newcommand{\kB}{k_{\mathrm{B}}}              %% 玻尔兹曼常数
\allowdisplaybreaks
\usefonttheme{serif}
\usefonttheme{professionalfonts}
\usepackage{scislide}
\usepackage[absolute,overlay]{textpos}
\setlength{\TPHorizModule}{1mm}
\setlength{\TPVertModule}{1mm}
%% 关掉两件事：自动目录页（会打乱 页序=页码 的对应）、顶部导航条（改由标题栏承担）
\AtBeginSection[]{}
\AtBeginSubsection[]{}
\setbeamertemplate{headline}{}
\setbeamertemplate{navigation symbols}{}
\setbeamerfont{frametitle}{size=\fontsize{%(title_s)s}{%(title_l)s}\selectfont}
\setbeamerfont{title}{size=\fontsize{%(cov_s)s}{%(cov_l)s}\selectfont}
\setbeamerfont{subtitle}{size=\fontsize{%(sub_s)s}{%(sub_l)s}\selectfont}
\setbeamertemplate{blocks}[rounded][shadow=true]
\renewcommand{\arraystretch}{%(arraystretch)s}
\newsavebox{\bx}
\title{%(title)s}
\subtitle{%(sub)s}
\author{%(author)s}
\institute{%(inst)s}
\date{%(date)s}
\begin{document}
""" % dict(
        title=title, sub=sub, author=author, inst=inst, date=date,
        title_s=C.n(C.size("title")), title_l=C.n(C.size("title") * 1.18),
        cov_s=C.n(C.size("cover_title")), cov_l=C.n(C.size("cover_title") * 1.25),
        sub_s=C.n(C.size("cover_sub")), sub_l=C.n(C.size("cover_sub") * 1.35),
        latin_font=latin_font, math_font=math_font, cjk_font=cjk_font,
        ecglue=C.n(t.get("math", {}).get("ecglue", 0.18), 2),
        arraystretch="%.2f" % C.theme()["table"]["arraystretch"],
    )


def _logo_block(logo):
    """logo 由 scislide_tex.logo.render() 给出：已按形状/尺寸合成好，这里只负责放。"""
    if not logo or not logo.get("rel"):
        return ""
    cw = C.theme()["canvas"]["width_mm"]
    d = float(logo["size_mm"])
    right = float(logo["right_mm"])
    top = float(logo["top_mm"])
    return (r"\begin{textblock*}{%smm}(%smm,%smm)"
            r"\includegraphics[width=%smm]{%s}\end{textblock*}" %
            (C.n(d + 1), C.n(cw - right - d), C.n(top), C.n(d), logo["rel"]))


def _frame_content(page, fits, warns, pno=1):
    out = []
    blocks = page.get("blocks", [])
    # 1) 量测（必须在竖排模式、且在 textblock 之前）
    meas = []
    for b in blocks:
        if b.get("type") in ("text", "note", "formula", "table", "image"):
            w, inner = block_content(b, warns)
            meas.append(r"\sbox{\bx}{%s}\typeout{BOXFIT|%d|%s|\the\dimexpr\ht\bx+\dp\bx\relax}" %
                        (inner, pno, b.get("id", "x")))
    if meas:
        out.append(r"\setbox0=\vbox{%s}" % "".join(meas))
    # 2) 落笔
    for b in blocks:
        t = b.get("type")
        x, y = float(b.get("x") or 0), float(b.get("y") or 0)
        if t in ("text", "note", "formula", "table"):
            w, inner = block_content(b, warns)
            out.append(r"\begin{textblock*}{%smm}(%smm,%smm)%s\end{textblock*}" %
                       (C.n(w), C.n(x), C.n(y), inner))
        elif t == "image":
            w, inner = block_content(b, warns)
            out.append(r"\begin{textblock*}{%smm}(%smm,%smm)%s\end{textblock*}" %
                       (C.n(w), C.n(x), C.n(y), inner))
        elif t in ("rect", "rule"):
            col = C.color(b.get("fill", "brand"))
            w = float(b.get("w") or 10)
            h = float(b.get("h") or 1)
            out.append(r"\begin{textblock*}{%smm}(%smm,%smm)"
                       r"{\color[HTML]{%s}\rule{%smm}{%smm}}\end{textblock*}" %
                       (C.n(w), C.n(x), C.n(y), col, C.n(w), C.n(h)))
    return out


def serialize(deck, fits=None, logo=None):
    """deck -> .tex 文本。返回 (tex, warns)。"""
    fits = fits or {}
    warns = []
    fig_no = tab_no = 0
    for page in deck.get("pages", []):
        for b in page.get("blocks", []):
            if b.get("type") == "image" and b.get("caption"):
                fig_no += 1
                b["_num"] = fig_no
            elif b.get("type") == "table" and b.get("caption"):
                tab_no += 1
                b["_num"] = tab_no
    parts = [_preamble(deck)]
    for i, page in enumerate(deck.get("pages", []), 1):
        page.setdefault("blocks", [])
        page["_no"] = i
        manual = any(b.get("auto") is False for b in page["blocks"])
        if not manual:
            flow(page, fits)
        else:
            for b in page["blocks"]:
                b.setdefault("x", C.theme()["layout"]["margin_x"])
                b.setdefault("y", C.theme()["layout"]["body_top"])
                b.setdefault("w", C.theme()["canvas"]["width_mm"] - 2 * C.theme()["layout"]["margin_x"])
                b["_lay_h"] = float(fits.get("%d:%s" % (i, b.get("id"))) or b.get("h") or 0)
        kind = page.get("kind", "content")
        parts.append("\n%% ===== page %d (%s) =====" % (i, kind))
        if kind == "cover":
            parts.append(r"\begin{frame}{~}")
            parts.append(r"\titlepage")
            lg = _logo_block(logo)
            if lg:
                parts.append(lg)
            parts.append(r"\end{frame}")
        elif kind == "section":
            parts.append(r"\begin{frame}{%s}" % (page.get("title") or ""))
            parts.append(_logo_block(logo))
            parts.append(r"\vspace*{8mm}\begin{center}"
                         r"{\color[HTML]{%s}\fontsize{%s}{%s}\selectfont\bfseries %s}\end{center}" %
                         (C.color("brand"), C.n(C.size("section")), C.n(C.size("section") * 1.2),
                          page.get("title") or ""))
            if page.get("subtitle"):
                parts.append(r"\begin{center}{\color[HTML]{%s}\fontsize{%s}{%s}\selectfont %s}\end{center}" %
                             (C.color("ink_soft"), C.n(C.size("body")), C.n(C.size("body") * 1.4),
                              page["subtitle"]))
            parts.append(r"\end{frame}")
        elif kind == "thanks":
            parts.append(r"\begin{frame}{~}")
            parts.append(_logo_block(logo))
            parts.append(r"\vspace*{14mm}\begin{center}{\fontsize{%s}{%s}\selectfont\calligra %s}\end{center}" %
                         (C.n(C.size("thanks")), C.n(C.size("thanks") * 1.2), page.get("title", "Thanks!")))
            parts.append(r"\end{frame}")
        else:
            title = page.get("title", "")
            if len(re.sub(r"\$[^$]*\$", "", title)) > 34:
                warns.append("第 %d 页标题过长（>34 字），标题栏可能换行压到正文" % i)
            parts.append(r"\begin{frame}{%s}" % title)
            parts += _frame_content(page, fits, warns, i)
            lg = _logo_block(logo)
            if lg:
                parts.append(lg)
            parts.append(r"\end{frame}")
    parts.append(r"\end{document}")
    return "\n".join(parts) + "\n", warns
