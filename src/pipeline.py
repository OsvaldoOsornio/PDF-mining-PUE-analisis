from __future__ import annotations

from pathlib import Path
import shutil
import time

try:
    from .pipeline_config import PipelineSettings, default_settings, load_settings_from_toml
    from .stage1_preprocess import batch_preprocess_pdfs
    from .stage2_ocr import batch_extract_text_from_digital_pdfs, batch_ocr_preprocessed_pages
    from .stage2_1_group_pages import group_txt_by_apu
    from .stage2_1group_pages_json import group_tokens_json_by_apu
    from .stage3.qa_stage3_1 import apply_stage3_1_qa
    from .stage3.runner import batch_parse_apu_pages, batch_parse_apu_tokens
    from .stage4_export import export_apu_dataframe_to_excel
except ImportError:
    from pipeline_config import PipelineSettings, default_settings, load_settings_from_toml
    from stage1_preprocess import batch_preprocess_pdfs
    from stage2_ocr import batch_extract_text_from_digital_pdfs, batch_ocr_preprocessed_pages
    from stage2_1_group_pages import group_txt_by_apu
    from stage2_1group_pages_json import group_tokens_json_by_apu
    from stage3.qa_stage3_1 import apply_stage3_1_qa
    from stage3.runner import batch_parse_apu_pages, batch_parse_apu_tokens
    from stage4_export import export_apu_dataframe_to_excel


def _reset_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for child in path.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink(missing_ok=True)


def clean_pipeline_artifacts(settings: PipelineSettings, *, clean_input_raw_pdfs: bool = False) -> None:
    clean_targets = [
        settings.stage1_preprocessed_dir,
        settings.stage2_ocr_txt_dir,
        settings.stage2_1_grouped_dir,
        settings.stage3_boxes_dir,
        settings.stage3_debug_dir,
        settings.output_excel_dir,
    ]
    if clean_input_raw_pdfs:
        clean_targets.insert(0, settings.input_raw_pdfs_dir)

    for target in clean_targets:
        _reset_dir(target)


def _ensure_runtime_dirs(settings: PipelineSettings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.input_raw_pdfs_dir.mkdir(parents=True, exist_ok=True)
    settings.stage1_preprocessed_dir.mkdir(parents=True, exist_ok=True)
    settings.stage2_ocr_txt_dir.mkdir(parents=True, exist_ok=True)
    settings.stage2_1_grouped_dir.mkdir(parents=True, exist_ok=True)
    settings.stage3_boxes_dir.mkdir(parents=True, exist_ok=True)
    settings.output_excel_dir.mkdir(parents=True, exist_ok=True)


def run_full_pipeline(settings: PipelineSettings | None = None):
    settings = (settings or default_settings()).validate()
    _ensure_runtime_dirs(settings)

    df_apu = None

    if settings.mode == "scan" and settings.run_stage_1:
        print("\n=== STAGE 1: PREPROCESS PDFs (SCANNED) ===")
        t1 = time.time()
        batch_preprocess_pdfs(
            pdf_dir=settings.input_raw_pdfs_dir,
            out_dir=settings.stage1_preprocessed_dir,
        )
        print(f"[Timing] Stage 1 took {time.time() - t1:.2f} seconds")

    if settings.run_stage_2:
        if settings.mode == "scan":
            print("\n=== STAGE 2: OCR PAGES (SCANNED) ===")
            t2 = time.time()
            batch_ocr_preprocessed_pages(
                in_dir=settings.stage1_preprocessed_dir,
                out_dir=settings.stage2_ocr_txt_dir,
            )
            print(f"[Timing] Stage 2 took {time.time() - t2:.2f} seconds")
        elif settings.mode == "digital":
            print("\n=== STAGE 2: EXTRACT TEXT FROM DIGITAL PDFs ===")
            t2 = time.time()
            batch_extract_text_from_digital_pdfs(
                pdf_dir=settings.input_raw_pdfs_dir,
                out_dir=settings.stage2_ocr_txt_dir,
            )
            print(f"[Timing] Stage 2/Digital took {time.time() - t2:.2f} seconds")

    if settings.run_stage_2_1_tokens:
        print("\n=== STAGE 2.1: GROUP TOKEN JSON PAGES BY APU ===")
        t21 = time.time()
        group_tokens_json_by_apu(
            tok_dir=settings.stage2_ocr_txt_dir,
            out_dir=settings.stage2_1_grouped_dir,
            trigger_regex=settings.partida_trigger,
            y_top_cutoff=settings.stage2_1_y_top_cutoff,
            y_bottom_cutoff=settings.stage2_1_y_bottom_cutoff,
        )
        print(f"[Timing] Stage 2.1/Tokens took {time.time() - t21:.2f} seconds")
    elif settings.run_stage_2_1:
        print("\n=== STAGE 2.1: GROUP TXT PAGES BY APU ===")
        t21 = time.time()
        group_txt_by_apu(
            txt_dir=settings.stage2_ocr_txt_dir,
            out_dir=settings.stage2_1_grouped_dir,
            trigger_regex=settings.partida_trigger,
        )
        print(f"[Timing] Stage 2.1/TXT took {time.time() - t21:.2f} seconds")

    if settings.run_stage_3_tokens:
        print("\n=== STAGE 3: PARSE APU TOKENS (BOXES+VALUES) ===")
        t3 = time.time()
        df_apu = batch_parse_apu_tokens(
            profile_name=settings.profile_name,
            grouped_dir=settings.stage2_1_grouped_dir,
            out_dir=settings.stage3_boxes_dir,
            y_top_cutoff=settings.stage3_y_top_cutoff,
            y_bottom_cutoff=settings.stage3_y_bottom_cutoff,
        )
        print(f"[Timing] Stage 3/Tokens took {time.time() - t3:.2f} seconds")
    elif settings.run_stage_3:
        print("\n=== STAGE 3: PARSE APU TXT ===")
        t3 = time.time()
        txt_dir = settings.stage2_1_grouped_dir if settings.run_stage_2_1 else settings.stage2_ocr_txt_dir
        df_apu = batch_parse_apu_pages(
            profile_name=settings.profile_name,
            trigger_word=settings.partida_trigger,
            txt_dir=txt_dir,
        )
        print(f"[Timing] Stage 3/TXT took {time.time() - t3:.2f} seconds")

    if df_apu is not None and not df_apu.empty:
        df_apu = apply_stage3_1_qa(
            df_apu,
            component_cols=None,
            print_summary=True,
        )

    if settings.run_stage_4:
        if df_apu is None:
            print("\n[WARNING] Stage 4 requested but df_apu is None (Stage 3 skipped or failed).")
        else:
            print("\n=== STAGE 4: EXPORT TO EXCEL ===")
            t4 = time.time()
            df_apu = df_apu.drop(columns=list(settings.drop_columns), errors="ignore")
            export_apu_dataframe_to_excel(
                df_apu,
                filename=settings.output_filename,
                output_dir=settings.output_excel_dir,
            )
            print(f"[Timing] Stage 4 took {time.time() - t4:.2f} seconds")

    return df_apu


def run_pipeline_from_config(config_path: str | Path):
    settings = load_settings_from_toml(config_path)
    return run_full_pipeline(settings)


if __name__ == "__main__":
    config_file = Path(__file__).resolve().parent.parent / "configs" / "default.toml"
    if config_file.exists():
        run_pipeline_from_config(config_file)
    else:
        run_full_pipeline(default_settings())
