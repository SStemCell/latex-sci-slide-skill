# 模板外观：顶栏、logo、页脚、安全区

> 什么时候读我：想动顶栏/logo/页边距，或者不理解画布上那块灰色区域为什么不能放东西。

## 一、页面

- 16:9，**160 × 90 mm**（= beamer `aspectratio=169`，实测 PDF 尺寸 160.00 × 90.00）。
- 原点在**左上角**，`x` 向右、`y` 向下，单位毫米。

## 二、三段结构（实测像素）

| 区域 | y 范围 | 归属 |
|---|---|---|
| 蓝色标题栏 | 0 – 6.9 mm（含 0.94mm 的底边） | 模板（beamer `frametitle`）**封面/章节/致谢页也有，且留空** |
| 正文区 | **15 – 81.5 mm** | 你的块（上界由徽标下沿决定） |
| 页脚 | 83.2 – 90 mm（两条蓝带） | 模板（footline） |

- 正文块 `y < 15mm` 会压到标题栏或右上角徽标 → `check` 报"压到标题栏"。
- 正文块 `y + 实测高度 > 90` 会吃掉页脚 → 报"越界"。

## 三、右上角 logo

- 全篇同一位置，默认**深蓝圆底 + 浅蓝双环 + 白色图形**，直径 12.5mm、右边距 5mm、顶边距 1.5mm，
  圆心落在标题栏下沿附近（跨栏压线）。
- 形状可选 **圆形 / 方形 / 圆角 / 不裁切**；可以换成任意 PNG/JPG/PDF（矢量图会被渲成位图）。
  引擎按 `shape`、`size_mm`、`bg`、`ring`、`pad` 预合成一张 PNG 放到 `out/.logo/`，
  LaTeX 只负责放置——所以画布（`/api/logo`）与 PDF 是同一张图，不存在"预览一套、印出来另一套"。
- 参数在 `config/theme.json` 的 `logo`；工作台改的写在 `deck.json` 的 `meta.logo`（只影响这一个 deck）。
- 徽标跨栏压线是设计的一部分：它下沿约 14mm，所以 `layout.body_top` 必须 ≥ 15mm。
  把徽标改到 13.5mm 以上时，记得同步下移 `body_top`，否则首行会被压住（`check` 会报）。

## 四、页脚显示什么

来自 `meta`：

```
作者                         单位
标题                         n / N
```

- `author` → 左下；`institute` → 右下；`title` → 左下第二行；
  `n / N` → 右下第二行（N 由 `len(pages)` 直接写入，避免第二遍编译）。
- 想精简就把 `institute` 留空。

## 五、为什么关了自动目录页

上游的学术主题默认在 `\AtBeginSection` 里**自动插入一张目录页**。
这会让"第 3 页"在 PDF 里变成第 4 页，画布与成品彻底错位。

所以引擎在导言区做了三件事：

```latex
\AtBeginSection[]{}
\AtBeginSubsection[]{}
\setbeamertemplate{headline}{}     % 去掉顶部小节导航条，改由标题栏承担
```

**一页 deck.json = 一个 PDF 页**，这是整条链路（画布坐标、页码、真渲染对照）成立的前提。

## 六、想改外观先改哪

| 想改 | 改哪里 |
|---|---|
| 主题色深浅 | `template/scislide.sty` 的 `\definecolor{scibrand}`（会随 init 拷进项目） |
| 标题栏高度/字号 | `config/theme.json` 的 `sizes.title`；栏高由主题决定 |
| logo 大小/位置 | `config/theme.json` 的 `logo` |
| 正文区上下限 | `config/theme.json` 的 `layout.body_top` / `body_bottom` |
| 三线表粗细 | `config/theme.json` 的 `table.rule_*_pt` |

改 `scislide.sty` 属于改模板本身：改完记得**同步回 `template/scislide.sty`**，
否则下一次 `init` 会把项目里的覆盖掉。
