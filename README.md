# latex-sci-slide

**把科研汇报做成 LaTeX 排版的 PDF —— 文案由 AI 写，版式由你拖，出稿交给 xelatex。**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![LaTeX](https://img.shields.io/badge/engine-xelatex-008080.svg)](https://tug.org/texlive/)

它不是"一键生成 PPT"，而是一条**可控的三段流水线**：

```
deck.json（内容）  →  浏览器工作台（拖毫米坐标）  →  out/deck.pdf（LaTeX 排版）
```

公式是 `$...$` 原生排版，不是图片；表格是 booktabs 三线表；图注编号由程序生成；
字号全篇一套，塞不下就删句子——**不许缩字号**。

![预览](docs/preview-1.png)

## 为什么不用 pptx

| | python-pptx 生成 | 手写 beamer | 本项目 |
|---|---|---|---|
| 公式 | 渲成图片，缩放糊、改不动 | 原生 | **原生** |
| 版式微调 | 改代码里的坐标 | 改 tex，编译 10 秒才看到 | **浏览器里直接拖，所见即坐标** |
| 内容与版式分离 | 混在一份脚本里 | 混在一份 tex 里 | **`deck.json` 是唯一事实** |
| AI 参与 | 能写代码但改不动版式 | 写 tex 容易把版面写崩 | **AI 只动文字与块结构** |

核心设计：**毫米坐标系**。画布 160×90mm，与 PDF 一一对应（实测落点误差 0），
所以你拖到哪儿，LaTeX 就排到哪儿；编译后每块的真实高度回写 `meta.fits`，
下一轮自动排版按真实高度装箱，内容改了也不会互相压。

## 特性

- **一套字号，全篇统一**：标题 13 / 正文 11.5 / 表格 9 / 附注 7.5 pt，越界会被夹回区间。
- **公式原生**：行内 `$T_{\mathrm{c}}$`，行间 `formula` 块；按 APS/PRL 约定处理正体/斜体/单位。
- **三线表**：`header_rows` + `colspec`，顶线/表头线/底线，无竖线。
- **矢量图优先**：`\includegraphics` 直接吃 PDF，matplotlib 存 PDF 即可，缩放不糊。
- **可视化工作台**：拖拽/八向缩放/0.5mm 吸附、改字号对齐、逐格改表格、换图、看源码行号、真渲染对照。
- **防呆**：`check` 报越界/重叠/压标题栏；过期标签页 409 保护；手改 tex 不被静默覆盖。
- **徽标随便换**：圆形 / 方形 / 圆角一键切换，6–20mm 拖滑杆，可上传自己的图（PNG/JPG/PDF），全篇同步。
- **可换外观**：主题色、字体、字号、版心全在 `config/theme.json`，不用改引擎。

## 预览

| 内容页 | 结果页 |
|---|---|
| ![p2](docs/preview-2.png) | ![p3](docs/preview-3.png) |

## 安装

### 方式一：作为 AI 技能（推荐）

克隆到你的技能目录，重启会话即可被自动加载：

```bash
# WorkBuddy / Claude Code 等读取 SKILL.md 的客户端
git clone https://github.com/SStemCell/latex-sci-slide-skill.git ~/.workbuddy/skills/latex-sci-slide
# 或
git clone https://github.com/SStemCell/latex-sci-slide-skill.git ~/.claude/skills/latex-sci-slide
```

之后在任意会话里说「用 latex-sci-slide 做个组会汇报」即可。

### 方式二：当命令行工具用

```bash
git clone https://github.com/SStemCell/latex-sci-slide-skill.git
cd latex-sci-slide-skill
pip install -r requirements.txt
python deck.py init demo        # 建一个带示例内容的工程
python deck.py build demo       # 出 PDF
```

### 依赖

| 项 | 要求 |
|---|---|
| Python | 3.9+ |
| TeX | TeX Live 2020+ / MiKTeX，需要 `xelatex`、`ctex`、`beamer`、`textpos`、`unicode-math`、`booktabs`、`calligra` |
| Python 包 | `pymupdf`、`Pillow`（见 `requirements.txt`） |
| 字体 | 中文楷体 + Times 系衬线体（见下） |

**字体**：`config/theme.json` 的 `fonts` 是候选链，按顺序取第一个已安装的，缺了就自动退让。

| 平台 | 中文 | 西文 |
|---|---|---|
| Windows | `KaiTi`（系统自带） | `Times New Roman`（系统自带） |
| macOS | `Kaiti SC` | `Times New Roman` |
| Linux | `Noto Serif CJK SC`（`fonts-noto-cjk`） | `TeX Gyre Termes`（TeX Live 自带） |

Linux 上若中文变方框，装 `fonts-noto-cjk` 后 `fc-cache -fv` 再编译。

## 三步工作流

```bash
# ① 文案：AI 写 deck.json（或手写），一页一个论点
python deck.py init demo

# ② 版式：打开工作台，拖到满意
python deck.py serve demo 8772     # → http://127.0.0.1:8772

# ③ 出稿
python deck.py build demo          # → demo/out/deck.pdf
python deck.py check demo          # 交付前体检
```

Windows 用户可直接双击 `scripts/start-workbench.bat`：它会自动 `init` 一个 `demo/` 工程并打开浏览器。

工作台里能做的事（详见 [SKILL.md](SKILL.md)）：拖框改位置、改字号对齐、逐格改表格、
换图（支持 PDF 矢量图）、改标题/讲稿/内容提示词、一键交回 LaTeX 自动排版、
元素跳转到 `out/deck.tex` 对应行、把 PDF 叠在画布下做真渲染对照。

## 项目结构

```
latex-sci-slide/
├── SKILL.md                 技能入口：流程与硬约束（AI 读这个）
├── deck.py                  跨目录 CLI：init / serve / build / check / outline
├── scislide_tex/            引擎：deck.json → tex → pdf
│   ├── tex.py               序列化（坐标、公式、三线表、图注编号）
│   ├── build.py             编译、实测高度回写、体检、指纹
│   ├── outline.py           deck.json → 大纲.md
│   └── config.py            主题与字号解析
├── tools/editor/            可视化工作台（本地 HTTP，只绑 127.0.0.1）
├── template/
│   ├── scislide.sty         Beamer 主题：标题栏 / 页脚 / 徽标
│   ├── pic/mark_navy.png    右上角圆形徽标（中性图形，可替换）
│   └── calib/c.tex          坐标标定用最小样例
├── config/theme.json        颜色 / 字号 / 字体 / 版心 / 徽标参数
├── references/              写作规范：文案、数学、字体、版面、踩坑
├── examples/                示例 deck.json 与配图
└── scripts/                 启动脚本、徽标生成器
```

工程目录（`init` 后）：

```
demo/
├── deck.json      ★ 内容 + 版式
├── figures/       图片
├── pic/           徽标（init 自动拷入）
├── scislide.sty   主题（init 自动拷入）
├── 大纲.md        生成物（每次保存重写）
└── out/deck.tex   LaTeX 源码（可单独拿走编译）
    out/deck.pdf   交付物
```

## 换成你自己的外观

| 想改 | 改哪里 |
|---|---|
| 主题色 | `config/theme.json` → `colors.brand`，并同步 `template/scislide.sty` 的 `\definecolor{scibrand}` |
| 徽标 | 工作台「徽标 → 换图片…」；或替换 `template/pic/mark_navy.png`、改 `logo.file` |
| 徽标形状/大小 | 工作台「徽标」面板（圆形/方形/圆角 + 6–20mm），写入 `deck.json` 的 `meta.logo` |
| 字体 | `config/theme.json` → `fonts` |
| 字号 / 版心 | `config/theme.json` → `sizes` / `layout` |

徽标可用 `python scripts/make_badge.py --brand 1F6FEB` 重新生成，再换掉 `template/pic/mark_navy.png`。

## 常见问题

**编译很慢？** 单次 10–14 秒基本是 xelatex 启动开销，与页数无关，所以工作台不做"边拖边编"。
把 TeX Live 目录加入杀软排除项可以明显改善。

**`fwrite: Invalid argument`，日志里没有 `!`？** `out/deck.pdf` 被 PDF 阅读器锁住了，关掉再编。

**中文标题不粗？** 楷体没有 bold 字形，模板用 `AutoFakeBold=2.2` 伪粗。

**改了 `deck.json` 但 PDF 没变？** 工作台里某页有手拖过的块（`auto:false`）时会整页跳过自动排版，
点「LaTeX 自动排版」交回去。

更多真实故障排查见 [references/pitfalls.md](references/pitfalls.md)。

## 贡献

欢迎 issue / PR。改引擎前先读 `references/pitfalls.md`——里面每一条都是真踩出来的，
尤其是"实测高度回写"和"页序重映射"两处，改动容易连带出假重叠。

## License

[MIT](LICENSE)。`template/scislide.sty` 基于 beamer 的 `smoothbars` 外主题改写，
遵循其原始授权（LPPL / GPL 双许可）。

## 致谢

- [beamer](https://ctan.org/pkg/beamer) 与 `smoothbars` 外主题
- `ctex` / `xeCJK` / `unicode-math` / `textpos` / `booktabs`
- 排版规范部分参考 APS/PRL 的物理写作惯例
