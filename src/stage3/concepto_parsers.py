# src/stage3/concepto_parsers.py
from __future__ import annotations

import re
from typing import Optional, Tuple

from .section_boxes import build_lines
from .helpers_common import normalize_text

def _tokens_in_y_window(tokens: list[dict], y0: float, y1: float, x0: float | None = None, x1: float | None = None) -> list[dict]:
    out = []
    for t in tokens:
        ty0 = t.get("y0")
        tx0 = t.get("x0")
        if ty0 is None or tx0 is None:
            continue
        ty0 = float(ty0)
        tx0 = float(tx0)

        if ty0 < y0 or ty0 >= y1:
            continue
        if x0 is not None and tx0 < float(x0):
            continue
        if x1 is not None and tx0 > float(x1):
            continue
        out.append(t)

    out.sort(key=lambda t: (float(t.get("y0", 0.0)), float(t.get("x0", 0.0))))
    return out

def _rebuild_text(tokens: list[dict], y_tol_mult: float = 0.4) -> str:
    lines = build_lines(tokens, y_tol_mult=y_tol_mult)
    raw = "\n".join(ln.text for ln in lines if ln.text)
    # normalize_text lowercases; for Concepto you may want to preserve case:
    # keep it simple: collapse whitespace only
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = re.sub(r"\n{2,}", "\n", raw).strip()
    return raw

def extract_concepto_from_grouped_apu(grouped_apu: dict, profile: dict) -> tuple[str, dict]:
    """
    Returns: (concepto_text, trace)
    profile expected keys:
      - anchor: regex string for 'CONCEPTO' trigger
      - stop: regex string for end boundary (e.g. COSTO DIRECTO)
      - y_tol_mult: float (optional)
      - x_min/x_max: optional clamp for Concepto column
      - max_pages: optional safety
    """
    anchor_rx = re.compile(profile["anchor"], re.IGNORECASE)
    stop_rx = re.compile(profile["stop"], re.IGNORECASE) if profile.get("stop") else None

    y_tol_mult = float(profile.get("y_tol_mult", 0.4))
    y_min = profile.get("y_min", None)
    y_max = profile.get("y_max", None)
    x_min = profile.get("x_min", None)
    x_max = profile.get("x_max", None)
    max_pages = int(profile.get("max_pages", 50))

    best_text = ""
    best_trace = {
        "found": False,
        "anchor_line": None,
        "page_index": None,
        "span": None,
        "n_tokens": 0,
        "preview": "",
    }

    pages = grouped_apu.get("pages", []) or []
    for pi, p in enumerate(pages[:max_pages]):
        page_idx = p.get("page_index")
        tokens = p.get("tokens", []) or []
        if not tokens:
            continue

        # Build lines for anchor/stop detection
        lines = build_lines(tokens, y_tol_mult=y_tol_mult)

        stop_words = [w.upper() for w in profile.get("stop_words", [])]
        stop_mode = profile.get("stop_mode", "regex")

        anchor_i = None
        stop_i = None

        for i, ln in enumerate(lines):
            text_u = (ln.text or "").upper()

            if anchor_i is None and anchor_rx.search(ln.text):
                anchor_i = i
                continue

            if anchor_i is not None and stop_words:
                for w in stop_words:
                    if w in text_u:
                        stop_i = i
                        break
                if stop_i is not None:
                    break

        # Default start: just below anchor line
        start_y = float(lines[anchor_i].y0) + 1.0

        # If profile y_min is set, it overrides the anchor-based start
        if y_min is not None:
            start_y = float(y_min)

        # Default end: stop line or page end
        if stop_i is not None:
            end_y = float(lines[stop_i].y0)
        else:
            end_y = float(lines[-1].y0) + 2.0

        # If profile y_max is set, cap the end_y (hard ceiling)
        if y_max is not None:
            end_y = min(end_y, float(y_max))

        window_tokens = _tokens_in_y_window(
            tokens,
            y0=start_y,
            y1=end_y,
            x0=x_min,
            x1=x_max,
        )

        if not window_tokens:
            continue

        text = _rebuild_text(window_tokens, y_tol_mult=y_tol_mult)

        # Cleaning rule (minimal): drop empty / extremely short results
        if len(text.strip()) < 5:
            continue

        # Choose first good hit (or you can choose the longest)
        best_text = text.strip()
        best_trace = {
            "found": True,
            "anchor_line": lines[anchor_i].text,
            "page_index": page_idx,
            "span": {"y0": start_y, "y1": end_y, "x0": x_min, "x1": x_max},
            "n_tokens": len(window_tokens),
            "preview": " ".join(best_text.split()[:20]),
        }
        break

    return best_text, best_trace
