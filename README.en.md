# latex-sci-slide

**Turn a research talk into a LaTeX-typeset PDF: the AI writes the content, you drag the layout, xelatex produces the deck.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)](https://www.python.org/)

This is not a one-click PPT generator. It is a three-stage pipeline with a human in the layout loop:

```
deck.json (content)  →  browser workbench (drag in millimetres)  →  out/deck.pdf (LaTeX)
```

Equations are native `$...$`, not screenshots. Tables are booktabs three-line tables.
Figure numbers are generated. One font scale for the whole deck — if it does not fit,
you cut words, never the font size.

![preview](docs/preview-1.png)

> The documents and UI are in Chinese (the tool targets Chinese-language academic talks),
> but the engine, JSON schema and CLI are language-agnostic.

## Why not python-pptx or hand-written beamer?

| | python-pptx | hand-written beamer | this project |
|---|---|---|---|
| Equations | rasterised, blurry, uneditable | native | **native** |
| Layout tweaks | edit coordinates in code | edit tex, recompile to see | **drag in the browser** |
| Content / layout separation | tangled in one script | tangled in one .tex | **`deck.json` is the single source of truth** |
| AI involvement | can write code, cannot adjust layout | breaks the page easily | **touches text and block structure only** |

The key idea is a **millimetre coordinate system**: the canvas is 160×90 mm and maps 1:1 to the
PDF (measured offset: 0). Whatever you drag is where LaTeX puts it. After each compile the real
height of every block is written back to `meta.fits`, so auto-layout on the next run packs by
measured height and blocks stop overlapping when the text changes.

## Features

- **One type scale** for the whole deck (title 13 / body 11.5 / table 9 / note 7.5 pt), clamped to a range.
- **Native math**, inline and display, following APS/PRL conventions for upright vs italic and units.
- **Three-line tables**, vector figures (PDF passes straight through `\includegraphics`).
- **Visual workbench**: drag/resize with 0.5 mm snapping, per-cell table editing, image replacement,
  jump-to-source-line, overlay the rendered PDF for comparison.
- **Guard rails**: `check` reports out-of-bounds / overlap / header collision; stale-tab protection;
  hand-edited `.tex` is never silently overwritten.
- **Any badge**: circle / square / rounded, 6–20 mm, your own PNG/JPG/PDF, applied to every page at once.
- **Themeable**: colour, fonts, sizes and margins live in `config/theme.json`.

## Install

### As an AI skill (recommended)

```bash
git clone https://github.com/SStemCell/latex-sci-slide-skill.git ~/.workbuddy/skills/latex-sci-slide
# or
git clone https://github.com/SStemCell/latex-sci-slide-skill.git ~/.claude/skills/latex-sci-slide
```

Any client that reads `SKILL.md` will pick it up on the next session.

### As a CLI

```bash
git clone https://github.com/SStemCell/latex-sci-slide-skill.git
cd latex-sci-slide-skill
pip install -r requirements.txt
python deck.py init demo
python deck.py build demo
```

### Requirements

- Python 3.9+
- TeX Live 2020+ / MiKTeX with `xelatex`, `ctex`, `beamer`, `textpos`, `unicode-math`, `booktabs`, `calligra`
- `pymupdf`, `Pillow`

**Fonts** — `config/theme.json` → `fonts` is a fallback chain; the first installed candidate wins.

| Platform | CJK | Latin |
|---|---|---|
| Windows | `KaiTi` | `Times New Roman` |
| macOS | `Kaiti SC` | `Times New Roman` |
| Linux | `Noto Serif CJK SC` | `TeX Gyre Termes` |

On Linux install `fonts-noto-cjk` and run `fc-cache -fv` if CJK glyphs come out as boxes.

## Workflow

```bash
python deck.py init demo          # 1. scaffold: deck.json + template + example figure
python deck.py serve demo 8772    # 2. workbench at http://127.0.0.1:8772
python deck.py build demo         # 3. out/deck.pdf + per-page PNGs
python deck.py check demo         # pre-delivery sanity check
```

Windows users can double-click `scripts/start-workbench.bat`, which scaffolds `demo/` if needed
and opens the browser.

## Repository layout

```
SKILL.md                skill entry point: workflow and hard rules (what the AI reads)
deck.py                 CLI: init / serve / build / check / outline
scislide_tex/           engine: deck.json → tex → pdf
tools/editor/           local workbench (HTTP, bound to 127.0.0.1 only)
template/               beamer theme (scislide.sty), badge, calibration sample
config/theme.json       colours, sizes, fonts, margins, badge
references/             writing rules: content, math, typography, layout, pitfalls
examples/               sample deck.json and figure
scripts/                launcher scripts, badge generator
```

## Make it yours

| Change | Where |
|---|---|
| Brand colour | `config/theme.json` → `colors.brand` **and** `\definecolor{scibrand}` in `template/scislide.sty` |
| Badge | workbench "徽标 → 换图片…", or replace `template/pic/mark_navy.png` / change `logo.file` |
| Badge shape & size | workbench badge panel (circle/square/rounded, 6–20 mm) → `deck.json` → `meta.logo` |
| Fonts | `config/theme.json` → `fonts` |
| Type scale / margins | `config/theme.json` → `sizes` / `layout` |

`python scripts/make_badge.py --brand 1F6FEB` regenerates the badge in a different colour.

## License

[MIT](LICENSE). `template/scislide.sty` is derived from beamer's `smoothbars` outer theme and
keeps its original (LPPL / GPL) licensing.

## Acknowledgements

beamer, `smoothbars`, `ctex` / `xeCJK`, `unicode-math`, `textpos`, `booktabs`, and the APS/PRL
typesetting conventions.
