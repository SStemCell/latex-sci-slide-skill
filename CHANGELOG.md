# Changelog

本项目遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [1.0.0] — 2026-12-04

首次公开发布。

### 核心

- `deck.json` → `.tex` → `.pdf` 三段流水线：内容、版式、出稿彻底分离。
- 毫米坐标系（160×90mm，原点左上），画布坐标与 `textblock*` 落点实测误差 0。
- 编译后按 `BOXFIT` 实测高度回写 `meta.fits`；高度漂移 > 0.35mm 自动带新高度重编一次。
- 块级 `auto` 语义：未拖过由 `flow()` 装箱，人拖过即锁定，整页「交回 LaTeX」可解绑。
- 自动排版按行装箱：窄块并排、整行块换行，可并排关系由 `blocks` 顺序控制。

### 排版

- 全篇一套字号（标题 13 / 正文 11.5 / 表格 9 / 附注 7.5 / 公式 11.5 pt），越界自动夹回区间。
- 行内公式原生 `$...$`；`formula` 块行间公式；APS/PRL 记法约定（`\vect`、`\dd`、`\kB` 等）。
- 三线表（booktabs），图注/表注编号按文档顺序自动生成。
- 字体候选链：缺 KaiTi / Times New Roman 时自动退到 macOS、Linux 的等价字体。

### 工作台

- 拖拽/八向缩放、0.5mm 吸附、方向键微调、逐格表格编辑、字号与对齐。
- 改标题、讲稿、内容提示词、全局信息；`大纲.md` 随保存自动重写。
- 换图支持 PDF 矢量图，自动拷入 `figures/` 并保持比例。
- 元素 → `out/deck.tex` 行号定位，可拉起外部编辑器。
- 「真渲染对照」把编译后的 PDF 叠在画布下核对。

### 稳健性

- `check`：越界 / 重叠 / 压标题栏；`build` 时再报一次。
- 过期标签页保护：`X-Deck-Rev` 指纹不符返回 409，前端停止自动保存。
- 手改 `out/deck.tex` 记指纹（`.texsrc.json`），发现外部改动直接编译该文件并在顶栏提示。
- `out/deck.pdf` 被占用时提前探锁，给出人话而不是 `fwrite: Invalid argument`。
- 页序调整同步重映射 `meta.fits`，避免实测高度张冠李戴。

### 主题

- `template/scislide.sty`：蓝色标题栏 + 两行页脚 + 右上角圆形徽标。
- 主题色、徽标、字体、字号、版心集中在 `config/theme.json`。
- `scripts/make_badge.py` 可重新生成中性徽标（改 `--brand` 换色）。

[1.0.0]: https://github.com/YOUR_GITHUB/latex-sci-slide/releases/tag/v1.0.0
