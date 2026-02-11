from pathlib import Path
import json
import re

BASE_DIR = Path(__file__).resolve().parent.parent
TOK_DIR = BASE_DIR / "data" / "stage2_ocr_txt"
OUT_JSON = BASE_DIR / "data" / "token_coord_hits.json"

def find_token_coords(
    query: str,
    tok_dir: Path = TOK_DIR,
    use_regex: bool = False,
    case_insensitive: bool = True,
    max_hits_per_file: int = 50,
):
    flags = re.IGNORECASE if case_insensitive else 0
    pattern = re.compile(query, flags) if use_regex else None

    hits = []
    files = sorted(tok_dir.glob("*.tokens.json"))
    print(f"[FindTokens] Scanning {len(files)} file(s) in {tok_dir}")

    for fp in files:
        try:
            payload = json.loads(fp.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[FindTokens] ERROR reading {fp.name}: {e}")
            continue

        tokens = payload.get("tokens", [])
        n_hits = 0

        for t in tokens:
            text = (t.get("text") or "").strip()
            if not text:
                continue

            ok = False
            if use_regex:
                ok = bool(pattern.search(text))
            else:
                if case_insensitive:
                    ok = (text.lower() == query.lower())
                else:
                    ok = (text == query)

            if not ok:
                continue

            hit = {
                "file": fp.name,
                "source_type": payload.get("source_type"),
                "source_file": payload.get("source_file"),
                "page_index": payload.get("page_index"),
                "token_text": text,
                "x0": t.get("x0"), "y0": t.get("y0"),
                "x1": t.get("x1"), "y1": t.get("y1"),
                "w": t.get("w"),  "h": t.get("h"),
                "conf": t.get("conf"),
                "block": t.get("block"),
                "line": t.get("line"),
                "word": t.get("word"),
            }
            hits.append(hit)
            n_hits += 1

            if n_hits >= max_hits_per_file:
                break
    

    
    # Print summary
    print(f"[FindTokens] Total hits: {len(hits)}")
    for h in hits[:25]:
        print(
            f"{h['file']} | page={h['page_index']} | '{h['token_text']}' "
            f"x0={h['x0']} y0={h['y0']} x1={h['x1']} y1={h['y1']} "
            f"block={h['block']} line={h['line']} word={h['word']}"
        )

    # Write results JSON
    OUT_JSON.write_text(json.dumps(hits, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[FindTokens] Wrote: {OUT_JSON}")

    return hits

if __name__ == "__main__":
    # Examples:
    # find_token_coords("Análisis")               # exact
    # find_token_coords(r"^\$?\d[\d,\.]+$", use_regex=True)  # numbers
    find_token_coords("REPRESENTANTE")
