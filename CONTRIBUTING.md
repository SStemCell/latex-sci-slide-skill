# 贡献与发布流程

## 分支模型

```
dev   —— 日常开发。所有改动先落这里
main  —— 发布分支。只接受来自 dev 的合并，合并后打 tag
```

- 小改动（文档、措辞、单个 bug）直接在 `dev` 上提交。
- 功能改动（新增字段、改渲染逻辑、动工作台）同样在 `dev` 上提交，自测通过后再合并。
- **不要在 `main` 上直接改**。`main` 的内容应当永远等于"最近一次发布"。

```bash
git checkout dev
# …改代码…
git add -A && git commit -m "feat: …"

# 自测：全新克隆能跑通
python deck.py init /tmp/t && python deck.py build /tmp/t && python deck.py check /tmp/t

# 发布
git checkout main
git merge --no-ff dev -m "release: v1.x.y"
git tag -a v1.x.y -m "v1.x.y"
git push origin main dev --tags
git checkout dev
```

## 版本号

`SKILL.md`、`scislide_tex/__init__.py`、`tools/editor/server.py` 三处的版本号要一致，
并在 `CHANGELOG.md` 顶部加一节。语义化版本：

- **主版本**：`deck.json` 结构或 CLI 不兼容
- **次版本**：新增能力（如 1.1.0 的可配置徽标）
- **修订号**：修 bug、改文档、调参数

## 发布清单

1. `python deck.py init demo && python deck.py build demo && python deck.py check demo` 通过
2. `docs/preview-*.png` 用新构建的页面覆盖（外观有变时）
3. 版本号三处同步 + `CHANGELOG.md` 有对应小节
4. `git merge --no-ff dev` 到 `main`，打 tag 并推送
5. GitHub 上建 Release，正文粘贴 CHANGELOG 对应小节，可附 `demo/out/deck.pdf`

## 与私用 skill 的同步约定

本仓库是**脱敏后的公开版本**，外观中性（无院校标识）。私用版本可能带单位徽标、配色。

- 引擎（`scislide_tex/`、`tools/editor/`）的改动**两边都要有**：先在本仓库改，再同步回私用版本，
  或反过来——但每次只认一个方向，别让两份各自演化。
- 私用差异应当**只落在配置层**：`config/theme.json` 的 `colors.brand`、`logo.file`，
  以及 `deck.json` 的 `meta.logo`。这些不需要进本仓库。
- 提交前自查，别把单位信息带进来：

```bash
grep -rniE "大学|学院|研究所|university|institute" --include="*.md" --include="*.json" \
  --include="*.py" --include="*.sty" . | grep -v "institute"   # meta.institute 是字段名，正常
```

## 不要提交

`out/`、`demo/`、`__pycache__/`、`*.aux/log/nav/toc`、`tools/editor/prefs.json`（含本机绝对路径）。
已在 `.gitignore` 里，新增产物记得补规则。

## 提交信息

`<type>: <一句话>`，type 取 `feat` / `fix` / `docs` / `refactor` / `chore`。
正文写"为什么"，不写"改了什么"——改动本身 git 已经记下了。
