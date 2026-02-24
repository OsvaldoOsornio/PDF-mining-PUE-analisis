# PUE PDF to Excel Pipeline

Pipeline de automatizacion en Python que convierte catalogos APU en PDF a un Excel validado para analisis de costos.

## Que resuelve
Equipos de obra y costos reciben APUs en PDF (escaneados o digitales) que normalmente se capturan a mano en Excel.
Este proyecto automatiza ese flujo para:

- extraer valores por seccion (materiales, mano de obra, etc.),
- validar consistencia numerica (QA),
- entregar salida tabular lista para analisis.

## Demo en 1 comando (Windows)
Desde la raiz del repositorio:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_demo.ps1
```

Este comando ejecuta:
1. `python -m src.cli preflight`
2. `python scripts/generate_synthetic_demo.py`
3. `python -m src.cli run --config configs/demo_scan.toml --clean`
4. `python scripts/validate_demo_output.py`

Salida esperada:
- `data/output_excel/apu_resumen.xlsx`

## Arquitectura
```mermaid
flowchart LR
    A[PDFs de entrada] --> B[Stage 1<br/>Preprocesamiento]
    B --> C[Stage 2<br/>OCR + tokens]
    C --> D[Stage 2.1<br/>Agrupacion por APU]
    D --> E[Stage 3<br/>Extraccion por secciones]
    E --> F[Stage 3.1<br/>QA de consistencia]
    F --> G[Stage 4<br/>Exportacion a Excel]
```

## Estructura principal
- `src/pipeline.py`: orquestacion end-to-end con `PipelineSettings`.
- `src/cli.py`: comandos `run`, `preflight`, `demo`.
- `src/preflight.py`: validaciones de entorno (Python, Tesseract, idiomas, directorios).
- `src/synthetic_demo.py`: generacion deterministic de PDF sintetico.
- `configs/default.toml`: configuracion base del pipeline.
- `configs/demo_scan.toml`: configuracion demo completa Stage 1->4.
- `scripts/run_demo.ps1`: lanzador de demo en un comando.
- `examples/synthetic_demo/expected_values.json`: resultados esperados de validacion.

## Instalacion
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Uso CLI
Preflight:
```powershell
python -m src.cli preflight
```

Ejecucion normal:
```powershell
python -m src.cli run --config configs/default.toml
```

Demo completa:
```powershell
python -m src.cli demo --config configs/demo_scan.toml --clean
```

## Calidad tecnica
- Lint: `python -m ruff check src Tools tests`
- Tests unitarios: `python -m pytest -q -m "not ocr_integration"`
- Smoke test OCR (manual/opt-in): `python -m pytest -q -m "ocr_integration"`
- CI en GitHub Actions: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)

## Documentacion adicional
- Guia demo: [`docs/DEMO.md`](docs/DEMO.md)
- Troubleshooting Windows OCR: [`docs/TROUBLESHOOTING_WINDOWS.md`](docs/TROUBLESHOOTING_WINDOWS.md)
- Bitacora tecnica: [`LEARNING_LOG.md`](LEARNING_LOG.md)

## English TL;DR
This repository showcases a Python automation pipeline that extracts APU cost data from PDF files (including OCR flow), validates numeric consistency, and exports analyst-ready Excel outputs.
It includes a one-command Windows demo with synthetic public-safe data and reproducible validation.

