# latex-sci-slide

[简体中文](README.md) ｜ **English**

> A LaTeX slide template for science and engineering talks: **the AI writes, you drag, xelatex typesets.**
> Fixed look, native equations, three-line tables, vector figures — no design work required.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![version](https://img.shields.io/badge/version-1.1.2-blue)](https://github.com/SStemCell/latex-sci-slide-skill/tree/v1.1.2)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![LaTeX](https://img.shields.io/badge/engine-xelatex-008080.svg)](https://tug.org/texlive/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

![workbench](docs/screenshot-workbench.png)

> The engine, JSON schema and CLI are language-agnostic; the UI, docs and default type
> settings target Chinese-language academic talks (KaiTi body text, 160×90 mm canvas).

## What it is

A **fixed-look** 16:9 academic deck template plus a visual layout pipeline:

```
deck.json (content)  →  browser workbench (drag in millimetres)  →  out/deck.pdf (LaTeX)
```

It is not a free-form designer. It gives group meetings, defences and conference talks a
consistent frame — title bar, footer, top-right badge, one type scale for the whole deck —
so you can spend your time on the argument instead of on alignment.

## Why it suits science and engineering

| Pain | Here |
|---|---|
| Equations pasted as images, or sized inconsistently | Inline `$T_{\mathrm{c}}$`, display `formula` blocks — **native LaTeX**, same font family as body text |
| Units come out italic (`4.3 fm` reads as three variables) | Notes stay upright, units stay outside math; APS/PRL upright/italic/bold conventions |
| Hand-drawn three-line tables | `booktabs`: top rule, header rule, bottom rule, no verticals, bold header |
| Blurry figures, wrong figure numbers | **PDF vector figures** pass straight through; "Figure 1 / Table 1" are generated in document order |
| Each page a different font size | One scale for the whole deck (13 / 11.5 / 9 / 7.5 pt), clamped — cut words, not font size |
| One sentence change breaks the page | Real block heights are measured after compiling and written back; the next pass re-flows with them |
| Institution / group badge | Top-right badge: any image, circle / square / rounded, 6–20 mm, applied to every page |

## Three-step workflow

| Step | You | The AI | Output |
|---|---|---|---|
| **① Outline** | Give the topic, audience, duration, results and figures | Split into pages, write each title as a **falsifiable claim**, write a "what belongs on this page" prompt | `deck.json` skeleton + `大纲.md` (generated outline) |
| **② Layout** | Drag blocks, or tell the AI in one sentence | First auto-layout pass; then apply your instructions to coordinates, sizes, block order | `x / y / w / h` in millimetres |
| **③ Typeset** | Review | `build` + `check` | `out/deck.pdf` |

### Step 1 — AI drafts the outline, you revise it, AI fills the pages

```
You: 12-minute group meeting, topic "critical temperature vs. gap",
     three conclusions: …; I have fig1.pdf and a table of three samples.
```

The AI writes the page skeleton into `deck.json` and a plain-text `大纲.md` you can edit directly:

```markdown
## Page 2
**Title**: The critical temperature is set by the gap and Boltzmann's constant
**What this page should say (prompt)**: Lead with the claim, then unpack the symbols
**Speaker notes**: Point ahead, then explain why Tc depends only on the gap ratio
```

You revise **titles and prompts** — "Background" becomes "A gap ratio of 3.53 reproduces the
measured Tc"; "Results" becomes "Tc rises monotonically with doping across three samples".
Then hand it back:

```
You: Fill in body text, equations, tables and captions following each page's prompt.
     One claim per page; split the page if it does not fit.
```

> The only test: can the title be proven true or false by data? If not, it is a section label.

### Step 2 — AI lays out a first pass, you drag or instruct

The AI runs `build` once for an auto-laid-out draft (narrow blocks sit side by side, full-width
blocks wrap). Then open the workbench:

```bash
python deck.py serve demo 8772     # → http://127.0.0.1:8772
```

- **Drag directly**: 0.5 mm snapping, eight-way resize, arrow-key nudging. Dragged blocks are
  remembered and never re-flowed behind your back.
- **Or instruct in words**: block IDs are the shared coordinate system —
  `page 3, move A2 up 5 mm, shrink the figure to 52 mm`.
- **Edit text**: the "文字" panel lists every text block of the page in one column; `大纲.md`
  is rewritten on save.
- **Swap figures**: select an image block → "图片"; the file is copied into `figures/`, PDF vectors included.
- **Hand it back to LaTeX**: "LaTeX 自动排版" returns the whole page to the engine.

![content page](docs/screenshot-content.png)

### Step 3 — AI typesets

```bash
python deck.py build demo     # → demo/out/deck.pdf (+ per-page PNGs + measured heights)
python deck.py check demo     # out of bounds / overlap / title-bar collision
```

If `check` fails, do not ship. `out/deck.tex` is a complete, standalone LaTeX source.

## Output

| Content page (equation + figure) | Results page (three-line table) |
|---|---|
| ![p2](docs/preview-2.png) | ![p3](docs/preview-3.png) |

## What the workbench does

| Action | Where | Notes |
|---|---|---|
| Drag / eight-way resize | canvas | 0.5 mm snapping, arrow keys |
| Font size / alignment / per-cell table editing | inspector | edit table cells without touching JSON |
| Page title / content prompt / speaker notes | "本页" | the prompt drives AI iterations and lands in `outline.md` |
| Title / subtitle / author / institute / date | "全局信息" | edit once, cover and footer follow |
| Badge shape / size / image | "徽标" | circle / square / rounded, 6–20 mm, deck-wide |
| LaTeX auto-layout | "排版" | returns the whole page, including blocks you dragged |
| Element → source line | "源码" | jump to the line in `out/deck.tex`, open your editor |
| Rendered overlay | toolbar | overlay the compiled PDF under the canvas |
| Replace figure | select image block | PNG / JPG / **PDF vector** |
| Reorder pages | left list | drag, or use ▲▼ |

## Install

### Paste this into your AI assistant (recommended)

```text
Please install the latex-sci-slide skill (LaTeX slides for science talks), main branch (release):

1. git clone --branch main --depth 1 https://github.com/SStemCell/latex-sci-slide-skill.git ~/.workbuddy/skills/latex-sci-slide
   (for Claude Code use ~/.claude/skills/latex-sci-slide)
2. Check that version in SKILL.md is 1.1.2; if not, stop and tell me
3. pip install -r requirements.txt
4. Check xelatex --version; if missing, tell me how to install TeX Live with ctex / beamer / textpos / unicode-math / booktabs
5. Verify: python deck.py init /tmp/slide-demo && python deck.py build /tmp/slide-demo && python deck.py check /tmp/slide-demo
6. Report back: install path, version, verification result (page count, warnings)
```

Then just say "use latex-sci-slide to build my group-meeting deck" in any session.

### Branches

| Branch | Purpose | Notes |
|---|---|---|
| `main` | **release** (install this) | currently `v1.1.2`, only validated versions |
| `dev` | development | new features land here first, may be unstable |

To try the development version, change `--branch main` to `--branch dev` in step 1.

### Manual install

```bash
git clone git@github.com:SStemCell/latex-sci-slide-skill.git
cd latex-sci-slide-skill
pip install -r requirements.txt
python deck.py init demo
python deck.py build demo
```

### Requirements

| Item | Requirement |
|---|---|
| Python | 3.9+ |
| TeX | TeX Live 2020+ / MiKTeX with `xelatex`, `ctex`, `beamer`, `textpos`, `unicode-math`, `booktabs`, `calligra` |
| Python packages | `pymupdf`, `Pillow` |
| Fonts | a Chinese Kai (楷体) face + a Times-like serif |

`fonts` in `config/theme.json` is a fallback chain — the first installed candidate wins:

| Platform | CJK | Latin |
|---|---|---|
| Windows | `KaiTi` | `Times New Roman` |
| macOS | `Kaiti SC` | `Times New Roman` |
| Linux | `Noto Serif CJK SC` (`fonts-noto-cjk`) | `TeX Gyre Termes` (ships with TeX Live) |

On Linux, install `fonts-noto-cjk` and run `fc-cache -fv` if CJK glyphs render as boxes.

## Commands

| Command | Purpose |
|---|---|
| `python deck.py init <dir>` | Scaffold: template, badge, sample `deck.json` |
| `python deck.py serve <dir> [port]` | Open the workbench (bound to 127.0.0.1 only) |
| `python deck.py build <dir>` | Compile PDF + per-page PNGs + measured heights |
| `python deck.py check <dir>` | Out of bounds / overlap / title-bar collision |
| `python deck.py outline <dir>` | Rewrite `大纲.md` from `deck.json` |

Windows users can double-click `scripts/start-workbench.bat`: it scaffolds `demo/` and opens the browser.

## Project layout

```
demo/
├── deck.json      ★ single source of truth for content + layout
├── figures/       images
├── pic/           badge (copied by init)
├── scislide.sty   theme (copied by init)
├── 大纲.md        generated outline, rewritten on every save
└── out/
    ├── deck.tex   LaTeX source (standalone)
    ├── deck.pdf   deliverable
    └── page-N.png per-page renders (used by the overlay view)
```

Minimal `deck.json`:

```jsonc
{
  "meta": {"title": "…", "author": "…", "institute": "…", "date": "December 2026"},
  "pages": [
    {"kind": "cover", "notes": "how to open"},
    {"kind": "content",
     "title": "A falsifiable claim (≤ 26 CJK chars)",
     "blocks": [
       {"id": "A1", "type": "text",    "text": "Full sentences, may contain $T_{\\mathrm{c}}$ and **emphasis**"},
       {"id": "C1", "type": "formula", "tex": "T_{\\mathrm{c}}=\\frac{2\\Delta}{k_{\\mathrm{B}}\\ln 2}"},
       {"id": "B1", "type": "image",   "path": "figures/fig1.png", "caption": "one-line takeaway"},
       {"id": "D1", "type": "table",   "header_rows": 1, "colspec": "lccc",
        "rows": [["sample","$x$","$\\Delta$ (meV)"], ["A","0.05","1.2"]], "caption": "table note"},
       {"id": "E1", "type": "note",    "text": "note: definition / source / units"}
     ]},
    {"kind": "section", "title": "Results"},
    {"kind": "thanks",  "title": "Thanks!"}
  ]
}
```

Block IDs: `A` text / `B` image / `C` formula / `D` table / `E` note — **the ID is the shared coordinate**.

## Make it yours

| Change | Where |
|---|---|
| Brand colour | `config/theme.json` → `colors.brand`, plus `\definecolor{scibrand}` in `template/scislide.sty` |
| Badge image | workbench "徽标 → 换图片…", or replace `template/pic/mark_navy.png` / change `logo.file` |
| Badge shape & size | workbench badge panel (writes `deck.json` → `meta.logo`, per deck) |
| Fonts | `config/theme.json` → `fonts` |
| Type scale / margins | `config/theme.json` → `sizes` / `layout` |

`python scripts/make_badge.py --brand 1F6FEB` regenerates the neutral badge in another colour.

## FAQ

**Compiling takes 10–14 s?** That is xelatex start-up, independent of page count — which is why the
workbench does not compile while you drag. Excluding the TeX Live directory from antivirus helps.

**`fwrite: Invalid argument` with no `!` in the log?** `out/deck.pdf` is locked by a PDF viewer. Close it.

**Bold Chinese headings look thin?** The Kai face has no bold; the template uses `AutoFakeBold=2.2`.

**I changed `deck.json` but the PDF did not change?** A page with manually dragged blocks
(`auto:false`) skips auto-layout entirely. Click "LaTeX 自动排版" to hand it back.

More real-world failures: [references/pitfalls.md](references/pitfalls.md) (every entry was hit in practice).

## Repository layout

```
latex-sci-slide/
├── SKILL.md                 skill entry point: workflow and hard rules (what the AI reads)
├── deck.py                  cross-directory CLI
├── scislide_tex/            engine: deck.json → tex → pdf
├── tools/editor/            visual workbench (local HTTP)
├── template/                beamer theme, badge, calibration sample
├── config/theme.json        colours, sizes, fonts, margins, badge
├── references/              writing rules: content, math, typography, layout, pitfalls
├── examples/                sample deck.json and figure
└── scripts/                 launcher scripts, badge generator
```

## Contributing

Issues and PRs welcome. Branch model: `dev` for development, `main` for releases — see
[CONTRIBUTING.md](CONTRIBUTING.md). Read [references/pitfalls.md](references/pitfalls.md)
before touching the engine.

## License

[MIT](LICENSE). `template/scislide.sty` is derived from beamer's `smoothbars` outer theme and
keeps its original (LPPL / GPL) licensing.
