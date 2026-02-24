from __future__ import annotations

from pathlib import Path
import fitz


SYNTHETIC_ROWS = (
    {
        "apu_key": "70.01",
        "concepto": "TRAZO Y NIVELACION EN AREA DE TRABAJO",
        "materiales": 600.0,
        "mano_obra": 400.0,
        "costo_directo": 1000.0,
        "precio_unitario": 1200.0,
        "pass_all": True,
    },
    {
        "apu_key": "70.02",
        "concepto": "EXCAVACION MANUAL EN TERRENO TIPO II",
        "materiales": 700.0,
        "mano_obra": 300.0,
        "costo_directo": 1000.0,
        "precio_unitario": 1200.0,
        "pass_all": True,
    },
)


def _format_money(value: float) -> str:
    return f"{value:.2f}"


def _build_page_lines(row: dict) -> list[str]:
    return [
        f"ANALISIS : {row['apu_key']}",
        "CONCEPTO",
        row["concepto"],
        f"MATERIALES : {_format_money(row['materiales'])}",
        f"MANO DE OBRA : {_format_money(row['mano_obra'])}",
        f"COSTO DIRECTO : {_format_money(row['costo_directo'])}",
        f"PRECIO UNITARIO : {_format_money(row['precio_unitario'])}",
    ]


def generate_synthetic_demo_pdf(
    output_dir: Path,
    *,
    filename: str = "synthetic_demo_apu.pdf",
    clean_existing: bool = True,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    if clean_existing:
        for old_file in output_dir.glob("synthetic_demo_*.pdf"):
            old_file.unlink(missing_ok=True)
        (output_dir / filename).unlink(missing_ok=True)

    out_pdf = output_dir / filename
    doc = fitz.open()

    for row in SYNTHETIC_ROWS:
        page = doc.new_page(width=595, height=842)
        y = 110
        for line in _build_page_lines(row):
            page.insert_text(
                (72, y),
                line,
                fontsize=20,
                fontname="helv",
                color=(0, 0, 0),
            )
            y += 72

    doc.save(str(out_pdf))
    doc.close()
    return out_pdf
