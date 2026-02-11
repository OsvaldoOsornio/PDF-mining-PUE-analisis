from pathlib import Path
import re
import pandas as pd

# -------------------------------
# Paths
# -------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
TXT_DIR = BASE_DIR / "data" / "stage2_ocr_txt"          # 1 TXT por página
GROUPED_DIR = BASE_DIR / "data" / "stage2_1_grouped"    # 1 TXT por APU
GROUPED_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_XLSX = GROUPED_DIR / "stage2_1_merge_summary.xlsx"


# -------------------------------
# Helpers
# -------------------------------
def extract_key_from_text(text: str, trigger_regex: str) -> str | None:
    """
    Usa el regex que tú defines para extraer la clave de APU (partida / análisis).
    El regex DEBE tener un grupo de captura, por ejemplo:

        r"Partida\\s+No\\.\\s*([0-9.]+)"
        r"An[aá]lisis\\s*:\\s*([0-9.]+)"

    Devuelve la clave tal cual (sin padding), ej. "86.03".
    """
    m = re.search(trigger_regex, text, re.IGNORECASE)
    if not m:
        return None

    raw = m.group(1).strip()
    return raw


def sort_key(path: Path) -> tuple:
    """
    Ordena primero por nombre base y luego por número de página (_page_####).
    Así garantizamos el orden correcto de páginas de cada PDF.
    """
    name = path.name
    m = re.search(r"_page_(\d+)\.txt$", name)
    if m:
        base = name.rsplit("_page_", 1)[0]
        return (base, int(m.group(1)))
    return (name, 0)


def page_index_from_name(name: str) -> int | None:
    m = re.search(r"_page_(\d+)\.txt$", name)
    if m:
        return int(m.group(1))
    return None


def apu_key_sort(key: str):
    """
    Ordena las claves APU de forma 'numérica' cuando se puede:
    - Primero parte entera (antes del punto)
    - Luego parte decimal (después del punto)
    Si no se puede parsear, cae a orden de texto.
    """
    try:
        if "." in key:
            left, right = key.split(".", 1)
            return (int(left), float("0." + right))
        return (int(key), 0.0)
    except ValueError:
        # ej. "S/C" u otras etiquetas no numéricas
        return (10**9, key)


# -------------------------------
# Stage 2.1 – Agrupar páginas por APU
# -------------------------------
def group_txt_by_apu(
    txt_dir: Path = TXT_DIR,
    out_dir: Path = GROUPED_DIR,
    trigger_regex: str = r"Partida\s+No\.\s*([0-9.]+)",
) -> pd.DataFrame:
    """
    Stage 2.1:
      - Lee TXT (uno por página) desde txt_dir
      - Usa trigger_regex para detectar la PRIMER página de cada APU
      - Todas las páginas siguientes sin trigger se agregan al mismo APU
      - Escribe un TXT por APU en out_dir: APU_<key>.txt
      - Construye y guarda un Excel con el resumen del merge:
            APU_KEY, N_PAGES, PAGE_FILES, MIN_PAGE, MAX_PAGE, GAPS
      - Devuelve el DataFrame resumen.
    """
    txt_files = sorted(txt_dir.glob("*.txt"), key=sort_key)
    print(f"[Stage 2.1] Found {len(txt_files)} TXT file(s) in {txt_dir}")

    apu_pages: dict[str, list[str]] = {}   # key → [page_texts]
    apu_files: dict[str, list[str]] = {}   # key → [filenames]
    current_key: str | None = None

    for path in txt_files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"[Stage 2.1] ERROR reading {path.name}: {e}")
            continue

        # Detectar si esta página inicia un NUEVO APU
        new_key = extract_key_from_text(text, trigger_regex=trigger_regex)
        if new_key:
            current_key = new_key
            if current_key not in apu_pages:
                apu_pages[current_key] = []
                apu_files[current_key] = []

        if current_key is None:
            print(f"[Stage 2.1] WARNING: {path.name} has no key and no current_key. Skipping.")
            continue

        # Añadir esta página al APU actual
        apu_pages[current_key].append(text)
        apu_files[current_key].append(path.name)

    # Escribir un TXT agrupado por APU
    for key, pages in apu_pages.items():
        out_path = out_dir / f"APU_{key}.txt"
        joined = "\n\n===== PAGE BREAK =====\n\n".join(pages)
        out_path.write_text(joined, encoding="utf-8")
        print(f"[Stage 2.1] Wrote {out_path.name} with {len(pages)} page(s)")

    # Construir resumen para análisis y Excel
    rows = []
    for key in sorted(apu_files.keys(), key=apu_key_sort):
        files = apu_files[key]
        idxs = [page_index_from_name(f) for f in files]
        idxs = [i for i in idxs if i is not None]
        idxs_sorted = sorted(idxs)

        gaps = []
        for a, b in zip(idxs_sorted, idxs_sorted[1:]):
            if b - a > 1:
                gaps.append(f"{a}->{b}")

        rows.append(
            {
                "apu_key": key,
                "n_pages": len(files),
                "page_files": ", ".join(files),
                "min_page_index": idxs_sorted[0] if idxs_sorted else None,
                "max_page_index": idxs_sorted[-1] if idxs_sorted else None,
                "gaps": "; ".join(gaps) if gaps else "",
            }
        )

    df_summary = pd.DataFrame(rows)


    # Guardar Excel
    df_summary.to_excel(SUMMARY_XLSX, index=False)
    print(f"\n[Stage 2.1] Summary Excel written to: {SUMMARY_XLSX}")

    print(f"[Stage 2.1] Done. Created {len(apu_pages)} grouped APU file(s) in {out_dir}")
    return df_summary


if __name__ == "__main__":
    # Ejecución directa de Stage 2.1 para pruebas
    print("[Stage 2.1] Running standalone grouping...")
    df = group_txt_by_apu()
    print(df.head())
