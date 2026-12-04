# -*- coding: utf-8 -*-
"""任意目录下的入口（不依赖 cwd）。

    python <技能根>/deck.py init  <项目目录>
    python <技能根>/deck.py build <项目目录>
    python <技能根>/deck.py check <项目目录>
    python <技能根>/deck.py serve <项目目录> [端口]

之所以有这个文件：`python -m scislide_tex` 要求当前目录在技能根下，
换个目录就 ModuleNotFoundError。这里把技能根塞进 sys.path 再转发。
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from scislide_tex.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
