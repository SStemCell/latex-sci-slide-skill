# latex-sci-slide

**简体中文** ｜ [English](README.en.md)

> 面向理工科研汇报的 LaTeX 幻灯片模板：**AI 写内容、你拖版式、xelatex 出 PDF**。
> 套模板出稿，不折腾设计；公式、三线表、矢量图、图注编号全部原生排版。

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![version](https://img.shields.io/badge/version-1.1.2-blue)](https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.1.2)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![LaTeX](https://img.shields.io/badge/engine-xelatex-008080.svg)](https://tug.org/texlive/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

![工作台](docs/screenshot-workbench.png)

## 这是什么

一套**固定外观**的 16:9 学术汇报模板 + 一条可视化排版流水线：

```
deck.json（内容）  →  浏览器工作台（拖毫米坐标）  →  out/deck.pdf（LaTeX 排版）
```

它不追求"任意设计"，而是把组会、答辩、学术报告这类**内容密度高、公式多、图表多**的汇报，
做成一套可复用的版式：标题栏、页脚、右上角徽标固定，字号全篇一套，你只需要关心讲什么。

## 为什么适合理工科

| 痛点 | 这里怎么做 |
|---|---|
| 公式要么截图、要么字号对不齐 | 行内 `$T_{\mathrm{c}}$`、行间 `formula` 块，**原生 LaTeX**，与正文同一套字体 |
| 单位被拉斜（`4.3 fm` 变成三个变量相乘） | 附注正体、单位留在数学外，按 APS/PRL 约定处理正体/斜体/粗体 |
| 三线表要手动画线 | `booktabs`：顶线 / 表头线 / 底线，无竖线，表头自动加粗 |
| 图糊、图注编号对不上 | 直接吃 **PDF 矢量图**；「图 1 / 表 1」由程序按顺序生成，不手写 |
| 一页一个字号，越写越乱 | 全篇一套字号（13 / 11.5 / 9 / 7.5 pt），越界自动夹回，逼你删句子而不是缩字 |
| 改一句话，整页错位 | 编译后按**实测高度**回写，下一轮按真实高度重排；块不会再互相压 |
| 想要单位/课题组标识 | 右上角徽标可换图、可改形状（圆/方/圆角）与大小，全篇同步 |

## 三步使用流程

| 步 | 你做什么 | AI 做什么 | 产出 |
|---|---|---|---|
| **① 大纲** | 给题目、听众、时长、已有结论和图表 | 拆页、把每页标题写成**可判真假的结论句**、写"这一页该有什么"的提示词 | `deck.json` 页骨架 + `大纲.md` |
| **② 排版** | 拖版式，或用一句话指挥 AI 改 | 先自动排一版；之后按你的指令改坐标、字号、块顺序 | `x / y / w / h`（毫米） |
| **③ 出稿** | 验收 | `build` 编译 + `check` 体检 | `out/deck.pdf` |

### 第一步：AI 搭大纲 → 你改大纲 → AI 补内容

```
你：帮我做 12 分钟的组会汇报，题目是「超导临界温度与能隙的关系」，
    结论有三条：……；手上有图 fig1.pdf 和一张三组样品的表。
```

AI 会产出 `deck.json` 的页骨架和一份 `大纲.md`（纯文字，方便你直接读改）：

```markdown
## 第 2 页
**标题**：临界温度由能隙与玻尔兹曼常数共同决定
**这一页要讲什么（提示词）**：先给结论式，再展开符号含义
**讲稿**：指路：先给结论，再解释 $T_c$ 为什么只依赖能隙比
```

你改的是**标题和提示词**——把"研究背景"改成"能隙比取 3.53 时临界温度与实测吻合"，
把"结果分析"改成"三组样品的 $T_c$ 随掺杂单调上升"。改完再让 AI：

```
你：按每页的提示词补齐正文、公式、表格和图注；一页一个论点，放不下就拆页。
```

> 判据只有一条：标题能不能被数据判真假。不能，就是栏目名，不是结论。

### 第二步：AI 先排一版 → 你拖，或用文字指挥

AI 先 `build` 一次，得到自动排版的初稿（窄块并排、整行块换行）。
然后打开工作台：

```bash
python deck.py serve demo 8772     # → http://127.0.0.1:8772
```

- **直接拖**：0.5mm 吸附、八向缩放、方向键微调；拖过的块会被记住，不再被自动排版冲掉。
- **或者用文字指挥 AI**：块编号就是沟通坐标——`第 3 页 A2 往上挪 5mm，图缩到 52mm 宽`。
- **改文字**：右侧「文字」把一页所有文字块列成一列直接改，`大纲.md` 随保存自动重写。
- **换图**：选中图片块 →「图片」，自动拷进 `figures/`，支持 PDF 矢量图。
- **交回 LaTeX**：点「LaTeX 自动排版」，把整页坐标还给引擎重排。

![内容页](docs/screenshot-content.png)

### 第三步：AI 出稿

```bash
python deck.py build demo     # → demo/out/deck.pdf（+ 每页 PNG + 实测高度）
python deck.py check demo     # 越界 / 重叠 / 压标题栏
```

`check` 不通过就不交付。`out/deck.tex` 是完整可编译的源码，可以单独拿走。

## 成品长这样

| 内容页（公式 + 图） | 结果页（三线表） |
|---|---|
| ![p2](docs/preview-2.png) | ![p3](docs/preview-3.png) |

## 工作台能做什么

| 操作 | 在哪 | 说明 |
|---|---|---|
| 拖框 / 八向缩放 | 画布 | 0.5mm 吸附，方向键微调 |
| 改字号 / 对齐 / 表格逐格编辑 | 右侧检查器 | 表格单元格直接改，不用碰 JSON |
| 改页标题 / 内容提示词 / 讲稿 | 「本页」 | 提示词是 AI 迭代的依据，会写进 `大纲.md` |
| 题目 / 副题 / 作者 / 单位 / 日期 | 「全局信息」 | 一处改，封面与全篇页脚同步 |
| 徽标形状 / 大小 / 换图 | 「徽标」 | 圆形 / 方形 / 圆角，6–20mm，全篇同步 |
| LaTeX 自动排版 | 「排版」 | 整页坐标交回引擎，包括你拖过的 |
| 元素 → 源码行 | 「源码」 | 定位到 `out/deck.tex` 第几行，可拉起 IDE |
| 真渲染对照 | 顶栏 | 把编译后的 PDF 叠在画布下核对 |
| 换图 | 选中图片块 | 支持 PNG/JPG/**PDF 矢量** |
| 调整页序 | 左侧列表拖拽 | 或点 ▲▼ |

## 安装

### 把下面这段直接发给 AI（推荐）

复制整段发给你的 AI 助手，它会自己装好并验证：

```text
请帮我安装 latex-sci-slide 技能（LaTeX 学术汇报模板），装 main 分支（发布版）：

1. git clone --branch main --depth 1 https://github.com/SStemCell/latex-sci-slide-skill.git ~/.workbuddy/skills/latex-sci-slide
   （用 Claude Code 的话，装到 ~/.claude/skills/latex-sci-slide）
2. 确认 SKILL.md 里的 version 是 1.1.2；不是就停下来告诉我
3. pip install -r requirements.txt
4. 检查 xelatex --version；没有就告诉我怎么装 TeX Live（含 ctex / beamer / textpos / unicode-math / booktabs）
5. 验证：python deck.py init /tmp/slide-demo && python deck.py build /tmp/slide-demo && python deck.py check /tmp/slide-demo
6. 回报：技能路径、版本号、验证结果（页数、有无告警）
```

装好后在任意会话里说「用 latex-sci-slide 做个组会汇报」即可触发。

### 分支说明

| 分支 | 用途 | 说明 |
|---|---|---|
| `main` | **发布版**（默认装这个） | 当前 `v1.1.2`，只放验证过的稳定版本 |
| `dev` | 开发版 | 新功能先进这里，可能不稳定；想试新东西再装它 |

想装开发版，把上面第 1 步的 `--branch main` 改成 `--branch dev`。

### 手动安装

```bash
git clone git@github.com:SStemCell/latex-sci-slide-skill.git
cd latex-sci-slide-skill
pip install -r requirements.txt
python deck.py init demo        # 建一个带示例内容的工程
python deck.py build demo       # 出 PDF
```

### 依赖

| 项 | 要求 |
|---|---|
| Python | 3.9+ |
| TeX | TeX Live 2020+ / MiKTeX：`xelatex`、`ctex`、`beamer`、`textpos`、`unicode-math`、`booktabs`、`calligra` |
| Python 包 | `pymupdf`、`Pillow` |
| 字体 | 中文楷体 + Times 系衬线体 |

`config/theme.json` 的 `fonts` 是候选链，按顺序取第一个已安装的，缺了自动退让：

| 平台 | 中文 | 西文 |
|---|---|---|
| Windows | `KaiTi`（自带） | `Times New Roman`（自带） |
| macOS | `Kaiti SC` | `Times New Roman` |
| Linux | `Noto Serif CJK SC`（`fonts-noto-cjk`） | `TeX Gyre Termes`（TeX Live 自带） |

Linux 上中文变方框时，装 `fonts-noto-cjk` 后 `fc-cache -fv` 再编译。

## 命令

| 命令 | 作用 |
|---|---|
| `python deck.py init <目录>` | 建工程：拷模板 + 徽标 + 示例 `deck.json` |
| `python deck.py serve <目录> [端口]` | 打开工作台（只绑 127.0.0.1） |
| `python deck.py build <目录>` | 编译 PDF + 逐页 PNG + 实测高度 |
| `python deck.py check <目录>` | 体检：越界 / 重叠 / 压标题栏 |
| `python deck.py outline <目录>` | 由 `deck.json` 重写 `大纲.md` |

Windows 可双击 `scripts/start-workbench.bat`：自动 `init` 一个 `demo/` 并打开浏览器。

## 工程目录

```
demo/
├── deck.json      ★ 内容 + 版式的唯一事实
├── figures/       图片素材
├── pic/           徽标（init 自动拷入）
├── scislide.sty   主题（init 自动拷入）
├── 大纲.md        生成物（每次保存重写）
└── out/
    ├── deck.tex   LaTeX 源码（可单独编译）
    ├── deck.pdf   交付物
    └── page-N.png 逐页渲染（真渲染对照用）
```

`deck.json` 最小结构：

```jsonc
{
  "meta": {"title": "…", "author": "…", "institute": "…", "date": "2026 年 12 月"},
  "pages": [
    {"kind": "cover", "notes": "开场怎么说"},
    {"kind": "content",
     "title": "一句可判真假的结论（≤26 字）",
     "blocks": [
       {"id": "A1", "type": "text",    "text": "完整句子，可含 $T_{\\mathrm{c}}$ 与 **重点**"},
       {"id": "C1", "type": "formula", "tex": "T_{\\mathrm{c}}=\\frac{2\\Delta}{k_{\\mathrm{B}}\\ln 2}"},
       {"id": "B1", "type": "image",   "path": "figures/fig1.png", "caption": "一句结论"},
       {"id": "D1", "type": "table",   "header_rows": 1, "colspec": "lccc",
        "rows": [["样品","$x$","$\\Delta$ (meV)"], ["A","0.05","1.2"]], "caption": "表注"},
       {"id": "E1", "type": "note",    "text": "注：口径 / 出处 / 单位"}
     ]},
    {"kind": "section", "title": "结果"},
    {"kind": "thanks",  "title": "Thanks!"}
  ]
}
```

块编号 `A` 文字 / `B` 图片 / `C` 公式 / `D` 表格 / `E` 附注——**编号就是沟通坐标**。

## 换成你自己的外观

| 想改 | 改哪里 |
|---|---|
| 主题色 | `config/theme.json` → `colors.brand`，并同步 `template/scislide.sty` 的 `\definecolor{scibrand}` |
| 徽标 | 工作台「徽标 → 换图片…」；或替换 `template/pic/mark_navy.png`、改 `logo.file` |
| 徽标形状/大小 | 工作台「徽标」面板（写入 `deck.json` 的 `meta.logo`，只影响这一个 deck） |
| 字体 | `config/theme.json` → `fonts` |
| 字号 / 版心 | `config/theme.json` → `sizes` / `layout` |

徽标可用 `python scripts/make_badge.py --brand 1F6FEB` 重新生成中性图形，再替换模板素材。

## 常见问题

**编译慢？** 单次 10–14 秒基本是 xelatex 启动开销，与页数无关，所以工作台不做"边拖边编"。
把 TeX Live 目录加入杀软排除项可明显改善。

**`fwrite: Invalid argument`，日志里没有 `!`？** `out/deck.pdf` 被 PDF 阅读器锁住了，关掉再编。

**中文标题不粗？** 楷体没有 bold 字形，模板用 `AutoFakeBold=2.2` 伪粗。

**改了 `deck.json` 但 PDF 没变？** 某页有手拖过的块（`auto:false`）会整页跳过自动排版，
点「LaTeX 自动排版」交回去。

更多真实故障排查见 [references/pitfalls.md](references/pitfalls.md)（每条都是真踩过的）。

## 项目结构

```
latex-sci-slide/
├── SKILL.md                 技能入口：流程与硬约束（AI 读这个）
├── deck.py                  跨目录 CLI
├── scislide_tex/            引擎：deck.json → tex → pdf
├── tools/editor/            可视化工作台（本地 HTTP）
├── template/                Beamer 主题、徽标、坐标标定样例
├── config/theme.json        颜色 / 字号 / 字体 / 版心 / 徽标
├── references/              写作规范：文案、数学、字体、版面、踩坑
├── examples/                示例 deck.json 与配图
└── scripts/                 启动脚本、徽标生成器
```

## 贡献

欢迎 issue / PR。分支模型：`dev` 开发，`main` 只放发布版本，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。
改引擎前请先读 [references/pitfalls.md](references/pitfalls.md)。

## License

[MIT](LICENSE)。`template/scislide.sty` 基于 beamer 的 `smoothbars` 外主题改写，
遵循其原始授权（LPPL / GPL 双许可）。
