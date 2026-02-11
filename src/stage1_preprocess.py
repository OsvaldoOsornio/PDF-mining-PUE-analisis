# %% [markdown]
# ## Stage 1 – Preprocessing: PDF → cleaned PNG pages

# %%
from pathlib import Path
import fitz      # PyMuPDF
import cv2
import numpy as np
import re

# Optional: use Tesseract OSD for robust orientation detection if available.
try:
    import pytesseract
    from PIL import Image as PILImage
    ORIENT_SUPPORT = True
except Exception:
    ORIENT_SUPPORT = False

# Adjust this to your project root if needed
BASE_DIR = Path(".").resolve()

PDF_DIR = BASE_DIR / "data" / "input_raw_pdfs"      # original PDFs
PREPROC_DIR = BASE_DIR / "data" / "stage1_preprocessed"  # cleaned pages

PREPROC_DIR.mkdir(parents=True, exist_ok=True)

DPI = 350 # 300–600, 400 is a good balance


# %% [markdown]
# ## Cell 2 – Render PDF pages → images (PyMuPDF)

# %%
# NOTE: the main preprocess function is defined later; the original early
# implementation was removed to avoid duplicate definitions and inconsistent
# orientation enforcement. Orientation fixes are applied after the main
# preprocessing (see the final `preprocess_page_image` definition below).

# %% [markdown]
# ## Cell 3 – Image helpers (grayscale, denoise, contrast, B&W, deskew, crop)

# %%
def to_grayscale(img_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)


def denoise(gray: np.ndarray) -> np.ndarray:
    # Light denoising; increase h if you see a lot of noise
    return cv2.fastNlMeansDenoising(gray, h=10)


def increase_contrast(gray: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def to_binary(gray: np.ndarray) -> np.ndarray:
    """
    Convert to black & white using Otsu threshold.
    Output: uint8 image, 0 or 255.
    """
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    _, bw = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return bw


def compute_skew_angle(binary: np.ndarray) -> float:
    """
    Estimate skew angle.
    """
    # Ensure text is white on black for detection
    if np.mean(binary) < 127:
        bw = 255 - binary
    else:
        bw = binary.copy()

    coords = np.column_stack(np.where(bw > 0))  # (row, col) = (y, x)
    if coords.size == 0:
        return 0.0

    pts = coords[:, ::-1].astype(np.float32)  # (x, y)
    rect = cv2.minAreaRect(pts)
    angle = rect[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    return float(angle)


def rotate_image(img: np.ndarray, angle: float) -> np.ndarray:
    (h, w) = img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        img, M, (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE
    )
    return rotated


def remove_margins(binary: np.ndarray, padding: int = 20) -> np.ndarray:
    # Ensure text is dark on light background:
    if np.mean(binary) > 127:
        # text likely white on dark background -> invert
        bin_inv = 255 - binary
    else:
        bin_inv = binary
    coords = cv2.findNonZero(255 - bin_inv if np.mean(bin_inv) > 127 else bin_inv)
    # (simpler: use np.where on thresholded image, then boundingRect)
    pts = np.column_stack(np.where(bin_inv < 128))  # text pixels (y, x)
    if pts.size == 0:
        return binary
    x, y, w, h = cv2.boundingRect(pts[:, ::-1].astype(np.int32))
    x0 = max(x - padding, 0)
    y0 = max(y - padding, 0)
    x1 = min(x + w + padding, binary.shape[1])
    y1 = min(y + h + padding, binary.shape[0])
    return binary[y0:y1, x0:x1]


def pdf_to_images_pymupdf(pdf_path: Path, dpi: int = DPI):
    """
    Render each page of a PDF as a high-DPI BGR image.
    NO rotation, NO OSD here. Orientation is handled later.
    Returns list of (page_index, img_bgr).
    """
    images = []
    try:
        doc = fitz.open(str(pdf_path))
    except Exception as e:
        print(f"ERROR opening {pdf_path}: {e}")
        return images

    zoom = dpi / 72.0  # 72 DPI = default PDF resolution
    mat = fitz.Matrix(zoom, zoom)

    for page_idx in range(len(doc)):
        try:
            page = doc[page_idx]

            # Just render the page with zoom
            pix = page.get_pixmap(matrix=mat, alpha=False)

            arr = np.frombuffer(pix.samples, dtype=np.uint8)
            expected = pix.h * pix.w * pix.n
            if arr.size != expected:
                print(
                    #f"WARNING: buffer size mismatch on {pdf_path.name} "
                    f"page {page_idx+1}: {arr.size} != {expected}"
                )
                continue

            img = arr.reshape((pix.h, pix.w, pix.n))

            # Convert to BGR
            if pix.n == 1:
                img_bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif pix.n == 3:
                img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            elif pix.n == 4:
                img_bgr = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
            else:
                print(f"Unsupported channel count {pix.n} on {pdf_path.name}")
                continue

            images.append((page_idx + 1, img_bgr))

        except Exception as e:
            pass #print(f"ERROR rendering page {page_idx+1} of {pdf_path.name}: {e}")

    try:
        doc.close()
    except:
        pass

    return images



# %% [markdown]
# ## Cell 4 – Preprocess a single page image

# %%
def preprocess_page_image(img_bgr: np.ndarray) -> np.ndarray:
    """
    Full preprocessing for one page:
      - grayscale
      - denoise
      - increase contrast
      - convert to B&W
      - (small) deskew
      - remove margins
      - enforce portrait orientation

    Returns final B&W image (0/255, uint8).
    """
    # 1) Grayscale
    gray = to_grayscale(img_bgr)

    # 2) Denoise (light)
    gray = denoise(gray)

    # 3) Contrast
    gray = increase_contrast(gray)

    # 4) B&W (Otsu)
    bw = to_binary(gray)

    # 5) Deskew – ONLY small angles to avoid 90° flips
    angle = compute_skew_angle(bw)
    if -5.0 <= angle <= 5.0:
        bw = rotate_image(bw, angle)
    else:
        pass #print(f"[Stage 1]   Skipping deskew, abnormal angle: {angle:.2f}°")

    # 6) Remove margins – simple bounding box on dark pixels
    img_for_box = bw if np.mean(bw) < 127 else 255 - bw
    ys, xs = np.where(img_for_box < 128)  # text pixels
    if len(xs) > 0:
        x0, x1 = xs.min(), xs.max()
        y0, y1 = ys.min(), ys.max()
        padding = 20
        x0 = max(x0 - padding, 0)
        y0 = max(y0 - padding, 0)
        x1 = min(x1 + padding, bw.shape[1])
        y1 = min(y1 + padding, bw.shape[0])
        bw_cropped = bw[y0:y1, x0:x1]
    else:
        bw_cropped = bw

    # 7) Enforce portrait orientation:
    # If width > height, rotate 90° (flip direction if needed)
    h, w = bw_cropped.shape[:2]
    if w > h:
        bw_cropped = cv2.rotate(bw_cropped, cv2.ROTATE_90_COUNTERCLOCKWISE)
        # If you see them upside down, change to:
        # bw_cropped = cv2.rotate(bw_cropped, cv2.ROTATE_90_CLOCKWISE)

    return bw_cropped



# %% [markdown]
# ## Cell 5 – Process one PDF → multiple cleaned PNG page

# %%
def preprocess_pdf(pdf_path: Path, out_dir: Path = PREPROC_DIR, dpi: int = DPI):
    """
    For a given PDF:
      - render pages at high DPI
      - preprocess each page
      - save each as PNG in out_dir

    Returns: list of (page_index, output_path)
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    # 👇 PRINT: which PDF we are working on
    print(f"\n[Stage 1] Processing PDF: {pdf_path}")

    images = pdf_to_images_pymupdf(pdf_path, dpi=dpi)

    if not images:
        print(f"[Stage 1] WARNING: No pages rendered for {pdf_path.name}")
        return []

    outputs = []
    for page_idx, img_bgr in images:
        # 👇 PRINT: page-level progress
        print(f"[Stage 1]   Preprocessing page {page_idx} of {pdf_path.name}")

        bw_clean = preprocess_page_image(img_bgr)

        out_name = f"{pdf_path.stem}_page_{page_idx:03d}.png"
        out_path = out_dir / out_name

        cv2.imwrite(str(out_path), bw_clean)
        outputs.append((page_idx, out_path))

    print(f"[Stage 1]   Saved {len(outputs)} pages for {pdf_path.name}")
    return outputs



# %% [markdown]
# ## Cell 6 – Batch over all PDFs

# %%
def batch_preprocess_pdfs(pdf_dir: Path = PDF_DIR, out_dir: Path = PREPROC_DIR):
    pdf_files = sorted(pdf_dir.glob("*.pdf"))

    # 👇 PRINT: how many PDFs we found
    print(f"[Stage 1] Looking for PDFs in: {pdf_dir}")
    print(f"[Stage 1] Found {len(pdf_files)} PDF(s).")

    all_results = {}
    for pdf_path in pdf_files:
        outputs = preprocess_pdf(pdf_path, out_dir=out_dir, dpi=DPI)
        all_results[str(pdf_path)] = outputs

    print(f"[Stage 1] Done. Processed {len(pdf_files)} PDF(s).")
    return all_results

# Run this once to build Stage 1 for all your docs:
# results = batch_preprocess_pdfs()
