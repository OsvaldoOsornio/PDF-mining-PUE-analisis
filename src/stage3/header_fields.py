# src/stage3/header_fields.py
from __future__ import annotations

import re
from typing import Optional, Tuple, Dict, Any

NUM_TOKEN_RE = re.compile(r"^\$?\(?\d[\d,]*\.?\d*\)?$")  # token-level numeric/currency
PCT_RE = re.compile(r"%$")


def _norm_num_token(s: str) -> Optional[float]:
    if not s:
        return None
    s = s.strip().replace("$", "").replace(",", "").replace(" ", "")
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    try:
        v = float(s)
        return -v if neg else v
    except Exception:
        return None


def _choose_rightmost_number(tokens: list[dict]) -> Tuple[Optional[float], dict]:
    """
    Choose numeric token with max x0 (rightmost) among candidates.
    """
    candidates = []
    for t in tokens:
        txt = (t.get("text") or "").strip()
        if not txt:
            continue
        if PCT_RE.search(txt):
            continue
        if not NUM_TOKEN_RE.match(txt):
            continue

        v = _norm_num_token(txt)
        if v is None:
            continue

        candidates.append({
            "raw": txt,
            "value": v,
            "x0": float(t.get("x0", 0.0)),
            "y0": float(t.get("y0", 0.0)) if t.get("y0") is not None else None,
            "x1": float(t.get("x1", 0.0)),
            "y1": float(t.get("y1", 0.0)) if t.get("y1") is not None else None,
        })

    if not candidates:
        return None, {"n_candidates": 0, "candidates": [], "chosen": None}

    candidates.sort(key=lambda c: c["x0"])
    chosen = candidates[-1]
    return chosen["value"], {"n_candidates": len(candidates), "candidates": candidates[-5:], "chosen": chosen}


def extract_field_by_anchor(
    page_lines: list[dict],
    anchor_rx: re.Pattern,
    lookahead_lines: int = 2,
) -> Tuple[Optional[float], dict]:
    """
    page_lines: list of dicts like {"text_norm": "...", "tokens": [...], "text": "..."}
    Finds anchor line, then searches same line and up to lookahead_lines below.
    """
    for i, ln in enumerate(page_lines):
        if anchor_rx.search(ln["text_norm"]):
            region_tokens = []
            region_lines = []
            for j in range(i, min(len(page_lines), i + 1 + lookahead_lines)):
                region_lines.append(page_lines[j]["text"])
                region_tokens.extend(page_lines[j]["tokens"])

            value, sel_trace = _choose_rightmost_number(region_tokens)
            trace = {
                "anchor_line": ln["text"],
                "region_lines": region_lines,
                "selector": "rightmost_number",
                "selector_trace": sel_trace,
            }
            return value, trace

    return None, {"anchor_line": None, "region_lines": [], "selector": "rightmost_number", "selector_trace": {"n_candidates": 0}}
