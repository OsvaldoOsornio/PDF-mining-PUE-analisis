# src/stage3/description_parsers.py
from __future__ import annotations
import re

HARD_STOP_WORDS = [
    "MATERIALES",
    "MANO DE OBRA",
    "EQUIPO",
    "HERRAMIENTA",
    "SUBTOTAL",
    "TOTAL",
    "COSTO DIRECTO",
    "INDIRECTOS",
    "FINANCIAMIENTO",
    "UTILIDAD",
    "IMPORTE",
]

def extract_descripcion_vertical(text: str, trigger_word: str) -> str:
    lines = [ln.rstrip() for ln in text.splitlines()]
    trig = trigger_word.upper()
    start_idx = None

    for idx, line in enumerate(lines):
        if trig in line.upper():
            start_idx = idx
            break
    if start_idx is None:
        return ""

    desc = []
    for i in range(start_idx + 1, len(lines)):
        line = lines[i].strip()
        up = line.upper()
        if not line:
            continue
        if up.startswith("PARTIDA"):
            continue
        if any(w in up for w in HARD_STOP_WORDS):
            break

        cut = re.split(
            r"(?i)\b(Unidad\s*:|CANTIDAD\s*:|Precio unitario\s*:)",
            line,
            maxsplit=1,
        )[0].strip()
        if cut:
            desc.append(cut)

    return " ".join(desc).strip()


def extract_descripcion_horizontal(text: str, trigger_word: str) -> str:
    lines = [ln.rstrip() for ln in text.splitlines()]
    trig = trigger_word.upper()
    start_idx = None

    for idx, line in enumerate(lines):
        if trig in line.upper():
            start_idx = idx
            break
    if start_idx is None:
        return ""

    desc = []

    first = lines[start_idx]
    m = re.search(r"\$\s*[\d.,]+\s*(.*)", first)
    if m and m.group(1).strip():
        desc.append(m.group(1).strip())

    for i in range(start_idx + 1, len(lines)):
        line = lines[i].strip()
        up = line.upper()
        if not line:
            continue
        if any(w in up for w in HARD_STOP_WORDS):
            break
        desc.append(line)

    return " ".join(desc).strip()


def extract_descripcion(text: str, strategy: str, trigger_word: str) -> str:
    if strategy == "vertical":
        return extract_descripcion_vertical(text, trigger_word)
    if strategy == "horizontal":
        return extract_descripcion_horizontal(text, trigger_word)
    # "none" or unknown → no descripcion
    return ""


def extract_descripcion_none(text: str) -> str:
    return ""
