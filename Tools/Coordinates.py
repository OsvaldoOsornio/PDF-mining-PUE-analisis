"""from pypdf import PdfReader

reader = PdfReader("your.pdf")
page = reader.pages[3812]

print("Lower-left:", page.mediabox.lower_left)
print("Upper-right:", page.mediabox.upper_right)
"""

#%% Imports
import fitz  # PyMuPDF
from pathlib import Path

#%% Configuration
BASE_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = BASE_DIR  / "data" / "input_raw_pdfs"
pdf_path = PDF_DIR / "5200008271 PU CONTRATO ORIGINAL PART. 1.pdf"
page_index = 106  # 0-based index: 0 = first page

# RANGES IN POINTS (x0, y0, x1, y1)
# Put here the coordinates you want to test
rects_points = {
    "range1": (70, 200, 390, 470),   # your current guess
    "range2": (40, 192, 460, 240),   # example variation # green
    "range3": (95, 180, 390, 490),   # another example
}

#%% Open PDF and load page
doc = fitz.open(str(pdf_path))
page = doc.load_page(page_index)

#%% Draw rectangles on a copy of the page and save overview image
# (so you see the 3 boxes on the full page)

# We work on the same page object; this only affects the in-memory doc
colors = {
    "range1": (1, 0, 0),  # red
    "range2": (0, 1, 0),  # green
    "range3": (0, 0, 1),  # blue
}

for name, coords in rects_points.items():
    rect = fitz.Rect(*coords)
    color = colors[name]
    # draw rectangle
    page.draw_rect(rect, color=color, width=1)
    # label
    page.insert_text(
        (rect.x0 + 3, rect.y1 + 3),
        name,
        fontsize=8,
        color=color,
    )

overview_pix = page.get_pixmap()
overview_path = pdf_path.with_name(pdf_path.stem + f"_page{page_index+1}_overview.png")
overview_pix.save(str(overview_path))
print(f"Saved overview with rectangles to: {overview_path}")

#%% Save one cropped image per range
for name, coords in rects_points.items():
    rect = fitz.Rect(*coords)
    pix = page.get_pixmap(clip=rect)
    out_path = pdf_path.with_name(pdf_path.stem + f"_page{page_index+1}_{name}.png")
    pix.save(str(out_path))
    print(f"Saved cropped image for {name} to: {out_path}")

doc.close()
