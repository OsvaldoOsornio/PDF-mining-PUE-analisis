from pathlib import Path
import sys
import time

# ------------------------------------
# Project base & imports
# ------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR / "src"))

from stage1_preprocess import batch_preprocess_pdfs

from stage2_ocr import (
    batch_ocr_preprocessed_pages,
    batch_extract_text_from_digital_pdfs,
)

from stage2_1_group_pages import group_txt_by_apu

from stage2_1group_pages_json import group_tokens_json_by_apu

# NEW: use the modular stage3 package
from stage3.runner import ( 
    batch_parse_apu_pages, 
    batch_parse_apu_tokens
)
from stage3.profiles import (
    PERFIL_ANEXO7_VERTICAL,
    PERFIL_SUMAS_BLOCKS,
)
from stage3.qa_stage3_1 import apply_stage3_1_qa


from stage4_export import export_apu_dataframe_to_excel

# ------------------------------------
# Paths used by Stage 2 / 2.1 / 3
# ------------------------------------
OCR_TXT_DIR = BASE_DIR  / "data" / "stage2_ocr_txt"
GROUPED_DIR = BASE_DIR  / "data" / "stage2_1_grouped"

# ------------------------------------
# CONFIG – EDIT ONLY THIS BLOCK
# ------------------------------------

# How are your PDFs?
MODE = "digital"   # "digital" or "scan"
 
# Which stages do you want to run?
RUN_STAGE_1 = False   # Preprocess PDF → PNG (only for scanned PDFs)
RUN_STAGE_2 = True     # OCR or digital-text extraction → TXT/page
RUN_STAGE_2_1 = False  # Group TXT pages by APU (one TXT per APU)
RUN_STAGE_2_1_TOKENS = True # Group JSON pages by APU (one JSON per APU)
RUN_STAGE_3 = False    # Parse TXT → DataFrame
RUN_STAGE_3_TOKENS = True   # NEW: Stage 3 from grouped token JSON (boxes+values)
RUN_STAGE_4 = True    # Export DataFrame → Excel

# Stage 2.1 – regex to detect the APU key (partida / análisis) in TXT
# Example for: "Análisis: 70.01"
PARTIDA_TRIGGER = r"An[áa]lisis\s*[:\-]?\s*([0-9.]+(?:[.-][0-9]+)*)"
# Example alternative for: "Partida No. 70.01"
# PARTIDA_TRIGGER = r"Partida\s+No\.\s*([0-9.]+)"

# Stage 3 – choose which PROFILE (format) to use
# For Anexo 7 vertical-style:
# ACTIVE_PROFILE = PERFIL_ANEXO7_VERTICAL
# For the new "SUBTOTAL blocks" format (sumas):
# PUE_SECTION_BOX_V1
PROFILE_NAME = "PUE_SECTION_BOX_V1"   # or whatever key you put in PROFILE_REGISTRY


# ------------------------------------
# Pipeline
# ------------------------------------

def run_full_pipeline():
    df_apu = None

    # ---------- STAGE 1 ----------
    if MODE == "scan" and RUN_STAGE_1:
        print("\n=== STAGE 1: PREPROCESS PDFs (SCANNED) ===")
        t1 = time.time()
        batch_preprocess_pdfs()
        print(f"[Timing] Stage 1 took {time.time() - t1:.2f} seconds")
    else: 
        None

    # ---------- STAGE 2 ----------
    if RUN_STAGE_2:
        if MODE == "scan":
            print("\n=== STAGE 2: OCR PAGES (SCANNED) ===")
            t2 = time.time()
            batch_ocr_preprocessed_pages()
            print(f"[Timing] Stage 2 took {time.time() - t2:.2f} seconds")
        elif MODE == "digital":
            print("\n=== STAGE 2: EXTRACT TEXT FROM DIGITAL PDFs ===")
            t2 = time.time()
            batch_extract_text_from_digital_pdfs()
            print(f"[Timing] Stage 2/Digital took {time.time() - t2:.2f} seconds")
    else:
        None

    # ---------- STAGE 2.1 (GROUPING) ----------
    if RUN_STAGE_2_1_TOKENS:
        print("\n=== STAGE 2.1: GROUP TOKEN JSON PAGES BY APU ===")
        t21 = time.time()
        group_tokens_json_by_apu(
            trigger_regex=PARTIDA_TRIGGER,
            y_top_cutoff=None,
            y_bottom_cutoff=None,
        )
        print(f"[Timing] Stage 2.1/Tokens took {time.time() - t21:.2f} seconds")

    elif RUN_STAGE_2_1:
        print("\n=== STAGE 2.1: GROUP TXT PAGES BY APU ===")
        t21 = time.time()
        group_txt_by_apu(trigger_regex=PARTIDA_TRIGGER)
        print(f"[Timing] Stage 2.1/TXT took {time.time() - t21:.2f} seconds")

    else:
        pass



   # ---------- STAGE 3 (SINGLE DISPATCHER) ----------

    if RUN_STAGE_3_TOKENS:
        print("\n=== STAGE 3: PARSE APU TOKENS (BOXES+VALUES) ===")
        t3 = time.time()
        df_apu = batch_parse_apu_tokens(
            profile_name=PROFILE_NAME,
            out_dir=BASE_DIR / "data" / "stage3_boxes",
            y_top_cutoff=None,
            y_bottom_cutoff=None,
        )
        print(f"[Timing] Stage 3/Tokens took {time.time() - t3:.2f} seconds")

    elif RUN_STAGE_3:
        print("\n=== STAGE 3: PARSE APU TXT ===")
        t3 = time.time()
        df_apu = batch_parse_apu_pages(
            profile_name=PROFILE_NAME,
            trigger_word=PARTIDA_TRIGGER,
            txt_dir=GROUPED_DIR if RUN_STAGE_2_1 else OCR_TXT_DIR,
        )
        print(f"[Timing] Stage 3/TXT took {time.time() - t3:.2f} seconds")


    # ---------- STAGE 3.1 QA ----------
    if df_apu is not None and not df_apu.empty:
        df_apu = apply_stage3_1_qa(
            df_apu,
            component_cols=None,     # use headers
            print_summary=True       # prints pass_all + missing-rates
        )


    # ---------- STAGE 4 ----------
    if RUN_STAGE_4:
        if df_apu is None:
            print("\n[WARNING] Stage 4 requested but df_apu is None (Stage 3 skipped or failed).")
        else:
            print("\n=== STAGE 4: EXPORT TO EXCEL ===")
            t4 = time.time()
            # quick coverage check
            cols = [c for c in df_apu.columns if c not in ("apu_key", "source_file")]
            if cols:
                missing = df_apu[cols].isna().mean().sort_values(ascending=False)
                #print("\n[QA] Missing-rate by field (top 10):")
                #print(missing.head(10))

            drop_cols = ["delta_cd", "delta_cd_pct", "fail_reason_pu", "delta_pu", "delta_pu_pct", "concepto_preview"]
            df_apu = df_apu.drop(columns=drop_cols, errors="ignore")
            export_apu_dataframe_to_excel(df_apu, filename="apu_resumen.xlsx")
            print(f"[Timing] Stage 4 took {time.time() - t4:.2f} seconds")
    else:
        None

    return df_apu



if __name__ == "__main__":
    run_full_pipeline()