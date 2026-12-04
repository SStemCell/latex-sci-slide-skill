# -*- coding: utf-8 -*-
"""命令行入口。

    python -m scislide_tex init   <项目目录>     建工程（拷模板 + 示例 deck.json）
    python -m scislide_tex build  <项目目录>     出 PDF（+ 每页 PNG + 实测高度）
    python -m scislide_tex check  <项目目录>     交付前体检
    python -m scislide_tex outline <项目目录>    由 deck.json 重新生成 大纲.md
    python -m scislide_tex serve  <项目目录>     打开可视化版式工作台
"""
import json
import os
import shutil
import sys

from . import build as B
from . import config as C
from . import outline as O


def _example():
    path = os.path.join(C.ROOT, "examples", "demo.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "init":
        d = args[0]
        B.init_project(d, _example())
        fig = os.path.join(C.ROOT, "examples", "figures")
        if os.path.isdir(fig):
            for f in os.listdir(fig):
                shutil.copy(os.path.join(fig, f), os.path.join(d, "figures", f))
        print("已建立工程：", os.path.abspath(d))
        return 0
    if cmd == "build":
        d = os.path.abspath(args[0])
        r = B.build(d, dpi=140)
        if not r.get("pdf"):
            print("编译失败：")
            print(r.get("log", "")[-2500:])
            return 1
        print("出稿：%s（%.1fs，%d 页）" % (r["pdf"], r["seconds"], r.get("page_count", 0)))
        deck = B.load(d)
        for w in r.get("warnings", []) + B.check(deck):
            print("  ! " + w)
        return 0
    if cmd == "check":
        d = os.path.abspath(args[0])
        deck = B.load(d)
        ws = B.check(deck)
        if not ws:
            print("体检通过：无越界、无重叠。")
        for w in ws:
            print("  ! " + w)
        return 0
    if cmd == "outline":
        d = os.path.abspath(args[0])
        p = O.write(d)
        print("已重写：", p)
        return 0
    if cmd == "serve":
        d = os.path.abspath(args[0])
        sys.path.insert(0, os.path.join(C.ROOT, "tools", "editor"))
        import server
        server.serve(d, port=int(args[1]) if len(args) > 1 else 8772)
        return 0
    print("未知命令：", cmd)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
