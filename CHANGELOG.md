# Changelog

本项目遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [1.1.2] — 2026-12-04

### 安装方式

- README 改为「把一段提示词发给 AI」，由 AI 自己 clone、装依赖、验证并回报；默认装 `main`（发布版）。
- 补分支说明表：`main` = 发布版（当前 v1.1.2），`dev` = 开发版。
- 不再使用 GitHub Releases：`main` + tag 即发布版，CHANGELOG 记录版本；相关链接改指 tag 树。

### 工作台

- 修复检查器输入框溢出面板：`width:100%` 会把 label 的 44px 一起撑出去，导致右侧文字被裁。
- 修复顶栏在窄窗口下溢出（项目名可省略号收缩，"打开 PDF" 不再被切）。

### 截图

- `docs/screenshot-workbench.png` / `docs/screenshot-content.png` 换为 1920×869 实机截图。

## [1.1.1] — 2026-12-04

### 文档

- 中英文 README 重写：补工作台实机截图、三步流程（大纲 → 排版 → 出稿）的 AI/人分工、
  理工科研场景的痛点对照表、语言切换入口。
- `CONTRIBUTING.md` 明确双版同步顺序：私有版改动 → 先同步本地仓库 → 再 push 云端。

## [1.1.0] — 2026-12-04

### 徽标可配置（全篇同步）

- 形状：`circle` / `square` / `rounded` / `none`，工作台一键切换，写入 `deck.json` 的 `meta.logo`。
- 尺寸：`size_mm` 6–20mm，滑杆实时预览；位置仍由 `right_mm` / `top_mm` 控制。
- 自定义图片：工作台「换图片…」弹系统对话框，PNG/JPG/**PDF 矢量**均可；文件自动拷进项目
  `pic/`，同名不同内容不覆盖（`logo-2.png` 依次编号）。
- 合成：新增 `scislide_tex/logo.py`，按形状/底色/描边/留白预合成到 `out/.logo/`，
  画布与 PDF 共用同一张 PNG；缓存按源图字节 + 参数哈希，内容不变不重算。
- 新增接口：`GET /api/logo`（合成图预览）、`POST /api/logo`（换图）、`POST /api/logo/pick`（系统对话框）。
- 兼容：旧字段 `diameter_mm` 仍可用；未配置时行为与 1.0.0 完全一致。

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

[1.1.2]: https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.1.2
[1.1.1]: https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.1.1
[1.1.0]: https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.1.0
[1.0.0]: https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.0.0
