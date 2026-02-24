# Troubleshooting OCR on Windows

## 1) `tesseract` no se reconoce como comando
Sintoma:
- `python -m src.cli preflight` falla con "Command 'tesseract' not found in PATH."

Accion:
1. Instala Tesseract OCR.
2. Agrega la carpeta de instalacion a `PATH`, por ejemplo:
   - `C:\Program Files\Tesseract-OCR`
3. Abre una terminal nueva y valida:
```powershell
tesseract --version
```

## 2) Falta idioma `spa` o `eng`
Sintoma:
- Preflight indica "Missing required languages: spa" o "eng".

Accion:
1. Verifica idiomas instalados:
```powershell
tesseract --list-langs
```
2. Instala los paquetes faltantes en tu `tessdata`.
3. Si usas `TESSDATA_PREFIX`, verifica que apunte al directorio correcto.

## 3) El demo no genera filas en Excel
Checklist:
1. Confirmar que existe `data/input_raw_pdfs/synthetic_demo_apu.pdf`.
2. Revisar si Stage 2 genero `*.tokens.json` en `data/stage2_ocr_txt/`.
3. Revisar APUs agrupados en `data/stage2_1_grouped/`.
4. Ejecutar de nuevo con limpieza:
```powershell
python -m src.cli demo --config configs/demo_scan.toml --clean
```

## 4) Validacion de salida falla
Ejecuta manualmente:
```powershell
python scripts/validate_demo_output.py --expected examples/synthetic_demo/expected_values.json --excel data/output_excel/apu_resumen.xlsx
```

El mensaje de error indicara `apu_key` y campo que no coinciden.

