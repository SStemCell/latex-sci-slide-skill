# 踩过的坑（每条都是真跑出来的）

> 出问题先翻这里。按"症状 → 原因 → 解法"写。

## 1. `Illegal unit of measure` / 坐标整体偏移

**症状**：beamer + textpos 里 `\setlength{\TPHorizModule}{\paperwidth}` 直接报错；
或框全跑到页面左下角。

**原因**：beamer 内部的 `\paperwidth` 在框架里不是稳定尺寸；`textpos` 的模块长度必须给绝对值。

**解法**：`\TPHorizModule = 1mm`、`\TPVertModule = 1mm`，坐标全部写毫米。
本引擎就是这么做的，标定见 `template/calib/`：(0,0) 与 (20,10) 落点误差 0。

## 2. `Missing number, treated as zero` + `\c__xeCJK_.../quanjiao/...`

**症状**：只要被量测的中文段落里有句号/逗号，`\sbox{...}` 或 `\vbox{...}` 就炸；
直接排在页面上却没事。

**原因**：xeCJK 处理行末全角标点时要算一个 dimen，在"被保存的盒子"里上下文不对。

**解法**：把量测语句放到 **tikzpicture / 正文之外**，并塞进一个**被丢弃的 vbox**：

```latex
\setbox0=\vbox{\sbox{\bx}{<内容>}\typeout{BOXFIT|页|块|\the\dimexpr\ht\bx+\dp\bx\relax}}
```

实测：既能拿到真实高度，又不会把页面原点顶下去（(0,0) 仍在 0.00mm）。

## 3. 编译后"第 3 页"对不上画布

**症状**：编辑器里第 3 页，PDF 里是第 4 页，坐标全错位。

**原因**：主题（`scislide.sty`）默认的 `\AtBeginSection` 会自动插目录页。

**解法**：导言区 `\AtBeginSection[]{}` + `\AtBeginSubsection[]{}` + 关掉 `headline`。
**一页 deck = 一页 PDF** 是硬前提。

## 4. 页码显示 `n / 0` 或永远是 `n / n`

**症状**：页脚总数不对；跑两遍才对。

**原因**：beamer 的 `\inserttotalframenumber` 要等全文结束才知道；且
`totalframenumber` 这个计数器在某些版本里**还没定义**。

**解法**：因为页数 = `len(pages)`，直接写进计数器，省掉第二遍编译：

```latex
\makeatletter\@ifundefined{c@totalframenumber}{\newcounter{totalframenumber}}{}\makeatother
\setcounter{totalframenumber}{4}
```

## 5. `Unable to load picture or PDF file 'figures/xxx.png'`

**原因**：xelatex 的工作目录决定相对路径能不能解析；Windows 下传路径还必须用**正斜杠**。

**解法**：从**项目根目录**编译，产物用 `-output-directory=out`；命令里写 `out/deck.tex`，
不要写 `out\deck.tex`（反斜杠会被当成控制序列）。

## 6. 中文标题不粗

**症状**：标题明明写了 `\bfseries`，看起来还是细的。

**原因**：`KaiTi` 没有 bold 字形，LaTeX 静默回退。

**解法**：`\setCJKmainfont[AutoFakeBold=2.2]{KaiTi}`（伪粗）。本项目默认走这条。

## 7. 图片块在画布里是空白

**症状**：PDF 正常，工作台画布上一个空框。

**原因**：画布用 `<img>` 渲染时，`renderSlide()` 每拖一次就重建 DOM，
加载被反复取消；在 `transform: scale()` + 百分比高度下更容易出现。

**解法**：改用 `background-image` + `background-size:contain`（已修）。

## 8. 自动排版越跑越乱

**症状**：每编译一次，块的位置就往下漂一点。

**原因**：自动排版把结果写进了 `deck.json`，下一次又当成"人手放的位置"尊重。

**解法**：自动排过的块带 `"auto": true`，每次 build 都重排；
人一拖就把 `auto` 改成 `false`，此后只尊重手放的位置。

## 9. 表格/图片编号总是 0

**原因**：编号在序列化时按**文档顺序**扫一遍才赋 `_num`，漏扫就没有。

**解法**：`serialize()` 里先扫全篇给 `_num` 赋值，再逐页输出。编号不要手写。

## 10. 内容一改就互相压（**最坑的一个**）

**症状**：改了段文字重新生成，公式/表格和上面的文字叠在一起。

**原因**：位置是用**上一次**的实测高度算的，而这次文字变高了。
用旧高度摆新内容，必然错位——这就是“看着不是所见即所得”的根源。

**解法**：每个块记录本次排版用的高度 `_lay_h`，编完拿 `BOXFIT` 实测值比对；
差超过 0.35mm 就带着新高度**自动再编一遍**（`build.py` 的 `drift` 分支）。
稳定后不再触发，只有内容真变了才多花一次编译。

## 11. 画布里文字被截断、和 PDF 对不上

**原因**：浏览器与 XeTeX 断行规则不同，同一段话浏览器常多排小半行；
按 LaTeX 高度裁切就会切掉最后一行。

**解法**：画布**不裁切**，改用橙色虚线标出 `LaTeX xx.xmm` 实测高度。
文字越过虚线 = 内容比 LaTeX 排出来更高，该删句子或加宽。

## 12. 公式块下方凭空多出 3–4mm

**原因**：公式外面套了 `center` 环境，`\topsep`/`\partopsep` 带进竖向留白。

**解法**：不用 `center`，直接在 parbox 里 `\centering`（已改）。

## 13. 首行文字被右上角徽标压住

**原因**：徽标跨在标题栏下沿（下沿约 14mm），而正文区起点原来是 10mm。

**解法**：`layout.body_top = 15mm`。徽标改大时，这个值要跟着下移。

## 15. 加了页，页码总数还是旧值（`3 / 4`）

**症状**：deck 里已经是 7 页，PDF 也出了 7 页，但页脚一直写 `/4`。

**原因**：beamer 在 `\begin{document}` 时会从 `.aux`/`.nav` **恢复上一轮**的
`totalframenumber`。写在导言区的 `\setcounter` 会被这一步覆盖。

**解法**：把设置放到 `\begin{document}` **之后**，并且先判空再建计数器
（这个版本里 beamer 并未预定义该计数器）：

```latex
\begin{document}
\makeatletter\@ifundefined{c@totalframenumber}{\newcounter{totalframenumber}}{}\makeatother
\setcounter{totalframenumber}{7}
```

## 16. 编译一次 10–14 秒

**症状**：`build` 一次十几秒，感觉"拖一下等半天"。

**原因**：这台机器的 xelatex 启动本身就要 7.5 s（最小文档也是），lualatex 更慢（23.8 s）；
**与页数无关**（1 页和 12 页耗时相同）。

**应对**：所以本 skill **不做"边拖边编译"**——只在点"生成 PDF"时编译一次；
画布用浏览器近似排版，位置与内容照常可调，"装不装得下"看 `meta.fits` 的实测高度。

**想根治**：把 texlive 目录加入杀软排除项，或换 tectonic；两者都能把启动压到 1–2 s。

## 17. 按字面 grep `%% ===== page` 什么都搜不到

**症状**：想在 `deck.tex` 里定位某一页/某一块，`grep "%% ===== page"` 零命中。

**原因**：`tex.py` 里写的是 `"\n%% ===== page %d (%s) =====" % (...)`——
Python 的 `%` 格式化把 `%%` 转义成了**一个** `%`。源码里的分隔行实际长这样：

```latex
% ===== page 3 (content) =====
```

**解法**：按 `^%+\s*=+\s*page\s+(\d+)` 匹配（不要假设 `%` 的个数）。
同理，"页内第 k 个 `\begin{textblock*}`" 就是"第 k 个块"，页末那个是徽标，别算进去。

## 18. 手改 deck.tex 一编译就没了

**症状**：在编辑器里改好 `out/deck.tex`，点一次「生成 PDF」改动被覆盖。

**原因**：`build()` 每次都 `serialize(deck.json)` 重写 tex。

**解法**：`build.make_tex()` 写盘后立刻记 `out/.texsrc.json`（sha1 指纹）；
`build.tex_state()` 比对当前哈希，不符即判定"被手改"，工作台改为**直接编译该文件**
（`_compile_existing()`），不再重新生成。要回到流水线就调 `POST /api/revert`。
副作用：此时 `deck.json` 与 PDF 脱钩，画布坐标会失准——所以顶栏必须亮提示。

## 19. 工作台用 `&` 挂后台，一分钟后端口就没了

**症状**：`curl` 一开始 200，过一会儿 000；日志文件是空的。

**原因**：在 shell 里用 `python ... serve &` 起的进程不归任务托管，父 shell 一退就被回收；
`print()` 还带缓冲，连启动横幅都来不及落盘。

**解法**：交给任务管理器（`run_in_background`）启动，并加 `python -u`；
起完必须用 `curl -o /dev/null -w "%{http_code}"` 自证 200 再对外说"已打开"。

## 20. `which("code")` 拉起来的是 Qoder，不是 VS Code

**症状**：点「用 IDE 修改」，打开的是另一个编辑器（装了 Qoder / Trae 之类 fork 之后常见）。

**原因**：这些 IDE 安装时会把 `code` / `code.cmd` 写进 PATH，`shutil.which` 只看名字，
拿到的其实是抢注者的 shim。

**解法**：**不要猜**。`editorPath` 默认留空，由用户在「源码 → 程序 → 浏览…」里指定 `.exe`
（`POST /api/pick-editor` 弹系统文件对话框，拿不到就让用户手填）。
参数模板存 `editorArgs`，`{file}`/`{line}` 在服务端替换；切 argv 时先用占位符替换 `{file}` 再按空白切分，
这样中文/带空格的路径不加引号也不会被拆断。

## 21. 大纲.md 与 deck.json 各改一半，谁是准的

**症状**：`.md` 里改了句子，页面上没变；或者页面改了，`.md` 还是旧的。

**原因**：两者是"事实"与"投影"的关系，不是双向同步。

**解法**：`deck.json` 是唯一事实，`scislide_tex/outline.py` 每次保存（`POST /api/deck`）都重写 `.md`。
要改文字就在工作台「文字 → 编辑本页文字」里改；直接改 `.md` 会被下一次保存覆盖。

## 22. `xelatex.exe: fwrite: Invalid argument`，日志里没有任何 `!`

**症状**：编译到某一页突然停住，日志最后是 `[4` + 一行 `fwrite: Invalid argument`，
`grep '^!'` 一条都没有；看起来像"LaTeX 在这一页崩了"，换内容、拆页面都不管用。

**原因**：`out/deck.pdf` 正被别的进程打开——PDF 阅读器、桌面端的 PDF 预览面板都会锁住它。
xelatex 写不进去就直接死，且**不会**报 LaTeX 错误，所以极难定位。

**判别**：`mv out/deck.pdf out/x`，报 `Device or resource busy` 就是被锁。

**解法**：关掉预览再编译。`build.pdf_locked()` 会在编译前探一次，直接给出
"out/deck.pdf 正被别的程序占用"这句人话，而不是把 `fwrite` 丢给用户猜。

## 23. 页序一拖动，体检就报一堆假重叠

**症状**：在左侧拖了几页顺序，`check` 突然报"A 与 B 重叠 130×5.8mm"，但画布上看明明不挨着。

**原因**：`meta.fits` 的键是 `页号:块号`。页序变了，键还留在原页号上，
于是第 5 页拿到了第 7 页的实测高度，重叠判定自然错乱。

**解法**：改页序时同步重映射 `fits`（工作台 `movePage()` 里的 `remapFits()`）；
重新编译一次也能自愈，因为 build 会按新页号重新量一遍。

## 24. 行内公式比汉字大一圈，某几行行距忽大忽小

**症状**：一段中文里嵌了 `$a$`、`$\Lambda$`，数学符号明显"跳出来"；
再往下看，含公式的那两行之间间距比别的行宽（或挤）。

**原因**：两条独立的毛病。
1. 同一 pt 下 Times 数学的视觉重心比楷体汉字高，1:1 设定必然失衡；
2. 行内写了 `\sum_j`、`\int`、`\prod` 这类大运算符——它们把该行的
   `\baselineskip` 顶破，TeX 改用 `\lineskip`，于是这一段的行距和别处不一样。

**解法**：
- `config/theme.json` 的 `math.scale` 调 0.94（配 `\setmathfont[Scale=…]`）；
- **行内不放大运算符**，改成"按 $j$ 求和"这类写法，或把式子挪到行间块；
- 详细规范见 `references/math-style.md`。

## 25. 单位的字被拉斜了

**症状**：`4.3 fm` 里的 fm 是斜的，`600 MeV` 看着像三个变量相乘。

**原因**：附注块原来整段 `\itshape`，把紧跟其后的单位也带斜了；
或者作者把单位写进了 `$...$` 里，数学斜体照单全收。

**解法**：附注改**正体**（0.4.0 起）；单位永远留在数学外，写 `4.3 fm` 而不是 `$4.3fm$`。

## 26. 开着的旧标签页把新内容冲掉了

**症状**：明明加过内容（例如每页的提示词、outline_intro），过一会儿打开 `deck.json` 发现全没了；
`大纲.md` 也跟着变回旧样子。

**原因**：浏览器里一个早先打开的标签页，内存里还是旧 deck。它只要触发一次自动保存
（拖一下、改一个字），就会把整份旧数据 `POST` 回来，覆盖磁盘上的新内容。

**解法**：`GET /api/deck` 返回响应头 `X-Deck-Rev`（deck.json 的 sha1），前端保存时带上它；
服务端比对，不一致就回 409，前端立刻停止自动保存并提示"页面已过期，请刷新"。
**改完服务端要记得同时改前端**，只做一半等于没做。

## 27. 从服务里拉不起 VS Code / Cursor / Qoder

**症状**：点「用 IDE 修改」，接口回 `ok`，但窗口不出现；同一台机器上双击 exe 一切正常。

**先别怀疑安装**。判别方法：**把 `C:\Windows\System32\notepad.exe` 拷一份到项目目录，
再用同样的方式启动**——

- 原位置的 notepad 能起、拷贝到项目目录的起不来 → **是执行策略/沙箱按路径拦截**，
  与编辑器无关；
- 两者行为一致，才是程序自身的问题。

**根因（本机实测）**：工作台若由受限环境（agent 沙箱）启动，它 fork 出的进程不能执行
工作区、用户目录下的二进制——ShellExecute 仍返回 42（成功），但进程根本没起来。

**解法**：让**用户自己**双击 `启动工作台.bat` 起服务（在资源管理器会话里），
再从工作台拉起 IDE 就正常；代码侧只做"尽力启动 + 软提示"，不要因此报失败。
