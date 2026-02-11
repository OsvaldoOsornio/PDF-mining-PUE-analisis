from pathlib import Path
import re
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
TOK_DIR = BASE_DIR / "data" / "stage2_ocr_txt"          # per-page .tokens.json lives here
GROUPED_DIR = BASE_DIR / "data" / "stage2_1_grouped"    # choose the folder you want
GROUPED_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_XLSX = GROUPED_DIR / "stage2_1_merge_summary_tokens.xlsx"



def extract_key_from_text(text: str, trigger_regex: str) -> str | None:
    m = re.search(trigger_regex, text, re.IGNORECASE)
    if not m:
        return None
    return m.group(1).strip()


def sort_key_tokens_json(path: Path) -> tuple:
    """
    Order by pdf base name and page number in *_page_####.tokens.json
    """
    name = path.name
    m = re.search(r"_page_(\d+)\.tokens\.json$", name)
    if m:
        base = name.rsplit("_page_", 1)[0]
        return (base, int(m.group(1)))
    return (name, 0)


def page_index_from_tokens_name(name: str) -> int | None:
    m = re.search(r"_page_(\d+)\.tokens\.json$", name)
    if m:
        return int(m.group(1))
    return None


def apu_key_sort(key: str):
    try:
        if "." in key:
            left, right = key.split(".", 1)
            return (int(left), float("0." + right))
        return (int(key), 0.0)
    except ValueError:
        return (10**9, key)


def tokens_to_search_text(tokens: list[dict], y_min=None, y_max=None) -> str:
    tokens = filter_tokens_by_y(tokens, y_min=y_min, y_max=y_max)
    toks = sorted(tokens, key=lambda t: (t.get("y0", 0), t.get("x0", 0)))
    words = [(t.get("text") or "").strip() for t in toks]
    words = [w for w in words if w]
    return " ".join(words)

def tokens_to_preview(tokens: list[dict], n: int = 20) -> str:
    txt = tokens_to_text_lines(tokens, y_tol_mode="height").replace("\n", " ")
    parts = [p for p in txt.split(" ") if p]
    return " ".join(parts[:n])

def filter_tokens_by_y(tokens: list[dict], y_min: float | None = None, y_max: float | None = None) -> list[dict]:
    """
    Keep only tokens whose y0 is within [y_min, y_max].
    - y_min: exclude everything above this (top cutoff)
    - y_max: exclude everything below this (bottom cutoff)
    """
    out = []
    for t in tokens:
        y0 = t.get("y0")
        if y0 is None:
            continue
        y0 = float(y0)
        if (y_min is not None) and (y0 < y_min):
            continue
        if (y_max is not None) and (y0 > y_max):
            continue
        out.append(t)
    return out


def tokens_to_text_lines(tokens: list[dict], y_tol_mode: str = "height") -> str:
    """
    Line-aware reconstruction with Y tolerance.
    - Groups tokens into lines using y0 clustering.
    - Sorts within each line by x0.
    """

    # Keep only usable tokens
    clean = []
    for t in tokens:
        w = (t.get("text") or "").strip()
        if not w:
            continue
        clean.append({
            "text": w,
            "x0": float(t.get("x0", 0.0)),
            "y0": float(t.get("y0", 0.0)),
            "h": float(t.get("h", 0.0)) if t.get("h") is not None else 0.0,
        })

    if not clean:
        return ""

    # Determine y tolerance
    hs = sorted([t["h"] for t in clean if t["h"] > 0])
    if y_tol_mode == "height" and hs:
        # Practical guidance
        #0.6 = forgiving (merges more tokens into same line)
        #0.4 = balanced
        #0.25–0.30 = strict (splits lines more aggressively; may fragment superscripts/diacritics)
        
        mid = hs[len(hs)//2]
        y_tol = max(2.0, 0.4 * mid)
    else:
        y_tol = 8.0  # fallback

    # Sort by y then x
    clean.sort(key=lambda t: (t["y0"], t["x0"]))

    # Cluster into lines
    lines: list[list[dict]] = []
    current: list[dict] = []
    current_y = None

    for t in clean:
        if current_y is None:
            current = [t]
            current_y = t["y0"]
            continue

        # If within tolerance → same line
        if abs(t["y0"] - current_y) <= y_tol:
            current.append(t)
            # update running y reference (stabilizes drift)
            current_y = (current_y * (len(current)-1) + t["y0"]) / len(current)
        else:
            lines.append(current)
            current = [t]
            current_y = t["y0"]

    if current:
        lines.append(current)

    # Sort each line left-to-right and join
    out_lines = []
    for ln in lines:
        ln.sort(key=lambda t: t["x0"])
        out_lines.append(" ".join(t["text"] for t in ln))

    return "\n".join(out_lines)


def group_tokens_json_by_apu(
    tok_dir: Path = TOK_DIR,
    out_dir: Path = GROUPED_DIR,
    trigger_regex: str = r"Partida\s+No\.\s*([0-9.]+)",
    overwrite: bool = False,
    write_grouped_txt: bool = True,   # keeps continuity with existing Stage 3 while migrating
    y_top_cutoff: float | None = None,
    y_bottom_cutoff: float | None = None,
) -> pd.DataFrame:
    tok_files = sorted(tok_dir.glob("*.tokens.json"), key=sort_key_tokens_json)
    # summary counters (aggregate messages instead of per-file prints)
    n_tok_files = len(tok_files)
    n_read_errors = 0
    n_no_key_skipped = 0
    n_grouped_written = 0
    n_grouped_skipped_existing = 0
    n_grouped_txt_written = 0

    apu_pages: dict[str, list[dict]] = {}   # key → [page_payload]
    apu_files: dict[str, list[str]] = {}    # key → [filenames]
    apu_triggered: dict[str, bool] = {}     # key → ever saw trigger on a page
    current_key: str | None = None

    for path in tok_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            n_read_errors += 1
            continue

        tokens = payload.get("tokens", [])
        filtered = filter_tokens_by_y(tokens, y_min=y_top_cutoff, y_max=y_bottom_cutoff)
        page_text = tokens_to_text_lines(filtered, y_tol_mode="height").replace("\n", " ")


        new_key = extract_key_from_text(page_text, trigger_regex=trigger_regex)
        if new_key:
            current_key = new_key
            if current_key not in apu_pages:
                apu_pages[current_key] = []
                apu_files[current_key] = []
                apu_triggered[current_key] = False
            apu_triggered[current_key] = True

        if current_key is None:
            n_no_key_skipped += 1
            continue

        apu_pages[current_key].append(payload)
        apu_files[current_key].append(path.name)

    # Write grouped outputs
    for key, pages in apu_pages.items():
        out_json = out_dir / f"APU_{key}.tokens.json"
        if (not overwrite) and out_json.exists():
            n_grouped_skipped_existing += 1
        else:
            grouped = {
                "apu_key": key,
                "n_pages": len(pages),
                "page_files": apu_files[key],
                "pages": pages,  # keep per-page payloads intact for downstream use
            }
            out_json.write_text(json.dumps(grouped, ensure_ascii=False, indent=2), encoding="utf-8")
            n_grouped_written += 1

        if write_grouped_txt:
            out_txt = out_dir / f"APU_{key}.txt"
            if overwrite or (not out_txt.exists()):
                page_texts = []
                for p in pages:
                    toks = filter_tokens_by_y(p.get("tokens", []), y_min=y_top_cutoff, y_max=y_bottom_cutoff)
                    page_texts.append(tokens_to_text_lines(toks, y_tol_mode="height"))
                out_txt.write_text("\n\n===== PAGE BREAK =====\n\n".join(page_texts), encoding="utf-8")
                n_grouped_txt_written += 1

    # Summary
    rows = []
    for key in sorted(apu_files.keys(), key=apu_key_sort):
        files = apu_files[key]
        idxs = [page_index_from_tokens_name(f) for f in files]
        idxs = [i for i in idxs if i is not None]
        idxs_sorted = sorted(idxs)

        gaps = []
        for a, b in zip(idxs_sorted, idxs_sorted[1:]):
            if b - a > 1:
                gaps.append(f"{a}->{b}")

        # preview from first page
        first_payload = apu_pages[key][0] if apu_pages[key] else {}
        preview = tokens_to_preview(first_payload.get("tokens", []), n=20)

        rows.append({
            "apu_key": key,
            "n_pages": len(files),
            "page_files": ", ".join(files),
            "min_page_index": idxs_sorted[0] if idxs_sorted else None,
            "max_page_index": idxs_sorted[-1] if idxs_sorted else None,
            "gaps": "; ".join(gaps) if gaps else "",
            "has_trigger_page": bool(apu_triggered.get(key)),
            "first_20_tokens_preview": preview,
        })

    df_summary = pd.DataFrame(rows)
    df_summary.to_excel(SUMMARY_XLSX, index=False)
    print(f"[Stage 2.2/Tokens] Summary Excel written to: {SUMMARY_XLSX}")
    # Aggregate summary of loop activity
    print(f"[Stage 2.2/Tokens] Found {n_tok_files} token JSON file(s) in {tok_dir}")
    print(f"[Stage 2.2/Tokens] Read errors: {n_read_errors}")
    print(f"[Stage 2.2/Tokens] Pages skipped (no key): {n_no_key_skipped}")
    print(f"[Stage 2.2/Tokens] Grouped JSONs written: {n_grouped_written}")
    print(f"[Stage 2.2/Tokens] Grouped JSONs skipped (existing): {n_grouped_skipped_existing}")
    print(f"[Stage 2.2/Tokens] Grouped TXT files written: {n_grouped_txt_written}")
    print(f"[Stage 2.2/Tokens] Done. Created {len(apu_pages)} grouped APU token file(s) in {out_dir}")
    return df_summary


if __name__ == "__main__":
    df = group_tokens_json_by_apu(
        trigger_regex=r"An[aá]lisis\s*:\s*([0-9.]+)",
        y_top_cutoff=150,      # ⬅️ IGNORE HEADER ABOVE THIS Y
        y_bottom_cutoff=1079,   # ⬅️ IGNORE FOOTER BELOW THIS Y
    )
