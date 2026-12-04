---
name: latex-sci-slide
version: 1.1.0
description: >
  【LaTeX 出稿 · 科研汇报】把组会/答辩/学术报告做成 PDF：先写内容（deck.json）→
  在可视化工作台里拖版式（毫米坐标）→ 一次编译出 LaTeX 排版的 PDF。
  行内公式、行间公式、三线表、图片、图注全部原生排版，不渲图。
  触发词：做汇报PPT、组会、答辩、学术报告、LaTeX 幻灯片、beamer、出 PDF。
license: MIT
---

# 科研汇报 · LaTeX 出稿

这个 skill **不是"生成任意幻灯片"**，而是把内容模块化地套进**一个固定模板**，
用 LaTeX 排版、出 PDF。外观参数在 `config/theme.json`，本文件只管**流程与规矩**。

## 三条铁律

1. **产出永远是 `.pdf`**（同时保留可再编译的 `out/deck.tex`）。
   不交付 pptx、不交付截图。PDF 里的字是 LaTeX 排的，不是转曲、不是图。
2. **没有 `deck.json` 不许出稿**。内容先行、版式后调、最后编译。
3. **文字由 AI 改，版式由人改**。AI 只写 `deck.json` 的文字与块结构；
   坐标由引擎先自动排（`auto`），人拖过之后 `auto=false`，以后重编译不再覆盖。

## 依赖

| 项 | 要求 |
|---|---|
| Python | 3.9+ |
| TeX | TeX Live 2020+ / MiKTeX，需 `xelatex`、`ctex`、`beamer`、`textpos`、`unicode-math`、`booktabs` |
| 字体 | 中文楷体（Windows `KaiTi`／macOS `Kaiti SC`／Linux `Noto Serif CJK SC`）、Times 系衬线体；缺字体时按 `config/theme.json` 的 `fonts` 顺序自动退让 |
| Python 包 | `pymupdf`（渲染逐页 PNG、预览 PDF 图）、`Pillow`（读图片尺寸、生成徽标） |

## 流程（三步，顺序不可跳）

| 步 | 产出 | 谁来做 |
|---|---|---|
| ① 文案 | `deck.json`：页面、块、公式、表格、图注、讲稿 | AI 写，用户提意见 |
| ② 版式 | 同一个 `deck.json` 里的 `x/y/w/h`（毫米） | **用户在工作台里拖** |
| ③ 出稿 | `out/deck.pdf` + 每页 PNG + 实测高度 | AI 执行命令 |

```bash
# 下文的 <skill> 指本仓库的绝对路径，例如 ~/.workbuddy/skills/latex-sci-slide
python <skill>/deck.py init  <项目目录>        # 建工程（拷 scislide.sty + pic + 示例）
python <skill>/deck.py serve <项目目录> 8772   # 打开工作台 http://127.0.0.1:8772
python <skill>/deck.py build <项目目录>        # 出 PDF
python <skill>/deck.py check <项目目录>        # 体检：越界 / 重叠 / 压标题栏
```

> `deck.py` 是跨目录入口：**当前目录在哪都行**。
> 只有在技能根目录下才可以简写成 `python -m scislide_tex ...`。
> Windows 双击 `scripts/start-workbench.bat` 可直接起一个带示例的工作台。

**工作台里能做的事**：

| 操作 | 在哪 | 说明 |
|---|---|---|
| 拖框改位置 / 八向缩放 | 画布 | 0.5mm 吸附，方向键微调 |
| 改字号 / 对齐 / 表格逐格编辑 | 右侧检查器 | — |
| **改页标题** | 「本页」 | 结论句、≤26 字 |
| **内容提示词** | 「内容提示词」 | 这一页"应该有什么"，AI 迭代以它为准；会写进 `大纲.md` |
| **讲稿** | 「讲稿」 | 现场怎么说，不进入 PDF |
| **题目/副题/作者/单位/日期** | 「全局信息」 | 一处改，封面与全篇页脚（左下作者、右下单位）同步 |
| **LaTeX 自动排版** | 「排版」 | 把本页（或整篇）**所有**块的坐标交回 `flow()` 重排，包括你拖过的；没有锁定 |
| **改文字 / 看大纲** | 「文字」 | 一页所有文字块列成一列直接改；`大纲.md` 保存时自动重写 |
| **元素 → 源码行** | 「源码」 | 显示该块在 `out/deck.tex` 的第几行，可只读查看，也可拉起 IDE 改 |
| **换图** | 选中图片块 →「图片」 | 弹系统文件对话框选图，自动复制进 `figures/` 并重设高度；**支持 PDF 矢量图** |
| **徽标形状/大小/换图** | 「徽标」 | 圆形/方形/圆角一键切换、6–20mm 拖滑杆、上传自己的图；**全篇所有页同步** |
| 保存 | `Ctrl/Cmd+S` | 立刻落盘并提示（平时输入 0.5s 自动存） |
| 打开 PDF | 顶栏右侧 | 刷新页面也会扫 `out/deck.pdf` 恢复按钮与"编译于几点"；文件不在就报错 |
| 拖拽左侧页列表调整页序 | 左侧 | 或点 ▲▼；切「真渲染对照」把 PDF 叠在画布下核对 |

**图片**：`\includegraphics` 直接吃 PDF，所以矢量图请给 PDF（matplotlib 存 `figures/xxx.pdf` 即可），
编译后仍是矢量、缩放不糊；PNG/JPG 会按 150–300 dpi 栅格化。换图时引擎把文件拷进 `figures/`
（同名且内容相同则复用，不产生 `_1`、`_2` 碎片），并按原图比例重算块高。
画布无法显示 PDF，服务端用 pymupdf 渲第一页做预览（缓存于 `out/.preview/`）。

**编辑器打开方式**：默认**留空**，由用户在「源码 → 程序 → 浏览…」里指定 .exe，
配置存在 `tools/editor/prefs.json`（`editorPath` / `editorArgs`）。
不自动猜——`code` 这类命令名常被别的 IDE 抢占（实测会拉起同名的另一个编辑器），猜错比不猜更麻烦。
参数模板里 `{file}` / `{line}` 会被替换，VS Code / Cursor 用 `-g {file}:{line}`。

> **拉起 IDE 有条件**：工作台必须跑在用户自己的会话里（双击 `scripts/start-workbench.bat`）。
> 若服务是由受限环境（agent 沙箱）启动的，它 fork 的进程**不能执行工作区里的二进制**——
> ShellExecute 照样返回成功，但窗口不会出现。判别方法：把 `notepad.exe` 拷进项目目录再拉起，
> 起不来就是执行策略按路径拦截，与编辑器无关。

**`大纲.md` 是生成物**：`deck.json` 是唯一事实，`deck.py outline <项目>` 或工作台每次保存都会重写它。
改文字请在工作台里改，直接改 .md 不会回流。

> **过期标签页保护**：每次保存带 `X-Deck-Rev`（deck.json 的 sha1）。若磁盘已被别的窗口改过，
> 保存返回 409，前端停止自动保存并提示刷新——否则一个开着不动的旧标签页会把新内容抹掉。

> 手改 `out/deck.tex` 不会被下次编译悄悄覆盖：引擎给写出的 tex 记了指纹
> （`out/.texsrc.json`），发现被外部改动就**直接编译你改过的版本**，并在顶栏亮
> 「手改 tex 生效中」；点「恢复生成」才回到从 `deck.json` 重新生成。

## 在别的项目里怎么调

三种方式，从"最自动"到"最手动"：

1. **作为技能自动触发（推荐）**：把本仓库 `git clone` 到你的技能目录
   （如 `~/.workbuddy/skills/latex-sci-slide` 或 `~/.claude/skills/latex-sci-slide`），
   在任意会话里说"用 latex-sci-slide 做个组会汇报"即可。
   *新装的技能要下一次会话才会被加载。*
2. **命令行（不依赖对话）**：在任意目录执行
   `python <skill>/deck.py build <项目目录>`。适合挂到批处理、定时任务、或别的 agent 里。
3. **项目级隔离**：把本仓库拷到 `<项目>/.workbuddy/skills/latex-sci-slide`，只在该项目生效
   （注意：拷一份就有两份，改模板时容易分叉）。

## 项目目录

```
<项目>/
├── deck.json      ★ 内容 + 版式的唯一事实
├── figures/       图片素材
├── pic/           模板素材（徽标，init 时自动拷入）
├── scislide.sty   模板样式（init 时自动拷入，别改）
└── out/
    ├── deck.tex       LaTeX 源码（可单独拿走编译）
    ├── deck.pdf       交付物
    └── page-N.png     逐页渲染（工作台的"真渲染对照"用）
```

## 硬约束（违反即返工）

| 项 | 规定 |
|---|---|
| 字号 | **全篇一套**：标题 13 / 正文 11.5 / 表格 9 / 附注 7.5 / 公式 11.5（pt），见 `sizes` |
| 字体 | 中文 **楷体**（`\kaishu` 由模板给出），英文/数字 **Times New Roman** |
| 标题 | 一句**可判真假**的结论，≤ 26 字，不写公式、不写"研究背景"这类空话 |
| 一页 | **一页一论点**；放不下就删句子或拆页，**不许缩字号** |
| 重点词 | `**…**` → 红色加粗（`#C00000`）；**一页最多 2 处** |
| 附注 | `note` 块，7.5pt **正体**深灰，只写口径/出处/单位（斜体会把 fm/MeV 一起拉斜，违反单位正体） |
| 公式 | 行内 `$…$` 直接写在文字里（原生排版）；独立公式用 `formula` 块，**不写 `$` 定界符** |
| 表格 | 三线表（booktabs），只有顶线/表头线/底线，无竖线，表头加粗 |
| 图注/表注 | 写在块的 `caption` 里，编号「图 1 / 表 1」由程序按顺序生成，**不要手写** |
| 压栏红线 | 正文块 `y ≥ 15mm`（标题栏 0–7mm，右上角徽标下沿约 14mm，页脚 83.2–90mm） |

## deck.json 结构

```jsonc
{
  "meta": {
    "title": "…", "subtitle": "…", "author": "…", "institute": "…",
    "date": "2026 年 11 月",
    "fits": {}                       // 编译后自动写入的实测高度，别手改
  },
  "pages": [
    {"kind": "cover", "notes": "开场怎么说"},
    {"kind": "content",
     "title": "一句可判真假的结论（≤26 字）",
     "notes": "讲稿：写指路/过渡/口径，不要逐字稿",
     "blocks": [
       {"id": "A1", "type": "text",    "text": "完整句子，可含 $T_{\\mathrm{c}}$ 与 **重点**"},
       {"id": "C1", "type": "formula", "tex": "T_{\\mathrm{c}}=\\frac{2\\Delta}{k_{\\mathrm{B}}\\ln 2}"},
       {"id": "B1", "type": "image",   "path": "figures/fig1.png", "caption": "一句结论"},
       {"id": "D1", "type": "table",   "header_rows": 1, "colspec": "lccc",
        "rows": [["样品","$x$","$\\Delta$ (meV)"], ["A","0.05","1.2"]], "caption": "表注：一句结论"},
       {"id": "E1", "type": "note",    "text": "注：口径 / 出处 / 单位"}
     ]},
    {"kind": "section", "title": "结果", "subtitle": "可选"},
    {"kind": "thanks",  "title": "Thanks!"}
  ]
}
```

- **一页 = 一个 PDF 页**，页序与页码严格一致（模板里已关掉自动目录页）。
- 块编号：`A` 文字 / `B` 图片 / `C` 公式 / `D` 表格 / `E` 附注，**编号是沟通坐标**
  ——"第 3 页 A2 往上挪"说的就是它。

## 坐标与自动排版

- 单位 **毫米**，原点 = 页面左上角，y 向下。已实测：画布坐标与 `textblock` 落点**误差为 0**。
- 块不写 `x/y` → 引擎按行装箱自动排（窄块并排、整行块换行），并带上 `"auto": true`；
- 编译后每块的**真实高度**回写到 `meta.fits`（键为 `页号:块号`），下一次编译按真实高度重排；
  **页序一变就必须跟着重映射**（工作台的 `movePage` 会做），否则别的页的实测高度会张冠李戴，
  体检报出一堆假重叠；
- 人一拖，该块 `auto` 变 `false`，以后只尊重手放的位置。
- 工作台的「LaTeX 自动排版」= 把该页**所有**块改回 `auto: true` 并删掉 `x/y`，再编一遍；
  拖过没拖过都一样，没有锁定。它按**块的数组顺序**装箱，所以想控制并排关系就先调 `blocks` 的顺序。
- 平时编译时，只要该页还有一个 `auto: false` 的块，`flow()` 就整页跳过——这是为了让你拖过的位置
  不被下一次「生成 PDF」冲掉；想重新交给 LaTeX 就点那个按钮。

## 手改 tex 的边界

- `out/deck.tex` 是**生成物**，但允许手改：引擎记指纹（`out/.texsrc.json`），
  哈希不符就认为是你改的，**直接编译该文件**、不重新生成，并在工作台顶栏亮提示。
- 此时 `deck.json` 与 PDF 不再同步，画布的坐标/实测高度会失准；改完点「恢复生成」回到流水线。
- 页面级 API：`GET /api/line?p=&id=` 给行号与源码片段，`POST /api/autolayout` 重排，
  `POST /api/open` 拉起 IDE（默认编辑器存在 `tools/editor/prefs.json`）。

## 自检

```bash
python <skill>/deck.py check <项目>     # 越界 / 重叠 / 压标题栏
python <skill>/deck.py build <项目>     # 编译时再报一次，并给实测高度
```

工作台里也会把这些提醒列在右侧检查器底部。**红线只有一条：`check` 不通过不交付。**

## 换外观（不改引擎）

| 想改 | 改哪里 |
|---|---|
| 主题色 | `config/theme.json` → `colors.brand`；**同时**改 `template/scislide.sty` 的 `\definecolor{scibrand}` |
| 右上角徽标 | 工作台「徽标 → 换图片…」；或替换 `template/pic/mark_navy.png`、改 `logo.file` |
| 徽标形状/大小 | 工作台「徽标」面板（写入 `deck.json` 的 `meta.logo`）；或改 `config/theme.json` 的 `logo.shape` / `logo.size_mm` |
| 字体 | `config/theme.json` → `fonts.cjk` / `fonts.latin` / `fonts.math`（候选链，自动退让） |
| 字号 | `config/theme.json` → `sizes`（有区间限制，越界会被夹回） |
| 版心 / 页脚 | `config/theme.json` → `layout` |

改完 `template/` 里的东西，已建好的工程不会自动更新——重新 `init` 或手工覆盖项目内的
`scislide.sty` / `pic/`。

## 什么时候读哪份 reference

| 文件 | 什么时候读 |
|---|---|
| `references/content.md` | 写文案前：标题怎么写、一页放多少、骨架 |
| `references/math-style.md` | **写公式前必读**：正/斜/粗、单位、行内与行间、APS 约定 |
| `references/typography.md` | 要动字号/字体/颜色 |
| `references/layout.md` | 解释模板外观（顶栏/徽标/页脚/安全区）为什么是这样 |
| `references/pitfalls.md` | 出问题先翻这里（每条都是真踩过的） |
