# -*- coding: utf-8 -*-
"""latex-sci-slide 版式工作台服务。

    python -m scislide_tex serve <项目目录> [端口]

只绑定 127.0.0.1。API：
    GET  /api/deck          读 deck.json
    POST /api/deck          写 deck.json（顺带重写 大纲.md）
    POST /api/tex           只出 .tex（看源码）
    POST /api/build         编译出 PDF + 每页 PNG + 实测高度
    GET  /api/meta          项目路径 / theme / 是否手改了 tex
    GET  /api/line?p=&id=   某个块对应的 deck.tex 行号 + 该段源码
    GET  /api/outline       大纲.md 的当前内容（由 deck.json 生成）
    GET  /api/editors       取「用哪个程序打开 tex」的配置
    POST /api/editors       存该配置（程序路径 + 参数模板）
    POST /api/pick-editor   弹系统文件对话框选 .exe
    POST /api/open          用该程序打开 out/deck.tex 的某一行
    POST /api/autolayout    把某页（或全篇）的坐标整页交回 LaTeX 重排
    POST /api/revert        丢弃手改，按 deck.json 重新生成并编译
    GET  /out/… /figures/… /pic/…   静态文件
"""
import hashlib
import json
import mimetypes
import os
import posixpath
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SKILL_ROOT)

from scislide_tex import build as builder          # noqa: E402
from scislide_tex import config as cfg            # noqa: E402
from scislide_tex import logo as logo_mod          # noqa: E402
from scislide_tex import outline as outline_mod    # noqa: E402

PROJECT = None
_LOCK = threading.Lock()
PREFS = os.path.join(HERE, "prefs.json")

# ---------------------------------------------------------------- 编辑器

# 默认留空，不做任何猜测：`code` 这类命令名常被别的 IDE 抢占（实测会拉起 Qoder）。
# 由用户在「源码 → 程序路径」里显式选一个 .exe，存进 prefs.json。
_DEFAULT_PREFS = {"editorPath": "", "editorArgs": "-g {file}:{line}"}
_PH = "\x00FILE\x00"
EXE_HINT = [
    r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",
    r"%ProgramFiles%\Microsoft VS Code\Code.exe",
    r"%LOCALAPPDATA%\Programs\cursor\Cursor.exe",
]


def load_prefs():
    p = dict(_DEFAULT_PREFS)
    if os.path.exists(PREFS):
        try:
            with open(PREFS, encoding="utf-8") as f:
                p.update(json.load(f))
        except Exception:
            pass
    p.pop("editor", None)          # 旧版的 id 式配置，已废弃
    p.pop("custom", None)
    return p


def save_prefs(p):
    with open(PREFS, "w", encoding="utf-8") as f:
        json.dump({"editorPath": p.get("editorPath", ""),
                   "editorArgs": p.get("editorArgs", _DEFAULT_PREFS["editorArgs"])},
                  f, ensure_ascii=False, indent=2)


def _arg_list(tpl, target, line):
    """参数模板 -> argv 列表。

    先把 {file} 换成不可能出现在路径里的占位符，再按空白切分，最后换回真实路径：
    这样带空格的路径（中文目录很常见）不必加引号也不会被拆开。
    """
    cmd = (tpl or "{file}").replace("{file}", _PH).replace("{line}", str(line))
    return [t.replace(_PH, target) for t in cmd.split() if t]


def _proc_alive(image):
    """按镜像名查进程还在不在。查不了就当活着（不误报）。"""
    if not sys.platform.startswith("win"):
        return True
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % image], capture_output=True)
        return image.encode("mbcs", "replace") in (r.stdout or b"")
    except Exception:
        return True


def _launch(target, line):
    """用用户指定的程序打开 target 并定位到 line。

    返回 (程序名, 是否证实已启动)。

    为什么要"证实"：Electron 系（VS Code/Qoder/Cursor）从某些受限会话里拉起时，
    ShellExecute 会返回成功、进程也能起来，但一两秒内就退出，界面上什么都没有；
    而记事本这类原生程序同样条件下正常。所以这里 2 秒后查一次进程，
    查不到就**只提示、不失败**——宁可让用户自己判断，也不要拦下一个其实能用的配置。
    """
    prefs = load_prefs()
    exe = (prefs.get("editorPath") or "").strip()
    if not exe:
        raise RuntimeError("还没选编辑器程序：请在「源码 → 程序路径」里指定一个 .exe")
    if not os.path.exists(exe):
        raise RuntimeError("程序不存在：%s" % exe)

    params = " ".join('"%s"' % a if (" " in a or not a) else a
                      for a in _arg_list(prefs.get("editorArgs"), target, line))
    image = os.path.basename(exe)

    # 先按资源管理器双击的方式（ShellExecute）拉起，失败再退回 Popen
    started = False
    if sys.platform.startswith("win"):
        try:
            import ctypes
            rc = ctypes.windll.shell32.ShellExecuteW(None, "open", exe, params,
                                                     os.path.dirname(exe), 1)
            started = rc > 32
        except Exception:
            started = False
    if not started:
        args = [exe] + _arg_list(prefs.get("editorArgs"), target, line)
        if exe.lower().endswith((".cmd", ".bat")):
            args = ["cmd", "/c"] + args
        kw = {"close_fds": True}
        if sys.platform.startswith("win"):
            kw["creationflags"] = 0x00000008              # DETACHED_PROCESS
        else:
            kw["start_new_session"] = True
        subprocess.Popen(args, **kw)

    time.sleep(2.0)
    return image, _proc_alive(image)


def _pick_exe():
    """弹系统文件对话框让用户选 .exe；拿不到就让前端改成手填。"""
    return _pick_file("选择用来打开 deck.tex 的程序",
                      "程序 (*.exe)|*.exe|所有文件 (*.*)|*.*")


# ---------------------------------------------------------------- 图片

IMG_EXT = (".pdf", ".png", ".jpg", ".jpeg")


def _img_size(path):
    """返回 (w, h)：PDF 用第一页的页面尺寸，位图用像素尺寸。"""
    if path.lower().endswith(".pdf"):
        import pymupdf
        d = pymupdf.open(path)
        try:
            r = d[0].rect
            return float(r.width), float(r.height)
        finally:
            d.close()
    from PIL import Image
    with Image.open(path) as im:
        return float(im.width), float(im.height)


def _same_file(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as f1, open(b, "rb") as f2:
            h1 = hashlib.sha1(f1.read()).hexdigest()
            h2 = hashlib.sha1(f2.read()).hexdigest()
        return h1 == h2
    except Exception:
        return False


def _store_image(src):
    """把用户选的图片拷进 <项目>/figures，返回 (相对路径, w, h)。

    - 只收 pdf / png / jpg；PDF 原样保留为矢量，交给 xelatex 直接排版
    - 同名但内容相同 → 复用，不产生 _1、_2 的碎片
    """
    src = os.path.abspath(src)
    if not os.path.isfile(src):
        raise RuntimeError("文件不存在：%s" % src)
    ext = os.path.splitext(src)[1].lower()
    if ext not in IMG_EXT:
        raise RuntimeError("只支持 %s（PDF 是矢量，优先用它）" % " / ".join(IMG_EXT))
    stem = re.sub(r"[^\w\u4e00-\u9fa5.\-]+", "_", os.path.splitext(os.path.basename(src))[0])[:60] or "img"
    dstdir = os.path.join(PROJECT, "figures")
    os.makedirs(dstdir, exist_ok=True)

    name, i = stem + ext, 1
    while os.path.exists(os.path.join(dstdir, name)):
        dst = os.path.join(dstdir, name)
        if _same_file(src, dst):
            return "figures/" + name, *_img_size(dst)
        name = "%s_%d%s" % (stem, i, ext)
        i += 1
    dst = os.path.join(dstdir, name)
    shutil.copy2(src, dst)
    w, h = _img_size(dst)
    return "figures/" + name, w, h


LOGO_EXT = (".png", ".jpg", ".jpeg", ".pdf")


def _store_logo(src):
    """把用户选的徽标拷进 <项目>/pic，返回相对路径。同名不同内容不覆盖，另起编号。"""
    src = os.path.abspath(src)
    if not os.path.isfile(src):
        raise RuntimeError("文件不存在：%s" % src)
    ext = os.path.splitext(src)[1].lower()
    if ext not in LOGO_EXT:
        raise RuntimeError("徽标只支持 %s" % " / ".join(LOGO_EXT))
    try:
        _img_size(src)                       # 打不开的图提前报错，别等到编译
    except Exception as e:
        raise RuntimeError("这张图读不出来：%s" % e)
    dstdir = os.path.join(PROJECT, "pic")
    os.makedirs(dstdir, exist_ok=True)
    name, i = "logo" + ext, 1
    while os.path.exists(os.path.join(dstdir, name)):
        dst = os.path.join(dstdir, name)
        if _same_file(src, dst):
            return "pic/" + name
        name = "logo-%d%s" % (i, ext)
        i += 1
    shutil.copy2(src, os.path.join(dstdir, name))
    return "pic/" + name


def _preview(rel, dpi=170):
    """画布用的位图预览。PDF 用 pymupdf 渲第一页（并落盘缓存），其余原样返回。"""
    src = _safe(PROJECT, rel)
    if not src or not os.path.isfile(src):
        return None
    if not src.lower().endswith(".pdf"):
        return src
    cache = os.path.join(PROJECT, "out", ".preview")
    os.makedirs(cache, exist_ok=True)
    key = hashlib.sha1(("%s|%d|%.0f" % (rel, dpi, os.path.getmtime(src))).encode("utf-8")).hexdigest()[:16]
    out = os.path.join(cache, key + ".png")
    if not os.path.exists(out):
        import pymupdf
        d = pymupdf.open(src)
        try:
            d[0].get_pixmap(dpi=dpi).save(out)
        finally:
            d.close()
    return out


def _pick_file(title, flt):
    """弹系统文件对话框，返回用户选的绝对路径。"""
    if not sys.platform.startswith("win"):
        return {"ok": False, "error": "当前系统不支持系统文件对话框，请直接粘贴路径"}
    ps = (
        "$ErrorActionPreference='Stop';"
        "Add-Type -AssemblyName System.Windows.Forms;"
        "$d=New-Object System.Windows.Forms.OpenFileDialog;"
        "$d.Title='%s';"
        "$d.Filter='%s';"
        "if($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK)"
        "{[Console]::Out.Write($d.FileName)}"
    ) % (title, flt)
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps],
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "对话框超时（可能没显示在你的桌面上），请手工粘贴路径"}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    path = (r.stdout or "").strip()
    if not path:
        return {"ok": False, "error": "没有选择文件"}
    return {"ok": True, "path": path}


# ---------------------------------------------------------------- 源码行号

def _tex_text():
    """取 deck.tex 文本，并保证它与 deck.json 一致（除非用户手改过）。"""
    path = os.path.join(PROJECT, "out", "deck.tex")
    st = builder.tex_state(PROJECT)
    if st.get("edited"):
        with open(path, encoding="utf-8") as f:
            return f.read(), True
    deck = builder.load(PROJECT)
    tex, _ = builder.make_tex(deck, project_dir=PROJECT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(tex)
    builder.stamp_tex(PROJECT)
    return tex, False


_PAGE_RE = re.compile(r"^\s*%+\s*=+\s*page\s+(\d+)", re.I)


def _line_map(tex):
    """(页号, 块序号) -> [起行, 止行]。

    serialize() 每页先写 `% ===== page N (kind) =====`（源码里是单个 %，
    因为 Python 的 `"%%"` 转义了），随后每个块恰好写一个 textblock*（rect 也是），
    页末再有 1 个徽标 textblock。所以「页内第 k 个」=「第 k 个块」。
    """
    m = {}
    pno, idx, cur = 0, 0, None
    for i, ln in enumerate(tex.split("\n"), 1):
        hit = _PAGE_RE.match(ln)
        if hit:
            try:
                pno = int(hit.group(1))
            except ValueError:
                pno = 0
            idx = 0
            cur = None
            continue
        if "\\begin{textblock*}" in ln:
            idx += 1
            cur = [i, i]
            m[(pno, idx)] = cur
            if "\\end{textblock*}" in ln:
                cur = None
        elif "\\end{textblock*}" in ln and cur is not None:
            cur[1] = i
            cur = None
    return m


def _locate(pno, bid):
    deck = builder.load(PROJECT)
    pages = deck.get("pages", [])
    if not (1 <= pno <= len(pages)):
        return {"ok": False, "error": "页号越界"}
    page = pages[pno - 1]
    if page.get("kind", "content") != "content":
        return {"ok": False, "error": "封面/章节/致谢页没有独立块"}
    ids = [b.get("id") for b in page.get("blocks", [])]
    if bid not in ids:
        return {"ok": False, "error": "本页没有这个块"}
    idx = ids.index(bid) + 1

    tex, hand = _tex_text()
    rng = _line_map(tex).get((pno, idx))
    if not rng:
        return {"ok": False, "error": "源码里没找到对应的 textblock"}
    lines = tex.split("\n")
    return {"ok": True, "file": "out/deck.tex", "line": rng[0], "end": rng[1],
            "code": "\n".join(lines[rng[0] - 1:rng[1]]), "tex": tex, "handEdited": hand}


# ---------------------------------------------------------------- 编译

def _compile_existing():
    """直接编译磁盘上的 out/deck.tex（用户手改过的版本），不重新生成。"""
    t0 = time.time()
    proc = builder._run_xelatex(PROJECT)
    res = {"seconds": round(time.time() - t0, 2), "fits": {}, "warnings": [],
           "log": (proc.stdout or "")[-2500:]}
    pdf = os.path.join(PROJECT, "out", "deck.pdf")
    if proc.returncode != 0 or not os.path.exists(pdf):
        res["error"] = "xelatex failed"
        return res
    res["pdf"] = pdf
    res["fits"] = builder._parse_fits(proc.stdout) or {}
    try:
        import pymupdf
        doc = pymupdf.open(pdf)
        for i, pg in enumerate(doc):
            pg.get_pixmap(dpi=140).save(os.path.join(PROJECT, "out", "page-%d.png" % (i + 1)))
        res["page_count"] = len(doc)
    except Exception as e:                                     # pragma: no cover
        res["log"] += "\n[png] %s" % e
    res["warnings"] = ["正在编译你手改过的 out/deck.tex（没有用 deck.json 重新生成）"]
    return res


def _do_build(force=False):
    hand = builder.tex_state(PROJECT).get("edited", False)
    if hand and not force:
        r = _compile_existing()
        r["handEdited"] = True
        return r
    r = builder.build(PROJECT)
    r["handEdited"] = False
    return r


def _autolayout(spec):
    """整页交回 LaTeX：把该页**所有**块都改回自动（含你拖过的），再编一遍。"""
    deck = builder.load(PROJECT)
    want = None
    if spec not in ("all", None, "ALL"):
        want = set(int(x) for x in spec)
    touched = 0
    for i, page in enumerate(deck.get("pages", []), 1):
        if want is not None and i not in want:
            continue
        for b in page.get("blocks", []):
            b["auto"] = True
            b.pop("x", None)
            b.pop("y", None)
            touched += 1
    builder.save(PROJECT, deck)
    r = _do_build(force=True)
    r["blocks"] = touched
    return r


def _write_outline(deck):
    try:
        return outline_mod.write(PROJECT, deck)
    except Exception:
        return None


def _deck_rev():
    """deck.json 的内容指纹。前端带着它来写，用来挡住"过期标签页覆盖新内容"。"""
    p = os.path.join(PROJECT, "deck.json")
    if not os.path.exists(p):
        return ""
    with open(p, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def _pdf_info():
    """扫描 out/deck.pdf：有没有、什么时候编的、页数、是不是比 deck.json 旧。

    刷新页面时用它恢复「打开 PDF」按钮与编译状态——否则一刷新就变成"未编译"，
    让人以为 PDF 没了。
    """
    path = os.path.join(PROJECT, "out", "deck.pdf")
    if not os.path.exists(path):
        return {"exists": False}
    st = os.stat(path)
    info = {
        "exists": True,
        "mtime": int(st.st_mtime),
        "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
        "size": st.st_size,
        "stale": builder.pdf_stale(PROJECT),
    }
    try:
        import pymupdf
        d = pymupdf.open(path)
        info["pages"] = d.page_count
        d.close()
    except Exception:
        pass
    return info


# ---------------------------------------------------------------- HTTP

def _safe(base, rel):
    rel = posixpath.normpath("/" + str(rel)).lstrip("/")
    path = os.path.abspath(os.path.join(base, rel))
    return path if path.startswith(os.path.abspath(base)) else None


class Handler(BaseHTTPRequestHandler):
    server_version = "latex-sci-slide/1.1.2"

    def log_message(self, fmt, *a):
        pass

    def _json(self, obj, code=200, headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, ctype=None, cache="no-store"):
        if not path or not os.path.exists(path) or os.path.isdir(path):
            self.send_error(404)
            return
        ctype = ctype or mimetypes.guess_type(path)[0] or "application/octet-stream"
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def _jsonbody(self):
        raw = self._body()
        return json.loads(raw.decode("utf-8")) if raw else {}

    def do_HEAD(self):
        u = urlparse(self.path)
        p = u.path
        for pre, sub in (("/out/", "out"), ("/figures/", "figures"), ("/pic/", "pic")):
            if p.startswith(pre):
                fp = _safe(os.path.join(PROJECT, sub), p[len(pre):])
                if fp and os.path.isfile(fp):
                    self.send_response(200)
                    self.send_header("Content-Type",
                                     mimetypes.guess_type(fp)[0] or "application/octet-stream")
                    self.send_header("Content-Length", str(os.path.getsize(fp)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    return
        self.send_error(404)

    def do_GET(self):
        u = urlparse(self.path)
        p, q = u.path, parse_qs(u.query)
        if p in ("/", "/index.html"):
            return self._file(os.path.join(HERE, "static", "index.html"), "text/html; charset=utf-8")
        if p.startswith("/static/"):
            return self._file(_safe(os.path.join(HERE, "static"), p[8:]))
        if p == "/api/deck":
            return self._json(builder.load(PROJECT), headers={"X-Deck-Rev": _deck_rev()})
        if p == "/api/meta":
            try:
                deck_now = builder.load(PROJECT)
            except Exception:
                deck_now = {}
            return self._json({"project": PROJECT, "pid": os.getpid(), "theme": cfg.theme(),
                               "logo": logo_mod.cfg(deck_now),
                               "handEdited": builder.tex_state(PROJECT).get("edited", False),
                               "pdf": _pdf_info()})
        if p == "/api/outline":
            path = os.path.join(PROJECT, "大纲.md")
            txt = ""
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    txt = f.read()
            return self._json({"ok": True, "file": "大纲.md", "text": txt})
        if p == "/api/logo":
            try:
                info = logo_mod.render(PROJECT, builder.load(PROJECT))
            except Exception:
                info = None
            if not info or not info.get("abs"):
                self.send_error(404)
                return
            return self._file(info["abs"], "image/png")

        if p == "/api/line":
            try:
                pno = int((q.get("p") or ["0"])[0])
                bid = (q.get("id") or [""])[0]
            except ValueError:
                return self._json({"ok": False, "error": "参数不对"}, 400)
            with _LOCK:
                return self._json(_locate(pno, bid))
        if p == "/api/editors":
            prefs = load_prefs()
            return self._json({"path": prefs.get("editorPath", ""),
                               "args": prefs.get("editorArgs", _DEFAULT_PREFS["editorArgs"]),
                               "hint": [os.path.expandvars(h) for h in EXE_HINT]})
        if p == "/api/preview":
            rel = (q.get("p") or [""])[0]
            try:
                dpi = int((q.get("dpi") or ["170"])[0])
            except ValueError:
                dpi = 170
            try:
                out = _preview(rel, dpi)
            except Exception:
                out = None
            if not out:
                self.send_error(404)
                return
            return self._file(out, "image/png", "public, max-age=3600")
        if p == "/api/imgsize":
            rel = (q.get("p") or [""])[0]
            fp = _safe(PROJECT, rel)
            if not fp or not os.path.isfile(fp):
                return self._json({"ok": False, "error": "文件不存在"})
            try:
                w, h = _img_size(fp)
            except Exception as e:
                return self._json({"ok": False, "error": str(e)})
            return self._json({"ok": True, "w": w, "h": h})
        for pre, sub in (("/out/", "out"), ("/figures/", "figures"), ("/pic/", "pic")):
            if p.startswith(pre):
                return self._file(_safe(os.path.join(PROJECT, sub), p[len(pre):]))
        self.send_error(404)

    def do_POST(self):
        p = self.path.split("?")[0]
        try:
            if p == "/api/deck":
                body = self._jsonbody()
                deck = body.get("deck", body) if isinstance(body, dict) else body
                rev = body.get("rev") if isinstance(body, dict) else None
                cur = _deck_rev()
                if rev and cur and rev != cur:
                    return self._json({"ok": False, "conflict": True, "rev": cur,
                                       "error": "磁盘上的 deck.json 已经被别的窗口改过"}, 409)
                # fits 按页号索引，页数变少时会留下指向空页的键，顺手剪掉
                fits = (deck.get("meta") or {}).get("fits")
                if isinstance(fits, dict):
                    np_ = len(deck.get("pages") or [])
                    deck["meta"]["fits"] = {
                        k: v for k, v in fits.items()
                        if k.split(":")[0].isdigit() and 1 <= int(k.split(":")[0]) <= np_
                    }
                with _LOCK:
                    builder.save(PROJECT, deck)
                    _write_outline(deck)
                return self._json({"ok": True, "rev": _deck_rev()})

            if p == "/api/tex":
                deck = self._jsonbody()
                tex, warns = builder.make_tex(deck, project_dir=PROJECT)
                return self._json({"tex": tex, "warnings": warns})

            if p == "/api/build":
                with _LOCK:
                    r = _do_build()
                if r.get("pdf"):
                    deck = builder.load(PROJECT)
                    deck.setdefault("meta", {})["fits"] = r.get("fits", {})
                    builder.save(PROJECT, deck)
                    r["warnings"] = (r.get("warnings") or []) + builder.check(deck)
                return self._json({
                    "ok": bool(r.get("pdf")),
                    "seconds": r.get("seconds"),
                    "pageCount": r.get("page_count"),
                    "fits": r.get("fits", {}),
                    "handEdited": r.get("handEdited", False),
                    "warnings": r.get("warnings", []),
                    "log": (r.get("log") or "")[-2500:],
                    "error": r.get("error"),
                    "rev": _deck_rev(),
                })

            if p == "/api/autolayout":
                body = self._jsonbody()
                with _LOCK:
                    r = _autolayout(body.get("pages", "all"))
                ok = bool(r.get("pdf"))
                return self._json({
                    "ok": ok, "seconds": r.get("seconds"), "blocks": r.get("blocks", 0),
                    "pageCount": r.get("page_count"), "fits": r.get("fits", {}),
                    "warnings": r.get("warnings", []) or ([] if ok else [r.get("error") or "编译失败"]),
                    "error": r.get("error"),
                    "rev": _deck_rev(),
                })

            if p == "/api/editors":
                body = self._jsonbody()
                prefs = load_prefs()
                if body.get("path") is not None:
                    prefs["editorPath"] = str(body["path"])
                if body.get("args") is not None:
                    prefs["editorArgs"] = str(body["args"])
                save_prefs(prefs)
                return self._json({"ok": True})

            if p == "/api/pick-editor":
                return self._json(_pick_exe())

            if p == "/api/image/pick":
                return self._json(_pick_file(
                    "选择要插入的图片",
                    "图片与矢量图 (*.pdf;*.png;*.jpg;*.jpeg)|*.pdf;*.png;*.jpg;*.jpeg|"
                    "PDF 矢量图 (*.pdf)|*.pdf|位图 (*.png;*.jpg)|*.png;*.jpg|所有文件 (*.*)|*.*"))

            if p == "/api/logo/pick":
                return self._json(_pick_file(
                    "选择徽标图片（圆形/方形会自动裁切）",
                    "图片与矢量图 (*.png;*.jpg;*.jpeg;*.pdf)|*.png;*.jpg;*.jpeg;*.pdf|"
                    "PNG (*.png)|*.png|PDF 矢量图 (*.pdf)|*.pdf|所有文件 (*.*)|*.*"))

            if p == "/api/logo":
                body = self._jsonbody()
                try:
                    rel = _store_logo(body.get("src") or "")
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)})
                with _LOCK:
                    deck = builder.load(PROJECT)
                    deck.setdefault("meta", {}).setdefault("logo", {})["file"] = rel
                    builder.save(PROJECT, deck)
                return self._json({"ok": True, "path": rel, "rev": _deck_rev()})

            if p == "/api/image":
                body = self._jsonbody()
                src = body.get("src") or ""
                try:
                    rel, w, h = _store_image(src)
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)})
                return self._json({"ok": True, "path": rel, "w": w, "h": h,
                                   "vector": rel.lower().endswith(".pdf")})

            if p == "/api/open":
                body = self._jsonbody()
                line = int(body.get("line") or 1)
                target = os.path.join(PROJECT, "out", "deck.tex")
                if not os.path.exists(target):
                    return self._json({"ok": False, "error": "还没有 out/deck.tex，先编译一次"}, 400)
                try:
                    name, alive = _launch(target, line)
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)})
                out = {"ok": True, "editor": name, "verified": alive}
                if not alive:
                    out["warn"] = ("已请求「%s」打开，但没看到它的进程。如果这个工作台不是你自己双击 "
                                   "启动工作台.bat 起的（看顶栏 pid），IDE 会被沙箱拦下——"
                                   "请关掉它，双击 scripts/start-workbench.bat 重开后再试。" % name)
                return self._json(out)

            if p == "/api/revert":
                with _LOCK:
                    r = builder.build(PROJECT)
                return self._json({"ok": bool(r.get("pdf")), "error": r.get("error")})
        except Exception:
            return self._json({"ok": False, "log": traceback.format_exc()[-2000:]}, 500)
        self.send_error(404)


def serve(project_dir, port=8772):
    global PROJECT
    PROJECT = os.path.abspath(project_dir)
    if not os.path.exists(os.path.join(PROJECT, "deck.json")):
        raise SystemExit("找不到 %s/deck.json，先运行 init" % PROJECT)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("工作台 -> http://127.0.0.1:%d   （项目：%s）" % (port, PROJECT), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    serve(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SKILL_ROOT, "demo"))
