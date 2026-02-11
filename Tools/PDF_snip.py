
from pathlib import Path
import fitz  # PyMuPDF
import sys


# =========================
# CONFIG (edit here)
# =========================

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR / ""))

INPUT_PDF = BASE_DIR / "5200011506.pdf"

# Output #1
OUT1_PDF = BASE_DIR / "data/input_raw_pdfs/5200011506-DE1.pdf"
OUT1_RANGE = (2, 1625)  # (start_page, end_page), inclusive, 1-based

# Output #2
OUT2_PDF = BASE_DIR / "data/input_raw_pdfs_concepts/5200011506-DE4.pdf"
OUT2_RANGE = (3306, 3513)  # (start_page, end_page), inclusive, 1-based

# Overwrite behavior
OVERWRITE = True


# =========================
# IMPLEMENTATION
# =========================

def _validate_range(rng: tuple[int, int], n_pages: int, label: str) -> tuple[int, int]:
    """Return (start0, end0_exclusive) after validating 1-based inclusive range."""
    if not (isinstance(rng, tuple) and len(rng) == 2):
        raise ValueError(f"{label}: range must be a tuple like (start, end). Got: {rng}")

    start, end = rng
    if not (isinstance(start, int) and isinstance(end, int)):
        raise ValueError(f"{label}: start/end must be ints. Got: {rng}")

    if start < 1 or end < 1:
        raise ValueError(f"{label}: start/end must be >= 1. Got: {rng}")

    if start > end:
        raise ValueError(f"{label}: start cannot be > end. Got: {rng}")

    if end > n_pages:
        raise ValueError(f"{label}: end page {end} exceeds PDF page count {n_pages}.")

    # Convert to 0-based half-open interval for fitz.insert_pdf
    start0 = start - 1
    end0_exclusive = end  # because end is inclusive 1-based; exclusive 0-based is end
    return start0, end0_exclusive


def cut_two_ranges(
    input_pdf: Path,
    out1_pdf: Path,
    out1_range: tuple[int, int],
    out2_pdf: Path,
    out2_range: tuple[int, int],
    overwrite: bool = True,
) -> None:
    input_pdf = Path(input_pdf)
    out1_pdf = Path(out1_pdf)
    out2_pdf = Path(out2_pdf)

    if not input_pdf.exists():
        raise FileNotFoundError(f"Input PDF not found: {input_pdf}")

    out1_pdf.parent.mkdir(parents=True, exist_ok=True)
    out2_pdf.parent.mkdir(parents=True, exist_ok=True)

    if (not overwrite) and out1_pdf.exists():
        raise FileExistsError(f"Output already exists and overwrite=False: {out1_pdf}")
    if (not overwrite) and out2_pdf.exists():
        raise FileExistsError(f"Output already exists and overwrite=False: {out2_pdf}")

    with fitz.open(input_pdf) as src:
        n_pages = src.page_count

        s1, e1 = _validate_range(out1_range, n_pages, "OUT1_RANGE")
        s2, e2 = _validate_range(out2_range, n_pages, "OUT2_RANGE")

        # Build output #1
        doc1 = fitz.open()
        doc1.insert_pdf(src, from_page=s1, to_page=e1 - 1)  # to_page is inclusive 0-based
        doc1.save(out1_pdf)
        doc1.close()

        # Build output #2
        doc2 = fitz.open()
        doc2.insert_pdf(src, from_page=s2, to_page=e2 - 1)
        doc2.save(out2_pdf)
        doc2.close()

    print(f"[pdf_cutter] Input: {input_pdf} ({n_pages} pages)")
    print(f"[pdf_cutter] Wrote: {out1_pdf} pages {out1_range[0]}–{out1_range[1]}")
    print(f"[pdf_cutter] Wrote: {out2_pdf} pages {out2_range[0]}–{out2_range[1]}")


if __name__ == "__main__":
    cut_two_ranges(
        input_pdf=INPUT_PDF,
        out1_pdf=OUT1_PDF,
        out1_range=OUT1_RANGE,
        out2_pdf=OUT2_PDF,
        out2_range=OUT2_RANGE,
        overwrite=OVERWRITE,
    )
