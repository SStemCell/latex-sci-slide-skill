# -*- coding: utf-8 -*-
"""deck.json -> 大纲.md（纯文字版）。

deck.json 是唯一事实；大纲.md 是它的**可读投影**，每次保存时由工作台重写。
要改文字就在工作台里改（那里改的是 deck.json），这个文件跟着变，不要直接改它。

CLI:  python deck.py outline <项目目录>
"""
import os
import re


def _plain(s):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", s or "")


_KIND_TAIL = {"cover": "（封面）", "thanks": "（致谢）", "section": "（章节页）"}
_TYPE_NAME = {"text": "正文", "note": "附注", "formula": "公式",
              "image": "图", "table": "表", "rect": "色块"}


def _table_md(rows):
    if not rows:
        return []
    head = rows[0]
    out = ["  | " + " | ".join(str(c) for c in head) + " |",
           "  |" + "|".join(["---"] * len(head)) + "|"]
    for r in rows[1:]:
        out.append("  | " + " | ".join(str(c) for c in r) + " |")
    return out


def render(deck):
    meta = deck.get("meta", {}) or {}
    pages = deck.get("pages", []) or []
    L = []
    A = L.append

    A("# 汇报大纲（文字版）")
    A("")
    A("**题目**：%s" % meta.get("title", ""))
    A("")
    A("**副题**：%s" % meta.get("subtitle", ""))
    A("")
    A("**报告人 / 单位 / 时间**：%s ｜ %s ｜ %s" %
      (meta.get("author", ""), meta.get("institute", ""), meta.get("date", "")))
    A("")
    A("---")
    A("")

    intro = (meta.get("outline_intro") or "").strip()
    if intro:
        A(intro)
        A("")
        A("---")
        A("")

    for i, p in enumerate(pages, 1):
        kind = p.get("kind", "content")
        A("## 第 %d 页%s" % (i, _KIND_TAIL.get(kind, "")))
        A("")
        if kind == "content":
            A("**标题**：%s" % p.get("title", ""))
            if (p.get("prompt") or "").strip():
                A("")
                A("**这一页要讲什么（提示词）**：%s" % p["prompt"].strip())
            if (p.get("notes") or "").strip():
                A("")
                A("**讲稿**：%s" % p["notes"].strip())
        else:
            if (p.get("notes") or "").strip():
                A("**这一页讲什么**：%s" % p["notes"].strip())
            else:
                A("_（由模板自动生成，无正文块）_")

        blocks = p.get("blocks") or []
        if blocks:
            A("")
            A("**页上文字**：")
            A("")
            ordered = sorted(blocks, key=lambda z: (round(z.get("y") or 0), z.get("x") or 0))
            for b in ordered:
                t = b.get("type", "text")
                bid = b.get("id", "?")
                nm = _TYPE_NAME.get(t, t)
                if t in ("text", "note"):
                    A("- **`%s` %s**　%s" % (bid, nm, b.get("text", "")))
                elif t == "formula":
                    A("- **`%s` 公式**　$%s$" % (bid, b.get("tex", "")))
                elif t == "image":
                    A("- **`%s` 图**　`%s`　图注：%s" % (bid, b.get("path", ""), b.get("caption") or "（无）"))
                elif t == "table":
                    A("- **`%s` 表**　三线表，%d 行" % (bid, len(b.get("rows") or [])))
                    A("")
                    L.extend(_table_md(b.get("rows") or []))
                    if b.get("caption"):
                        A("")
                        A("  表注：%s" % b["caption"])
                A("")
        A("")
        A("---")
        A("")

    A("> 本文件由工作台自动生成（`deck.json` → `大纲.md`）。")
    A("> 要改文字请在工作台里改（右侧「编辑本页文字」），改完这里会同步更新；")
    A("> 直接改这个文件不会回流到 deck.json，下次保存会被覆盖。")
    A("")
    return "\n".join(L)


def write(project_dir, deck=None):
    """把大纲写到 <项目>/大纲.md。deck 省略时从 deck.json 读。"""
    if deck is None:
        import json
        with open(os.path.join(project_dir, "deck.json"), encoding="utf-8") as f:
            deck = json.load(f)
    path = os.path.join(project_dir, "大纲.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(deck))
    return path
