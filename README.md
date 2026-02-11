# Pdf to Excel PUE

Small pipeline to convert PUE PDF catalogs into structured Excel output.

## Overview

The pipeline processes raw PDFs through preprocessing, page grouping, OCR, section detection and value extraction, then exports results to Excel.

High-level stages:
- Stage 1: Preprocess (clean/normalize PDFs)
- Stage 2: Group pages and produce tokenized data
- Stage 2B: OCR (produce plain text)
- Stage 3: Sectioning & extraction (boxes, values, concepto extract/clean)
- Stage 4: Export to Excel

## Repository layout

- `data/` — input and output folders (see below)
- `src/` — main scripts and pipeline code
  - `src/pipeline.py` — top-level pipeline entry
  - `src/stage1_preprocess.py` — preprocessing
  - `src/stage2_1_group_pages.py`, `src/stage2_1group_pages_json.py` — group pages / tokens
  - `src/stage2_ocr.py` — OCR processing
  - `src/stage4_export.py` — export results to Excel
  - `src/stage3/` — extraction logic (runner, section parsers, concepto files)

Data folders used by the pipeline:
- `data/input_raw_pdfs/` — raw PDFs input
- `data/stage2_ocr_txt/` — OCR text outputs
- `data/stage2_1_grouped/` — grouped page outputs and tokens
- `data/output_excel/` — exported Excel files

## Requirements

This project uses Python; install dependencies from `requirements.txt`.

On Windows PowerShell (example):

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running the pipeline

Primary entry (recommended):

```powershell
python src\pipeline.py
```

You can run individual stages for debugging:

```powershell
python src\stage1_preprocess.py
python src\stage2_1_group_pages.py
python src\stage2_ocr.py
python src\stage3\runner.py
python src\stage4_export.py
```

Adjust CLI args in each script as needed (inspect the script top-level `if __name__ == "__main__"` block).

## Mermaid workflow diagram

Paste the block below into a Mermaid renderer (VS Code Mermaid preview or mermaid-cli) to visualize the pipeline.

```mermaid
flowchart TD
  A[Input PDFs\ndata/input_raw_pdfs] --> B[Stage 1: Preprocess\nsrc/stage1_preprocess.py]
  B --> C[Stage 2A: Group Pages\nsrc/stage2_1_group_pages.py\nsrc/stage2_1group_pages_json.py]
  C --> D[Stage 2B: OCR\nsrc/stage2_ocr.py\ndata/stage2_ocr_txt]
  D --> E[Stage 3: Sectioning & Extraction\nsrc/stage3/runner.py\nsrc/stage3/section_boxes.py\nsrc/stage3/section_values.py\nsrc/stage3/concepto_extract.py\nsrc/stage3/concepto_clean.py]
  E --> F[Quality Assurance / Tests\nsrc/stage3/qa_stage3_1.py\nsrc/stage3/test_section_boxes.py]
  F --> G[Stage 4: Export\nsrc/stage4_export.py\noutput -> data/output_excel]
```

## Key files
- See `src/` for pipeline scripts and `src/stage3/` for extraction and parsing logic.

## Tests & QA

Lightweight tests live in `src/stage3/test_section_boxes.py` and `src/stage3/qa_stage3_1.py` — run them with your preferred test runner or directly.

## Next steps (suggested)
- Optionally render the Mermaid diagram to a PNG and add to `docs/` or `LEARNING_LOG.md`.
- Add usage examples and sample input PDFs into `data/` for reproducible runs.

---
Generated README for developer reference.
