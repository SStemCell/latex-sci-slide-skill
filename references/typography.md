# 字号 · 字体 · 颜色 · 公式

> 什么时候读我：要动字号/字体/颜色，或这一页的文字里有公式。

## 一、字号：全篇只有一套

| 角色 | 值（pt） | 说明 |
|---|---|---|
| `title` | 13 | 标题栏（`\setbeamerfont{frametitle}`） |
| `body` | 11.5 | 正文段落 |
| `table` | 9 | 三线表 |
| `note` | 7.5 | 附注（正体深灰） |
| `formula` | 11.5 | 独立公式，与正文同号 |

值在 `config/theme.json` 的 `sizes`。**换算口径**：16:9 的 PPT 正文 24pt
（960×540pt 画布）≈ 这里 11.5pt（160×90mm 画布）——同一视觉占比，不是随手定的。

`scislide_tex/config.py` 的 `clamp_size()` 会把越界值夹回区间：
body 10–13、title 12–16、table 7.5–10.5、note 6.5–9。
一旦允许"这一页小一点"，全篇就再也统一不起来。

**不要**为了塞下一段话去调字号。正确做法是删句子、拆页、挪到备查页。

## 二、字体

- 中文 **楷体**：`\setCJKmainfont[AutoFakeBold=2.2]{KaiTi}`。
- 英文/数字 **Times New Roman**：`\setmainfont{Times New Roman}`。
- 公式/数学符号 **TeX Gyre Termes Math**：`\setmathfont`。这是 Times 的数学配套字体，
  与正文同笔画粗细——公式看起来不跳，靠的就是它。
- beamer 默认用无衬线体，所以导言区必须同时有 `\usefonttheme{serif}`（正文回衬线）
  和 `\usefonttheme{professionalfonts}`（禁止 beamer 改数学字体），两者缺一不可。
- 上下标：LaTeX 原生，按数学习惯自动缩放（数学模式里的 `_`/`^`），**不做人为统一**——
  上下标的基线由排版引擎处理，不需要手工调。

## 三、颜色

| 用途 | 颜色 | 说明 |
|---|---|---|
| 正文 | `#1A1A1A` | 不用纯黑，投影上纯黑边缘会发毛 |
| 重点词 | `#C00000` + 加粗 | `**…**` 自动转换；一页最多 2 处 |
| 附注 | `#5A5A5A` 正体 | 只写口径/出处/单位 |
| 主题色 | `#3434B4` | `colors.brand`，标题栏/页脚/色块用 |

## 四、公式

- **行内公式就是 `$…$`**，直接写在 `text` 里。不再渲图、不再有"受限子集"，
  `\frac`、`\sqrt`、`\langle`、`\gg`、`\mathrm`、`\mathbf` 全都原样可用。
- **独立公式用 `formula` 块**，内容不写 `$` 定界符：

```json
{"id":"C1","type":"formula","tex":"T_{\\mathrm{c}}=\\frac{2\\Delta}{k_{\\mathrm{B}}\\ln 2}"}
```

多行推导用 `aligned`，**换行写 `\\\\`，对齐写 `&`**：

```json
{"id":"C1","type":"formula","tex":"H_{\\mathrm{c}} &= \\sqrt{\\frac{2}{\\mu_0}}\\frac{\\Delta}{2} \\\\ &= \\frac{\\Delta}{\\sqrt{2\\mu_0 k_{\\mathrm{B}}T_{\\mathrm{c}}}}"}
```

- JSON 里反斜杠要写两个：`\\frac`、`\\Delta`。
- 公式块的 `align` 默认 `center`；要跟文本列左对齐就设 `"align":"left"`。
- **不要**把独立公式塞进 `text` 里——那样它会被当成行内公式，行距被撑乱。

## 五、图与表

- 图片 `contain` 缩放，绝不拉伸；PDF 矢量图可直接给。
- 图注写 `caption`：写"所以呢"（一句结论），编号由程序生成，**不要手写**。
- 三线表：`header_rows` 指表头行数，`colspec` 写列格式（`lccc`）。
  单元格里可以写 `$x$`，与正文走同一套公式。
- 表注同样写 `caption`，生成「表 1 …」。

## 六、自查（30 秒）

1. 扫一眼：全篇字号是不是看起来一样大？
2. 有没有哪一页红色超过两处？
3. 附注是不是都在 7.5pt、灰色、正体，而不是被当成正文？
4. 独立公式是不是都单独成块，没有夹在段落里撑乱行距？
