from __future__ import annotations

import re

from .section_boxes import build_lines


def _tokens_in_y_window(
    tokens: list[dict],
    y0: float,
    y1: float,
    x0: float | None = None,
    x1: float | None = None,
) -> list[dict]:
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
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = re.sub(r"\n{2,}", "\n", raw).strip()
    return raw


def _find_anchor_line(lines, anchor_rx: re.Pattern):
    for i, ln in enumerate(lines):
        if anchor_rx.search(ln.text):
            return i
    return None


def _find_stop_line(lines, start_i: int, stop_words: list[str], stop_rx: re.Pattern | None):
    for i in range(start_i + 1, len(lines)):
        txt_upper = (lines[i].text or "").upper()
        if stop_words and any(word in txt_upper for word in stop_words):
            return i
        if stop_rx and stop_rx.search(lines[i].text):
            return i
    return None


def extract_concepto_from_grouped_apu(grouped_apu: dict, profile: dict) -> tuple[str, dict]:
    """Extract concepto text block from grouped token pages."""
    anchor_rx = re.compile(profile["anchor"], re.IGNORECASE)
    stop_rx = re.compile(profile["stop"], re.IGNORECASE) if profile.get("stop") else None

    y_tol_mult = float(profile.get("y_tol_mult", 0.4))
    y_min = profile.get("y_min")
    y_max = profile.get("y_max")
    x_min = profile.get("x_min")
    x_max = profile.get("x_max")
    max_pages = int(profile.get("max_pages", 50))
    stop_words = [w.upper() for w in profile.get("stop_words", [])]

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
    for page in pages[:max_pages]:
        page_idx = page.get("page_index")
        tokens = page.get("tokens", []) or []
        if not tokens:
            continue

        lines = build_lines(tokens, y_tol_mult=y_tol_mult)
        if not lines:
            continue

        anchor_i = _find_anchor_line(lines, anchor_rx)
        if anchor_i is None and y_min is None:
            continue

        if y_min is not None:
            start_y = float(y_min)
            anchor_line_text = lines[anchor_i].text if anchor_i is not None else None
            stop_i = _find_stop_line(lines, anchor_i or 0, stop_words, stop_rx)
        else:
            start_y = float(lines[anchor_i].y0) + 1.0
            anchor_line_text = lines[anchor_i].text
            stop_i = _find_stop_line(lines, anchor_i, stop_words, stop_rx)

        if stop_i is not None:
            end_y = float(lines[stop_i].y0)
        else:
            end_y = float(lines[-1].y0) + 2.0

        if y_max is not None:
            end_y = min(end_y, float(y_max))

        if end_y <= start_y:
            continue

        window_tokens = _tokens_in_y_window(tokens, y0=start_y, y1=end_y, x0=x_min, x1=x_max)
        if not window_tokens:
            continue

        text = _rebuild_text(window_tokens, y_tol_mult=y_tol_mult)
        if len(text.strip()) < 5:
            continue

        best_text = text.strip()
        best_trace = {
            "found": True,
            "anchor_line": anchor_line_text,
            "page_index": page_idx,
            "span": {"y0": start_y, "y1": end_y, "x0": x_min, "x1": x_max},
            "n_tokens": len(window_tokens),
            "preview": " ".join(best_text.split()[:20]),
        }
        break

    return best_text, best_trace
