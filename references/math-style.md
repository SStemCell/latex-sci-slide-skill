# 数学排版：按 APS / Physical Review 的规矩

> 什么时候读我：要写公式、要改字号/字体，或者有人问"这个符号该正体还是斜体"。
> 依据：APS 作者指南 `journals.aps.org/authors/vectors-matrices-h7`、
> `.../general-notation-terminology`、`.../vector-notation`，以及 REVTeX 4 字体表。

## 一、字体

| 位置 | 字体 | 说明 |
|---|---|---|
| 正文西文/数字 | Times New Roman | 与 APS 排版同族 |
| 数学 | TeX Gyre Termes Math | Times 的数学companion，`Scale=0.94` |
| 中文 | KaiTi | 模板既定，不参与数学 |

**为什么 `Scale=0.94`**：同一 pt 下 Times 数学的 x-height 比楷体汉字的视觉重心高，
1:1 会让行内公式"跳出"正文（`a`、`π`、`Λ` 一个比一个大）。0.94 是实测下最不突兀的值，
想调就改 `config/theme.json` 的 `math.scale`，**不要再往单块 `size` 上打补丁**。

`math.ecglue`（默认 0.18em）控制汉字与公式之间的自动间距；默认的 0.25em 偏松。

## 二、正体 / 斜体 / 粗体

**斜体**（变量的默认形态）
- 单字母拉丁变量：$x$、$E$、$L$、$a$
- 希腊小写变量：$\kappa$、$\lambda$、$\mu$、$\sigma$、$\psi$

**正体**（`\mathrm{}` 或专用宏）
- **单位**：fm、MeV、K、mK —— 永远正体，且**不要写进 `$...$` 里**（写成 `10 fm` 而不是 `$10fm$`）
- **多字母函数名**：sin cos tan exp ln log Tr det Re Im max min sup inf lim
  （`\ln`、`\exp`、`\det`、`\max` 自带正体；`\Tr` 是本模板给的宏）
- **描述性下标**：$E_{\mathrm{c}}$、$T_{\mathrm{c}}$、$V_{\mathrm{cont}}$
- **微分算子 d**：`\dd` → $\mathrm{d}$，如 $\frac{\dd}{\dd s}$、$\dd x$（本项目统一用正体）
- 数字：$2$、$0.102$

**粗体**
- **三矢量**：粗**斜**体，用 `\vect{r}`（= `\boldsymbol{r}`），**不要用 `\vec` 的箭头**——
  APS 明确"preferably by boldface"，箭头是备选
- 单位矢量：粗体加帽子，如 $\hat{\vect{x}}$（首选小写粗体）
- 四矢量与各分量的大小：**细体**，不要粗
- 二阶张量：APS 习惯用大写无衬线（$\mathsf{T}$）；本模板没有这条需求，用到再议

> 常见坑：`\boldsymbol` 在 unicode-math 下给的是**粗斜体**，正是 APS 要的；
> `\mathbf` 给的是**粗正体**，那是矩阵/算符的用法，别混。

## 三、几个具体约定

| 符号 | 写法 | 备注 |
|---|---|---|
| 玻尔兹曼常数 | `k_{\mathrm{B}}` 或 `\kB` | APS 原话说下标用 *capital italic B*；本模板取正体 B，全篇统一即可 |
| 微分 d | `\frac{\dd}{\dd s}` | **本项目取正体**（ISO 约定）。APS 印出来是斜体，但正体更好认；关键是全篇统一 |
| 自然指数底 | `\ee` → $\mathrm{e}$ | $e^{-\kappa r}$ 里的 e 是常数，正体 |
| 虚数单位 | `\ii` → $\mathrm{i}$ | 同上 |
| 矩阵转置/厄米 | `^{\mathsf{T}}`、`^{\dagger}` | — |

## 四、行内 vs 行间

**行内**（`$...$` 直接写在句子里）
- **不要放 `\sum`、`\int`、`\prod`、`\bigcup` 这类大运算符**：它们会把该行行距顶开，
  一页里出现两三次，整段就"高低不平"——这是本模板最容易露馅的地方
- 需要求和时，行内改写：$\sum_j A_j$ → $A_1+\cdots+A_n$，或把式子挪到行间
- 不要写 `\displaystyle`：行内就是要紧凑

**行间**（`formula` 块）
- 一个块一个公式，**不写 `$` 定界符**（引擎自己加）
- 需要断行时用 `aligned`：
  ```latex
  \begin{aligned}
  H &= -\frac{1}{2\mu}\nabla^2 + V \\
    &= E
  \end{aligned}
  ```
- 长公式宁可拆两块，也不要缩字号

## 五、自检清单

出稿前扫一眼：

1. 单位有没有被塞进 `$...$`？有没有跟着附注一起变斜？
2. 行内有没有大运算符顶着行距？
3. 三矢量是不是粗斜体？有没有混用箭头？
4. 函数名是不是正体？（`sin` 而不是 `sin` 斜体）
5. 同一符号全篇是否一致（$k_{\mathrm{B}}$ 不要一处正一处斜）？
