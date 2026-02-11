# %% [markdown]
# ## Cell 1 – Imports, paths, and Tesseract config

# %%
# Stage 2 – OCR: cleaned PNG pages → plain text

from pathlib import Path
import pytesseract
from PIL import Image
import fitz  # PyMuPDF
import os
import json

# If needed on Windows, set the Tesseract executable path explicitly:
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

BASE_DIR = Path(".").resolve()

PDF_DIR = BASE_DIR / "data" / "input_raw_pdfs"
STAGE1_DIR = BASE_DIR / "data" / "stage1_preprocessed"  # from Stage 1
STAGE2_DIR = BASE_DIR / "data" / "stage2_ocr_txt"       # new folder for TXT output

STAGE2_DIR.mkdir(parents=True, exist_ok=True)

# Tesseract config
TESS_LANG = "spa+eng"  # Spanish; you can do "spa+eng" if needed
TESS_CONFIG = r"--oem 1 --psm 6"  
# oem 1: LSTM engine, psm 6: assume a block of text (good for dense docs)


# %% [markdown]
# ## Cell 2 – OCR for a single image → text

# %%
def ocr_image_to_text(image_path: Path) -> str:
    """
    Run Tesseract on a preprocessed page image and return plain text.
    Also prints word-level coordinates.
    """
    img = Image.open(image_path)

    # ---- TEXT (unchanged behavior) ----
    text = pytesseract.image_to_string(
        img,
        lang=TESS_LANG,
        config=TESS_CONFIG,
    )

    """# ---- COORDINATES ----
    data = pytesseract.image_to_data(
        img,
        lang=TESS_LANG,
        config=TESS_CONFIG,
        output_type=pytesseract.Output.DICT,
    )

    print(f"\n[OCR COORDINATES] {image_path.name}")
    for i in range(len(data["text"])):
        word = data["text"][i].strip()
        if not word:
            continue

        x = data["left"][i]
        y = data["top"][i]
        w = data["width"][i]
        h = data["height"][i]
        conf = data["conf"][i]

        print(f"WORD='{word}'  x={x} y={y} w={w} h={h} conf={conf}")"""

    return text.replace("\r\n", "\n").strip()


# %% [markdown]
# ## Cell 3 – Process one PNG page and save .txt

# %%
def ocr_page_file(
    image_path: Path,
    out_dir: Path = STAGE2_DIR,
    overwrite: bool = False,
    write_tokens_json: bool = True,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    out_txt = out_dir / (image_path.stem + ".txt")
    out_json = out_dir / (image_path.stem + ".tokens.json")

    # If txt exists and we are not overwriting, still ensure JSON exists
    if out_txt.exists() and not overwrite:
        if write_tokens_json and (not out_json.exists()):
            img = Image.open(image_path)
            payload = {
                "source_type": "scan",
                "source_file": None,
                "page_index": None,
                "image_file": image_path.name,
                "tokens": ocr_image_to_tokens(img),
            }
            out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_txt


    img = Image.open(image_path)

    # existing behavior preserved
    text = pytesseract.image_to_string(img, lang=TESS_LANG, config=TESS_CONFIG)
    out_txt.write_text(text.replace("\r\n", "\n").strip(), encoding="utf-8")

    if write_tokens_json:
        payload = {
            "source_type": "scan",
            "source_file": None,
            "page_index": None,
            "image_file": image_path.name,
            "tokens": ocr_image_to_tokens(img),
        }
        out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return out_txt

def pymupdf_words_to_tokens(words) -> list[dict]:
    tokens = []
    for (x0, y0, x1, y1, txt, block, line, wno) in words:
        txt = (txt or "").replace("\t", " ").replace("\n", " ").strip()
        if not txt:
            continue
        tokens.append({
            "text": txt,
            "x0": float(x0), "y0": float(y0), "x1": float(x1), "y1": float(y1),
            "w": float(x1 - x0),
            "h": float(y1 - y0),
            "conf": None,     # PyMuPDF doesn't provide OCR confidence
            "block": int(block),
            "line": int(line),
            "word": int(wno),
        })
    return tokens

# %% [markdown]
# ## Cell 4 – Batch OCR over all preprocessed pages (Stage 1 output)

# %%
def batch_ocr_preprocessed_pages(
    in_dir: Path = STAGE1_DIR,
    out_dir: Path = STAGE2_DIR,
    overwrite: bool = False,
):
    """
    OCR all PNG files in the preprocessed folder.
    Returns a dict: {image_path_str: txt_path_str}
    """
    png_files = sorted(in_dir.glob("*.png"))
    print(f"Found {len(png_files)} preprocessed pages in {in_dir}")

    results = {}
    for img_path in png_files:
        print(f"OCR: {img_path.name}")
        txt_path = ocr_page_file(img_path, out_dir=out_dir, overwrite=overwrite)
        results[str(img_path)] = str(txt_path)

    return results

# Example run:
# ocr_results = batch_ocr_preprocessed_pages()
i=0

def extract_text_from_digital_pdf(pdf_path: Path, out_dir: Path = STAGE2_DIR):
    """
    For a born-digital PDF:
      - open with PyMuPDF
      - extract text
      - print coordinates
      - write plain text per page
    """
    try:
        doc = fitz.open(str(pdf_path))
    except Exception as e:
        print(f"[Stage 2/Digital] ERROR opening {pdf_path.name}: {e}")
        return

    for page_idx, page in enumerate(doc, start=1):
        try:
            words = page.get_text("words")

        except Exception as e:
            print(f"[Stage 2/Digital] ERROR reading page {page_idx}: {e}")
            continue

        """print(f"\n[PDF COORDINATES] {pdf_path.name} | Page {page_idx}")
        for w in words:
            x0, y0, x1, y1, txt, block, line, word = w
            print(
                f"WORD='{txt}' "
                f"x0={x0:.2f} y0={y0:.2f} x1={x1:.2f} y1={y1:.2f} "
                f"block={block} line={line} word={word}"
            )"""

        # Keep existing plain-text output
        text = page.get_text("text")
        out_name = f"{pdf_path.stem}_page_{page_idx:03d}.txt"
        out_path = out_dir / out_name
        out_path.write_text(text, encoding="utf-8", errors="ignore")

    doc.close()


def batch_extract_text_from_digital_pdfs(
    pdf_dir: Path = PDF_DIR,
    out_dir: Path = STAGE2_DIR,
    overwrite: bool = False,
    write_tokens_json: bool = True,
    include_coords_in_txt: bool = False,
):
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    print(f"[Stage 2/Digital] Found {len(pdf_files)} PDF(s) in {pdf_dir}")

    out_dir.mkdir(parents=True, exist_ok=True)

    for pdf_path in pdf_files:
        print(f"\n[Stage 2/Digital] Processing: {pdf_path.name}")
        try:
            doc = fitz.open(str(pdf_path))
        except Exception as e:
            print(f"[Stage 2/Digital] ERROR opening {pdf_path.name}: {e}")
            continue

        n_pages = doc.page_count
        print(f"[Stage 2/Digital]   Page count reported by PyMuPDF: {n_pages}")

        pages_ok = 0
        pages_fail = 0

        for i in range(n_pages):
            try:
                page = doc.load_page(i)

                # Outputs
                out_txt  = out_dir / f"{pdf_path.stem}_page_{i+1:04d}.txt"
                out_json = out_dir / f"{pdf_path.stem}_page_{i+1:04d}.tokens.json"

                # Skip if already done (but still ensure JSON if requested)
                if out_txt.exists() and (not overwrite):
                    if write_tokens_json and (not out_json.exists()):
                        words = page.get_text("words")
                        payload = {
                            "source_type": "digital",
                            "source_file": pdf_path.name,
                            "page_index": i + 1,
                            "image_file": None,
                            "tokens": pymupdf_words_to_tokens(words),
                        }
                        out_json.write_text(
                            json.dumps(payload, ensure_ascii=False, indent=2),
                            encoding="utf-8",
                        )
                    pages_ok += 1
                    continue

                # 1) Plain text
                text = page.get_text("text")

                # 2) Word tokens for JSON
                words = page.get_text("words")

                # TXT content (choose)
                if include_coords_in_txt:
                    coord_lines = []
                    for x0, y0, x1, y1, wtxt, block, line, wno in words:
                        wtxt = (wtxt or "").replace("\t", " ").replace("\n", " ").strip()
                        if not wtxt:
                            continue
                        coord_lines.append(
                            f"WORD\t{wtxt}\t{x0:.2f}\t{y0:.2f}\t{x1:.2f}\t{y1:.2f}\tblock={block}\tline={line}\tword={wno}"
                        )

                    txt_payload = (
                        "=== TEXT ===\n"
                        + text
                        + "\n\n=== COORDS (PyMuPDF words) ===\n"
                        + "\n".join(coord_lines)
                        + "\n"
                    )
                else:
                    txt_payload = text

                # Write TXT once
                out_txt.write_text(txt_payload, encoding="utf-8", errors="ignore")

                # Write JSON once
                if write_tokens_json:
                    payload = {
                        "source_type": "digital",
                        "source_file": pdf_path.name,
                        "page_index": i + 1,
                        "image_file": None,
                        "tokens": pymupdf_words_to_tokens(words),
                    }
                    out_json.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )

                pages_ok += 1

            except Exception as e:
                pages_fail += 1
                print(f"[Stage 2/Digital]   ERROR page {i+1}/{n_pages}: {e}")

        doc.close()
        print(f"[Stage 2/Digital] Done: ok={pages_ok}, fail={pages_fail}")




def pymupdf_words_to_tokens(words) -> list[dict]:
    tokens = []
    for (x0, y0, x1, y1, txt, block, line, wno) in words:
        txt = (txt or "").replace("\t", " ").replace("\n", " ").strip()
        if not txt:
            continue
        tokens.append({
            "text": txt,
            "x0": float(x0), "y0": float(y0), "x1": float(x1), "y1": float(y1),
            "w": float(x1 - x0),
            "h": float(y1 - y0),
            "conf": None,     # PyMuPDF doesn't provide OCR confidence
            "block": int(block),
            "line": int(line),
            "word": int(wno),
        })
    return tokens


def crop_image(img: Image.Image, zone):
    return img.crop((zone.x0, zone.y0, zone.x1, zone.y1))


def ocr_image_with_zones(image_path: Path, profile):
    img = Image.open(image_path)

    # If no zones → fallback to current behavior
    if not hasattr(profile, "zones") or not profile.zones:
        return ocr_image_to_text(image_path)

    texts = []

    for zone in sorted(profile.zones, key=lambda z: (z.y0, z.x0)):
        cropped = crop_image(img, zone)
        text = pytesseract.image_to_string(
            cropped,
            lang=TESS_LANG,
            config=TESS_CONFIG,
        ).strip()

        if text:
            texts.append(f"[ZONE:{zone.name}]\n{text}")

    return "\n\n".join(texts)

def ocr_image_to_tokens(img: Image.Image) -> list[dict]:
    data = pytesseract.image_to_data(
        img,
        lang=TESS_LANG,
        config=TESS_CONFIG,
        output_type=pytesseract.Output.DICT,
    )

    tokens = []
    n = len(data["text"])
    for i in range(n):
        word = (data["text"][i] or "").strip()
        if not word:
            continue

        x0 = int(data["left"][i])
        y0 = int(data["top"][i])
        w  = int(data["width"][i])
        h  = int(data["height"][i])
        conf_raw = data["conf"][i]

        try:
            conf = int(float(conf_raw))
        except Exception:
            conf = -1

        tokens.append({
            "text": word,
            "x0": x0,
            "y0": y0,
            "x1": x0 + w,
            "y1": y0 + h,
            "w": w,
            "h": h,
            "conf": conf,
            "block": int(data.get("block_num", [0]*n)[i]) if "block_num" in data else None,
            "line": int(data.get("line_num",  [0]*n)[i]) if "line_num"  in data else None,
            "word": int(data.get("word_num",  [0]*n)[i]) if "word_num"  in data else None,
        })

    return tokens
