from __future__ import annotations

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "data" / "output_excel"


def export_apu_dataframe_to_excel(
    df: pd.DataFrame,
    filename: str = "apu_resumen.xlsx",
    output_dir: Path | None = None,
) -> Path:
    """Export parsed APU data to an Excel file and auto-size columns."""
    target_dir = output_dir or DEFAULT_OUTPUT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / filename

    if df is None or df.empty:
        print("[Stage 4] WARNING: DataFrame is empty or None. Skipping Excel export.")
        return out_path

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="APUs")
        worksheet = writer.sheets["APUs"]

        for col_cells in worksheet.columns:
            max_len = len(str(col_cells[0].value or ""))
            for cell in col_cells[1:]:
                if cell.value is not None:
                    max_len = max(max_len, len(str(cell.value)))
            worksheet.column_dimensions[col_cells[0].column_letter].width = min(max_len + 2, 60)

    print(f"[Stage 4] Excel exported to: {out_path}")
    return out_path

