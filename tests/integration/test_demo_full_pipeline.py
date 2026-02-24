from __future__ import annotations

import pytest

from pipeline import clean_pipeline_artifacts, run_full_pipeline
from pipeline_config import PipelineSettings
from preflight import check_tesseract_available, detect_tesseract_languages
from synthetic_demo import generate_synthetic_demo_pdf


@pytest.mark.ocr_integration
def test_demo_full_pipeline(tmp_path):
    tesseract_ok = check_tesseract_available().ok
    langs, _ = detect_tesseract_languages()
    if not tesseract_ok or not {"eng", "spa"}.issubset(langs):
        pytest.skip("Skipping OCR integration: tesseract with eng+spa is not available.")

    settings = PipelineSettings(
        base_dir=tmp_path,
        data_dir=tmp_path / "data",
        mode="scan",
        run_stage_1=True,
        run_stage_2=True,
        run_stage_2_1=False,
        run_stage_2_1_tokens=True,
        run_stage_3=False,
        run_stage_3_tokens=True,
        run_stage_4=True,
        partida_trigger=r"AN[A\u00c1]LISIS\s*[:\-]?\s*([0-9.]+(?:[.-][0-9]+)*)",
        output_filename="apu_resumen.xlsx",
    ).validate()

    clean_pipeline_artifacts(settings, clean_input_raw_pdfs=True)
    generate_synthetic_demo_pdf(settings.input_raw_pdfs_dir, clean_existing=True)

    df = run_full_pipeline(settings)
    assert df is not None
    assert not df.empty
    assert len(df) >= 2
    assert "apu_key" in df.columns
    assert "pass_all" in df.columns

    out_excel = settings.output_excel_dir / settings.output_filename
    assert out_excel.exists()

