# -*- coding: utf-8 -*-
"""主题与字号解析。"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME_PATH = os.path.join(ROOT, "config", "theme.json")

_cache = None


def theme():
    global _cache
    if _cache is None:
        with open(THEME_PATH, encoding="utf-8") as f:
            _cache = json.load(f)
    return _cache


def clamp_size(role, value):
    """字号越界就夹回区间，并返回 (值, 是否被夹)。

    硬规矩：不允许"这一页小一点"——一页破例，全篇就再也统一不起来。
    """
    t = theme()
    v = float(value if value is not None else t["sizes"].get(role, 11.5))
    lo, hi = t["sizes"]["range"].get(role, (v, v))
    if v < lo:
        return lo, True
    if v > hi:
        return hi, True
    return v, False


def size(role, override=None):
    v, _ = clamp_size(role, override if override is not None else theme()["sizes"].get(role))
    return v


def color(name):
    return theme()["colors"].get(name, "1A1A1A")


def n(v, nd=2):
    s = ("%." + str(nd) + "f") % float(v)
    s = s.rstrip("0").rstrip(".")
    return s or "0"
