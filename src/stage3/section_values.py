# src/stage3/section_values.py
from __future__ import annotations

import re
from typing import Optional

from .section_boxes import build_lines
from .header_fields import extract_field_by_anchor

NUM_TOKEN_RE = re.compile(r"^\$?\(?\d[\d,]*\.?\d*\)?$")   # token-level numeric
PCT_RE = re.compile(r"%$")


def _norm_num_token(s: str) -> Optional[float]:
    """
    Convert token like "$2,336,414.55" or "2,336,414.55" to float.
    Returns None if not parseable.
    """
    if not s:
        return None
    s = s.strip()
    s = s.replace("$", "").replace(",", "")
    s = s.replace(" ", "")
    # parentheses for negatives: (123.45)
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    try:
        v = float(s)
        return -v if neg else v
    except Exception:
        return None


def extract_last_non_percent_number(tokens: list[dict]) -> tuple[Optional[float], dict]:
    """
    Returns (value, trace)
    """
    candidates = []
    for t in tokens:
        txt = (t.get("text") or "").strip()
        if not txt:
            continue

        # Skip obvious percentages
        if PCT_RE.search(txt):
            continue

        # Must look like a numeric token
        if not NUM_TOKEN_RE.match(txt):
            continue

        v = _norm_num_token(txt)
        if v is None:
            continue

        candidates.append({
            "raw": txt,
            "value": v,
            "x0": t.get("x0"), "y0": t.get("y0"),
            "x1": t.get("x1"), "y1": t.get("y1"),
        })

    chosen = candidates[-1] if candidates else None
    trace = {
        "n_candidates": len(candidates),
        "last_candidates": candidates[-3:] if len(candidates) >= 3 else candidates,
        "chosen": chosen,
    }
    return (chosen["value"] if chosen else None, trace)


def tokens_in_span(page_tokens: list[dict], span: dict) -> list[dict]:
    """
    Filter tokens within the span rectangle on the page.
    Span fields: x0,x1,y0,y1
    """
    x0, x1 = float(span["x0"]), float(span["x1"])
    y0, y1 = float(span["y0"]), float(span["y1"])

    out = []
    for t in page_tokens:
        ty0 = t.get("y0")
        tx0 = t.get("x0")
        if ty0 is None or tx0 is None:
            continue
        ty0 = float(ty0)
        tx0 = float(tx0)

        if ty0 < y0 or ty0 >= y1:
            continue
        if tx0 < x0 or tx0 > x1:
            continue

        out.append(t)

    # reading-ish order
    out.sort(key=lambda t: (float(t.get("y0", 0.0)), float(t.get("x0", 0.0))))
    return out


def extract_values_from_boxes(grouped_apu: dict, boxes_out: dict) -> dict:
    """
    grouped_apu: the original grouped APU payload with pages/tokens
    boxes_out: output from extract_section_boxes_from_grouped_apu

    Returns: boxes_out + {sections: {name: {value, traces, spans}}}
    """
    # index tokens by page_index for fast lookup
    page_tokens_map = {}
    for p in grouped_apu.get("pages", []):
        page_tokens_map[p.get("page_index")] = p.get("tokens", [])

    out = {"apu_key": boxes_out.get("apu_key"), 
           "sections": {}, 
           "debug": boxes_out.get("debug", [])
        }

        # ----------------------------
    # NEW: header fields (once per APU)
    # ----------------------------
    COSTO_DIRECTO_RX = re.compile(r"\bCOSTO\s+DIRECTO\b", re.IGNORECASE)
    PRECIO_UNITARIO_RX = re.compile(r"\bPRECIO\s+UNITARIO\b", re.IGNORECASE)

    costo_directo = None
    precio_unitario = None
    header_traces = {"costo_directo": [], "precio_unitario": []}

    for p in grouped_apu.get("pages", []):
        page_idx = p.get("page_index")
        toks = p.get("tokens", [])

        # Build line objects from tokens
        lines_obj = build_lines(toks, y_tol_mult=0.4)
        page_lines = [{"text": ln.text, "text_norm": ln.text_norm, "tokens": ln.tokens} for ln in lines_obj]

        v_cd, tr_cd = extract_field_by_anchor(page_lines, COSTO_DIRECTO_RX, lookahead_lines=0) #tolerance of lines
        if v_cd is not None:
            costo_directo = v_cd
        header_traces["costo_directo"].append({"page_index": page_idx, **tr_cd})

        v_pu, tr_pu = extract_field_by_anchor(page_lines, PRECIO_UNITARIO_RX, lookahead_lines=0) #tolerance of lines
        if v_pu is not None:
            precio_unitario = v_pu
        header_traces["precio_unitario"].append({"page_index": page_idx, **tr_pu})

    out["costo_directo"] = costo_directo
    out["precio_unitario"] = precio_unitario
    out["header_traces"] = header_traces


    for sec_name, sec in (boxes_out.get("sections", {}) or {}).items():
        spans = sec.get("spans", [])
        sec_values = []
        sec_traces = []

        for sp in spans:
            page_idx = sp["page_index"]
            toks = tokens_in_span(page_tokens_map.get(page_idx, []), sp)
            v, trace = extract_last_non_percent_number(toks)

            sec_values.append(v)
            sec_traces.append({
                "page_index": page_idx,
                "span": sp,
                "trace": trace,
            })

        # Aggregation rule (v1): last non-null across spans
        final = None
        for v in sec_values:
            if v is not None:
                final = v


        out["sections"][sec_name] = {
            "value": final,
            "span_values": sec_values,
            "spans": spans,
            "traces": sec_traces,
        }

    return out
