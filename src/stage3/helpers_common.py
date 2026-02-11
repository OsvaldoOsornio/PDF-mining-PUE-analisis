# src/stage3/helpers_common.py
import re
import unicodedata



def parse_number(raw):
    """
    Normalize numbers like:
      "$ 1,234.56"  → 1234.56
      " 3 456,78 "  → 3456.78  (if you adapt it)
    For now: assumes dot as decimal separator, comma as thousand separator.
    """
    if raw is None:
        return None
    s = str(raw)
    s = s.replace("$", "").replace(" ", "").strip()
    if not s:
        return None
    # remove thousand separators
    s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None

def normalize_text(text: str) -> str:
    """
    Basic normalization for APU parsing:
      - NFC → NFKD + remove combining accents
      - lower-case
      - collapse multiple spaces
    Used so regex and keyword matching are more robust.
    """
    if text is None:
        return ""

    # 1) Remove accents
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))

    # 2) Lowercase
    text = text.lower()

    # 3) Normalize spaces
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_single_labeled_amount(text: str, labels, max_lookahead: int = 3) -> float | None:
    """
    Find a labeled amount like:

        (CD) Costo directo
        $1,750.72 100.00%

    or

        PRECIO UNITARIO   (CD+CI+CF+CU)
        $2,277.06

    Strategy:
      1) Find a line that contains any label in `labels`.
      2) Try to find an amount on that same line (prefer values with $).
      3) If not found, look ahead up to `max_lookahead` lines and
         pick the first amount that is NOT clearly a pure percentage.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    pattern = "|".join(re.escape(lb) for lb in labels)
    regex = re.compile(pattern, re.IGNORECASE)

    def find_amount_in_line(line: str) -> float | None:
        # 1) Prefer something with $
        m = re.search(r"\$\s*([\d.,]+)", line)
        if m:
            return parse_number(m.group(1))

        # 2) Otherwise take a bare number that is NOT immediately followed by %
        #    This avoids picking "15.1714%" instead of "$1,355.78".
        m = re.search(r"\b([\d.,]+)\b(?!\s*%)", line)
        if m:
            return parse_number(m.group(1))

        return None

    for idx, line in enumerate(lines):
        if not regex.search(line):
            continue

        # Same line
        val = find_amount_in_line(line)
        if val is not None:
            return val

        # Look ahead N lines
        for offset in range(1, max_lookahead + 1):
            j = idx + offset
            if j >= len(lines):
                break
            val = find_amount_in_line(lines[j])
            if val is not None:
                return val

    return None



def extract_totals_block(
    text: str,
    lookahead: dict[str, int] | None = None,
) -> dict:
    """
    Extract:
      - costo_directo
      - indirectos
      - financiamiento
      - utilidad
      - precio_unitario

    `lookahead` is a dict like:
      {
        "costo_directo": 3,
        "indirectos": 2,
        ...
      }
    so each profile can tune how many lines to scan after the label.
    """
    la = lookahead or {}

    return {
        "costo_directo": extract_single_labeled_amount(
            text,
            ["COSTO DIRECTO", "(CD) Costo directo", "Costo directo"],
            max_lookahead=la.get("costo_directo", 2),
        ),
        "indirectos": extract_single_labeled_amount(
            text,
            ["INDIRECTOS", "CARGOS INDIRECTOS", "(CI) INDIRECTOS"],
            max_lookahead=la.get("indirectos", 2),
        ),
        "financiamiento": extract_single_labeled_amount(
            text,
            ["FINANCIAMIENTO", "Financiamiento", "(CF) FINANCIAMIENTO"],
            max_lookahead=la.get("financiamiento", 2),
        ),
        "utilidad": extract_single_labeled_amount(
            text,
            ["UTILIDAD", "Utilidad", "(CU) UTILIDAD"],
            max_lookahead=la.get("utilidad", 2),
        ),
        "precio_unitario": extract_single_labeled_amount(
            text,
            ["PRECIO UNITARIO", "Precio unitario", "P. U. del análisis"],
            max_lookahead=la.get("precio_unitario", 2),
        ),
    }

