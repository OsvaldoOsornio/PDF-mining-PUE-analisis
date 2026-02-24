# Demo Guide (Windows)

## Objetivo
Ejecutar una demo completa Stage 1->4 con datos sinteticos y validar el resultado automaticamente.

## Requisitos
1. Python 3.11+
2. Tesseract OCR instalado y visible en `PATH`
3. Idiomas OCR `eng` y `spa` disponibles

## Ejecutar en un comando
```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_demo.ps1
```

## Flujo que ejecuta el script
1. `python -m src.cli preflight`
2. `python scripts/generate_synthetic_demo.py`
3. `python -m src.cli run --config configs/demo_scan.toml --clean`
4. `python scripts/validate_demo_output.py`

## Artefactos esperados
- PDF sintetico: `data/input_raw_pdfs/synthetic_demo_apu.pdf`
- OCR + tokens: `data/stage2_ocr_txt/`
- APUs agrupados: `data/stage2_1_grouped/`
- Debug Stage 3: `data/stage3_boxes/`
- Excel final: `data/output_excel/apu_resumen.xlsx`

## Validacion automatica
El validador compara `data/output_excel/apu_resumen.xlsx` contra:
- `examples/synthetic_demo/expected_values.json`

Si hay diferencias, termina con exit code `1`.

