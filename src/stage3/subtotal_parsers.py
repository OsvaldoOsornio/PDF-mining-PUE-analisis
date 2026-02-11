# src/stage3/subtotal_parsers.py
from __future__ import annotations
import re
from .helpers_common import parse_number

def classify_subtotal_label(label: str) -> str | None:
    if not label:
        return None
    txt = re.sub(r"\s+", " ", label.lower())

    if "material" in txt:
        return "materiales"

    if "mano" in txt and "obra" in txt:
        return "mano_obra"

    if "herramientas de mano" in txt and "equipo de seguridad" in txt:
        return "herramientas_seguridad"

    if (
        "equipo" in txt
        or "herramienta" in txt
        or "herramienta menor" in txt
        or "equipo menor" in txt
        or "equipo de seguridad" in txt
    ):
        return "equipo_herramienta"

    return None


def is_amount_only_line(line: str) -> bool:
    if re.search(r"[A-Za-zÁÉÍÓÚÜÑ]", line):
        return False
    return bool(re.search(r"\d", line))


def extract_amount_same_or_below(lines, idx, max_look_ahead=3):
    line0 = lines[idx]
    m0 = re.search(r"\$?\s*([\d.,]+)", line0)
    if m0:
        val = parse_number(m0.group(1))
        if val is not None:
            return val

    for offset in range(1, max_look_ahead + 1):
        j = idx + offset
        if j >= len(lines):
            break
        line = lines[j]
        if not is_amount_only_line(line):
            continue
        m = re.search(r"([\d.,]+)", line)
        if m:
            val = parse_number(m.group(1))
            if val is not None:
                return val
    return None


def extract_subtotals_inline(text: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    family_totals = {
        "materiales": 0.0,
        "mano_obra": 0.0,
        "equipo_herramienta": 0.0,
        "herramientas_seguridad": 0.0,
    }
    family_seen = {k: False for k in family_totals}

    for idx, line in enumerate(lines):
        lower = line.lower()
        if "subtotal" not in lower and "total de" not in lower and "total " not in lower:
            continue

        fam = classify_subtotal_label(line)
        if not fam:
            continue

        amount = extract_amount_same_or_below(lines, idx, max_look_ahead=3)
        if amount is None:
            continue

        family_totals[fam] += amount
        family_seen[fam] = True

    result = {}
    result["subtotal_materiales"] = (
        round(family_totals["materiales"], 2) if family_seen["materiales"] else None
    )
    result["subtotal_mano_obra"] = (
        round(family_totals["mano_obra"], 2) if family_seen["mano_obra"] else None
    )
    result["subtotal_equipo_herramienta"] = (
        round(family_totals["equipo_herramienta"], 2)
        if family_seen["equipo_herramienta"]
        else None
    )
    result["subtotal_herramientas_seguridad"] = (
        round(family_totals["herramientas_seguridad"], 2)
        if family_seen["herramientas_seguridad"]
        else None
    )
    return result


def extract_subtotals_blocks(text: str) -> dict:
    """
    For formats like:

        SUBTOTAL:
        MATERIALES
        123,456.78
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    family_totals = {
        "materiales": 0.0,
        "mano_obra": 0.0,
        "equipo_herramienta": 0.0,
        "herramientas_seguridad": 0.0,
    }
    family_seen = {k: False for k in family_totals}

    i = 0
    n = len(lines)
    while i < n:
        up = lines[i].upper()
        if "SUBTOTAL" not in up:
            i += 1
            continue

        # family label
        j = i + 1
        fam_label = None
        while j < n:
            candidate = lines[j].strip()
            if not candidate:
                j += 1
                continue
            if re.fullmatch(r"[\d\.,$]+", candidate):
                break
            fam_label = candidate
            break

        fam_key = classify_subtotal_label(fam_label) if fam_label else None

        amount = None
        for k in range(i + 1, min(i + 6, n)):
            candidate = lines[k]
            m = re.search(r"\$?\s*([\d\.,]+)", candidate)
            if m:
                amount = parse_number(m.group(1))
                if amount is not None:
                    break

        if fam_key and amount is not None and fam_key in family_totals:
            family_totals[fam_key] += amount
            family_seen[fam_key] = True

        i += 1

    result = {}
    result["subtotal_materiales"] = (
        round(family_totals["materiales"], 2) if family_seen["materiales"] else None
    )
    result["subtotal_mano_obra"] = (
        round(family_totals["mano_obra"], 2) if family_seen["mano_obra"] else None
    )
    result["subtotal_equipo_herramienta"] = (
        round(family_totals["equipo_herramienta"], 2)
        if family_seen["equipo_herramienta"]
        else None
    )
    result["subtotal_herramientas_seguridad"] = (
        round(family_totals["herramientas_seguridad"], 2)
        if family_seen["herramientas_seguridad"]
        else None
    )
    return result


def extract_single_labeled_amount(text: str, labels) -> float | None:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    pattern = "|".join(re.escape(lb) for lb in labels)
    regex = re.compile(pattern, re.IGNORECASE)

    for line in lines:
        if not regex.search(line):
            continue
        m = re.search(r"\$?\s*([\d.,]+)", line)
        if m:
            val = parse_number(m.group(1))
            if val is not None:
                return val
    return None


def extract_totals_block(text: str) -> dict:
    return {
        "costo_directo": extract_single_labeled_amount(
            text, ["COSTO DIRECTO", "(CD) Costo Directo", "Costo directo"]
        ),
        "indirectos": extract_single_labeled_amount(
            text, ["INDIRECTOS", "CARGOS INDIRECTOS"]
        ),
        "financiamiento": extract_single_labeled_amount(
            text, ["FINANCIAMIENTO", "Financiamiento"]
        ),
        "utilidad": extract_single_labeled_amount(
            text, ["UTILIDAD", "Utilidad"]
        ),
        "precio_unitario": extract_single_labeled_amount(
            text, ["PRECIO UNITARIO", "Precio unitario", "P. U. del análisis"]
        ),
    }

def extract_subtotals_de1(text: str) -> dict:
    """
    DE-1 format:
      SUBTOTAL:
      MATERIALES        $681.17
      SUBTOTAL:
      MANO DE OBRA      $464.42
      SUBTOTAL:
      EQUIPO Y HERRAMIENTA  $41.80
      SUBTOTAL:
      BASICOS           $563.33
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    family_map = {
        "MATERIALES": "subtotal_materiales",
        "MANO DE OBRA": "subtotal_mano_obra",
        "EQUIPO Y HERRAMIENTA": "subtotal_equipo_herramienta",
        "BASICOS": "subtotal_basicos",
    }

    result = {v: None for v in family_map.values()}
    n = len(lines)

    for i, line in enumerate(lines):
        if "SUBTOTAL" not in line.upper():
            continue

        # 1) detect section label
        family_label = None
        for j in range(i, min(i + 5, n)):
            upj = lines[j].upper()
            for label in family_map:
                if label in upj:
                    family_label = label
                    label_line_idx = j
                    break
            if family_label:
                break

        if not family_label:
            continue

        key = family_map[family_label]

        # 2) extract amount near this line
        amount = None
        for k in range(label_line_idx, min(label_line_idx + 5, n)):
            lj = lines[k]
            if "%" in lj and "$" not in lj:
                continue
            m = re.search(r"\$?\s*([\d.,]+)", lj)
            if m:
                val = parse_number(m.group(1))
                if val is not None:
                    amount = val
                    break

        result[key] = amount

    return result






