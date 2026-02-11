# src/stage3/section_boxes.py
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Dict, List, Any


@dataclass
class Line:
    y0: float
    tokens: list[dict]
    text: str
    text_norm: str


def _norm_text(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s


def build_lines(tokens: list[dict], y_tol_mult: float = 0.4) -> list[Line]:
    """
    Cluster tokens into visual lines using y0 tolerance derived from median token height.
    Then join each line into text.
    """
    clean = []
    for t in tokens:
        txt = (t.get("text") or "").strip()
        if not txt:
            continue
        clean.append({
            "text": txt,
            "x0": float(t.get("x0", 0.0)),
            "x1": float(t.get("x1", 0.0)),
            "y0": float(t.get("y0", 0.0)),
            "h": float(t.get("h", 0.0)) if t.get("h") is not None else 0.0,
            "raw": t,
        })

    if not clean:
        return []

    hs = sorted([t["h"] for t in clean if t["h"] > 0])
    if hs:
        mid = hs[len(hs) // 2]
        y_tol = max(2.0, y_tol_mult * mid)
    else:
        y_tol = 8.0

    clean.sort(key=lambda t: (t["y0"], t["x0"]))

    lines_raw: list[list[dict]] = []
    current: list[dict] = []
    current_y: Optional[float] = None

    for t in clean:
        if current_y is None:
            current = [t]
            current_y = t["y0"]
            continue

        if abs(t["y0"] - current_y) <= y_tol:
            current.append(t)
            current_y = (current_y * (len(current) - 1) + t["y0"]) / len(current)
        else:
            lines_raw.append(current)
            current = [t]
            current_y = t["y0"]

    if current:
        lines_raw.append(current)

    out: list[Line] = []
    for ln in lines_raw:
        ln.sort(key=lambda t: t["x0"])
        text = " ".join(t["text"] for t in ln)
        text = _norm_text(text)
        out.append(Line(
            y0=float(ln[0]["y0"]),
            tokens=[t["raw"] for t in ln],
            text=text,
            text_norm=text.upper(),
        ))
    return out


def detect_section(line_text_norm: str, section_regexes: list[tuple[str, re.Pattern]]) -> Optional[str]:
    for name, rx in section_regexes:
        if rx.search(line_text_norm):
            return name
    return None


def extract_section_boxes_from_grouped_apu(
    grouped_apu: dict,
    profile: dict,
    y_top_cutoff: float | None = None,
    y_bottom_cutoff: float | None = None,
) -> dict:
    """
    Input: one grouped APU tokens.json dict:
      {"apu_key": "...", "pages":[{"page_index":..., "tokens":[...]}]}

    Output:
      {"apu_key":..., "sections": {section_name: {"spans":[...]} }, "debug":[...]}
    """
    stop_all_rx = re.compile(profile["stop_all"], re.IGNORECASE)
    section_regexes = []
    for sec_name, patterns in profile["section_map"].items():
        for pat in patterns:
            section_regexes.append((sec_name, re.compile(pat, re.IGNORECASE)))

    apu_key = grouped_apu.get("apu_key")
    result = {"apu_key": apu_key, "sections": {}, "debug": []}

    # Sections appear in document order; we’ll build windows per page
    for page in grouped_apu.get("pages", []):
        page_idx = page.get("page_index")
        tokens = page.get("tokens", [])

        # y filtering (optional)
        if y_top_cutoff is not None or y_bottom_cutoff is not None:
            filtered = []
            for t in tokens:
                y0 = t.get("y0")
                if y0 is None:
                    continue
                y0 = float(y0)
                if (y_top_cutoff is not None) and (y0 < y_top_cutoff):
                    continue
                if (y_bottom_cutoff is not None) and (y0 > y_bottom_cutoff):
                    continue
                filtered.append(t)
            tokens = filtered

        lines = build_lines(tokens, y_tol_mult=profile.get("y_tol_mult", 0.4))

        # Find trigger lines (section starts) up to stop_all
        triggers: list[dict] = []
        for li, ln in enumerate(lines):
            if stop_all_rx.search(ln.text_norm):
                triggers.append({"type": "STOP_ALL", "line_i": li, "y0": ln.y0, "text": ln.text})
                break

            sec = detect_section(ln.text_norm, section_regexes)
            if sec:
                triggers.append({"type": "SECTION", "section": sec, "line_i": li, "y0": ln.y0, "text": ln.text})

        # Build windows by appearance
        # Example: SECTION(materiales) -> SECTION(mano_obra) -> ... -> STOP_ALL
        for ti, tr in enumerate(triggers):
            if tr["type"] != "SECTION":
                continue

            start_i = tr["line_i"]
            start_y = tr["y0"]

            # end at next SECTION or STOP_ALL, otherwise end at last line + epsilon
            end_y = None
            for nxt in triggers[ti + 1:]:
                if nxt["type"] in ("SECTION", "STOP_ALL"):
                    end_y = nxt["y0"]
                    break
            if end_y is None:
                # page ends; set to a value slightly larger than last line y0
                end_y = lines[-1].y0 + 1.0 if lines else start_y + 1.0

            # Collect tokens in [start_y, end_y)
            window_tokens = []
            for tok in tokens:
                y0 = tok.get("y0")
                if y0 is None:
                    continue
                y0 = float(y0)
                if y0 < start_y:
                    continue
                if y0 >= end_y:
                    continue
                window_tokens.append(tok)

            if not window_tokens:
                continue

            x0_min = min(float(t.get("x0", 0.0)) for t in window_tokens)
            x1_max = max(float(t.get("x1", 0.0)) for t in window_tokens)

            sec_name = tr["section"]
            sec_entry = result["sections"].setdefault(sec_name, {"spans": []})
            sec_entry["spans"].append({
                "page_index": page_idx,
                "y0": start_y,
                "y1": end_y,
                "x0": x0_min,
                "x1": x1_max,
                "trigger_text": tr["text"],
            })

        # Debug record per page
        result["debug"].append({
            "page_index": page_idx,
            "n_lines": len(lines),
            "triggers": triggers,
        })

    return result
